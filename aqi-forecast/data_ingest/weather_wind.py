from flask import Blueprint, jsonify, render_template
import requests
import pandas as pd
import csv
from tqdm import tqdm
from datetime import datetime, timezone, timedelta
import time

bp = Blueprint('wind_meteo',__name__)
measurements_file = "measurements_wide.csv"
@bp.route("/getWind")
def get_data():
    all_weather = []
    failed = []

    lat_long_df = pd.read_csv(measurements_file)

    # dedupe to one row per station — no point hitting the same lat/lon repeatedly
    unique_coords = lat_long_df[["station_id", "lat", "lon"]].drop_duplicates().reset_index(drop=True)
    total = len(unique_coords)
    print(f"Fetching weather for {total} unique stations", flush=True)

    for idx, row in unique_coords.iterrows():
        station_id = row["station_id"]
        lat, lon = row["lat"], row["lon"]

        print(f"[{idx+1}/{total}] fetching weather for station {station_id} ({lat},{lon})...", flush=True)

        try:
            response = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "hourly": "windspeed_10m,winddirection_10m,temperature_2m,boundary_layer_height,precipitation",
                    "past_days": 35,
                    "forecast_days": 3
                },
                timeout=10
            )
            response.raise_for_status()
            data = response.json()
            hourly = data.get("hourly", {})
            times = hourly.get("time", [])

            for i, t in enumerate(times):
                all_weather.append({
                    "station_id": station_id,
                    "lat": lat,
                    "lon": lon,
                    "timestamp": t,
                    "windspeed": hourly.get("windspeed_10m", [None]*len(times))[i],
                    "winddirection": hourly.get("winddirection_10m", [None]*len(times))[i],
                    "temperature": hourly.get("temperature_2m", [None]*len(times))[i],
                    "boundary_layer_height": hourly.get("boundary_layer_height", [None]*len(times))[i],
                    "precipitation": hourly.get("precipitation", [None]*len(times))[i]
                })

            print(f"  -> got {len(times)} hourly rows", flush=True)

        except Exception as err:
            print(f"  -> error: {err}", flush=True)
            failed.append({"station_id": station_id, "reason": str(err)})

        time.sleep(0.2)

    weather_df = pd.DataFrame(all_weather)
    weather_df.to_csv("weather.csv", index=False)
    print(f"Saved weather.csv with {len(weather_df)} rows", flush=True)

    return jsonify({
        "stations_processed": total,
        "weather_rows_saved": len(weather_df),
        "failed_count": len(failed),
        "failed": failed
    })

# csv_file = "sensors.csv"
# @bp.route("/getfinaldata")
# def get_final_data():
#     ans = []
#     failed = []
#     # print("entry")
#     sensors_df = pd.read_csv(csv_file)
#     total = len(sensors_df)
#     print(f"Total sensors to fetch: {total}", flush=True)
#     for idx, row in sensors_df.iterrows():
#         sensor_id = row["sensor_id"]
#         print(f"[{idx+1}/{total}] fetching sensor {sensor_id}...", flush=True)
#         try:
#             response = requests.get(f"https://api.openaq.org/v3/sensors/{sensor_id}/measurements?datetime_from=2026-06-18&datetime_to=2026-07-18&limit=1000",headers=headers,timeout=10)
#             response.raise_for_status()
#             data = response.json()
#             results = data.get("results", [])

#             if not results:
#                 failed.append({"sensor_id": sensor_id, "reason": "empty"})
#                 continue

#             ans.append({"sensor_id": sensor_id, "results": results})
#             # print(ans[-1])
#         except requests.exceptions.HTTPError as http_err:
#             failed.append({"sensor_id": sensor_id, "reason": f"HTTP error: {http_err}"})
#         except requests.exceptions.Timeout:
#             failed.append({"sensor_id": sensor_id, "reason": "timeout"})
#         except Exception as err:
#             failed.append({"sensor_id": sensor_id, "reason": f"Other error: {err}"})

#         time.sleep(0.3)
#     print(f"Fetch done. {len(ans)} sensors with data, {len(failed)} failed/empty", flush=True)
#     # return jsonify({"results": ans})
#     rows = []
#     for entry in ans:
#         sensor_id = entry["sensor_id"]
#         meta_row = sensors_df[sensors_df["sensor_id"] == sensor_id]
#         if meta_row.empty:
#             continue
#         location_id = meta_row.iloc[0]["location_id"]
#         location_name = meta_row.iloc[0]["location_name"]
#         lat = meta_row.iloc[0]["lat"]
#         lon = meta_row.iloc[0]["lon"]

#         for r in entry["results"]:
#             param = r.get("parameter") or {}
#             period = r.get("period") or {}
#             dt_from = period.get("datetimeFrom") or {}

#             rows.append({
#                 "station_id": location_id,
#                 "station_name": location_name,
#                 "lat": lat,
#                 "lon": lon,
#                 "timestamp": dt_from.get("utc"),
#                 "parameter": param.get("name"),
#                 "units": param.get("units"),
#                 "value": r.get("value")
#             })

#     long_df = pd.DataFrame(rows)
#     print(f"Long format rows: {len(long_df)}", flush=True)

#     if long_df.empty:
#         return jsonify({"error": "No data collected", "failed": failed}), 200

#     long_df.to_csv("measurements_long.csv", index=False)

#     # ---- pivot long -> wide (one row per station+timestamp, pollutants as columns) ----
#     wide_df = long_df.pivot_table(
#         index=["station_id", "station_name", "lat", "lon", "timestamp"],
#         columns="parameter",
#         values="value",
#         aggfunc="first"
#     ).reset_index()

#     for col in ["pm25", "pm10", "no2", "co", "no", "so2", "o3"]:
#         if col not in wide_df.columns:
#             wide_df[col] = None

#     wide_df.to_csv("measurements_wide.csv", index=False)
#     print(f"Saved measurements_wide.csv with {len(wide_df)} rows", flush=True)

#     return jsonify({
#         "sensors_with_data": len(ans),
#         "sensors_failed_or_empty": len(failed),
#         "long_rows": len(long_df),
#         "wide_rows": len(wide_df),
#         "failed": failed
#     })
# # if __name__ == '__main__':
# #     app.run(debug=True)