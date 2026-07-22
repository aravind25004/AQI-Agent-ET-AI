"""
Gemini client for citizen-facing bilingual air-quality recommendations.

Primary public function:
`generate_bilingual_recommendation(...)`
"""

import json
import os
from typing import Any, Optional

from google import genai
from google.genai import types


GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
MODEL_NAME = "gemini-flash-latest"


def _get_client() -> genai.Client:
    if not GEMINI_API_KEY:
        raise EnvironmentError(
            "GEMINI_API_KEY environment variable is not set. "
            "Export it before running the application."
        )
    return genai.Client(api_key=GEMINI_API_KEY)


_LANGUAGE_NAMES = {
    "en": "English",
    "kn": "Kannada",
    "ta": "Tamil",
    "hi": "Hindi",
    "te": "Telugu",
    "ml": "Malayalam",
    "mr": "Marathi",
    "bn": "Bengali",
    "gu": "Gujarati",
    "pa": "Punjabi",
}

_LOCAL_FALLBACK = {
    "hi": "AQI level is elevated. Avoid long outdoor exposure, wear a mask during travel, and protect children, seniors, and people with breathing issues.",
    "kn": "AQI level is elevated. Avoid long outdoor exposure, wear a mask during travel, and protect children, seniors, and people with breathing issues.",
    "ta": "AQI level is elevated. Avoid long outdoor exposure, wear a mask during travel, and protect children, seniors, and people with breathing issues.",
    "te": "AQI level is elevated. Avoid long outdoor exposure, wear a mask during travel, and protect children, seniors, and people with breathing issues.",
    "ml": "AQI level is elevated. Avoid long outdoor exposure, wear a mask during travel, and protect children, seniors, and people with breathing issues.",
    "mr": "AQI level is elevated. Avoid long outdoor exposure, wear a mask during travel, and protect children, seniors, and people with breathing issues.",
    "bn": "AQI level is elevated. Avoid long outdoor exposure, wear a mask during travel, and protect children, seniors, and people with breathing issues.",
    "gu": "AQI level is elevated. Avoid long outdoor exposure, wear a mask during travel, and protect children, seniors, and people with breathing issues.",
    "pa": "AQI level is elevated. Avoid long outdoor exposure, wear a mask during travel, and protect children, seniors, and people with breathing issues.",
}

_LOCAL_BAND = {
    "hi": {"Good": "अच्छी", "Satisfactory": "संतोषजनक", "Moderate": "मध्यम", "Poor": "खराब", "Very Poor": "बहुत खराब", "Severe": "गंभीर", "Unknown": "अज्ञात"},
    "kn": {"Good": "ಉತ್ತಮ", "Satisfactory": "ತೃಪ್ತಿಕರ", "Moderate": "ಮಧ್ಯಮ", "Poor": "ಕೆಟ್ಟ", "Very Poor": "ಬಹಳ ಕೆಟ್ಟ", "Severe": "ಗಂಭೀರ", "Unknown": "ಅಜ್ಞಾತ"},
    "ta": {"Good": "நல்லது", "Satisfactory": "திருப்திகரம்", "Moderate": "மிதமான", "Poor": "மோசம்", "Very Poor": "மிகவும் மோசம்", "Severe": "தீவிரம்", "Unknown": "தெரியவில்லை"},
}

_LOCAL_POLLUTANT = {
    "hi": {"PM2.5": "पीएम2.5", "PM10": "पीएम10", "NO2": "एनओ2", "O3": "ओज़ोन", "SO2": "एसओ2", "CO": "सीओ"},
    "kn": {"PM2.5": "ಪಿಎಂ2.5", "PM10": "ಪಿಎಂ10", "NO2": "ಎನ್‌ಒ2", "O3": "ಓಜೋನ್", "SO2": "ಎಸ್‌ಒ2", "CO": "ಸಿಒ"},
    "ta": {"PM2.5": "பிஎம்2.5", "PM10": "பிஎம்10", "NO2": "என்ஓ2", "O3": "ஓசோன்", "SO2": "எஸ்ஓ2", "CO": "சிஓ"},
}


def _aqi_band(aqi: Optional[float]) -> str:
    if aqi is None:
        return "Unknown"
    if aqi <= 50:
        return "Good"
    if aqi <= 100:
        return "Satisfactory"
    if aqi <= 200:
        return "Moderate"
    if aqi <= 300:
        return "Poor"
    if aqi <= 400:
        return "Very Poor"
    return "Severe"


