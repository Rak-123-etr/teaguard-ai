(() => {
  "use strict";

  const HISTORY_KEY = "teaguard_scan_history_v1";
  const MAX_HISTORY = 8;

  const state = {
    lang: "en",
    autoSpeak: true,
    useGemini: false,
    geminiEnabled: false,
    facingMode: "environment",
    stream: null,
    uploadFile: null,
    uploadDataUrl: null,
    lastResult: null,
    lastImageDataUrl: null,
    activeDetailTab: "organic",
    recognition: null,
    listening: false,
    speechRate: 1.0,
    languagesMeta: {
      en: { speech_lang: "en-IN", fallback_lang: "en-US" },
      hi: { speech_lang: "hi-IN", fallback_lang: "hi-IN" },
      bn: { speech_lang: "bn-IN", fallback_lang: "bn-BD" },
    },
  };

  // DOM helper
  const $ = (id) => document.getElementById(id);

  // Elements
  const engineStatusPill = $("engineStatusPill");
  const engineStatusText = $("engineStatusText");
  const langSelect = $("langSelect");
  const autoSpeakBtn = $("autoSpeakBtn");
  const libraryBtn = $("libraryBtn");
  const settingsBtn = $("settingsBtn");

  const tabCamera = $("tabCamera");
  const tabUpload = $("tabUpload");
  const tabDrone = $("tabDrone");
  const cameraView = $("cameraView");
  const uploadView = $("uploadView");
  const droneView = $("droneView");

  const droneStatusPill = $("droneStatusPill");
  const droneStatusText = $("droneStatusText");
  const dronePreview = $("dronePreview");
  const dronePlaceholder = $("dronePlaceholder");
  const baseStationUrlBox = $("baseStationUrlBox");
  const droneDeviceLabel = $("droneDeviceLabel");
  const droneRamTemp = $("droneRamTemp");
  const triggerDroneBtn = $("triggerDroneBtn");
  const clearDroneScansBtn = $("clearDroneScansBtn");
  const autoAnnounceDrone = $("autoAnnounceDrone");
  const droneFeedList = $("droneFeedList");

  const cameraVideo = $("cameraVideo");
  const capturedPreview = $("capturedPreview");
  const captureCanvas = $("captureCanvas");
  const cameraPlaceholder = $("cameraPlaceholder");
  const reticleOverlay = $("reticleOverlay");
  const scanOverlay = $("scanOverlay");
  const startCameraBtn = $("startCameraBtn");
  const captureBtn = $("captureBtn");
  const retakeBtn = $("retakeBtn");
  const flipCameraBtn = $("flipCameraBtn");
  const stopCameraBtn = $("stopCameraBtn");

  const dropZone = $("dropZone");
  const fileInput = $("fileInput");
  const uploadPreview = $("uploadPreview");
  const uploadPlaceholder = $("uploadPlaceholder");
  const uploadScanOverlay = $("uploadScanOverlay");
  const browseBtn = $("browseBtn");
  const analyzeUploadBtn = $("analyzeUploadBtn");
  const changeUploadBtn = $("changeUploadBtn");

  const diagnosisMeta = $("diagnosisMeta");
  const engineBadge = $("engineBadge");
  const diagnosisEmpty = $("diagnosisEmpty");
  const diagnosisContent = $("diagnosisContent");
  const warningBanner = $("warningBanner");
  const categoryBadge = $("categoryBadge");
  const severityBadge = $("severityBadge");
  const diseaseName = $("diseaseName");
  const scientificName = $("scientificName");
  const confidenceArc = $("confidenceArc");
  const confidenceValue = $("confidenceValue");
  const diseaseDesc = $("diseaseDesc");
  const primarySolutionText = $("primarySolutionText");
  const speakSolutionBtn = $("speakSolutionBtn");
  const detailList = $("detailList");
  const probBars = $("probBars");

  const voiceWave = $("voiceWave");
  const voiceStateText = $("voiceStateText");
  const rateSelect = $("rateSelect");
  const replayBtn = $("replayBtn");
  const stopSpeakBtn = $("stopSpeakBtn");
  const chatLog = $("chatLog");
  const voiceForm = $("voiceForm");
  const micBtn = $("micBtn");
  const chatInput = $("chatInput");

  const historySection = $("historySection");
  const historyGrid = $("historyGrid");
  const clearHistoryBtn = $("clearHistoryBtn");

  const libraryModal = $("libraryModal");
  const libraryGrid = $("libraryGrid");
  const settingsModal = $("settingsModal");
  const geminiKeyInput = $("geminiKeyInput");
  const useGeminiToggle = $("useGeminiToggle");
  const saveSettingsBtn = $("saveSettingsBtn");
  const settingsSavedMsg = $("settingsSavedMsg");
  const toastEl = $("toast");

  let toastTimer = null;
  function showToast(msg, duration = 3000) {
    toastEl.textContent = msg;
    toastEl.classList.remove("hidden");
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.add("hidden"), duration);
  }

  // ---------------- Engine Status Polling ----------------
  async function fetchStatus() {
    try {
      const res = await fetch("/api/status");
      const data = await res.json();
      if (!data.ok) return;
      if (data.languages) state.languagesMeta = data.languages;
      const eng = data.engine;
      state.geminiEnabled = Boolean(eng.gemini_enabled);

      if (eng.base_station_only) {
        engineStatusPill.className = "status-pill ready";
        engineStatusText.textContent = eng.gemini_enabled
          ? "Cloud Base Station + Gemini"
          : "Cloud Base Station Ready";
        if (!state.lastResult && !droneInitialSyncDone) {
          switchCaptureMode("drone");
        }
      } else if (eng.local_model_ready) {
        engineStatusPill.className = "status-pill ready";
        engineStatusText.textContent = eng.gemini_enabled
          ? "Local AI + Gemini Ready"
          : "AI Model Ready (Offline)";
      } else if (eng.local_model_error) {
        engineStatusPill.className = "status-pill error";
        engineStatusText.textContent = "Model Load Error";
      } else {
        engineStatusPill.className = "status-pill loading";
        engineStatusText.textContent = "Downloading AI Model...";
        setTimeout(fetchStatus, 2500);
      }
    } catch {
      engineStatusPill.className = "status-pill error";
      engineStatusText.textContent = "Server Disconnected";
    }
  }

  // ---------------- Speech Synthesis (TTS) ----------------
  function pickVoice(langCode) {
    const voices = window.speechSynthesis ? window.speechSynthesis.getVoices() : [];
    if (!voices.length) return null;
    const meta = state.languagesMeta[langCode] || state.languagesMeta.en;
    const target = (meta.speech_lang || "en-IN").toLowerCase();
    const fallback = (meta.fallback_lang || "en-US").toLowerCase();
    const prefix = langCode.toLowerCase();

    return (
      voices.find((v) => v.lang.toLowerCase() === target) ||
      voices.find((v) => v.lang.toLowerCase() === fallback) ||
      voices.find((v) => v.lang.toLowerCase().startsWith(prefix)) ||
      voices.find((v) => v.lang.toLowerCase().startsWith("en")) ||
      voices[0]
    );
  }

  function stopSpeaking() {
    if ("speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    voiceWave.classList.remove("speaking");
    if (!state.listening) {
      voiceStateText.textContent = "Tap the mic and ask anything about your leaf";
    }
  }

  function speakText(text, force = false) {
    if (!text) return;
    if (!force && !state.autoSpeak) return;
    if (!("speechSynthesis" in window)) {
      showToast("Voice playback is not supported in this browser.");
      return;
    }
    stopSpeaking();
    const utter = new SpeechSynthesisUtterance(text);
    const meta = state.languagesMeta[state.lang] || state.languagesMeta.en;
    utter.lang = meta.speech_lang || "en-IN";
    const voice = pickVoice(state.lang);
    if (voice) utter.voice = voice;
    utter.rate = state.speechRate;
    utter.pitch = 1.0;

    utter.onstart = () => {
      voiceWave.classList.add("speaking");
      voiceStateText.textContent = "Speaking diagnosis & guidance...";
    };
    utter.onend = utter.onerror = () => {
      voiceWave.classList.remove("speaking");
      if (!state.listening) {
        voiceStateText.textContent = "Tap the mic and ask anything about your leaf";
      }
    };
    window.speechSynthesis.speak(utter);
  }

  if ("speechSynthesis" in window) {
    window.speechSynthesis.onvoiceschanged = () => window.speechSynthesis.getVoices();
  }

  // ---------------- Speech Recognition (STT) ----------------
  function initSpeechRecognition() {
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SR) {
      micBtn.title = "Voice input not supported in this browser (use Chrome/Edge)";
      return null;
    }
    const rec = new SR();
    rec.continuous = false;
    rec.interimResults = true;

    rec.onstart = () => {
      state.listening = true;
      stopSpeaking();
      micBtn.classList.add("listening");
      voiceWave.classList.add("listening");
      voiceStateText.textContent = "Listening... speak your question now";
    };

    rec.onresult = (event) => {
      let transcript = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        transcript += event.results[i][0].transcript;
      }
      chatInput.value = transcript;
      if (event.results[event.results.length - 1].isFinal) {
        const finalText = transcript.trim();
        if (finalText) {
          sendVoiceQuestion(finalText);
        }
      }
    };

    rec.onerror = (event) => {
      if (event.error !== "no-speech") {
        showToast(`Voice input error: ${event.error}`);
      }
    };

    rec.onend = () => {
      state.listening = false;
      micBtn.classList.remove("listening");
      voiceWave.classList.remove("listening");
      if (!voiceWave.classList.contains("speaking")) {
        voiceStateText.textContent = "Tap the mic and ask anything about your leaf";
      }
    };

    return rec;
  }

  function toggleListening() {
    if (!state.recognition) {
      state.recognition = initSpeechRecognition();
    }
    if (!state.recognition) {
      showToast("Voice mic requires Chrome or Edge browser. You can type your question below!");
      chatInput.focus();
      return;
    }
    if (state.listening) {
      state.recognition.stop();
      return;
    }
    const meta = state.languagesMeta[state.lang] || state.languagesMeta.en;
    state.recognition.lang = meta.speech_lang || "en-IN";
    try {
      state.recognition.start();
    } catch {
      showToast("Could not start microphone. Please allow mic permissions.");
    }
  }

  // ---------------- Camera & Upload ----------------
  function switchCaptureMode(mode) {
    const isCam = mode === "camera";
    const isUp = mode === "upload";
    const isDrone = mode === "drone";
    tabCamera.classList.toggle("active", isCam);
    tabCamera.setAttribute("aria-selected", String(isCam));
    tabUpload.classList.toggle("active", isUp);
    tabUpload.setAttribute("aria-selected", String(isUp));
    tabDrone.classList.toggle("active", isDrone);
    tabDrone.setAttribute("aria-selected", String(isDrone));
    cameraView.classList.toggle("hidden", !isCam);
    uploadView.classList.toggle("hidden", !isUp);
    droneView.classList.toggle("hidden", !isDrone);
    if (isDrone) {
      pollDrone(true);
    }
  }

  async function startCamera() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      showToast("Camera API unavailable. Please switch to Upload Photo.");
      switchCaptureMode("upload");
      return;
    }
    stopCamera(true);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: {
          facingMode: { ideal: state.facingMode },
          width: { ideal: 1280 },
          height: { ideal: 960 },
        },
        audio: false,
      });
      state.stream = stream;
      cameraVideo.srcObject = stream;
      cameraVideo.classList.remove("hidden");
      capturedPreview.classList.add("hidden");
      cameraPlaceholder.classList.add("hidden");
      reticleOverlay.classList.remove("hidden");
      captureBtn.disabled = false;
      captureBtn.classList.remove("hidden");
      retakeBtn.classList.add("hidden");
      flipCameraBtn.classList.remove("hidden");
      stopCameraBtn.classList.remove("hidden");
    } catch (err) {
      showToast("Camera permission denied or no camera found. Use Upload Photo instead.");
      console.error(err);
    }
  }

  function stopCamera(keepUi = false) {
    if (state.stream) {
      state.stream.getTracks().forEach((t) => t.stop());
      state.stream = null;
    }
    cameraVideo.srcObject = null;
    if (!keepUi) {
      reticleOverlay.classList.add("hidden");
      capturedPreview.classList.add("hidden");
      cameraPlaceholder.classList.remove("hidden");
      captureBtn.disabled = true;
      captureBtn.classList.remove("hidden");
      retakeBtn.classList.add("hidden");
      flipCameraBtn.classList.add("hidden");
      stopCameraBtn.classList.add("hidden");
    }
  }

  async function captureAndAnalyze() {
    if (!state.stream) return;
    const vw = cameraVideo.videoWidth || 640;
    const vh = cameraVideo.videoHeight || 480;
    captureCanvas.width = vw;
    captureCanvas.height = vh;
    const ctx = captureCanvas.getContext("2d");
    ctx.drawImage(cameraVideo, 0, 0, vw, vh);
    const dataUrl = captureCanvas.toDataURL("image/jpeg", 0.92);

    capturedPreview.src = dataUrl;
    capturedPreview.classList.remove("hidden");
    cameraVideo.classList.add("hidden");
    reticleOverlay.classList.add("hidden");
    captureBtn.classList.add("hidden");
    retakeBtn.classList.remove("hidden");
    state.lastImageDataUrl = dataUrl;

    await runDiagnosis({ image_base64: dataUrl }, scanOverlay);
  }

  function retakePhoto() {
    capturedPreview.classList.add("hidden");
    cameraVideo.classList.remove("hidden");
    reticleOverlay.classList.remove("hidden");
    captureBtn.classList.remove("hidden");
    retakeBtn.classList.add("hidden");
  }

  function handleUploadFile(file) {
    if (!file || !file.type.startsWith("image/")) {
      showToast("Please select a valid image file (JPG, PNG, or WEBP).");
      return;
    }
    state.uploadFile = file;
    const reader = new FileReader();
    reader.onload = (e) => {
      state.uploadDataUrl = e.target.result;
      state.lastImageDataUrl = e.target.result;
      uploadPreview.src = e.target.result;
      uploadPreview.classList.remove("hidden");
      uploadPlaceholder.classList.add("hidden");
      analyzeUploadBtn.disabled = false;
      changeUploadBtn.classList.remove("hidden");
    };
    reader.readAsDataURL(file);
  }

  async function analyzeUploadedPhoto() {
    if (!state.uploadFile && !state.uploadDataUrl) return;
    const formData = new FormData();
    formData.append("image", state.uploadFile);
    formData.append("lang", state.lang);
    formData.append("use_gemini", String(state.useGemini && state.geminiEnabled));
    await runDiagnosis(formData, uploadScanOverlay, true);
  }

  // ---------------- Inference API ----------------
  async function runDiagnosis(payload, overlayEl, isFormData = false) {
    overlayEl.classList.remove("hidden");
    analyzeUploadBtn.disabled = true;
    captureBtn.disabled = true;

    try {
      let res;
      if (isFormData) {
        res = await fetch("/api/predict", { method: "POST", body: payload });
      } else {
        res = await fetch("/api/predict", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            ...payload,
            lang: state.lang,
            use_gemini: state.useGemini && state.geminiEnabled,
          }),
        });
      }
      const data = await res.json();
      if (!res.ok || !data.ok) {
        throw new Error(data.error || "Diagnosis failed.");
      }

      state.lastResult = data;
      renderDiagnosis(data);
      saveHistoryItem(data, state.lastImageDataUrl);

      const summary = data.disease.spoken_summary || data.disease.primary_solution_localized;
      appendMessage("ai", summary);
      speakText(summary);
    } catch (err) {
      showToast(err.message || "Error analyzing image.");
      appendMessage("ai", `Sorry, I couldn't analyze that photo: ${err.message}`);
    } finally {
      overlayEl.classList.add("hidden");
      analyzeUploadBtn.disabled = !state.uploadFile;
      captureBtn.disabled = !state.stream;
    }
  }

  // ---------------- Render Diagnosis ----------------
  function renderDiagnosis(data) {
    const d = data.disease;
    diagnosisEmpty.classList.add("hidden");
    diagnosisContent.classList.remove("hidden");

    const confPct = Math.round((data.confidence || 0) * 100);
    diagnosisMeta.textContent = `Analyzed in ${data.inference_ms || "—"} ms • Tea likelihood: ${Math.round((data.tea_likelihood || 1) * 100)}%`;
    engineBadge.textContent = data.engine_label || data.engine;

    if (data.warnings && data.warnings.length) {
      warningBanner.innerHTML = data.warnings.map((w) => `<div>⚠ ${escapeHtml(w)}</div>`).join("");
      warningBanner.classList.remove("hidden");
    } else {
      warningBanner.classList.add("hidden");
    }

    categoryBadge.textContent = d.category || "Tea Leaf";
    severityBadge.textContent = `Severity: ${d.severity || "Unknown"}`;
    severityBadge.className = "pill";
    if (d.severity_level === 0) severityBadge.classList.add("pill-good");
    else if (d.severity_level >= 3) severityBadge.classList.add("pill-high");
    else severityBadge.classList.add("pill-warn");

    diseaseName.textContent = d.name;
    scientificName.textContent = d.scientific_name || "";
    diseaseDesc.textContent = d.short_description || "";
    primarySolutionText.textContent = d.primary_solution_localized || d.primary_solution || "";

    // Confidence ring (circumference for r=33 is 207.35)
    const circumference = 207.35;
    const offset = circumference * (1 - Math.max(0, Math.min(1, data.confidence || 0)));
    confidenceArc.style.strokeDashoffset = String(offset);
    confidenceArc.style.stroke = d.badge_color || "#34d399";
    confidenceValue.textContent = `${confPct}%`;

    renderDetailTab(state.activeDetailTab);
  }

  function renderDetailTab(tab) {
    state.activeDetailTab = tab;
    document.querySelectorAll(".detail-tab").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.tab === tab);
    });
    if (!state.lastResult) return;
    const d = state.lastResult.disease;

    if (tab === "probs") {
      detailList.classList.add("hidden");
      probBars.classList.remove("hidden");
      const preds = state.lastResult.top_predictions || [];
      probBars.innerHTML = preds
        .map((p) => {
          const pct = (p.probability * 100).toFixed(1);
          return `
            <div class="prob-row">
              <span>${escapeHtml(p.name)}</span>
              <div class="prob-track">
                <div class="prob-fill" style="width:${Math.max(2, p.probability * 100)}%; background:${p.badge_color || '#34d399'}"></div>
              </div>
              <span class="prob-pct">${pct}%</span>
            </div>`;
        })
        .join("");
      return;
    }

    probBars.classList.add("hidden");
    detailList.classList.remove("hidden");
    const map = {
      organic: d.organic_remedies || [],
      treatment: d.recommended_treatment || [],
      symptoms: d.symptoms || [],
      prevention: d.prevention || [],
    };
    const items = map[tab] || [];
    detailList.innerHTML = items.length
      ? items.map((item) => `<li>${escapeHtml(item)}</li>`).join("")
      : "<li>No additional notes for this section.</li>";
  }

  // ---------------- Voice Chat ----------------
  function appendMessage(role, text) {
    const wrap = document.createElement("div");
    wrap.className = `msg msg-${role}`;
    const bubble = document.createElement("div");
    bubble.className = "msg-bubble";
    bubble.textContent = text;
    wrap.appendChild(bubble);
    chatLog.appendChild(wrap);
    chatLog.scrollTop = chatLog.scrollHeight;
  }

  async function sendVoiceQuestion(rawQuestion) {
    const question = (rawQuestion || "").trim();
    if (!question) return;
    appendMessage("user", question);
    chatInput.value = "";

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question,
          disease_id: state.lastResult?.disease_id || null,
          disease_name: state.lastResult?.disease?.name || null,
          confidence: state.lastResult?.confidence || null,
          lang: state.lang,
          use_gemini: state.geminiEnabled,
        }),
      });
      const data = await res.json();
      if (!res.ok || !data.ok) {
        throw new Error(data.error || "Could not get an answer.");
      }
      appendMessage("ai", data.answer);
      speakText(data.answer, true);
    } catch (err) {
      showToast(err.message);
    }
  }

  // ---------------- History (localStorage) ----------------
  function loadHistory() {
    try {
      return JSON.parse(localStorage.getItem(HISTORY_KEY) || "[]");
    } catch {
      return [];
    }
  }

  function createThumbnail(dataUrl) {
    return new Promise((resolve) => {
      if (!dataUrl) return resolve("");
      const img = new Image();
      img.onload = () => {
        const c = document.createElement("canvas");
        const size = 120;
        c.width = size;
        c.height = size;
        const ctx = c.getContext("2d");
        const scale = Math.max(size / img.width, size / img.height);
        const w = img.width * scale;
        const h = img.height * scale;
        ctx.drawImage(img, (size - w) / 2, (size - h) / 2, w, h);
        resolve(c.toDataURL("image/jpeg", 0.72));
      };
      img.onerror = () => resolve("");
      img.src = dataUrl;
    });
  }

  async function saveHistoryItem(result, dataUrl) {
    const thumb = await createThumbnail(dataUrl);
    const list = loadHistory();
    list.unshift({
      id: Date.now(),
      thumb,
      timestamp: new Date().toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }),
      result,
    });
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(list.slice(0, MAX_HISTORY)));
    } catch {
      // Ignore storage quota errors
    }
    renderHistory();
  }

  function renderHistory() {
    const list = loadHistory();
    if (!list.length) {
      historySection.classList.add("hidden");
      return;
    }
    historySection.classList.remove("hidden");
    historyGrid.innerHTML = "";
    list.forEach((item) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "history-card";
      btn.innerHTML = `
        ${item.thumb ? `<img src="${item.thumb}" alt="Scan thumbnail" />` : ""}
        <div class="history-info">
          <strong>${escapeHtml(item.result.disease.name)}</strong>
          <span>${Math.round((item.result.confidence || 0) * 100)}% • ${escapeHtml(item.timestamp)}</span>
        </div>`;
      btn.addEventListener("click", () => {
        state.lastResult = item.result;
        renderDiagnosis(item.result);
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
      historyGrid.appendChild(btn);
    });
  }

  // ---------------- Disease Encyclopedia Modal ----------------
  async function openLibrary() {
    libraryModal.classList.remove("hidden");
    libraryGrid.innerHTML = "<p>Loading disease library...</p>";
    try {
      const res = await fetch(`/api/diseases?lang=${encodeURIComponent(state.lang)}`);
      const data = await res.json();
      if (!data.ok) throw new Error("Failed to load diseases.");
      libraryGrid.innerHTML = data.diseases
        .map(
          (d) => `
          <div class="lib-card">
            <div class="badge-row">
              <span class="pill ${d.severity_level === 0 ? "pill-good" : d.severity_level >= 3 ? "pill-high" : "pill-warn"}">
                ${escapeHtml(d.severity)}
              </span>
            </div>
            <h3>${escapeHtml(d.name)}</h3>
            <div class="sci">${escapeHtml(d.scientific_name)}</div>
            <p>${escapeHtml(d.short_description)}</p>
            <p><strong>Primary solution:</strong> ${escapeHtml(d.primary_solution_localized)}</p>
            <button class="mini-btn" type="button" data-speak="${escapeAttr(d.spoken_summary)}">Speak Guide</button>
          </div>`
        )
        .join("");
      libraryGrid.querySelectorAll("[data-speak]").forEach((btn) => {
        btn.addEventListener("click", () => speakText(btn.dataset.speak, true));
      });
    } catch (err) {
      libraryGrid.innerHTML = `<p>${escapeHtml(err.message)}</p>`;
    }
  }

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function escapeAttr(str) {
    return escapeHtml(str).replace(/'/g, "&#39;");
  }

  // ---------------- Live Drone Base Station Polling ----------------
  let lastSeenDroneScanId = null;
  let droneScansCache = [];
  let droneInitialSyncDone = false;

  function showDroneScan(scan, speak = false) {
    state.lastResult = scan;
    renderDiagnosis(scan);
    if (scan.image_url) {
      dronePreview.src = scan.image_url;
      dronePreview.classList.remove("hidden");
      dronePlaceholder.classList.add("hidden");
    }
    droneFeedList.querySelectorAll(".drone-item").forEach((el) => {
      el.classList.toggle("active", el.dataset.scanId === scan.scan_id);
    });
    if (speak) {
      const summary = `Drone alert from ${scan.device_id}. ${scan.disease.spoken_summary}`;
      appendMessage("ai", summary);
      speakText(summary, true);
    }
  }

  function renderDroneFeed(scans) {
    droneScansCache = scans || [];
    if (!droneScansCache.length) {
      droneFeedList.innerHTML = `<div style="font-size:0.78rem;color:var(--text-soft);padding:6px 2px;">No drone scans received yet.</div>`;
      dronePreview.classList.add("hidden");
      dronePlaceholder.classList.remove("hidden");
      return;
    }
    droneFeedList.innerHTML = droneScansCache
      .map((s) => {
        const conf = Math.round((s.confidence || 0) * 100);
        const timeStr = s.received_at ? new Date(s.received_at).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" }) : "";
        const active = state.lastResult?.scan_id === s.scan_id ? "active" : "";
        return `
          <button type="button" class="drone-item ${active}" data-scan-id="${escapeAttr(s.scan_id)}">
            ${s.image_url ? `<img src="${escapeAttr(s.image_url)}" alt="Drone capture" />` : ""}
            <div class="drone-item-meta">
              <strong>${escapeHtml(s.disease.name)}</strong>
              <span>${escapeHtml(s.device_id)} • ${conf}% • ${escapeHtml(timeStr)}</span>
            </div>
          </button>`;
      })
      .join("");
    droneFeedList.querySelectorAll(".drone-item").forEach((btn) => {
      btn.addEventListener("click", () => {
        const found = droneScansCache.find((x) => x.scan_id === btn.dataset.scanId);
        if (found) showDroneScan(found, false);
      });
    });
  }

  async function pollDrone(forceRefreshList = false) {
    try {
      const res = await fetch("/api/drone/status");
      const st = await res.json();
      if (!st.ok) return;

      if (st.base_station_url && baseStationUrlBox) {
        baseStationUrlBox.textContent = st.base_station_url;
      }

      if (st.online && st.devices?.length) {
        const dev = st.devices.find((d) => d.online) || st.devices[0];
        const tel = dev.telemetry || {};
        const ramStr = tel.ram_used_mb ? `${Math.round(tel.ram_used_mb)}/${Math.round(tel.ram_total_mb || 1024)} MB` : "—";
        const tempStr = tel.cpu_temp_c != null ? `${tel.cpu_temp_c}°C` : "—";
        droneStatusPill.className = "status-pill ready";
        droneStatusText.textContent = `Drone Online (${dev.device_id})`;
        droneDeviceLabel.textContent = `Online: ${dev.device_id} • Queued: ${dev.queued_scans || 0}`;
        droneRamTemp.textContent = `RAM: ${ramStr} • Temp: ${tempStr}`;
      } else {
        droneStatusPill.className = "status-pill";
        droneStatusText.textContent = st.total_scans ? `Drone Offline (${st.total_scans} scans)` : "Drone Standby";
        droneDeviceLabel.textContent = st.devices?.length ? `Last seen: ${st.devices[0].device_id} (${st.devices[0].last_seen_age_s}s ago)` : "No drone connected";
        droneRamTemp.textContent = "RAM: — • Temp: —";
      }

      const hasNewScan = st.latest_scan_id && st.latest_scan_id !== lastSeenDroneScanId;
      if (hasNewScan || forceRefreshList) {
        const sRes = await fetch(`/api/drone/scans?lang=${encodeURIComponent(state.lang)}&limit=20`);
        const sData = await sRes.json();
        if (sData.ok) {
          renderDroneFeed(sData.scans);
          if (hasNewScan && sData.scans.length) {
            const newest = sData.scans[0];
            lastSeenDroneScanId = newest.scan_id;
            if (droneInitialSyncDone && autoAnnounceDrone.checked) {
              showDroneScan(newest, state.autoSpeak);
              showToast(`New drone scan: ${newest.disease.name} (${Math.round(newest.confidence * 100)}%)`);
            } else if (!droneInitialSyncDone && tabDrone.classList.contains("active")) {
              showDroneScan(newest, false);
            }
          }
          droneInitialSyncDone = true;
        }
      } else {
        droneInitialSyncDone = true;
      }
    } catch {
      // Ignore transient poll errors
    }
  }

  // ---------------- Wire Events ----------------
  tabCamera.addEventListener("click", () => switchCaptureMode("camera"));
  tabUpload.addEventListener("click", () => switchCaptureMode("upload"));
  tabDrone.addEventListener("click", () => switchCaptureMode("drone"));

  triggerDroneBtn.addEventListener("click", async () => {
    try {
      const res = await fetch("/api/drone/command", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ command: "capture_now" }),
      });
      const data = await res.json();
      if (data.ok) {
        showToast("Remote capture command queued for drone!");
      }
    } catch {
      showToast("Failed to send command to drone.");
    }
  });

  clearDroneScansBtn.addEventListener("click", async () => {
    try {
      await fetch("/api/drone/scans", { method: "DELETE" });
      lastSeenDroneScanId = null;
      renderDroneFeed([]);
      showToast("Drone feed cleared.");
    } catch {
      showToast("Failed to clear drone feed.");
    }
  });
  startCameraBtn.addEventListener("click", startCamera);
  captureBtn.addEventListener("click", captureAndAnalyze);
  retakeBtn.addEventListener("click", retakePhoto);
  stopCameraBtn.addEventListener("click", () => stopCamera(false));
  flipCameraBtn.addEventListener("click", () => {
    state.facingMode = state.facingMode === "environment" ? "user" : "environment";
    startCamera();
  });

  browseBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    fileInput.click();
  });
  dropZone.addEventListener("click", () => fileInput.click());
  dropZone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") fileInput.click();
  });
  fileInput.addEventListener("change", (e) => handleUploadFile(e.target.files[0]));
  changeUploadBtn.addEventListener("click", () => fileInput.click());
  analyzeUploadBtn.addEventListener("click", analyzeUploadedPhoto);

  ["dragenter", "dragover"].forEach((ev) => {
    dropZone.addEventListener(ev, (e) => {
      e.preventDefault();
      dropZone.classList.add("dragover");
    });
  });
  ["dragleave", "drop"].forEach((ev) => {
    dropZone.addEventListener(ev, (e) => {
      e.preventDefault();
      dropZone.classList.remove("dragover");
    });
  });
  dropZone.addEventListener("drop", (e) => {
    const file = e.dataTransfer?.files?.[0];
    if (file) handleUploadFile(file);
  });

  document.querySelectorAll(".detail-tab").forEach((btn) => {
    btn.addEventListener("click", () => renderDetailTab(btn.dataset.tab));
  });

  langSelect.addEventListener("change", () => {
    state.lang = langSelect.value;
    showToast(`Language set to ${langSelect.options[langSelect.selectedIndex].text}`);
  });

  autoSpeakBtn.addEventListener("click", () => {
    state.autoSpeak = !state.autoSpeak;
    autoSpeakBtn.classList.toggle("active", state.autoSpeak);
    autoSpeakBtn.setAttribute("aria-pressed", String(state.autoSpeak));
    autoSpeakBtn.querySelector(".btn-label").textContent = state.autoSpeak ? "Voice On" : "Muted";
    if (!state.autoSpeak) stopSpeaking();
  });

  rateSelect.addEventListener("change", () => {
    state.speechRate = parseFloat(rateSelect.value) || 1.0;
  });

  speakSolutionBtn.addEventListener("click", () => {
    if (state.lastResult) {
      speakText(
        state.lastResult.disease.primary_solution_localized || state.lastResult.disease.primary_solution,
        true
      );
    }
  });

  replayBtn.addEventListener("click", () => {
    if (state.lastResult) {
      speakText(state.lastResult.disease.spoken_summary, true);
    } else {
      showToast("Capture or upload a tea leaf first.");
    }
  });

  stopSpeakBtn.addEventListener("click", stopSpeaking);
  micBtn.addEventListener("click", toggleListening);

  voiceForm.addEventListener("submit", (e) => {
    e.preventDefault();
    sendVoiceQuestion(chatInput.value);
  });

  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => sendVoiceQuestion(chip.dataset.q));
  });

  clearHistoryBtn.addEventListener("click", () => {
    localStorage.removeItem(HISTORY_KEY);
    renderHistory();
  });

  libraryBtn.addEventListener("click", openLibrary);
  settingsBtn.addEventListener("click", () => {
    settingsSavedMsg.textContent = "";
    useGeminiToggle.checked = state.useGemini;
    settingsModal.classList.remove("hidden");
  });

  document.querySelectorAll("[data-close]").forEach((el) => {
    el.addEventListener("click", () => $(el.dataset.close).classList.add("hidden"));
  });

  saveSettingsBtn.addEventListener("click", async () => {
    const key = geminiKeyInput.value.trim();
    state.useGemini = useGeminiToggle.checked;
    try {
      const res = await fetch("/api/settings", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ gemini_api_key: key }),
      });
      const data = await res.json();
      if (data.ok) {
        state.geminiEnabled = Boolean(data.engine.gemini_enabled);
        settingsSavedMsg.textContent = state.geminiEnabled
          ? "Saved! Gemini AI enabled."
          : "Saved! Offline AI mode active.";
        fetchStatus();
      }
    } catch {
      settingsSavedMsg.textContent = "Failed to save settings.";
    }
  });

  // Boot
  fetchStatus();
  renderHistory();
  pollDrone(true);
  setInterval(() => pollDrone(false), 3000);
})();
