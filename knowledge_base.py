"""
TeaGuard AI - Tea Leaf Disease Knowledge Base & Offline Voice Assistant Engine

Contains structured agronomic profiles for the 8 tea leaf classes predicted by
the local EfficientNet-B0 model (pamiduvidusaka/tea-coconut-disease-classifier),
plus multilingual spoken summaries (English, Hindi, Bengali) and an intent-aware
Q&A engine that runs 100% offline.
"""

from __future__ import annotations

import re
from typing import Any

SUPPORTED_LANGUAGES = {
    "en": {"name": "English", "speech_lang": "en-IN", "fallback_lang": "en-US"},
    "hi": {"name": "हिन्दी (Hindi)", "speech_lang": "hi-IN", "fallback_lang": "hi-IN"},
    "bn": {"name": "বাংলা (Bengali)", "speech_lang": "bn-IN", "fallback_lang": "bn-BD"},
}

TEA_CLASSES = [
    "tea_algal_leaf_spot",
    "tea_anthracnose",
    "tea_bird_s_eyespot",
    "tea_brown_blight",
    "tea_gray_blight",
    "tea_healthy",
    "tea_red_leaf_spot",
    "tea_white_spot",
]

DISEASE_KB: dict[str, dict[str, Any]] = {
    "tea_healthy": {
        "id": "tea_healthy",
        "name": "Healthy Tea Leaf",
        "scientific_name": "Camellia sinensis (No disease detected)",
        "category": "Healthy",
        "severity": "None",
        "severity_level": 0,
        "badge_color": "#10b981",
        "short_description": (
            "The leaf appears vigorous with uniform green coloration and no visible "
            "fungal, algal, or necrotic lesions."
        ),
        "symptoms": [
            "Uniform deep-to-bright green leaf surface without spots or patches",
            "Smooth, intact margins with no drying, curling, or scorching",
            "No velvety orange, white, gray, or brown blotches visible",
        ],
        "primary_solution": (
            "No treatment is needed. Continue regular garden hygiene, balanced NPK "
            "nutrition, proper drainage, and routine weekly leaf inspections."
        ),
        "organic_remedies": [
            "Apply well-decomposed compost or vermicompost to sustain soil vitality",
            "Maintain mulching around bushes to conserve soil moisture",
            "Use preventive neem oil spray (3 ml/L) only if neighboring plots show outbreaks",
        ],
        "recommended_treatment": [
            "No fungicide or bactericide required",
            "Schedule routine foliar nutrition as recommended by your local tea board",
        ],
        "prevention": [
            "Ensure proper spacing and periodic pruning for good airflow and sunlight",
            "Keep drainage channels clear during monsoon months",
            "Sanitize plucking shears and inspect new shoots weekly",
        ],
        "spoken": {
            "en": (
                "Great news! This tea leaf looks healthy with no obvious signs of disease. "
                "No treatment is needed. Keep up regular watering, balanced nutrients, "
                "good drainage, and weekly inspections."
            ),
            "hi": (
                "अच्छी खबर है! यह चाय की पत्ती स्वस्थ दिख रही है और इसमें किसी बीमारी के संकेत नहीं हैं। "
                "किसी उपचार की जरूरत नहीं है। नियमित देखभाल, संतुलित खाद, अच्छी जल निकासी और साप्ताहिक जांच जारी रखें।"
            ),
            "bn": (
                "সুখবর! এই চা পাতাটি সুস্থ দেখাচ্ছে এবং রোগের কোনো স্পষ্ট লক্ষণ নেই। "
                "কোনো চিকিৎসার প্রয়োজন নেই। নিয়মিত পরিচর্যা, সুষম সার, ভালো জল নিষ্কাশন ও সাপ্তাহিক পর্যবেক্ষণ চালিয়ে যান।"
            ),
        },
        "i18n_primary": {
            "hi": "कोई उपचार आवश्यक नहीं है। नियमित देखभाल, संतुलित उर्वरक और अच्छी जल निकासी बनाए रखें।",
            "bn": "কোনো চিকিৎসার প্রয়োজন নেই। নিয়মিত পরিচর্যা, সুষম সার এবং ভালো জল নিষ্কাশন বজায় রাখুন।",
        },
    },
    "tea_algal_leaf_spot": {
        "id": "tea_algal_leaf_spot",
        "name": "Algal Leaf Spot (Red Rust)",
        "scientific_name": "Cephaleuros virescens",
        "category": "Algal Disease",
        "severity": "Moderate",
        "severity_level": 2,
        "badge_color": "#f97316",
        "short_description": (
            "A parasitic green alga causing raised, velvety orange-rust or greenish-gray "
            "circular patches, especially in humid, shaded, or poorly drained tea gardens."
        ),
        "symptoms": [
            "Circular, velvety orange-brown or rusty-red raised patches on upper leaf surfaces",
            "Older spots turn dull gray-green or pale grayish with a fuzzy texture",
            "Weakened shoots, premature leaf drop, and occasional stem dieback in severe cases",
        ],
        "primary_solution": (
            "Prune and destroy heavily infected leaves and twigs first to improve sunlight "
            "and airflow. Correct soil drainage and potash nutrition, then apply a copper-based "
            "fungicide/algaecide such as copper oxychloride or Bordeaux mixture if widespread."
        ),
        "organic_remedies": [
            "Spray 1% Bordeaux mixture carefully after pruning affected foliage",
            "Improve shade tree regulation so morning sun dries leaves faster",
            "Apply neem cake to soil and maintain optimal organic matter",
        ],
        "recommended_treatment": [
            "Copper oxychloride 50% WP at 2.5–3 g/L of water (follow label safety interval before plucking)",
            "Supplement potash (MOP) and check soil pH (ideal tea soil pH: 4.5–5.5)",
            "Spray during dry weather targeting both upper and lower leaf surfaces",
        ],
        "prevention": [
            "Clear blocked drains to stop waterlogging around tea bush roots",
            "Avoid excessive nitrogen fertilizer without balanced potassium",
            "Thin dense shade canopy before monsoon onset",
        ],
        "spoken": {
            "en": (
                "This tea leaf shows signs of Algal Leaf Spot, also known as Red Rust. "
                "Your primary solution is to prune and remove infected leaves to improve sunlight "
                "and airflow, fix poor drainage, and apply a copper-based spray such as "
                "one percent Bordeaux mixture or copper oxychloride following local guidelines."
            ),
            "hi": (
                "इस चाय की पत्ती में एल्गल लीफ स्पॉट, जिसे रेड रस्ट भी कहते हैं, के संकेत हैं। "
                "प्राथमिक समाधान यह है कि संक्रमित पत्तियों और टहनियों की छंटाई करें, धूप और हवा का प्रवाह बढ़ाएं, "
                "जल निकासी सुधारें और स्थानीय सलाह के अनुसार एक प्रतिशत बोर्डो मिश्रण या कॉपर ऑक्सीक्लोराइड का छिड़काव करें।"
            ),
            "bn": (
                "এই চা পাতায় অ্যালগাল লিফ স্পট বা রেড রাস্ট রোগের লক্ষণ দেখা যাচ্ছে। "
                "প্রাথমিক সমাধান হলো আক্রান্ত পাতা ও ডাল ছেঁটে সরিয়ে ফেলা, আলো-বাতাস চলাচল বাড়ানো, "
                "জল নিষ্কাশন ঠিক করা এবং স্থানীয় নির্দেশিকা মেনে এক শতাংশ বোর্দো মিশ্রণ বা কপার অক্সিক্লোরাইড স্প্রে করা।"
            ),
        },
        "i18n_primary": {
            "hi": "संक्रमित पत्तियों को काटकर नष्ट करें, जल निकासी व हवा प्रवाह सुधारें और आवश्यकता होने पर कॉपर आधारित दवा (जैसे 1% बोर्डो मिश्रण) का छिड़काव करें।",
            "bn": "আক্রান্ত পাতা ছেঁটে ধ্বংস করুন, জল নিষ্কাশন ও বাতাস চলাচল উন্নত করুন এবং প্রয়োজনে কপার-ভিত্তিক স্প্রে (যেমন ১% বোর্দো মিশ্রণ) ব্যবহার করুন।",
        },
    },
    "tea_anthracnose": {
        "id": "tea_anthracnose",
        "name": "Anthracnose",
        "scientific_name": "Colletotrichum spp.",
        "category": "Fungal Disease",
        "severity": "High",
        "severity_level": 3,
        "badge_color": "#ef4444",
        "short_description": (
            "A fungal disease that thrives in warm, wet weather, producing dark sunken "
            "lesions that often begin at leaf tips or margins and spread inward."
        ),
        "symptoms": [
            "Irregular dark brown to blackish sunken spots, often starting at leaf tips or edges",
            "Yellow halo surrounding young expanding lesions",
            "Dry, brittle, necrotic leaf areas that may crack or drop early",
        ],
        "primary_solution": (
            "Immediately remove and burn or bury infected leaves away from the field. "
            "Avoid overhead watering and excess leaf wetness, and apply a protective "
            "fungicide such as copper oxychloride or mancozeb if the infection is spreading."
        ),
        "organic_remedies": [
            "Remove affected shoots early and maintain strict sanitation",
            "Spray Trichoderma viride bio-fungicide as a preventive protective coat",
            "Use diluted neem oil (3–5 ml/L with mild soap) during early onset in dry hours",
        ],
        "recommended_treatment": [
            "Copper oxychloride 50% WP (2.5 g/L) or mancozeb 75% WP (2 g/L) per label instructions",
            "For severe outbreaks, consult a local tea extension officer about approved systemic fungicides",
            "Strictly observe pre-harvest safety intervals before plucking tender leaves",
        ],
        "prevention": [
            "Prune bushes to reduce dense humidity pockets inside the canopy",
            "Never work in tea plots while foliage is wet to prevent spore spread",
            "Dispose of pruned debris off-site rather than leaving it beneath bushes",
        ],
        "spoken": {
            "en": (
                "This tea leaf appears to have Anthracnose, a fungal disease favored by warm and wet weather. "
                "As a primary solution, remove and destroy infected leaves immediately, improve airflow "
                "by light pruning, avoid overhead irrigation, and apply a protective copper or mancozeb "
                "fungicide according to label safety rules."
            ),
            "hi": (
                "इस चाय की पत्ती में एंथ्रेक्नोज फफूंद रोग के लक्षण दिख रहे हैं। "
                "प्राथमिक समाधान है कि संक्रमित पत्तियों को तुरंत हटाकर नष्ट करें, हल्की छंटाई से हवा का संचार बढ़ाएं, "
                "ऊपर से पानी देने से बचें और लेबल निर्देशों के अनुसार कॉपर या मैंकोजेब फफूंदनाशक का छिड़काव करें।"
            ),
            "bn": (
                "এই চা পাতায় অ্যানথ্রাকনোজ ছত্রাকজনিত রোগের লক্ষণ দেখা যাচ্ছে। "
                "প্রাথমিক সমাধান হলো আক্রান্ত পাতা দ্রুত সরিয়ে ধ্বংস করা, হালকা ছাঁটাইয়ের মাধ্যমে বাতাস চলাচল বাড়ানো "
                "এবং নির্দেশিকা মেনে কপার বা ম্যানকোজেব ছত্রাকনাশক স্প্রে করা।"
            ),
        },
        "i18n_primary": {
            "hi": "संक्रमित पत्तियों को तुरंत हटाकर नष्ट करें, हवा का प्रवाह बढ़ाएं और लेबल निर्देशों के अनुसार कॉपर या मैंकोजेब फफूंदनाशक लगाएं।",
            "bn": "আক্রান্ত পাতা দ্রুত সরিয়ে ধ্বংস করুন, বাতাস চলাচল বাড়ান এবং নির্দেশিকা মেনে কপার বা ম্যানকোজেব ছত্রাকনাশক প্রয়োগ করুন।",
        },
    },
    "tea_bird_s_eyespot": {
        "id": "tea_bird_s_eyespot",
        "name": "Bird's Eye Spot",
        "scientific_name": "Cercospora theae",
        "category": "Fungal Disease",
        "severity": "Moderate",
        "severity_level": 2,
        "badge_color": "#eab308",
        "short_description": (
            "A fungal leaf-spot disease recognizable by small round spots with pale gray "
            "centers and distinct dark brown or reddish margins resembling a bird's eye."
        ),
        "symptoms": [
            "Small circular spots (2–5 mm) with grayish-white centers",
            "Distinct dark brown or reddish-brown border ring around each spot",
            "Multiple spots may merge, causing yellowing and drying of older or shaded leaves",
        ],
        "primary_solution": (
            "Pick and remove heavily spotted leaves and clear fallen leaf litter below bushes. "
            "Improve sunlight penetration and airflow through selective pruning, and apply "
            "balanced fertilizer. Use a mild copper-based fungicide if spotting spreads to new shoots."
        ),
        "organic_remedies": [
            "Sanitize ground litter to remove overwintering fungal spores",
            "Spray neem oil emulsion (3–4 ml/L) every 10–14 days for mild early cases",
            "Apply compost tea or Trichoderma bio-control spray to strengthen foliage",
        ],
        "recommended_treatment": [
            "Copper oxychloride 50% WP at 2.5 g/L or carbendazim/mancozeb where officially approved",
            "Avoid unnecessary sprays if only a few old lower leaves are affected",
            "Follow waiting periods before harvesting green leaf",
        ],
        "prevention": [
            "Maintain adequate spacing and balanced shade to prevent prolonged leaf wetness",
            "Strengthen bushes with potassium and balanced micronutrients",
            "Inspect shaded lower branches regularly during humid seasons",
        ],
        "spoken": {
            "en": (
                "This tea leaf looks like Bird's Eye Spot, a fungal leaf-spot disease. "
                "Start by removing heavily spotted leaves and clearing fallen debris under the bush. "
                "Increase airflow and sunlight, apply balanced nutrition, and if spots spread to young shoots, "
                "use a copper-based fungicide safely."
            ),
            "hi": (
                "इस चाय की पत्ती में बर्ड्स आई स्पॉट फफूंद रोग के संकेत हैं। "
                "प्राथमिक उपाय के रूप में अधिक धब्बे वाली पत्तियों और गिरे हुए पत्तों को साफ करें, "
                "धूप व हवा का प्रवाह बढ़ाएं, संतुलित खाद दें और नए पत्तों तक फैलने पर कॉपर आधारित फफूंदनाशक का उपयोग करें।"
            ),
            "bn": (
                "এই চা পাতায় বার্ডস আই স্পট ছত্রাকজনিত রোগের লক্ষণ দেখা যাচ্ছে। "
                "প্রথমে বেশি দাগযুক্ত পাতা এবং গাছের নিচের ঝরে পড়া পাতা পরিষ্কার করুন, "
                "আলো-বাতাস বাড়ান, সুষম সার দিন এবং কচি পাতায় ছড়ালে নিরাপদভাবে কপার ছত্রাকনাশক স্প্রে করুন।"
            ),
        },
        "i18n_primary": {
            "hi": "धब्बे वाली पत्तियों व गिरे पत्तों को हटाएं, धूप व हवा का प्रवाह बढ़ाएं और फैलने पर कॉपर आधारित फफूंदनाशक स्प्रे करें।",
            "bn": "দাগযুক্ত পাতা ও ঝরা পাতা সরান, আলো-বাতাস বাড়ান এবং রোগ ছড়ালে কপার-ভিত্তিক ছত্রাকনাশক স্প্রে করুন।",
        },
    },
    "tea_brown_blight": {
        "id": "tea_brown_blight",
        "name": "Brown Blight",
        "scientific_name": "Colletotrichum camelliae",
        "category": "Fungal Disease",
        "severity": "High",
        "severity_level": 3,
        "badge_color": "#b45309",
        "short_description": (
            "A common, destructive fungal disease causing large irregular brown patches that "
            "often spread from leaf tips or edges, especially on stressed or sun-scorched tea bushes."
        ),
        "symptoms": [
            "Large irregular yellowish-brown to dark chocolate-brown blotches",
            "Lesions commonly start at the leaf tip or margin and progress inward",
            "Tiny black dot-like fruiting bodies may appear inside dry brown patches",
        ],
        "primary_solution": (
            "Prune and destroy blighted leaves and weak twigs immediately. Reduce plant stress "
            "with proper watering, balanced potash nutrition, and optimal shade, then protect "
            "healthy foliage with a copper fungicide or approved protective spray."
        ),
        "organic_remedies": [
            "Remove infected leaves promptly and keep the field floor free of plant debris",
            "Apply neem oil (3–5 ml/L) in early mild stages during cool evening hours",
            "Strengthen root health with organic mulch and Trichoderma soil enrichment",
        ],
        "recommended_treatment": [
            "Copper oxychloride 50% WP at 2.5–3 g/L of water, repeated after 14 days if needed",
            "Alternative: mancozeb 75% WP at 2 g/L according to regional tea board guidelines",
            "Observe the required plucking safety interval after any chemical spray",
        ],
        "prevention": [
            "Avoid sun-scorch and drought stress by maintaining light, even shade trees",
            "Disinfect pruning tools between rows to prevent spore transfer",
            "Avoid mechanical wounding of young shoots during plucking and weeding",
        ],
        "spoken": {
            "en": (
                "This tea leaf shows signs of Brown Blight, a serious fungal disease. "
                "Your primary solution is to prune and destroy blighted leaves immediately, "
                "reduce drought or sun stress with proper shade and balanced nutrients, "
                "and spray a protective copper oxychloride fungicide if the infection is spreading."
            ),
            "hi": (
                "इस चाय की पत्ती में ब्राउन ब्लाइट नामक गंभीर फफूंद रोग के संकेत हैं। "
                "प्राथमिक समाधान यह है कि संक्रमित पत्तियों की तुरंत छंटाई कर नष्ट करें, "
                "उचित छाया व सिंचाई से पौधों का तनाव कम करें और रोग फैलने पर कॉपर ऑक्सीक्लोराइड फफूंदनाशक का छिड़काव करें।"
            ),
            "bn": (
                "এই চা পাতায় ব্রাউন ব্লাইট নামের গুরুতর ছত্রাক রোগের লক্ষণ দেখা যাচ্ছে। "
                "প্রাথমিক সমাধান হলো আক্রান্ত পাতা দ্রুত ছেঁটে ধ্বংস করা, "
                "সঠিক ছায়া ও সেচের মাধ্যমে গাছের চাপ কমানো এবং রোগ ছড়ালে কপার অক্সিক্লোরাইড ছত্রাকনাশক স্প্রে করা।"
            ),
        },
        "i18n_primary": {
            "hi": "संक्रमित पत्तियों को तुरंत काटकर नष्ट करें, छाया व सिंचाई सुधारें और फैलने पर कॉपर ऑक्सीक्लोराइड का छिड़काव करें।",
            "bn": "আক্রান্ত পাতা দ্রুত ছেঁটে ধ্বংস করুন, ছায়া ও সেচ ঠিক করুন এবং ছড়ালে কপার অক্সিক্লোরাইড স্প্রে করুন।",
        },
    },
    "tea_gray_blight": {
        "id": "tea_gray_blight",
        "name": "Gray Blight",
        "scientific_name": "Pestalotiopsis theae",
        "category": "Fungal Disease",
        "severity": "Moderate to High",
        "severity_level": 3,
        "badge_color": "#94a3b8",
        "short_description": (
            "A fungal blight that typically enters through pruning wounds, insect bites, or "
            "damaged older leaves, creating concentric silvery-gray patches with dark rims."
        ),
        "symptoms": [
            "Silvery-gray or ash-colored irregular patches, often with concentric rings",
            "Dark brown border surrounding each gray lesion",
            "Pinpoint black fungal specks clustered inside older gray dead zones",
        ],
        "primary_solution": (
            "Remove and dispose of blighted older leaves and dead twigs to cut down fungal spores. "
            "Protect bushes after pruning or heavy plucking by ensuring clean cuts and applying "
            "a copper-based fungicide when humidity is high."
        ),
        "organic_remedies": [
            "Hand-pick affected foliage and avoid leaving pruned clippings under bushes",
            "Spray Trichoderma harzianum bio-fungicide to suppress fungal colonization",
            "Maintain vigorous bush nutrition so leaves recover rapidly after plucking",
        ],
        "recommended_treatment": [
            "Copper oxychloride 50% WP (2.5 g/L) or mancozeb 75% WP (2 g/L) during active spread",
            "Apply protective spray soon after heavy pruning wounds heal in wet seasons",
            "Follow all local tea board dosage and pre-harvest waiting periods",
        ],
        "prevention": [
            "Use sharp, clean pruning knives to minimize jagged tearing injuries",
            "Control leaf-feeding pests that create entry wounds for spores",
            "Promote good airflow and avoid prolonged leaf wetness",
        ],
        "spoken": {
            "en": (
                "This tea leaf shows signs of Gray Blight, a fungal disease often entering through "
                "wounds or older leaves. The primary solution is to prune and clear affected leaves "
                "and twigs, keep pruning tools sharp and clean, and apply a protective copper-based "
                "fungicide if infection spreads during humid weather."
            ),
            "hi": (
                "इस चाय की पत्ती में ग्रे ब्लाइट फफूंद रोग के संकेत हैं, जो अक्सर पुरानी पत्तियों या घावों से फैलता है। "
                "प्राथमिक समाधान है कि प्रभावित पत्तियों और टहनियों को हटाकर साफ करें, औजारों को स्वच्छ रखें "
                "और नमी वाले मौसम में कॉपर आधारित फफूंदनाशक का सुरक्षात्मक छिड़काव करें।"
            ),
            "bn": (
                "এই চা পাতায় গ্রে ব্লাইট ছত্রাক রোগের লক্ষণ দেখা যাচ্ছে, যা প্রায়ই পুরোনো পাতা বা ক্ষতস্থান দিয়ে ছড়ায়। "
                "প্রাথমিক সমাধান হলো আক্রান্ত পাতা ও ডাল কেটে পরিষ্কার করা, ছাঁটাইয়ের যন্ত্র পরিষ্কার রাখা "
                "এবং আর্দ্র আবহাওয়ায় কপার-ভিত্তিক ছত্রাকনাশক স্প্রে করা।"
            ),
        },
        "i18n_primary": {
            "hi": "प्रभावित पत्तियों व सूखी टहनियों को हटाएं, स्वच्छ औजारों से छंटाई करें और नमी बढ़ने पर कॉपर आधारित फफूंदनाशक लगाएं।",
            "bn": "আক্রান্ত পাতা ও শুকনো ডাল সরিয়ে ফেলুন, পরিষ্কার যন্ত্র দিয়ে ছাঁটাই করুন এবং আর্দ্র আবহাওয়ায় কপার ছত্রাকনাশক স্প্রে করুন।",
        },
    },
    "tea_red_leaf_spot": {
        "id": "tea_red_leaf_spot",
        "name": "Red Leaf Spot",
        "scientific_name": "Fungal / Physiological Leaf Spot Complex",
        "category": "Fungal Leaf Spot",
        "severity": "Moderate",
        "severity_level": 2,
        "badge_color": "#dc2626",
        "short_description": (
            "Characterized by small reddish-brown circular or irregular spots across the "
            "leaf blade, often linked to fungal infection, high humidity, or nutrient stress."
        ),
        "symptoms": [
            "Scattered small reddish or rusty-brown spots on upper leaf surface",
            "Spots may darken or develop a faint yellow margin as they enlarge",
            "Reduced photosynthetic area and premature leaf drop in heavy infestations",
        ],
        "primary_solution": (
            "Isolate and remove heavily spotted leaves to reduce spore load. Check soil drainage "
            "and balance potassium/magnesium nutrition, improve canopy ventilation, and apply "
            "a mild copper fungicide or neem-based spray if spots continue spreading."
        ),
        "organic_remedies": [
            "Spray cold-pressed neem oil (3 ml/L with mild soap) during early mornings or evenings",
            "Remove severely spotted leaves and clear debris around the bush base",
            "Enrich soil with well-rotted compost to reduce plant stress",
        ],
        "recommended_treatment": [
            "Copper oxychloride 50% WP at 2–2.5 g/L when fungal spread is confirmed",
            "Test soil pH and correct potassium or micronutrient deficiencies",
            "Respect safe plucking intervals after any chemical spray",
        ],
        "prevention": [
            "Avoid waterlogging and overcrowding of shoots",
            "Monitor young flushes closely after heavy rain or foggy mornings",
            "Maintain consistent pruning cycles for healthy airflow",
        ],
        "spoken": {
            "en": (
                "This tea leaf indicates Red Leaf Spot. As a primary solution, remove heavily "
                "spotted leaves, improve canopy ventilation and drainage, check soil nutrients, "
                "and apply neem oil for mild cases or a copper-based fungicide if spots keep spreading."
            ),
            "hi": (
                "इस चाय की पत्ती में रेड लीफ स्पॉट के संकेत मिल रहे हैं। "
                "प्राथमिक समाधान है कि ज्यादा धब्बे वाली पत्तियों को हटाएं, हवा व जल निकासी सुधारें, "
                "मिट्टी के पोषक तत्वों की जांच करें और हल्के मामले में नीम तेल या बढ़ने पर कॉपर फफूंदनाशक का छिड़काव करें।"
            ),
            "bn": (
                "এই চা পাতায় রেড লিফ স্পট রোগের লক্ষণ দেখা যাচ্ছে। "
                "প্রাথমিক সমাধান হিসেবে বেশি দাগযুক্ত পাতা সরিয়ে ফেলুন, বাতাস ও জল নিষ্কাশন উন্নত করুন, "
                "মাটির পুষ্টি পরীক্ষা করুন এবং হালকা ক্ষেত্রে নিম তেল বা ছড়ালে কপার ছত্রাকনাশক স্প্রে করুন।"
            ),
        },
        "i18n_primary": {
            "hi": "अधिक धब्बे वाली पत्तियां हटाएं, हवा व जल निकासी सुधारें और जरूरत पर नीम तेल या कॉपर फफूंदनाशक स्प्रे करें।",
            "bn": "বেশি দাগযুক্ত পাতা সরান, বাতাস ও জল নিষ্কাশন ঠিক করুন এবং প্রয়োজনে নিম তেল বা কপার ছত্রাকনাশক স্প্রে করুন।",
        },
    },
    "tea_white_spot": {
        "id": "tea_white_spot",
        "name": "White Spot",
        "scientific_name": "Phyllosticta theaefolia",
        "category": "Fungal Disease",
        "severity": "Low to Moderate",
        "severity_level": 1,
        "badge_color": "#38bdf8",
        "short_description": (
            "A mild-to-moderate fungal leaf spot producing small pale white or chalky spots "
            "with thin darker borders, most common in humid nursery or shaded plots."
        ),
        "symptoms": [
            "Small round chalky-white or pale gray-white spots on leaf blades",
            "Thin brown or reddish-brown rim around older spots",
            "Spots are usually scattered and rarely kill mature bushes unless very dense",
        ],
        "primary_solution": (
            "Pluck and remove affected leaves to limit spore buildup, increase sunlight "
            "and airflow by reducing excessive shade, and avoid wetting leaves in the evening. "
            "If spots multiply rapidly, apply a light neem or copper-based protective spray."
        ),
        "organic_remedies": [
            "Remove infected leaves and dispose of them away from nursery beds",
            "Spray neem oil (3 ml/L) once every 10–14 days during damp weather",
            "Ensure gentle morning sun reaches the canopy to dry dew quickly",
        ],
        "recommended_treatment": [
            "Mild copper oxychloride (2 g/L) only if infection threatens young shoots or nurseries",
            "Focus mainly on cultural airflow and sanitation rather than heavy chemical use",
        ],
        "prevention": [
            "Do not crowd nursery seedlings together; space pots/sleeves properly",
            "Water at soil level instead of splashing leaves late in the day",
            "Keep weeds cleared around bush bases to lower ambient humidity",
        ],
        "spoken": {
            "en": (
                "This tea leaf shows signs of White Spot, a usually mild to moderate fungal disease. "
                "Your primary solution is to pluck and remove spotted leaves, reduce excessive shade "
                "so leaves dry faster in morning sunlight, and avoid evening overhead watering. "
                "Use neem oil or a light copper spray only if it starts spreading quickly."
            ),
            "hi": (
                "इस चाय की पत्ती में व्हाइट स्पॉट के संकेत हैं, जो सामान्यतः हल्का से मध्यम फफूंद रोग है। "
                "प्राथमिक समाधान यह है कि धब्बे वाली पत्तियों को तोड़कर हटाएं, अतिरिक्त छाया कम करें ताकि सुबह की धूप से "
                "पत्तियां सूख सकें और शाम को पत्तों पर पानी न डालें। तेजी से फैलने पर ही नीम तेल या हल्का कॉपर स्प्रे करें।"
            ),
            "bn": (
                "এই চা পাতায় হোয়াইট স্পট রোগের লক্ষণ দেখা যাচ্ছে, যা সাধারণত হালকা থেকে মাঝারি ছত্রাক রোগ। "
                "প্রাথমিক সমাধান হলো দাগযুক্ত পাতা তুলে সরানো, অতিরিক্ত ছায়া কমানো যাতে সকালের রোদে পাতা দ্রুত শুকায় "
                "এবং সন্ধ্যায় পাতায় জল না দেওয়া। দ্রুত ছড়ালে নিম তেল বা হালকা কপার স্প্রে করুন।"
            ),
        },
        "i18n_primary": {
            "hi": "धब्बे वाली पत्तियां हटाएं, धूप व हवा बढ़ाएं, शाम को पत्तों पर पानी न दें और फैलने पर नीम तेल या हल्का कॉपर स्प्रे करें।",
            "bn": "দাগযুক্ত পাতা সরান, রোদ-বাতাস বাড়ান, সন্ধ্যায় পাতায় জল দেবেন না এবং ছড়ালে নিম তেল বা হালকা কপার স্প্রে করুন।",
        },
    },
}