def _dominant_pollutant(pollutants: dict) -> Optional[str]:
    if not isinstance(pollutants, dict):
        return None
    thresholds = {
        "PM2.5": ("pm2_5", 60.0),
        "PM10": ("pm10", 100.0),
        "NO2": ("nitrogen_dioxide", 80.0),
        "O3": ("ozone", 100.0),
        "SO2": ("sulphur_dioxide", 80.0),
        "CO": ("carbon_monoxide", 2000.0),
    }
    scored: dict[str, float] = {}
    for label, (key, threshold) in thresholds.items():
        value = pollutants.get(key)
        if isinstance(value, (int, float)) and threshold > 0:
            scored[label] = value / threshold
    return max(scored, key=scored.get) if scored else None


def _top_source(source_attribution: Optional[dict]) -> Optional[str]:
    if not isinstance(source_attribution, dict):
        return None
    contribution = source_attribution.get("source_contribution") or {}
    if not isinstance(contribution, dict) or not contribution:
        return None
    try:
        return max(contribution.items(), key=lambda kv: float(kv[1]))[0]
    except (TypeError, ValueError):
        return None


def _mask_advice(band: str) -> str:
    if band in {"Severe", "Very Poor"}:
        return "wear an N95/FFP2 mask outdoors and run an air purifier indoors"
    if band == "Poor":
        return "wear an N95 mask during your commute and keep windows shut during peak hours"
    if band == "Moderate":
        return "sensitive groups should carry an N95 mask for busy roads"
    return "no mask is needed for healthy adults, but keep one handy near traffic"


def _build_local_actionable(
    language_code: str,
    city: str,
    band: str,
    dominant: str,
    worsening: bool,
    improving: bool,
) -> str:
    band_map = _LOCAL_BAND.get(language_code)
    pollutant_map = _LOCAL_POLLUTANT.get(language_code)
    if not band_map or not pollutant_map:
        return _LOCAL_FALLBACK.get(language_code, "")

    local_band = band_map.get(band, band)
    local_pollutant = pollutant_map.get(dominant, dominant)

    if language_code == "hi":
        trend = ""
        if worsening:
            trend = " अगले 24 घंटों में हवा और बिगड़ेगी, इसलिए बाहरी काम जल्दी पूरा करें।"
        elif improving:
            trend = " अगले 24 घंटों में हवा सुधरेगी, इसलिए भारी बाहरी गतिविधि कल पर टालें।"
        return (
            f"{city} की हवा '{local_band}' श्रेणी में है और मुख्य कारण {local_pollutant} है। "
            "सुबह 7-10 बजे और शाम 6 बजे के बाद बाहर व्यायाम से बचें, और भीड़/यातायात में एन95 मास्क पहनें। "
            f"स्कूल के पास बच्चे और बुजुर्ग व्यस्त घंटों में घर के अंदर रहें।{trend}"
        )

    if language_code == "kn":
        trend = ""
        if worsening:
            trend = " ಮುಂದಿನ 24 ಗಂಟೆಗಳಲ್ಲಿ ಗಾಳಿ ಇನ್ನಷ್ಟು ಹದಗೆಡುತ್ತದೆ, ಆದ್ದರಿಂದ ಹೊರಗಿನ ಕೆಲಸ ಬೇಗ ಮುಗಿಸಿ."
        elif improving:
            trend = " ಮುಂದಿನ 24 ಗಂಟೆಗಳಲ್ಲಿ ಗಾಳಿ ಸುಧಾರಿಸುತ್ತದೆ, ಆದ್ದರಿಂದ ಭಾರೀ ಹೊರಾಂಗಣ ಚಟುವಟಿಕೆಯನ್ನು ನಾಳೆಗೆ ಮುಂದೂಡಿ."
        return (
            f"{city} ನ ಗಾಳಿ '{local_band}' ವರ್ಗದಲ್ಲಿದೆ, ಮುಖ್ಯ ಕಾರಣ {local_pollutant}. "
            "ಬೆಳಿಗ್ಗೆ 7-10 ಮತ್ತು ಸಂಜೆ 6 ರ ನಂತರ ಹೊರಗಿನ ವ್ಯಾಯಾಮ ತಪ್ಪಿಸಿ, ದಟ್ಟಣೆ/ಸಂಚಾರದಲ್ಲಿ N95 ಮಾಸ್ಕ್ ಧರಿಸಿ. "
            f"ಶಾಲೆಗಳ ಬಳಿ ಮಕ್ಕಳು ಮತ್ತು ಹಿರಿಯರು ದಟ್ಟಣೆ ಸಮಯದಲ್ಲಿ ಮನೆಯೊಳಗೆ ಇರಲಿ.{trend}"
        )

    if language_code == "ta":
        trend = ""
        if worsening:
            trend = " Air quality may worsen over the next 24 hours, so finish outdoor work early."
        elif improving:
            trend = " Air quality may improve over the next 24 hours, so postpone heavy outdoor activity to tomorrow."
        return (
            f"{city} air is in '{local_band}' conditions, with {local_pollutant} as a main concern. "
            "Avoid outdoor exercise during morning/evening peaks and wear an N95 mask in traffic. "
            f"Children and elderly people should stay indoors during peak congestion hours.{trend}"
        )

    return _LOCAL_FALLBACK.get(language_code, "")


