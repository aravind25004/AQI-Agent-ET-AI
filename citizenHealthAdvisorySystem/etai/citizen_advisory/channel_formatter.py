from typing import Any, Dict


def _extract_message(advisory: Dict[str, Any]) -> str:
    city = advisory.get("city", "")
    state = advisory.get("state", "")
    aqi = advisory.get("forecast_aqi", "NA")
    risk = advisory.get("risk", {}).get("risk_level", "Unknown")

    recs = advisory.get("recommendations", {}) or {}
    english = recs.get("english", "")
    regional = recs.get("regional", "")

    # Backward compatibility with the older advisory.general/personalized shape.
    if not english:
        legacy = advisory.get("advisory", {}) or {}
        english = f"{legacy.get('general', '')} {legacy.get('personalized', '')}".strip()

    place = f"{city}, {state}".strip(", ")
    header = f"{place}: AQI {aqi} ({risk})."
    return header, english.strip(), regional.strip()


def format_for_channel(advisory: Dict[str, Any], channel: str) -> Dict[str, Any]:
    header, english, regional = _extract_message(advisory)
    language = advisory.get("recommendations", {}).get("regional_language_code") or advisory.get("language", "en")
    risk = advisory.get("risk", {}).get("risk_level", "Unknown")

    english_message = f"{header} {english}".strip()
    regional_message = f"{header} {regional}".strip() if regional else english_message

    if channel == "mobile":
        return {
            "channel": "mobile",
            "title": f"Air Quality Alert - {advisory.get('city', 'Your Area')}",
            "body": english_message,
            "regional_body": regional_message,
            "priority": "high" if risk in {"High", "Critical"} else "normal",
        }
    if channel == "display":
        return {
            "channel": "display",
            "ticker": english_message,
            "regional_ticker": regional_message,
            "icon": "warning" if risk in {"High", "Critical"} else "info",
        }
    if channel == "ivr":
        # IVR reads the regional-language message aloud for wider accessibility.
        return {
            "channel": "ivr",
            "tts_text": regional_message,
            "tts_text_english": english_message,
            "voice_profile": language,
        }

    return {
        "channel": "generic",
        "message": english_message,
    }