def get_localized_disease(disease_id: str, lang: str = "en") -> dict[str, Any]:
    """Return disease record with language-appropriate spoken summary and primary solution."""
    base = DISEASE_KB.get(disease_id, DISEASE_KB["tea_healthy"])
    lang = lang if lang in SUPPORTED_LANGUAGES else "en"
    record = dict(base)
    record["spoken_summary"] = base["spoken"].get(lang, base["spoken"]["en"])
    record["primary_solution_localized"] = base.get("i18n_primary", {}).get(
        lang, base["primary_solution"]
    )
    record["language"] = lang
    return record


def list_all_diseases(lang: str = "en") -> list[dict[str, Any]]:
    """Return all supported tea leaf disease records."""
    return [get_localized_disease(cid, lang) for cid in TEA_CLASSES]


def _find_mentioned_disease(text: str) -> str | None:
    """Detect if the user specifically names one of the tea diseases."""
    t = text.lower()
    patterns = [
        ("tea_algal_leaf_spot", [r"algal", r"red rust", r"cephaleuros", r"rust"]),
        ("tea_anthracnose", [r"anthracnose"]),
        ("tea_bird_s_eyespot", [r"bird'?s? ?eye", r"cercospora"]),
        ("tea_brown_blight", [r"brown blight"]),
        ("tea_gray_blight", [r"gray blight", r"grey blight", r"pestalotiopsis"]),
        ("tea_red_leaf_spot", [r"red leaf spot", r"red spot"]),
        ("tea_white_spot", [r"white spot", r"phyllosticta"]),
        ("tea_healthy", [r"\bhealthy\b"]),
    ]
    for disease_id, regexes in patterns:
        for pat in regexes:
            if re.search(pat, t):
                return disease_id
    return None


