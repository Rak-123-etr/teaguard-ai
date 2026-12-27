"""
TeaGuard AI - Base Station / Proxy Web Server

Run directly inside Antigravity IDE terminal:
    python app.py

Architecture:
    - Works standalone on PC (live webcam/upload + local EfficientNet-B0 + voice assistant)
    - ALSO acts as the Base Station / Proxy Server receiving analyzed leaf results
      from a Raspberry Pi 3 B+ drone edge agent (`drone_pi/pi_drone_agent.py`)
      over Wi-Fi/hotspot via POST /api/drone/ingest.
"""

from __future__ import annotations

import base64
import json
import os
import re
import socket
import threading
import time
import uuid
import webbrowser
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory

from knowledge_base import DISEASE_KB, SUPPORTED_LANGUAGES, answer_voice_question, get_localized_disease, list_all_diseases

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
DRONE_DATA_DIR = BASE_DIR / "drone_data"
DRONE_IMAGES_DIR = DRONE_DATA_DIR / "images"
DRONE_SCANS_FILE = DRONE_DATA_DIR / "scans.json"
MAX_DRONE_SCANS = 100

load_dotenv(BASE_DIR / ".env")

BASE_STATION_ONLY = os.getenv("BASE_STATION_ONLY", "0").lower() in ("1", "true", "yes")

DRONE_DATA_DIR.mkdir(parents=True, exist_ok=True)
DRONE_IMAGES_DIR.mkdir(parents=True, exist_ok=True)

app = Flask(__name__, static_folder=str(STATIC_DIR), static_url_path="/static")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB upload limit


