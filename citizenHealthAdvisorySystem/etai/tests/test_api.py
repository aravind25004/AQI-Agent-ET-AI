import unittest
from unittest.mock import Mock, patch

from app import create_app


class AdvisoryApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app().test_client()

    def test_health_endpoint(self) -> None:
        response = self.app.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "ok")

    def test_dashboard_home_page(self) -> None:
        response = self.app.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Citizen Health Risk Advisory Dashboard", response.get_data(as_text=True))

    @patch("citizen_advisory.connectors.requests.get")
    def test_metro_areas_geojson_endpoint(self, mock_get: Mock) -> None:
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "hourly": {
                "time": [f"2026-07-19T{str(i % 24).zfill(2)}:00" for i in range(80)],
                "pm2_5": [24] * 80,
                "pm10": [46] * 80,
                "nitrogen_dioxide": [15] * 80,
                "ozone": [48] * 80,
                "sulphur_dioxide": [5] * 80,
                "carbon_monoxide": [350] * 80,
            }
        }
        mock_get.return_value = mock_response

        response = self.app.get("/api/v1/metros/areas?hours_ahead=24")
        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["type"], "FeatureCollection")
        self.assertEqual(data["scope"], "india_metros")
        self.assertEqual(len(data["features"]), 10)
        first = data["features"][0]["properties"]
        self.assertIn("aqi", first)
        self.assertEqual(first["aqi_metric"], "India CPCB-like AQI (derived)")

    @patch("app.generate_bilingual_recommendation")
    @patch("citizen_advisory.connectors.requests.get")
    def test_location_advisory_endpoint_with_reverse_geocode(self, mock_get: Mock, mock_gemini: Mock) -> None:
        mock_gemini.return_value = {
            "english": "Limit outdoor exertion during afternoon peak.",
            "local_language": "ಮಧ್ಯಾಹ್ನ ಉಚ್ಚ ಮಟ್ಟದಲ್ಲಿ ಹೊರಗಿನ ಶ್ರಮವನ್ನು ಕಡಿಮೆ ಮಾಡಿ.",
            "language_code": "kn",
            "model": "gemini-flash-latest",
        }

        def fake_get(url: str, params=None, timeout=5, verify=True, headers=None):
            response = Mock()
            response.status_code = 200
            if "geocoding-api.open-meteo.com" in url:
                response.json.return_value = {
                    "results": [
                        {
                            "name": "Bengaluru",
                            "admin1": "Karnataka",
                            "country": "India",
                            "country_code": "IN",
                        }
                    ]
                }
            else:
                response.json.return_value = {
                    "hourly": {
                        "time": [f"2026-07-19T{str(i % 24).zfill(2)}:00" for i in range(80)],
                        "pm2_5": [22] * 80,
                        "pm10": [44] * 80,
                        "nitrogen_dioxide": [12] * 80,
                        "ozone": [41] * 80,
                        "sulphur_dioxide": [5] * 80,
                        "carbon_monoxide": [360] * 80,
                    }
                }
            return response

        mock_get.side_effect = fake_get

        payload = {
            "latitude": 12.9716,
            "longitude": 77.5946,
            "hours_ahead": 24,
            "profile": {"age": 35, "occupation": "driver", "has_respiratory_issue": False},
        }
        response = self.app.post("/api/v1/location/advisory", json=payload)

        self.assertEqual(response.status_code, 200)
        data = response.get_json()
        self.assertEqual(data["city"], "Bengaluru")
        self.assertEqual(data["state"], "Karnataka")
        self.assertEqual(data["aqi_metric"], "India CPCB-like AQI (derived)")
        self.assertIn("official_aqi", data)
        self.assertIn("us_category", data["official_aqi"])
        self.assertIn("source_attribution", data)
        self.assertIn("recommendations", data)
        self.assertIn("at_risk_group_impact", data)
        self.assertEqual(data["data_source"], "open-meteo+parquet+gemini")

    def test_location_advisory_bad_horizon(self) -> None:
        payload = {"latitude": 12.97, "longitude": 77.59, "hours_ahead": 12}
        response = self.app.post("/api/v1/location/advisory", json=payload)
        self.assertEqual(response.status_code, 400)

    def test_channel_message_and_dispatch_queue(self) -> None:
        advisory_payload = {
            "city": "Bengaluru",
            "forecast_aqi": 76,
            "risk": {"risk_level": "Elevated"},
            "language": "kn",
            "recommendations": {
                "english": "Avoid heavy outdoor activity.",
                "regional": "ಹೊರಗಿನ ಗಟ್ಟಿಯಾದ ಚಟುವಟಿಕೆಗಳನ್ನು ತಪ್ಪಿಸಿ.",
            },
        }

        format_response = self.app.post(
            "/api/v1/channel-message",
            json={"channel": "ivr", "advisory": advisory_payload},
        )
        self.assertEqual(format_response.status_code, 200)
        formatted = format_response.get_json()["formatted"]
        self.assertEqual(formatted["channel"], "ivr")
        self.assertIn("tts_text", formatted)
        self.assertIn("ಹೊರಗಿನ", formatted["tts_text"])
        self.assertEqual(formatted["voice_profile"], "kn")

        dispatch_response = self.app.post("/api/v1/dispatch", json={"message": formatted})
        self.assertEqual(dispatch_response.status_code, 201)

        queue_response = self.app.get("/api/v1/dispatch/queue")
        self.assertEqual(queue_response.status_code, 200)
        self.assertGreaterEqual(queue_response.get_json()["count"], 1)


if __name__ == "__main__":
    unittest.main()