def answer_voice_question(
    question: str,
    current_disease_id: str | None = None,
    confidence: float | None = None,
    lang: str = "en",
) -> str:
    """
    Fast, deterministic, offline Voice Assistant response engine.
    Answers follow-up questions about the current diagnosis or any disease in the KB.
    """
    q = (question or "").strip().lower()
    lang = lang if lang in SUPPORTED_LANGUAGES else "en"

    if not q:
        return (
            "Please ask a question about the captured tea leaf, such as its disease, "
            "primary solution, organic remedies, or prevention tips."
        )

    # Check if user asked about a specific disease explicitly
    mentioned_id = _find_mentioned_disease(q)
    target_id = mentioned_id or current_disease_id

    # Greeting / help
    if re.search(r"\b(hello|hi|hey|namaste|help|what can you do)\b", q) and not target_id:
        return (
            "Hello! I am TeaGuard AI, your tea leaf voice assistant. "
            "Capture or upload a tea leaf photo, and I will diagnose the disease, "
            "read out the primary solution, and answer questions about organic remedies, "
            "treatments, symptoms, or prevention."
        )

    # If no leaf analyzed and no disease mentioned
    if not target_id or target_id not in DISEASE_KB:
        return (
            "I don't have a tea leaf scan yet. Please capture a photo with your camera "
            "or upload an image first, and I will identify the disease and give you the primary solution. "
            "You can also ask me about diseases like Brown Blight, Red Rust, Gray Blight, "
            "Anthracnose, Bird's Eye Spot, Red Leaf Spot, or White Spot."
        )

    d = get_localized_disease(target_id, lang)
    name = d["name"]
    conf_text = f" with {confidence * 100:.0f}% model confidence" if (confidence and not mentioned_id) else ""

    # Organic / natural / home remedy intent
    if re.search(r"\b(organic|natural|home|bio|neem|chemical[- ]?free|eco|without chemical|deshi)\b", q):
        remedies = " ".join(f"{i+1}. {r}." for i, r in enumerate(d["organic_remedies"]))
        return f"For {name}, here are safe organic remedies: {remedies}"

    # Chemical / spray / fungicide / medicine intent
    if re.search(r"\b(spray|fungicide|chemical|medicine|pesticide|drug|dose|dosage|copper|bordeaux|mancozeb)\b", q):
        treatments = " ".join(f"{i+1}. {r}." for i, r in enumerate(d["recommended_treatment"]))
        return (
            f"Recommended treatment options for {name}: {treatments} "
            "Always follow the product label and local tea board safety interval before plucking."
        )

    # Prevention intent
    if re.search(r"\b(prevent|prevention|avoid|stop|future|protect|spread|next time)\b", q):
        prev = " ".join(f"{i+1}. {r}." for i, r in enumerate(d["prevention"]))
        return f"To prevent {name}: {prev}"

    # Symptoms / signs / cause intent
    if re.search(r"\b(symptom|sign|look like|identify|cause|why|pathogen|scientific|fungus|alga)\b", q):
        sym = " ".join(f"{i+1}. {r}." for i, r in enumerate(d["symptoms"]))
        return f"{name} is associated with {d['scientific_name']}. Key symptoms include: {sym}"

    # Severity / danger / serious intent
    if re.search(r"\b(severe|severity|serious|danger|dangerous|bad|urgent|risk|harmful)\b", q):
        return (
            f"The severity level for {name} is rated as {d['severity']}. "
            f"{d['primary_solution']}"
        )

    # Primary solution / cure / fix / treat intent
    if re.search(r"\b(solution|solve|cure|treat|treatment|fix|what should i do|how to|remedy|action|step|help)\b", q):
        return f"The primary solution for {name} is: {d['primary_solution_localized']}"

    # Disease identity / repeat summary intent
    if re.search(r"\b(what disease|which disease|diagnos|name|repeat|again|read|summary|result|report|tell me)\b", q):
        if not mentioned_id and confidence:
            return f"{d['spoken_summary']} (Model confidence: {confidence * 100:.0f}%.)"
        return d["spoken_summary"]

    # List supported diseases
    if re.search(r"\b(list|all disease|supported|detect|what can you detect)\b", q):
        names = ", ".join(DISEASE_KB[k]["name"] for k in TEA_CLASSES)
        return f"I can detect 8 tea leaf conditions locally: {names}."

    # Default helpful contextual answer
    return (
        f"Based on {name}{conf_text}: {d['short_description']} "
        f"Primary solution: {d['primary_solution_localized']} "
        "You can also ask me for organic remedies, spray treatments, symptoms, or prevention tips."
    )