class _LiteCloudEngine:
    """Zero-PyTorch Base Station engine for low-RAM cloud hosting (Render/Railway)."""

    def __init__(self) -> None:
        self._runtime_gemini_key: str | None = None
        self._gemini_model = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    def set_runtime_gemini_key(self, api_key: str | None) -> None:
        self._runtime_gemini_key = (api_key or "").strip() or None

    @property
    def gemini_api_key(self) -> str | None:
        return self._runtime_gemini_key or (os.getenv("GEMINI_API_KEY") or "").strip() or None

    @property
    def gemini_enabled(self) -> bool:
        return bool(self.gemini_api_key)

    def status(self) -> dict:
        return {
            "base_station_only": True,
            "local_model_ready": True,
            "local_model_loading": False,
            "local_model_error": None,
            "local_model_repo": "Edge ONNX on Raspberry Pi Drone",
            "device": "cloud-proxy",
            "num_tea_classes": len(DISEASE_KB),
            "gemini_enabled": self.gemini_enabled,
            "gemini_model": self._gemini_model,
        }

    def load_local_model_async(self) -> None:
        pass

    def predict(self, image_bytes: bytes, lang: str = "en", use_gemini: bool = False) -> dict:
        if self.gemini_enabled:
            import requests

            lang_name = {"en": "English", "hi": "Hindi", "bn": "Bengali"}.get(lang, "English")
            b64 = base64.b64encode(image_bytes).decode("ascii")
            prompt = (
                "You are an expert tea agronomist analyzing a photo of a tea leaf (Camellia sinensis). "
                "Respond strictly in valid JSON (no markdown fences) with these exact keys:\n"
                '{"is_tea_leaf": true/false, "disease_id": one of '
                '["tea_healthy","tea_algal_leaf_spot","tea_anthracnose","tea_bird_s_eyespot",'
                '"tea_brown_blight","tea_gray_blight","tea_red_leaf_spot","tea_white_spot","other"], '
                '"name": "Disease Name", "scientific_name": "...", "category": "...", '
                '"severity": "None|Low|Moderate|High", "confidence": 0.0-1.0, '
                '"short_description": "...", "symptoms": ["..."], "primary_solution": "...", '
                '"organic_remedies": ["..."], "recommended_treatment": ["..."], "prevention": ["..."], '
                f'"spoken_summary": "2-3 concise spoken sentences in {lang_name} stating the disease and primary solution."}}'
            )
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{self._gemini_model}:generateContent?key={self.gemini_api_key}"
            resp = requests.post(
                url,
                json={
                    "contents": [{"parts": [{"text": prompt}, {"inline_data": {"mime_type": "image/jpeg", "data": b64}}]}],
                    "generationConfig": {"temperature": 0.2, "responseMimeType": "application/json"},
                },
                timeout=25,
            )
            resp.raise_for_status()
            parsed = json.loads(resp.json()["candidates"][0]["content"]["parts"][0]["text"])
            disease_id = parsed.get("disease_id", "other")
            conf = float(parsed.get("confidence", 0.75))
            color = "#10b981" if disease_id == "tea_healthy" else "#f97316"
            return {
                "engine": f"gemini:{self._gemini_model}",
                "engine_label": f"Gemini Vision AI ({self._gemini_model})",
                "disease_id": disease_id,
                "confidence": round(conf, 4),
                "raw_confidence": round(conf, 4),
                "tea_likelihood": 1.0 if parsed.get("is_tea_leaf", True) else 0.25,
                "disease": {
                    "id": disease_id,
                    "name": parsed.get("name", "Tea Leaf Assessment"),
                    "scientific_name": parsed.get("scientific_name", ""),
                    "category": parsed.get("category", "AI Visual Analysis"),
                    "severity": parsed.get("severity", "Moderate"),
                    "severity_level": 0 if disease_id == "tea_healthy" else 2,
                    "badge_color": color,
                    "short_description": parsed.get("short_description", ""),
                    "symptoms": parsed.get("symptoms", []),
                    "primary_solution": parsed.get("primary_solution", ""),
                    "primary_solution_localized": parsed.get("primary_solution", ""),
                    "organic_remedies": parsed.get("organic_remedies", []),
                    "recommended_treatment": parsed.get("recommended_treatment", []),
                    "prevention": parsed.get("prevention", []),
                    "spoken_summary": parsed.get("spoken_summary", parsed.get("primary_solution", "")),
                    "language": lang,
                },
                "top_predictions": [{"id": disease_id, "name": parsed.get("name", disease_id), "probability": round(conf, 4), "raw_probability": round(conf, 4), "badge_color": color}],
                "warnings": [] if parsed.get("is_tea_leaf", True) else ["Gemini noted this may not be a clear tea leaf photo."],
                "inference_ms": 0,
            }
        raise RuntimeError(
            "This Cloud Base Station runs in lightweight Drone Proxy mode (no PyTorch). "
            "Open the 'Drone Feed' tab for live Raspberry Pi AI detections, or add a Gemini API key in Settings for direct cloud photo analysis."
        )

    def chat(
        self,
        question: str,
        current_disease_id: str | None = None,
        current_disease_name: str | None = None,
        confidence: float | None = None,
        lang: str = "en",
        use_gemini: bool = True,
    ) -> dict:
        if use_gemini and self.gemini_enabled:
            try:
                import requests

                lang_name = {"en": "English", "hi": "Hindi", "bn": "Bengali"}.get(lang, "English")
                ctx = ""
                if current_disease_id and current_disease_id in DISEASE_KB:
                    d = DISEASE_KB[current_disease_id]
                    ctx = f"Latest scanned leaf diagnosis: {d['name']} ({d['scientific_name']}), confidence {(confidence or 0)*100:.0f}%, severity {d['severity']}. Primary solution: {d['primary_solution']}."
                elif current_disease_name:
                    ctx = f"Latest scanned leaf diagnosis: {current_disease_name}."
                prompt = f"You are TeaGuard AI, a friendly concise voice assistant for tea farmers. Reply in {lang_name} in 2-4 plain sentences suitable for reading aloud (no markdown). {ctx}\n\nUser question: {question}"
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{self._gemini_model}:generateContent?key={self.gemini_api_key}"
                r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 0.4}}, timeout=15)
                r.raise_for_status()
                return {"answer": r.json()["candidates"][0]["content"]["parts"][0]["text"].strip(), "engine": f"gemini:{self._gemini_model}"}
            except Exception:  # noqa: BLE001
                pass
        return {
            "answer": answer_voice_question(question=question, current_disease_id=current_disease_id, confidence=confidence, lang=lang),
            "engine": "local-knowledge-assistant",
        }


if BASE_STATION_ONLY:
    engine = _LiteCloudEngine()
else:
    from model_service import TeaDiseaseEngine

    engine = TeaDiseaseEngine()