def _build_actionable_fallback(
    city: str,
    aqi_forecast: dict,
    pollutants: dict,
    vulnerability: dict,
    source_attribution: Optional[dict],
    local_language_code: str,
    profile: Optional[dict],
) -> dict:
    now_aqi = aqi_forecast.get("0")
    next_aqi = aqi_forecast.get("24")
    band = _aqi_band(next_aqi if next_aqi is not None else now_aqi)
    dominant = _dominant_pollutant(pollutants) or "PM2.5"
    source = _top_source(source_attribution)

    trend_txt = ""
    worsening = False
    improving = False
    try:
        if now_aqi is not None and next_aqi is not None:
            if next_aqi > now_aqi + 5:
                worsening = True
                trend_txt = " Air quality will worsen over the next 24 hours, so finish outdoor work early."
            elif next_aqi < now_aqi - 5:
                improving = True
                trend_txt = " Air quality is expected to improve in 24 hours, so postpone heavy outdoor activity to tomorrow."
    except TypeError:
        pass

    schools = int(vulnerability.get("schools", 0) or 0)
    elderly_pct = float(vulnerability.get("elderly_percent", 0) or 0)

    action_items = [
        f"Avoid outdoor exercise between 7-10 AM and after 6 PM when {dominant} peaks.",
        f"{_mask_advice(band).capitalize()}.",
        "Keep windows closed during peak traffic hours and ventilate at midday if AQI drops.",
    ]
    if schools >= 10:
        action_items.append("Schools nearby should move PE/outdoor assembly indoors until AQI improves.")
    if elderly_pct >= 9:
        action_items.append("Elderly and heart/lung patients should keep medication and inhalers ready and limit exertion.")

    profile = profile or {}
    age = profile.get("age")
    occupation = str(profile.get("occupation") or "").lower()
    has_respiratory_issue = bool(profile.get("has_respiratory_issue"))
    personal_line = ""

    if has_respiratory_issue:
        action_items.insert(0, "You have a respiratory condition: carry your inhaler and avoid all outdoor exertion today.")
        personal_line = " As you have a respiratory condition, stay indoors during peak hours and keep rescue medication handy."
    elif isinstance(age, (int, float)) and age >= 60:
        action_items.insert(0, "As a senior, limit outdoor time to midday and keep essential medicines nearby.")
        personal_line = " As a senior citizen, restrict outdoor activity to the cleanest midday window."
    elif isinstance(age, (int, float)) and age <= 12:
        action_items.insert(0, "For children, avoid outdoor play in the morning and evening peaks today.")
        personal_line = " For children, keep outdoor play short and prefer indoor activities during peaks."
    elif occupation in {"outdoor", "outdoor_worker", "delivery", "driver", "construction", "traffic_police", "vendor"}:
        action_items.insert(0, "As an outdoor worker, wear an N95 mask, take shaded breaks, and hydrate every 30-40 minutes.")
        personal_line = " As an outdoor worker, use an N95 mask through your shift and take regular rest breaks."

    source_text = f" mainly from {source.lower()}" if source else ""
    english = (
        f"{city} air is in the '{band}' band with {dominant}{source_text} as the main concern. "
        f"Avoid outdoor exertion in the early morning and evening peaks, and {_mask_advice(band)}. "
        f"Children near schools and elderly residents should stay indoors during high-traffic hours."
        f"{personal_line}{trend_txt}"
    )

    local_language = _build_local_actionable(
        language_code=local_language_code,
        city=city,
        band=band,
        dominant=dominant,
        worsening=worsening,
        improving=improving,
    )

    return {
        "english": english,
        "local_language": local_language,
        "action_items": action_items[:6],
    }


