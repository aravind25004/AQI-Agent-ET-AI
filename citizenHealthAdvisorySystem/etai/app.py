from pathlib import Path
from typing import Any, Dict, Optional

from flask import Flask, jsonify, render_template, request

from citizen_advisory.channel_formatter import format_for_channel
from citizen_advisory.connectors import ExternalDataClient
from citizen_advisory.dispatch_queue import DispatchQueue
from citizen_advisory.gemini_client import generate_bilingual_recommendation
from citizen_advisory.parquet_insights import ParquetInsightsEngine
from citizen_advisory.risk_engine import compute_risk


METRO_CITY_AREAS = [
    {
        "city": "Delhi",
        "area": "Connaught Place",
        "center": [28.6315, 77.2167],
        "polygon": [[28.6515, 77.1917], [28.6515, 77.2417], [28.6115, 77.2417], [28.6115, 77.1917], [28.6515, 77.1917]],
    },
    {
        "city": "Mumbai",
        "area": "Bandra",
        "center": [19.0596, 72.8295],
        "polygon": [[19.0796, 72.8045], [19.0796, 72.8545], [19.0396, 72.8545], [19.0396, 72.8045], [19.0796, 72.8045]],
    },
    {
        "city": "Bengaluru",
        "area": "MG Road",
        "center": [12.9758, 77.6055],
        "polygon": [[12.9958, 77.5805], [12.9958, 77.6305], [12.9558, 77.6305], [12.9558, 77.5805], [12.9958, 77.5805]],
    },
    {
        "city": "Chennai",
        "area": "T Nagar",
        "center": [13.0418, 80.2337],
        "polygon": [[13.0618, 80.2087], [13.0618, 80.2587], [13.0218, 80.2587], [13.0218, 80.2087], [13.0618, 80.2087]],
    },
    {
        "city": "Kolkata",
        "area": "Salt Lake",
        "center": [22.5867, 88.4170],
        "polygon": [[22.6067, 88.3920], [22.6067, 88.4420], [22.5667, 88.4420], [22.5667, 88.3920], [22.6067, 88.3920]],
    },
    {
        "city": "Hyderabad",
        "area": "HITEC City",
        "center": [17.4435, 78.3772],
        "polygon": [[17.4635, 78.3522], [17.4635, 78.4022], [17.4235, 78.4022], [17.4235, 78.3522], [17.4635, 78.3522]],
    },
    {
        "city": "Pune",
        "area": "Shivaji Nagar",
        "center": [18.5308, 73.8470],
        "polygon": [[18.5508, 73.8220], [18.5508, 73.8720], [18.5108, 73.8720], [18.5108, 73.8220], [18.5508, 73.8220]],
    },
    {
        "city": "Ahmedabad",
        "area": "Navrangpura",
        "center": [23.0360, 72.5610],
        "polygon": [[23.0560, 72.5360], [23.0560, 72.5860], [23.0160, 72.5860], [23.0160, 72.5360], [23.0560, 72.5360]],
    },
    {
        "city": "Jaipur",
        "area": "Malviya Nagar",
        "center": [26.8514, 75.8180],
        "polygon": [[26.8714, 75.7930], [26.8714, 75.8430], [26.8314, 75.8430], [26.8314, 75.7930], [26.8714, 75.7930]],
    },
    {
        "city": "Lucknow",
        "area": "Gomti Nagar",
        "center": [26.8565, 81.0086],
        "polygon": [[26.8765, 80.9836], [26.8765, 81.0336], [26.8365, 81.0336], [26.8365, 80.9836], [26.8765, 80.9836]],
    },
]


def _extract_payload() -> Dict[str, Any]:
    return request.get_json(silent=True) or {}


def _aqi_color(aqi: Optional[float]) -> str:
    if aqi is None:
        return "#6c757d"
    if aqi <= 50:
        return "#2a9d8f"
    if aqi <= 100:
        return "#90be6d"
    if aqi <= 200:
        return "#ffb703"
    if aqi <= 300:
        return "#f8961e"
    if aqi <= 400:
        return "#ef476f"
    return "#c1121f"