_drone_lock = threading.Lock()
_drone_state: dict = {
    "devices": {},
    "pending_commands": {},
}


# ---------------- Standard Web / Local AI Routes ----------------

@app.route("/")
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.route("/api/status", methods=["GET"])
def api_status():
    return jsonify(
        {
            "ok": True,
            "app": "TeaGuard AI",
            "languages": SUPPORTED_LANGUAGES,
            "engine": engine.status(),
        }
    )


@app.route("/api/diseases", methods=["GET"])
def api_diseases():
    lang = request.args.get("lang", "en")
    return jsonify({"ok": True, "diseases": list_all_diseases(lang=lang)})


@app.route("/api/settings", methods=["POST"])
def api_settings():
    data = request.get_json(silent=True) or {}
    if "gemini_api_key" in data:
        engine.set_runtime_gemini_key(data.get("gemini_api_key"))
    return jsonify({"ok": True, "engine": engine.status()})


@app.route("/api/predict", methods=["POST"])
def api_predict():
    lang = "en"
    use_gemini = False
    image_bytes: bytes | None = None

    if request.content_type and "multipart/form-data" in request.content_type:
        lang = request.form.get("lang", "en")
        use_gemini = request.form.get("use_gemini", "false").lower() in ("true", "1", "yes")
        file = request.files.get("image")
        if file:
            image_bytes = file.read()
    else:
        data = request.get_json(silent=True) or {}
        lang = data.get("lang", "en")
        use_gemini = bool(data.get("use_gemini", False))
        raw_b64 = data.get("image_base64", "")
        if raw_b64:
            if "," in raw_b64:
                raw_b64 = raw_b64.split(",", 1)[1]
            try:
                image_bytes = base64.b64decode(raw_b64)
            except Exception:  # noqa: BLE001
                return jsonify({"ok": False, "error": "Invalid base64 image data."}), 400

    if not image_bytes:
        return jsonify({"ok": False, "error": "No image provided. Please capture or upload a tea leaf photo."}), 400

    try:
        result = engine.predict(image_bytes=image_bytes, lang=lang, use_gemini=use_gemini)
        return jsonify({"ok": True, **result})
    except Exception as exc:  # noqa: BLE001
        return jsonify({"ok": False, "error": str(exc)}), 500


@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.get_json(silent=True) or {}
    question = (data.get("question") or "").strip()
    if not question:
        return jsonify({"ok": False, "error": "Please enter or speak a question."}), 400

    result = engine.chat(
        question=question,
        current_disease_id=data.get("disease_id"),
        current_disease_name=data.get("disease_name"),
        confidence=data.get("confidence"),
        lang=data.get("lang", "en"),
        use_gemini=bool(data.get("use_gemini", True)),
    )
    return jsonify({"ok": True, **result})


# ---------------- Drone Edge / Base Station Proxy Routes ----------------

def _check_drone_auth() -> bool:
    expected = (os.getenv("DRONE_API_TOKEN") or "").strip()
    if not expected:
        return True
    provided = (request.headers.get("X-Drone-Token") or "").strip()
    return provided == expected


