from typing import Dict

from .risk_engine import compute_risk


LANGUAGE_MESSAGES = {
    "en": {
        "Critical": "Avoid outdoor activity. Use N95 masks and keep children and elderly indoors.",
        "High": "Limit outdoor exertion and use masks during commute.",
        "Elevated": "Sensitive groups should reduce prolonged outdoor exposure.",
        "Moderate": "Air quality is acceptable for most people. Monitor updates.",
        "outdoor_worker": "Use mask breaks, hydration pauses, and rotate shifts away from peak traffic hours.",
        "elderly": "Keep rescue inhalers and medication ready. Avoid evening exposure.",
        "respiratory": "Use air purifiers where possible and avoid strenuous outdoor activity.",
    },
    "kn": {
        "Critical": "ಹೊರಾಂಗಣ ಚಟುವಟಿಕೆ ತಪ್ಪಿಸಿ. N95 ಮಾಸ್ಕ್ ಧರಿಸಿ ಮತ್ತು ಮಕ್ಕಳು ಹಾಗೂ ಹಿರಿಯರನ್ನು ಒಳಗೆ ಇರಿಸಿ.",
        "High": "ಹೊರಾಂಗಣ ಶ್ರಮ ಕಡಿಮೆ ಮಾಡಿ ಮತ್ತು ಪ್ರಯಾಣದ ವೇಳೆ ಮಾಸ್ಕ್ ಧರಿಸಿ.",
        "Elevated": "ಸೂಕ್ಷ್ಮ ಗುಂಪುಗಳು ದೀರ್ಘ ಕಾಲ ಹೊರಗೆ ಇರುವುದನ್ನು ಕಡಿಮೆ ಮಾಡಲಿ.",
        "Moderate": "ಬಹುತೇಕ ಜನರಿಗೆ ಗಾಳಿ ಗುಣಮಟ್ಟ ಸ್ವೀಕಾರಾರ್ಹವಾಗಿದೆ. ನವೀಕರಣಗಳನ್ನು ಗಮನಿಸಿ.",
        "outdoor_worker": "ಮಾಸ್ಕ್ ವಿರಾಮಗಳು, ನೀರಿನ ಸೇವನೆ ಮತ್ತು ಪೀಕ್ ಟ್ರಾಫಿಕ್ ಸಮಯದಿಂದ ದೂರ ಶಿಫ್ಟ್ ರೋಟೇಶನ್ ಮಾಡಿ.",
        "elderly": "ಇನ್ಹೇಲರ್ ಮತ್ತು ಔಷಧಿಗಳನ್ನು ಸಿದ್ಧವಾಗಿರಿಸಿ. ಸಂಜೆ ಸಮಯದ ಹೊರಾಂಗಣ ಸಂಪರ್ಕ ತಪ್ಪಿಸಿ.",
        "respiratory": "ಸಾಧ್ಯವಾದರೆ ಏರ್ ಪ್ಯೂರಿಫೈಯರ್ ಬಳಸಿ ಮತ್ತು ಕಠಿಣ ಹೊರಾಂಗಣ ಚಟುವಟಿಕೆ ತಪ್ಪಿಸಿ.",
    },
    "ta": {
        "Critical": "வெளிப்புற செயல்களைத் தவிர்க்கவும். N95 முகக்கவசம் அணிந்து, குழந்தைகள் மற்றும் முதியவர்கள் உள்ளேயிருப்பதை உறுதி செய்யவும்.",
        "High": "வெளிப்புற உழைப்பை குறைத்து, பயணத்தின் போது முகக்கவசம் அணியவும்.",
        "Elevated": "அதிக பாதிப்பு குழுக்கள் நீண்ட நேர வெளிப்புற இருப்பை குறைக்கவும்.",
        "Moderate": "பெரும்பாலானோருக்கு காற்றுத் தரம் ஏற்றதாக உள்ளது. புதுப்பிப்புகளை கவனிக்கவும்.",
        "outdoor_worker": "முகக்கவச இடைவெளி, நீர் உட்கொள்ளல், மற்றும் உச்ச போக்குவரத்து நேரத்திற்கு வெளியே முறை மாற்றம் செய்யவும்.",
        "elderly": "உங்கள் மருந்துகள் மற்றும் இன்ஹேலரை தயார் நிலையில் வைத்திருக்கவும். மாலை நேர வெளிப்பாட்டைத் தவிர்க்கவும்.",
        "respiratory": "சாத்தியமானால் காற்று சுத்திகரிப்பான் பயன்படுத்தி, கடின வெளிப்புற செயல்களைத் தவிர்க்கவும்.",
    },
}


def _profile_key(profile: Dict[str, str]) -> str:
    occupation = (profile.get("occupation") or "").lower()
    age = int(profile.get("age", 30))
    has_respiratory_issue = bool(profile.get("has_respiratory_issue", False))

    if has_respiratory_issue:
        return "respiratory"
    if age >= 60:
        return "elderly"
    if occupation in {"driver", "delivery", "traffic_police", "construction_worker"}:
        return "outdoor_worker"
    return "general"


def build_advisory_response(ward: Dict, hours_ahead: int, language: str, profile: Dict[str, str]) -> Dict:
    forecast_map = ward.get("aqi_forecast", {})
    aqi_value = int(forecast_map.get(str(hours_ahead), forecast_map.get("24", 120)))

    risk = compute_risk(aqi_value, ward.get("vulnerability", {}))

    lang = LANGUAGE_MESSAGES.get(language, LANGUAGE_MESSAGES["en"])
    persona = _profile_key(profile)

    personal_line = ""
    if persona == "outdoor_worker":
        personal_line = lang["outdoor_worker"]
    elif persona == "elderly":
        personal_line = lang["elderly"]
    elif persona == "respiratory":
        personal_line = lang["respiratory"]

    confidence = max(0.55, round(0.92 - (hours_ahead / 200), 2))

    return {
        "ward_id": ward.get("ward_id"),
        "ward_name": ward.get("ward_name"),
        "forecast_horizon_hours": hours_ahead,
        "forecast_aqi": aqi_value,
        "risk": risk,
        "language": language,
        "advisory": {
            "general": lang[risk["risk_level"]],
            "personalized": personal_line,
        },
        "confidence": confidence,
    }