def _aqi_band_label(aqi: Optional[float]) -> str:
    if aqi is None:
        return "Unavailable"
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


def _us_aqi_category(aqi: Optional[int]) -> str:
    if aqi is None:
        return "Unavailable"
    if aqi <= 50:
        return "Good"
    if aqi <= 100:
        return "Moderate"
    if aqi <= 150:
        return "Unhealthy for Sensitive Groups"
    if aqi <= 200:
        return "Unhealthy"
    if aqi <= 300:
        return "Very Unhealthy"
    return "Hazardous"


def _app_risk_from_us_aqi(aqi: Optional[int]) -> str:
    if aqi is None:
        return "Moderate"
    if aqi <= 50:
        return "Low"
    if aqi <= 100:
        return "Moderate"
    if aqi <= 150:
        return "Elevated"
    if aqi <= 200:
        return "High"
    return "Critical"


def _intervention_hint(risk_level: str) -> str:
    if risk_level == "Critical":
        return "Activate emergency messaging and restrict high-exposure outdoor activity immediately."
    if risk_level == "High":
        return "Issue health advisories and prioritize field action near schools and dense corridors."
    if risk_level == "Elevated":
        return "Warn sensitive groups and increase preventive monitoring in vulnerable clusters."
    return "Continue routine monitoring and daily citizen updates."


def _state_language_code(state: Optional[str]) -> str:
    mapping = {
        "karnataka": "kn",
        "tamil nadu": "ta",
        "telangana": "te",
        "andhra pradesh": "te",
        "kerala": "ml",
        "maharashtra": "mr",
        "west bengal": "bn",
        "gujarat": "gu",
        "punjab": "pa",
    }
    if not state:
        return "hi"
    return mapping.get(state.strip().lower(), "hi")


def _is_within_india_bounds(latitude: float, longitude: float) -> bool:
    return 6.0 <= latitude <= 38.5 and 68.0 <= longitude <= 98.0


def _at_risk_group_impact(vulnerability: Dict[str, float], forecast_aqi: int) -> Dict[str, Any]:
    elderly_pct = float(vulnerability.get("elderly_percent", 0) or 0)
    outdoor_workers = float(vulnerability.get("outdoor_workers_estimate", 0) or 0)
    respiratory_cases = float(vulnerability.get("respiratory_cases_per_10k", 0) or 0)
    schools = float(vulnerability.get("schools", 0) or 0)

    def level(score: float) -> str:
        if score >= 75:
            return "Critical"
        if score >= 60:
            return "High"
        if score >= 40:
            return "Elevated"
        return "Moderate"

    elderly_score = min(100.0, round((elderly_pct / 15.0) * 40 + (forecast_aqi / 500.0) * 60, 2))
    outdoor_score = min(100.0, round((outdoor_workers / 3000.0) * 45 + (forecast_aqi / 500.0) * 55, 2))
    respiratory_score = min(100.0, round((respiratory_cases / 420.0) * 50 + (forecast_aqi / 500.0) * 50, 2))
    # Children exposure is driven by nearby school density and forecast AQI.
    children_score = min(100.0, round((schools / 50.0) * 45 + (forecast_aqi / 500.0) * 55, 2))

    return {
        "elderly": {"score": elderly_score, "level": level(elderly_score)},
        "outdoor_workers": {"score": outdoor_score, "level": level(outdoor_score)},
        "respiratory": {"score": respiratory_score, "level": level(respiratory_score)},
        "children_schools": {"score": children_score, "level": level(children_score), "schools_nearby": int(schools)},
    }


