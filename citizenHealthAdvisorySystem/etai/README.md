# Citizen Health Risk Advisory System (Flask Prototype)

This is a working prototype for your hackathon module: a click-driven citizen advisory dashboard that combines Open-Meteo AQI, parquet vulnerability context, and Gemini bilingual recommendations.

## What this prototype includes

- India CPCB-like AQI derivation from Open-Meteo pollutant forecasts (0/24/48/72 hour horizons)
- Vulnerability-aware risk scoring (hospitals, schools, elderly share, outdoor workers, respiratory burden)
- Personalized advisory generation for:
  - General public
  - Outdoor workers
  - Elderly people
  - People with respiratory conditions
- Multilingual responses:
  - English (`en`)
  - Kannada (`kn`)
  - Tamil (`ta`)
- Flask REST APIs for mobile app, public display, or IVR integration
- Fancy web dashboard (`/`) with 10 metro AQI squares and click-to-select flow
- Channel message formatter and dispatch queue simulation for SMS/display/IVR pushes
- Real-world AQI integration using Open-Meteo (no API key required)
- Consolidated parquet context integration (schools, hospitals, population, roads, fire proximity, pollutants)
- Gemini bilingual recommendations (English + state language)
- Operational intervention hints attached to each advisory for city teams

## Project structure

- `app.py` - Flask API app
- `templates/dashboard.html` - Browser dashboard with Leaflet map
- `citizen_advisory/risk_engine.py` - Risk classification and scoring logic
- `citizen_advisory/advisory_engine.py` - Language and persona-specific advisories
- `citizen_advisory/channel_formatter.py` - Channel-specific message payload generator
- `citizen_advisory/dispatch_queue.py` - In-memory dispatch queue
- `citizen_advisory/connectors.py` - Optional external live-data connectors
- `data/model_dataset.parquet` - consolidated spatial-temporal vulnerability and pollutant context
- `demo_runner.py` - Tiny local demo harness
- `tests/test_api.py` - API tests

## API endpoints

- `GET /`
- `GET /health`
- `GET /api/v1/metros/areas?hours_ahead=24`
- `POST /api/v1/location/advisory`
- `POST /api/v1/channel-message`
- `POST /api/v1/dispatch`
- `GET /api/v1/dispatch/queue`

### Sample click-location advisory request

```json
{
  "latitude": 12.9716,
  "longitude": 77.5946,
  "language": "en",
  "hours_ahead": 24,
  "profile": {
    "age": 45,
    "occupation": "delivery",
    "has_respiratory_issue": false
  }
}
```

### Sample channel formatting request

```json
{
  "channel": "ivr",
  "advisory": {
    "city": "Bengaluru",
    "ward_name": "Mahadevapura",
    "forecast_aqi": 176,
    "risk": {"risk_level": "High"},
    "language": "kn",
    "advisory": {
      "general": "ಹೊರಾಂಗಣ ಶ್ರಮ ಕಡಿಮೆ ಮಾಡಿ ಮತ್ತು ಪ್ರಯಾಣದ ವೇಳೆ ಮಾಸ್ಕ್ ಧರಿಸಿ.",
      "personalized": "ಸಾಧ್ಯವಾದರೆ ಏರ್ ಪ್ಯೂರಿಫೈಯರ್ ಬಳಸಿ ಮತ್ತು ಕಠಿಣ ಹೊರಾಂಗಣ ಚಟುವಟಿಕೆ ತಪ್ಪಿಸಿ."
    }
  }
}
```

## Data integrations

For real-world AQI forecasts and reverse geocoding:

- `OPEN_METEO_AIR_API` (optional override)
- `OPEN_METEO_REVERSE_GEOCODE_API` (optional override)
- `NOMINATIM_REVERSE_GEOCODE_API` (optional fallback override)

For map-click flow, `/api/v1/location/advisory` resolves city/state from latitude-longitude,
fetches AQI forecast from Open-Meteo for that exact point, enriches with nearest parquet
record, and calls Gemini for English + regional-language recommendations.

This endpoint now also enriches each click with nearest-record context from
`data/model_dataset.parquet`, derives vulnerability indicators, and sends consolidated
AQI + vulnerability + geospatial context to Gemini for bilingual recommendations.

The dashboard now loads 10 metro area overlays (Delhi, Mumbai, Bengaluru, Chennai,
Kolkata, Hyderabad, Pune, Ahmedabad, Jaipur, Lucknow) with AQI risk coloring, while
still allowing click-anywhere-in-India advisories for non-metro locations.
Metro AQI labels are shown directly on the map.

The location advisory response returns:

- forecast-based AQI (`0/24/48/72`) without hardcoded city AQI values
- pollutant context (`pm2_5`, `pm10`, `NO2`, `O3`, `SO2`, `CO`)
- at-risk impact mini-metrics (elderly / outdoor workers / respiratory)
- bilingual recommendation payload (`english`, `regional`)
- intervention hint based on risk severity

### Practical deployment notes

1. Keep `/api/v1/location/advisory` as citizen-facing API for day-to-day operations.
2. Trigger `/api/v1/channel-message` + `/api/v1/dispatch` via scheduler every 1-3 hours.
3. Store dispatched alerts in a DB and track acknowledgement for ward-level response audits.
4. Add a worker queue (Celery/RQ) for resilient high-volume notifications.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python app.py
```

The server starts at `http://127.0.0.1:5000`.

## Run tests

```powershell
python -m unittest discover -s tests -p "test_*.py"
```

## Run demo harness

```powershell
python demo_runner.py
```

## Architecture diagram

```mermaid
flowchart LR
    A[CAAQMS + AQI Forecast Feed] --> J[Live Connector Layer]
    B[Vulnerability Layers: schools hospitals elderly outdoor workers] --> J
    C[Citizen Profile + Language Preference] --> D[Flask API]
    J --> D
    D --> E[Risk Engine]
    E --> F[Advisory Engine]
    F --> K[Channel Formatter]
    K --> G[Mobile App]
    K --> H[Public Display]
    K --> I[IVR/TTS Service]
    K --> L[Dispatch Queue]
```

## Next extensions for your final round

1. Replace static ward coordinates with true ward polygons (GeoJSON) and heatmaps.
2. Add role-based dashboards for municipal health officials and ward officers.
3. Plug in real notification providers (FCM/SMS/WhatsApp/IVR calls).
4. Add model monitoring and citizen feedback scoring for advisory quality.
