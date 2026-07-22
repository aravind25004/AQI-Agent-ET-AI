import os
from typing import Any, Dict, Optional

import requests


class ExternalDataClient:
    def __init__(self, timeout_seconds: int = 5) -> None:
        self.forecast_api = os.getenv("CPCB_FORECAST_API", "")
        self.vulnerability_api = os.getenv("CITY_VULNERABILITY_API", "")
        self.source_attribution_api = os.getenv("SOURCE_ATTRIBUTION_API", "http://127.0.0.1:5001/predict")
        self.open_meteo_air_api = os.getenv("OPEN_METEO_AIR_API", "https://air-quality-api.open-meteo.com/v1/air-quality")
        self.open_meteo_reverse_geocode_api = os.getenv(
            "OPEN_METEO_REVERSE_GEOCODE_API", "https://geocoding-api.open-meteo.com/v1/reverse"
        )
        self.nominatim_reverse_geocode_api = os.getenv(
            "NOMINATIM_REVERSE_GEOCODE_API", "https://nominatim.openstreetmap.org/reverse"
        )
        self.timeout_seconds = timeout_seconds

    def _coerce_int(self, value: Any) -> Optional[int]:
        if value is None:
            return None
        try:
            return int(round(float(value)))
        except (TypeError, ValueError):
            return None

    def _safe_get_json(self, url: str, params: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        if not url:
            return None
        try:
            response = requests.get(url, params=params, timeout=self.timeout_seconds, verify=False)
            if response.status_code != 200:
                return None
            return response.json()
        except requests.RequestException as exc:
            return None

    @staticmethod
    def _subindex(value: Optional[float], bp: list[tuple[float, float, int, int]]) -> Optional[int]:
        if value is None:
            return None
        for lo, hi, ilo, ihi in bp:
            if lo <= value <= hi:
                if hi == lo:
                    return ihi
                idx = ((ihi - ilo) / (hi - lo)) * (value - lo) + ilo
                return int(round(max(0, min(500, idx))))
        return None

    def _derive_cpcb_like_aqi(
        self,
        pm25: Optional[float],
        pm10: Optional[float],
        no2: Optional[float],
        o3: Optional[float],
        so2: Optional[float],
        co_ug_m3: Optional[float],
    ) -> Optional[int]:
        # CPCB-like breakpoints (approximate) for demo derivation.
        pm25_bp = [(0, 30, 0, 50), (31, 60, 51, 100), (61, 90, 101, 200), (91, 120, 201, 300), (121, 250, 301, 400), (251, 500, 401, 500)]
        pm10_bp = [(0, 50, 0, 50), (51, 100, 51, 100), (101, 250, 101, 200), (251, 350, 201, 300), (351, 430, 301, 400), (431, 600, 401, 500)]
        no2_bp = [(0, 40, 0, 50), (41, 80, 51, 100), (81, 180, 101, 200), (181, 280, 201, 300), (281, 400, 301, 400), (401, 800, 401, 500)]
        o3_bp = [(0, 50, 0, 50), (51, 100, 51, 100), (101, 168, 101, 200), (169, 208, 201, 300), (209, 748, 301, 400), (749, 1000, 401, 500)]
        so2_bp = [(0, 40, 0, 50), (41, 80, 51, 100), (81, 380, 101, 200), (381, 800, 201, 300), (801, 1600, 301, 400), (1601, 2000, 401, 500)]
        co_bp = [(0, 1, 0, 50), (1.1, 2, 51, 100), (2.1, 10, 101, 200), (10.1, 17, 201, 300), (17.1, 34, 301, 400), (34.1, 50, 401, 500)]

        co_mg_m3 = (co_ug_m3 / 1000.0) if co_ug_m3 is not None else None

        subindices = [
            self._subindex(pm25, pm25_bp),
            self._subindex(pm10, pm10_bp),
            self._subindex(no2, no2_bp),
            self._subindex(o3, o3_bp),
            self._subindex(so2, so2_bp),
            self._subindex(co_mg_m3, co_bp),
        ]
        valid = [s for s in subindices if s is not None]
        if not valid:
            return None
        return int(max(valid))

    def get_live_forecast(self, city: str, ward_id: str, hours_ahead: int) -> Optional[int]:
        payload = self._safe_get_json(
            self.forecast_api,
            {"city": city, "ward_id": ward_id, "hours_ahead": hours_ahead},
        )
        if not payload:
            return None

        forecast_aqi = payload.get("forecast_aqi")
        if forecast_aqi is None:
            return None

        try:
            return int(forecast_aqi)
        except (TypeError, ValueError):
            return None

    def get_live_vulnerability(self, city: str, ward_id: str) -> Optional[Dict[str, Any]]:
        payload = self._safe_get_json(self.vulnerability_api, {"city": city, "ward_id": ward_id})
        if not payload:
            return None

        data = payload.get("vulnerability")
        if not isinstance(data, dict):
            return None
        return data

    def get_source_attribution(self, latitude: float, longitude: float) -> Optional[Dict[str, Any]]:
        if not self.source_attribution_api:
            return None
        try:
            response = requests.post(
                self.source_attribution_api,
                json={"latitude": latitude, "longitude": longitude},
                timeout=self.timeout_seconds,
                verify=False,
            )
            if response.status_code != 200:
                return None
            payload = response.json()
            if not isinstance(payload, dict):
                return None
            return {
                "source_contribution": payload.get("source_contribution") or {},
                "recommendations": payload.get("recommendations") or [],
                "features": payload.get("features") or {},
            }
        except requests.RequestException:
            return None

    def get_open_meteo_air_data(self, latitude: float, longitude: float) -> Optional[Dict[str, Any]]:
        payload = self._safe_get_json(
            self.open_meteo_air_api,
            {
                "latitude": latitude,
                "longitude": longitude,
                "hourly": "us_aqi,european_aqi,pm2_5,pm10,nitrogen_dioxide,ozone,sulphur_dioxide,carbon_monoxide",
                "forecast_days": 5,
                "timezone": "auto",
            },
        )
        if not payload:
            return None

        hourly = payload.get("hourly", {})
        times = hourly.get("time", [])
        if not isinstance(times, list):
            return None

        def series_value(key: str, index: int) -> Optional[float]:
            series = hourly.get(key, [])
            if not isinstance(series, list) or not series:
                return None
            if index >= len(series):
                index = len(series) - 1
            if index < 0:
                return None
            try:
                value = series[index]
                if value is None:
                    return None
                return float(value)
            except (TypeError, ValueError):
                return None

        def series_int(key: str, index: int) -> Optional[int]:
            value = series_value(key, index)
            return self._coerce_int(value)

        def derived_aqi_at(index: int) -> Optional[int]:
            return self._derive_cpcb_like_aqi(
                pm25=series_value("pm2_5", index),
                pm10=series_value("pm10", index),
                no2=series_value("nitrogen_dioxide", index),
                o3=series_value("ozone", index),
                so2=series_value("sulphur_dioxide", index),
                co_ug_m3=series_value("carbon_monoxide", index),
            )

        forecast = {
            "0": derived_aqi_at(0),
            "24": derived_aqi_at(24),
            "48": derived_aqi_at(48),
            "72": derived_aqi_at(72),
        }

        official_us_aqi = {
            "0": series_int("us_aqi", 0),
            "24": series_int("us_aqi", 24),
            "48": series_int("us_aqi", 48),
            "72": series_int("us_aqi", 72),
        }
        official_eu_aqi = {
            "0": series_int("european_aqi", 0),
            "24": series_int("european_aqi", 24),
            "48": series_int("european_aqi", 48),
            "72": series_int("european_aqi", 72),
        }

        if all(v is None for v in forecast.values()):
            return None

        pollutants = {
            "pm2_5": self._coerce_int((hourly.get("pm2_5") or [None])[0]),
            "pm10": self._coerce_int((hourly.get("pm10") or [None])[0]),
            "nitrogen_dioxide": self._coerce_int((hourly.get("nitrogen_dioxide") or [None])[0]),
            "ozone": self._coerce_int((hourly.get("ozone") or [None])[0]),
            "sulphur_dioxide": self._coerce_int((hourly.get("sulphur_dioxide") or [None])[0]),
            "carbon_monoxide": self._coerce_int((hourly.get("carbon_monoxide") or [None])[0]),
            "aqi_metric": "India CPCB-like AQI (derived)",
        }

        return {
            "source": "open-meteo",
            "aqi_metric": "India CPCB-like AQI (derived)",
            "as_of": times[0] if times else None,
            "coordinates": {"latitude": latitude, "longitude": longitude},
            "aqi_forecast": forecast,
            "official_indices": {
                "us_aqi": official_us_aqi,
                "european_aqi": official_eu_aqi,
            },
            "pollutants": pollutants,
        }

    def reverse_geocode(self, latitude: float, longitude: float) -> Optional[Dict[str, Any]]:
        payload = self._safe_get_json(
            self.open_meteo_reverse_geocode_api,
            {
                "latitude": latitude,
                "longitude": longitude,
                "language": "en",
                "format": "json",
            },
        )

        if payload:
            results = payload.get("results")
            if isinstance(results, list) and results and isinstance(results[0], dict):
                top = results[0]
                return {
                    "name": top.get("name"),
                    "city": top.get("name"),
                    "state": top.get("admin1"),
                    "country": top.get("country"),
                    "country_code": top.get("country_code"),
                }

        # Fallback for broader global coverage including Indian localities.
        try:
            response = requests.get(
                self.nominatim_reverse_geocode_api,
                params={"lat": latitude, "lon": longitude, "format": "jsonv2"},
                headers={"User-Agent": "citizen-advisory/1.0"},
                verify=False,
                timeout=self.timeout_seconds,
            )
            if response.status_code != 200:
                return None
            fallback = response.json()
        except requests.RequestException:
            return None

        address = fallback.get("address", {}) if isinstance(fallback, dict) else {}
        city = address.get("city") or address.get("town") or address.get("village") or address.get("municipality")
        country_code = address.get("country_code")
        return {
            "name": fallback.get("name") or city,
            "city": city,
            "state": address.get("state"),
            "country": address.get("country"),
            "country_code": country_code.upper() if isinstance(country_code, str) else country_code,
        }