def create_app() -> Flask:
    app = Flask(__name__)
    connector = ExternalDataClient()
    dispatch_queue = DispatchQueue()

    parquet_path = Path(__file__).parent / "data" / "model_dataset.parquet"
    parquet_engine: Optional[ParquetInsightsEngine] = None
    if parquet_path.exists():
        try:
            parquet_engine = ParquetInsightsEngine(parquet_path=parquet_path)
        except Exception:
            parquet_engine = None

    @app.get("/")
    def home() -> Any:
        return render_template("dashboard.html")

    @app.get("/health")
    def health() -> Any:
        return jsonify({"status": "ok", "service": "citizen-health-risk-advisory"})

    @app.get("/api/v1/metros/areas")
    def metro_areas_geojson() -> Any:
        hours_ahead = int(request.args.get("hours_ahead", "24"))
        if hours_ahead not in {0, 24, 48, 72}:
            return jsonify({"error": "hours_ahead must be one of 0, 24, 48, 72"}), 400

        features = []
        for area in METRO_CITY_AREAS:
            lat, lon = area["center"]
            real_data = connector.get_open_meteo_air_data(latitude=lat, longitude=lon)
            forecast_map = (real_data or {}).get("aqi_forecast", {})
            aqi_value = forecast_map.get(str(hours_ahead), forecast_map.get("24"))
            us_aqi_map = ((real_data or {}).get("official_indices", {}) or {}).get("us_aqi", {})
            us_aqi_value = us_aqi_map.get(str(hours_ahead), us_aqi_map.get("24"))

            features.append(
                {
                    "type": "Feature",
                    "geometry": {"type": "Polygon", "coordinates": [[coord[::-1] for coord in area["polygon"]]]},
                    "properties": {
                        "city": area["city"],
                        "area": area["area"],
                        "center": area["center"],
                        "aqi": aqi_value,
                        "aqi_label": f"AQI {aqi_value}" if aqi_value is not None else "AQI N/A",
                        "aqi_band": _aqi_band_label(aqi_value),
                        "aqi_metric": "India CPCB-like AQI (derived)",
                        "official_us_aqi": us_aqi_value,
                        "official_us_category": _us_aqi_category(us_aqi_value),
                        "app_risk_level_from_us_aqi": _app_risk_from_us_aqi(us_aqi_value),
                        "color": _aqi_color(aqi_value),
                        "data_source": "open-meteo" if real_data else "unavailable",
                    },
                }
            )

        return jsonify({"type": "FeatureCollection", "scope": "india_metros", "hours_ahead": hours_ahead, "features": features})

    @app.post("/api/v1/location/advisory")
    def advisory_for_location() -> Any:
        payload = _extract_payload()

        latitude = payload.get("latitude")
        longitude = payload.get("longitude")
        hours_ahead = int(payload.get("hours_ahead", 24))
        profile = payload.get("profile", {})

        if latitude is None or longitude is None:
            return jsonify({"error": "latitude and longitude are required"}), 400

        try:
            latitude = float(latitude)
            longitude = float(longitude)
        except (TypeError, ValueError):
            return jsonify({"error": "latitude and longitude must be numeric"}), 400

        if hours_ahead not in {0, 24, 48, 72}:
            return jsonify({"error": "hours_ahead must be one of 0, 24, 48, 72"}), 400

        if not _is_within_india_bounds(latitude, longitude):
            return jsonify({"error": "Please click within India for this advisory flow."}), 400

        location = connector.reverse_geocode(latitude=latitude, longitude=longitude) or {}
        if location.get("country_code") and str(location.get("country_code")).upper() != "IN":
            return jsonify({"error": "Selected coordinates are outside India."}), 400

        real_data = connector.get_open_meteo_air_data(latitude=latitude, longitude=longitude)
        if not real_data:
            return jsonify({"error": "Unable to fetch AQI forecast for selected location."}), 502

        city_name = location.get("city") or "Selected Location"
        state_name = location.get("state")
        # Default regional language is derived from the state (e.g., Karnataka -> Kannada),
        # but a citizen can explicitly override it for accessibility.
        requested_language = str(payload.get("language") or "").strip().lower()
        supported_languages = {"kn", "ta", "te", "ml", "mr", "bn", "gu", "pa", "hi", "en"}
        if requested_language in supported_languages and requested_language != "en":
            local_language_code = requested_language
        else:
            local_language_code = _state_language_code(state_name)

        parquet_context = parquet_engine.get_location_context(latitude=latitude, longitude=longitude) if parquet_engine else {}
        vulnerability = parquet_context.get("vulnerability", {}) if isinstance(parquet_context, dict) else {}

        forecast_map = real_data.get("aqi_forecast", {})
        forecast_aqi = int(forecast_map.get(str(hours_ahead), forecast_map.get("24", 120)))
        risk = compute_risk(forecast_aqi, vulnerability)
        source_attribution = connector.get_source_attribution(latitude=latitude, longitude=longitude)
        us_map = ((real_data.get("official_indices", {}) or {}).get("us_aqi", {}) or {})
        eu_map = ((real_data.get("official_indices", {}) or {}).get("european_aqi", {}) or {})
        official_us_aqi = us_map.get(str(hours_ahead), us_map.get("24"))
        official_eu_aqi = eu_map.get(str(hours_ahead), eu_map.get("24"))

        bilingual = generate_bilingual_recommendation(
            city=city_name,
            state=state_name or "",
            latitude=latitude,
            longitude=longitude,
            aqi_forecast=forecast_map,
            pollutants=real_data.get("pollutants", {}),
            risk=risk,
            vulnerability=vulnerability,
            parquet_features=(parquet_context.get("raw_features") if parquet_context else {}),
            source_attribution=source_attribution,
            local_language_code=local_language_code,
            profile=profile,
        )

        response = {
            "city": city_name,
            "state": state_name,
            "country": location.get("country") or "India",
            "coordinates": {"latitude": latitude, "longitude": longitude},
            "forecast_horizon_hours": hours_ahead,
            "aqi_metric": "India CPCB-like AQI (derived)",
            "aqi_forecast": forecast_map,
            "forecast_aqi": forecast_aqi,
            "aqi_band": _aqi_band_label(forecast_aqi),
            "official_aqi": {
                "us_aqi": official_us_aqi,
                "us_category": _us_aqi_category(official_us_aqi),
                "european_aqi": official_eu_aqi,
                "app_risk_level_from_us_aqi": _app_risk_from_us_aqi(official_us_aqi),
            },
            "risk": risk,
            "intervention_hint": _intervention_hint(risk["risk_level"]),
            "vulnerability_context": vulnerability,
            "at_risk_group_impact": _at_risk_group_impact(vulnerability=vulnerability, forecast_aqi=forecast_aqi),
            "source_attribution": source_attribution,
            "recommendations": {
                "english": bilingual.get("english", ""),
                "regional": bilingual.get("local_language", ""),
                "regional_language_code": bilingual.get("language_code", local_language_code),
                "action_items": bilingual.get("action_items", []),
                "model": bilingual.get("model"),
            },
            "parquet_context": {
                "nearest_location_name": parquet_context.get("nearest_location_name") if parquet_context else None,
                "record_datetime": parquet_context.get("record_datetime") if parquet_context else None,
                "raw_features": parquet_context.get("raw_features") if parquet_context else None,
            },
            "exposure_context": {
                **real_data,
                "location": location,
            },
            "data_source": "open-meteo+parquet+gemini",
        }
        return jsonify(response)

    @app.post("/api/v1/channel-message")
    def channel_message() -> Any:
        payload = _extract_payload()
        advisory_payload = payload.get("advisory")
        channel = payload.get("channel", "mobile")

        if not isinstance(advisory_payload, dict):
            return jsonify({"error": "advisory object is required"}), 400

        formatted = format_for_channel(advisory=advisory_payload, channel=channel)
        return jsonify({"formatted": formatted})

    @app.post("/api/v1/dispatch")
    def dispatch() -> Any:
        payload = _extract_payload()
        message = payload.get("message")

        if not isinstance(message, dict):
            return jsonify({"error": "message object is required"}), 400

        entry = dispatch_queue.push(item=message)
        return jsonify({"queued": entry}), 201

    @app.get("/api/v1/dispatch/queue")
    def queue_items() -> Any:
        items = dispatch_queue.list()
        return jsonify({"count": len(items), "items": items})

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True, port=5000)

