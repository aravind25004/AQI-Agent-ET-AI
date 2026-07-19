
from flask import Blueprint, jsonify, render_template
import requests
import pandas as pd
import csv
from tqdm import tqdm
import os
from dotenv import load_dotenv
load_dotenv()
api_key = os.environ.get("CPCB_KEY")
headers = {
    "X-API-Key":api_key
}
bp = Blueprint('cpcb_openaq',__name__)

from datetime import datetime, timezone, timedelta
import time
@bp.route("/getdata")
def get_data():
    sensors = []
    stale_locations = []  # track skipped ones for debugging

    # only keep locations that reported within the last 60 days
    cutoff = datetime.now(timezone.utc) - timedelta(days=60)

    try:
        response = requests.get(
            'https://api.openaq.org/v3/locations?bbox=76.8,28.2,77.6,28.9&limit=1000',
            headers=headers
        )
        print(response.status_code, response.text[:300])
        response.raise_for_status()
        data = response.json()
        results = data["results"]

        for result in tqdm(results):
            last_field = result.get("datetimeLast")
            last_str = last_field.get("utc") if last_field else None

            if not last_str:
                stale_locations.append({"id": result["id"], "reason": "no datetimeLast"})
                continue

            last_dt = datetime.fromisoformat(last_str.replace("Z", "+00:00"))

            if last_dt < cutoff:
                stale_locations.append({
                    "id": result["id"],
                    "name": result.get("name"),
                    "datetimeLast": last_str
                })
                continue

            for sensor in result["sensors"]:
                sensors.append({
                    "sensor_id": sensor["id"],
                    "sensor_name": sensor["name"],
                    "location_id": result["id"],
                    "location_name": result.get("name"),
                    "lat": result["coordinates"]["latitude"],
                    "lon": result["coordinates"]["longitude"],
                    "datetimeLast": last_str
                })

    except requests.exceptions.HTTPError as http_err:
        return jsonify({'error': f'HTTP error occurred: {http_err}'}), 500
    except Exception as err:
        return jsonify({'error': f'Other error occurred: {err}'}), 500

    df = pd.DataFrame(sensors)
    df.to_csv("sensors.csv", index=False)

    print(f"Done! {len(sensors)} live sensors kept, {len(stale_locations)} stale locations skipped")

    return jsonify({
        "live_sensors": sensors,
        "stale_locations_skipped": stale_locations
    })

csv_file = "sensors.csv"
# @bp.route("/getfinaldata")
# def get_final_data():
#     ans = []
#     try:   
#         # sensors_id = 392
#         sensor_data_reader = csv.reader(csv_file)
#         for column in sensor_data_reader:
#             sensor_id = column[0]
#             response = requests.get(f"https://api.openaq.org/v3/sensors/{sensor_id}/measurements?datetime_from=2026-06-18&datetime_to=2026-07-18&limit=1000",headers=headers)
#             data = response.json()
#             results = data["results"]
#             if not results:
#                 continue 
#             ans.append(results)
#         # data = response.json()
#     except requests.exceptions.HTTPError as http_err:
#         return jsonify({'error': f'HTTP error occurred: {http_err}'}), 500
#     except Exception as err:
#         return jsonify({'error': f'Other error occurred: {err}'}), 500
#     return jsonify(ans)

@bp.route("/getfinaldata")
def get_final_data():
    ans = []
    failed = []
    # print("entry")
    sensors_df = pd.read_csv(csv_file)
    total = len(sensors_df)
    print(f"Total sensors to fetch: {total}", flush=True)
    for idx, row in sensors_df.iterrows():
        sensor_id = row["sensor_id"]
        print(f"[{idx+1}/{total}] fetching sensor {sensor_id}...", flush=True)
        try:
            response = requests.get(f"https://api.openaq.org/v3/sensors/{sensor_id}/measurements?datetime_from=2026-06-18&datetime_to=2026-07-18&limit=1000",headers=headers,timeout=10)
            response.raise_for_status()
            data = response.json()
            results = data.get("results", [])

            if not results:
                failed.append({"sensor_id": sensor_id, "reason": "empty"})
                continue

            ans.append({"sensor_id": sensor_id, "results": results})
            # print(ans[-1])
        except requests.exceptions.HTTPError as http_err:
            failed.append({"sensor_id": sensor_id, "reason": f"HTTP error: {http_err}"})
        except requests.exceptions.Timeout:
            failed.append({"sensor_id": sensor_id, "reason": "timeout"})
        except Exception as err:
            failed.append({"sensor_id": sensor_id, "reason": f"Other error: {err}"})

        time.sleep(0.3)
    print(f"Fetch done. {len(ans)} sensors with data, {len(failed)} failed/empty", flush=True)
    # return jsonify({"results": ans})
    rows = []
    for entry in ans:
        sensor_id = entry["sensor_id"]
        meta_row = sensors_df[sensors_df["sensor_id"] == sensor_id]
        if meta_row.empty:
            continue
        location_id = meta_row.iloc[0]["location_id"]
        location_name = meta_row.iloc[0]["location_name"]
        lat = meta_row.iloc[0]["lat"]
        lon = meta_row.iloc[0]["lon"]

        for r in entry["results"]:
            param = r.get("parameter") or {}
            period = r.get("period") or {}
            dt_from = period.get("datetimeFrom") or {}

            rows.append({
                "station_id": location_id,
                "station_name": location_name,
                "lat": lat,
                "lon": lon,
                "timestamp": dt_from.get("utc"),
                "parameter": param.get("name"),
                "units": param.get("units"),
                "value": r.get("value")
            })

    long_df = pd.DataFrame(rows)
    print(f"Long format rows: {len(long_df)}", flush=True)

    if long_df.empty:
        return jsonify({"error": "No data collected", "failed": failed}), 200

    long_df.to_csv("measurements_long.csv", index=False)

    # ---- pivot long -> wide (one row per station+timestamp, pollutants as columns) ----
    wide_df = long_df.pivot_table(
        index=["station_id", "station_name", "lat", "lon", "timestamp"],
        columns="parameter",
        values="value",
        aggfunc="first"
    ).reset_index()

    for col in ["pm25", "pm10", "no2", "co", "no", "so2", "o3"]:
        if col not in wide_df.columns:
            wide_df[col] = None

    wide_df.to_csv("measurements_wide.csv", index=False)
    print(f"Saved measurements_wide.csv with {len(wide_df)} rows", flush=True)

    return jsonify({
        "sensors_with_data": len(ans),
        "sensors_failed_or_empty": len(failed),
        "long_rows": len(long_df),
        "wide_rows": len(wide_df),
        "failed": failed
    })
# if __name__ == '__main__':
#     app.run(debug=True)