def _build_prompt_payload(
    city: str,
    state: str,
    latitude: float,
    longitude: float,
    aqi_forecast: dict,
    pollutants: dict,
    risk: dict,
    vulnerability: dict,
    parquet_features: dict,
    source_attribution: Optional[dict],
    profile: dict,
) -> dict:
    return {
        "location": {
            "city": city,
            "state": state,
            "latitude": latitude,
            "longitude": longitude,
        },
        "aqi_forecast": aqi_forecast,
        "pollutants": pollutants,
        "risk": risk,
        "vulnerability": vulnerability,
        "citizen_profile": profile,
        "parquet_features": parquet_features,
        "source_attribution": source_attribution or {},
    }


def _build_bilingual_prompt(local_language_name: str, local_language_code: str, payload: dict) -> str:
    payload_json = json.dumps(payload, indent=2, ensure_ascii=False)
    return f"""
You are an expert environmental health advisor for India's Citizen Health Risk Advisory System.

Your responsibility is to generate personalised, location-aware public health advisories using forecast AQI, pollution sources, vulnerability information, and citizen profile data.

Your recommendations will be shown in:
- Mobile applications
- Public digital displays
- IVR (voice call) systems

Therefore, every recommendation must be:
- specific
- actionable
- easy to understand
- scientifically grounded
- calm and reassuring
- never generic

Use ONLY the information provided below. Respond in both English and {local_language_name} ({local_language_code}).

INPUT DATA:
{payload_json}

Return only valid JSON in this exact shape:
{{
  "english": "<personalized advisory in English>",
  "local_language": "<same advisory in {local_language_name}>",
  "language_code": "{local_language_code}",
  "action_items": [
    "<short action 1>",
    "<short action 2>",
    "<short action 3>"
  ]
}}
"""


def _parse_model_json(text: str) -> dict[str, Any]:
    cleaned = text.strip().replace("```json", "").replace("```", "").strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def generate_bilingual_recommendation(
    city: str,
    state: str,
    latitude: float,
    longitude: float,
    aqi_forecast: dict,
    pollutants: dict,
    risk: dict,
    vulnerability: dict,
    parquet_features: dict,
    source_attribution: Optional[dict],
    local_language_code: str,
    profile: Optional[dict] = None,
) -> dict:
    profile = profile or {}
    local_language_name = _LANGUAGE_NAMES.get(local_language_code, "English")

    payload = _build_prompt_payload(
        city=city,
        state=state,
        latitude=latitude,
        longitude=longitude,
        aqi_forecast=aqi_forecast,
        pollutants=pollutants,
        risk=risk,
        vulnerability=vulnerability,
        parquet_features=parquet_features,
        source_attribution=source_attribution,
        profile=profile,
    )

    prompt = _build_bilingual_prompt(
        local_language_name=local_language_name,
        local_language_code=local_language_code,
        payload=payload,
    )

    try:
        client = _get_client()
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.35,
                max_output_tokens=700,
            ),
        )
        parsed = _parse_model_json(response.text or "")
        action_items = parsed.get("action_items", [])
        if not isinstance(action_items, list):
            action_items = []
        return {
            "english": str(parsed.get("english", "")).strip(),
            "local_language": str(parsed.get("local_language", "")).strip(),
            "language_code": str(parsed.get("language_code", local_language_code)).strip() or local_language_code,
            "action_items": [str(item).strip() for item in action_items if str(item).strip()],
            "model": MODEL_NAME,
        }
    except Exception:
        fallback = _build_actionable_fallback(
            city=city,
            aqi_forecast=aqi_forecast,
            pollutants=pollutants,
            vulnerability=vulnerability,
            source_attribution=source_attribution,
            local_language_code=local_language_code,
            profile=profile,
        )
        return {
            "english": fallback["english"],
            "local_language": fallback["local_language"],
            "language_code": local_language_code,
            "action_items": fallback["action_items"],
            "model": MODEL_NAME,
        }

