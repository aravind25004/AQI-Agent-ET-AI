import os
import time
import requests
from geopy.distance import geodesic

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

CACHE_TTL = 300  # 5 minutes
_cache = {}

WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

# NASA FIRMS endpoint using environment variable NASA_FIRMS_API_KEY
API_KEY = os.environ.get("NASA_FIRMS_API_KEY", None)
if not API_KEY:
    raise RuntimeError(
        "NASA_FIRMS_API_KEY environment variable is not set. "
        "Set it in your shell or in a .env file."
    )

FIRMS_URL = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{API_KEY}/MODIS_NRT/world/1"


def _cached(key, loader):
    now = time.time()
    if key in _cache and now - _cache[key]["time"] < CACHE_TTL:
        return _cache[key]["data"]
    data = loader()
    _cache[key] = {"time": now, "data": data}
    return data


def get_weather(lat, lon):
    key = ("weather", round(lat, 2), round(lon, 2))

    def fetch():

        params = {
            "latitude": lat,
            "longitude": lon,
            "current": ",".join([
                "temperature_2m",
                "relative_humidity_2m",
                "wind_speed_10m",
                "wind_direction_10m",
                "rain",
                "surface_pressure"
            ])
        }

        try:
            response = requests.get(
                WEATHER_URL,
                params=params,
                timeout=10
            )

            response.raise_for_status()

            current = response.json()["current"]

            return {
                "temperature": current.get("temperature_2m", 0),
                "humidity": current.get("relative_humidity_2m", 0),
                "wind_speed": current.get("wind_speed_10m", 0),
                "wind_direction": current.get("wind_direction_10m", 0),
                "rainfall": current.get("rain", 0),
                "surface_pressure": current.get("surface_pressure", 0)
            }

        except Exception as e:
            print("Weather API Error:", e)

            return {
                "temperature": 0,
                "humidity": 0,
                "wind_speed": 0,
                "wind_direction": 0,
                "rainfall": 0,
                "surface_pressure": 0
            }

    return _cached(key, fetch)

def get_air_quality(lat, lon):
    key = ("air", round(lat, 2), round(lon, 2))

    def fetch():

        params = {
            "latitude": lat,
            "longitude": lon,
            "current": ",".join([
                "carbon_monoxide",
                "ozone",
                "uv_index"
            ])
        }

        try:

            response = requests.get(
                AIR_URL,
                params=params,
                timeout=10
            )

            response.raise_for_status()

            current = response.json()["current"]

            return {
                "CO_satellite": current.get("carbon_monoxide", 0),
                "O3_satellite": current.get("ozone", 0),
                "Aerosol_Index": current.get("uv_index", 0)
            }

        except Exception as e:

            print("Air Quality API Error:", e)

            return {
                "CO_satellite": 0,
                "O3_satellite": 0,
                "Aerosol_Index": 0
            }

    return _cached(key, fetch)


def get_fire_data(lat, lon):
    key = ("fire", round(lat, 2), round(lon, 2))

    def fetch():
        try:
            rows = requests.get(FIRMS_URL, timeout=30).text.splitlines()[1:]

            fires = []
            for row in rows:
                cols = row.split(",")
                if len(cols) < 3:
                    continue
                flat = float(cols[0])
                flon = float(cols[1])
                fires.append((flat, flon))

            if not fires:
                return {
                    "distance_to_fire": 9999,
                    "fire_count": 0
                }

            distances = [geodesic((lat, lon), f).km for f in fires]

            return {
                "distance_to_fire": round(min(distances), 3),
                "fire_count": sum(d <= 50 for d in distances)
            }

        except Exception:
            return {
                "distance_to_fire": 9999,
                "fire_count": 0
            }

    return _cached(key, fetch)


def get_live_features(lat, lon):
    data = {}
    data.update(get_weather(lat, lon))
    data.update(get_air_quality(lat, lon))
    data.update(get_fire_data(lat, lon))
    return data


# if __name__ == "__main__":
#     lat = 20.00
#     lon = 90.00

#     print(get_live_features(lat, lon))