def _load_drone_scans() -> list[dict]:
    if not DRONE_SCANS_FILE.exists():
        return []
    try:
        data = json.loads(DRONE_SCANS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:  # noqa: BLE001
        return []


def _save_drone_scans(scans: list[dict]) -> None:
    DRONE_SCANS_FILE.write_text(json.dumps(scans[:MAX_DRONE_SCANS], indent=2), encoding="utf-8")


def _enrich_drone_scan(raw: dict, lang: str = "en") -> dict:
    disease_id = raw.get("disease_id", "tea_healthy")
    if disease_id not in DISEASE_KB:
        disease_id = "tea_healthy"
    disease = get_localized_disease(disease_id, lang=lang)
    top_preds = []
    for p in raw.get("top_predictions", []):
        pid = p.get("id", "")
        info = DISEASE_KB.get(pid, {})
        top_preds.append(
            {
                "id": pid,
                "name": p.get("name") or info.get("name", pid),
                "probability": p.get("probability", 0.0),
                "raw_probability": p.get("raw_probability", p.get("probability", 0.0)),
                "badge_color": info.get("badge_color", "#34d399"),
            }
        )
    image_file = raw.get("image_file")
    return {
        "scan_id": raw.get("scan_id"),
        "source": "drone",
        "device_id": raw.get("device_id", "drone-pi-01"),
        "timestamp": raw.get("timestamp"),
        "received_at": raw.get("received_at"),
        "engine": raw.get("engine", "raspberry-pi-onnx-efficientnet-b0"),
        "engine_label": f"Raspberry Pi Drone ({raw.get('device_id', 'drone-pi-01')})",
        "disease_id": disease_id,
        "confidence": raw.get("confidence", 0.0),
        "raw_confidence": raw.get("raw_confidence", raw.get("confidence", 0.0)),
        "tea_likelihood": raw.get("tea_likelihood", 1.0),
        "inference_ms": raw.get("inference_ms"),
        "warnings": raw.get("warnings", []),
        "image_stats": raw.get("image_stats", {}),
        "telemetry": raw.get("telemetry", {}),
        "image_url": f"/api/drone/images/{image_file}" if image_file else None,
        "disease": disease,
        "top_predictions": top_preds,
    }


def _get_lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:  # noqa: BLE001
        return "127.0.0.1"


@app.route("/api/drone/heartbeat", methods=["POST"])
def api_drone_heartbeat():
    if not _check_drone_auth():
        return jsonify({"ok": False, "error": "Unauthorized drone token."}), 401
    data = request.get_json(silent=True) or {}
    device_id = str(data.get("device_id") or "drone-pi-01")[:48]
    with _drone_lock:
        _drone_state["devices"][device_id] = {
            "device_id": device_id,
            "last_seen_ts": time.time(),
            "last_seen_iso": datetime.now(timezone.utc).isoformat(),
            "queued_scans": int(data.get("queued_scans", 0)),
            "telemetry": data.get("telemetry", {}),
        }
        cmd = _drone_state["pending_commands"].pop(device_id, None)
    return jsonify({"ok": True, "command": cmd})


@app.route("/api/drone/ingest", methods=["POST"])
def api_drone_ingest():
    if not _check_drone_auth():
        return jsonify({"ok": False, "error": "Unauthorized drone token."}), 401

    data = request.get_json(silent=True) or {}
    disease_id = str(data.get("disease_id") or "").strip()
    if not disease_id:
        return jsonify({"ok": False, "error": "Missing disease_id in drone payload."}), 400

    scan_id = re.sub(r"[^a-zA-Z0-9_-]", "", str(data.get("scan_id") or uuid.uuid4().hex))[:40]
    device_id = str(data.get("device_id") or "drone-pi-01")[:48]
    image_file = None

    raw_b64 = data.get("image_base64") or ""
    if raw_b64:
        if "," in raw_b64:
            raw_b64 = raw_b64.split(",", 1)[1]
        try:
            img_bytes = base64.b64decode(raw_b64)
            image_file = f"{scan_id}.jpg"
            (DRONE_IMAGES_DIR / image_file).write_bytes(img_bytes)
        except Exception:  # noqa: BLE001
            image_file = None

    record = {
        "scan_id": scan_id,
        "device_id": device_id,
        "timestamp": data.get("timestamp") or datetime.now(timezone.utc).isoformat(),
        "received_at": datetime.now(timezone.utc).isoformat(),
        "engine": data.get("engine", "raspberry-pi-onnx-efficientnet-b0"),
        "disease_id": disease_id,
        "confidence": float(data.get("confidence", 0.0)),
        "raw_confidence": float(data.get("raw_confidence", data.get("confidence", 0.0))),
        "tea_likelihood": float(data.get("tea_likelihood", 1.0)),
        "inference_ms": data.get("inference_ms"),
        "top_predictions": data.get("top_predictions", []),
        "warnings": data.get("warnings", []),
        "image_stats": data.get("image_stats", {}),
        "telemetry": data.get("telemetry", {}),
        "image_file": image_file,
    }

    with _drone_lock:
        scans = _load_drone_scans()
        # Deduplicate retries flushed from Pi outbox/
        scans = [s for s in scans if s.get("scan_id") != scan_id]
        scans.insert(0, record)
        _save_drone_scans(scans)
        _drone_state["devices"][device_id] = {
            "device_id": device_id,
            "last_seen_ts": time.time(),
            "last_seen_iso": record["received_at"],
            "queued_scans": 0,
            "telemetry": data.get("telemetry", {}),
        }

    return jsonify({"ok": True, "scan_id": scan_id, "stored": True})


@app.route("/api/drone/status", methods=["GET"])
def api_drone_status():
    now = time.time()
    with _drone_lock:
        devices = []
        for dev in _drone_state["devices"].values():
            age = round(now - dev["last_seen_ts"], 1)
            devices.append(
                {
                    **dev,
                    "online": age <= 20.0,
                    "last_seen_age_s": age,
                }
            )
        scans = _load_drone_scans()
    # Prefer the public HTTPS URL when deployed behind a cloud proxy (Render/Railway)
    if BASE_STATION_ONLY or (request.headers.get("X-Forwarded-Proto") == "https"):
        proto = request.headers.get("X-Forwarded-Proto", request.scheme)
        host = request.headers.get("X-Forwarded-Host", request.host)
        public_url = f"{proto}://{host}"
    else:
        public_url = f"http://{_get_lan_ip()}:{os.getenv('PORT', '5000')}"

    return jsonify(
        {
            "ok": True,
            "online": any(d["online"] for d in devices),
            "devices": devices,
            "total_scans": len(scans),
            "latest_scan_id": scans[0]["scan_id"] if scans else None,
            "base_station_url": public_url,
        }
    )


@app.route("/api/drone/scans", methods=["GET"])
def api_drone_scans():
    lang = request.args.get("lang", "en")
    limit = min(50, max(1, int(request.args.get("limit", "20"))))
    with _drone_lock:
        raw_scans = _load_drone_scans()[:limit]
    return jsonify(
        {
            "ok": True,
            "scans": [_enrich_drone_scan(s, lang=lang) for s in raw_scans],
        }
    )


@app.route("/api/drone/scans", methods=["DELETE"])
def api_drone_clear_scans():
    with _drone_lock:
        _save_drone_scans([])
        for f in DRONE_IMAGES_DIR.glob("*.jpg"):
            try:
                f.unlink()
            except OSError:
                pass
    return jsonify({"ok": True})


@app.route("/api/drone/images/<path:filename>", methods=["GET"])
def api_drone_image(filename: str):
    safe = Path(filename).name
    return send_from_directory(DRONE_IMAGES_DIR, safe)


@app.route("/api/drone/command", methods=["POST"])
def api_drone_command():
    data = request.get_json(silent=True) or {}
    cmd = str(data.get("command") or "capture_now").strip()
    device_id = str(data.get("device_id") or "").strip()
    if cmd not in ("capture_now",):
        return jsonify({"ok": False, "error": "Unsupported drone command."}), 400
    with _drone_lock:
        targets = [device_id] if device_id else (list(_drone_state["devices"].keys()) or ["drone-pi-01"])
        for t in targets:
            _drone_state["pending_commands"][t] = cmd
    return jsonify({"ok": True, "command": cmd, "targets": targets})


def _open_browser_later(url: str) -> None:
    def _open():
        try:
            webbrowser.open(url)
        except Exception:  # noqa: BLE001
            pass

    timer = threading.Timer(1.2, _open)
    timer.daemon = True
    timer.start()


if __name__ == "__main__":
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "5000"))
    no_browser = os.getenv("NO_BROWSER", "0").lower() in ("1", "true", "yes")
    local_url = f"http://127.0.0.1:{port}"
    lan_url = f"http://{_get_lan_ip()}:{port}"

    print("=" * 64)
    print("  TeaGuard AI - Base Station / Proxy Server")
    print(f"  Local Dashboard  : {local_url}")
    print(f"  Drone/LAN URL    : {lan_url}  (put this in drone_pi/pi_config.json)")
    print("  AI Model         : EfficientNet-B0 (Local PC + Pi ONNX ready)")
    print(f"  Gemini API       : {'Enabled' if engine.gemini_enabled else 'Not set (Offline mode active)'}")
    print("=" * 64)

    # Start warming up the local model in the background immediately
    engine.load_local_model_async()

    if not no_browser:
        _open_browser_later(local_url)

    app.run(host=host, port=port, debug=False, threaded=True)
