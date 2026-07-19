from flask import Blueprint, jsonify, render_template
import requests
import pandas as pd
import csv
import io
import time
from datetime import date, timedelta
import os
from dotenv import load_dotenv
load_dotenv()
map_key = os.environ.get("MAP_KEY")
print(map_key)
bp = Blueprint('fire_nasa',__name__)
bbox = "76.8,28.2,77.6,28.9"
start_date = date(2026, 1, 1)
end_date = date(2026, 7, 19)

@bp.route("/getfire")
def getFireData():
    all_fires = []
    failed_chunks = []

    start_date = date(2026, 1, 1)
    end_date = date(2026, 7, 19)
    chunk_days = 5  # matches your existing day_range of 5

    current = start_date

    while current <= end_date:
        url = f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{map_key}/VIIRS_SNPP_SP/{bbox}/{chunk_days}/{current.isoformat()}"
        print(f"Fetching from {current}...", flush=True)

        try:
            response = requests.get(url, timeout=15)
            response.raise_for_status()
            chunk_df = pd.read_csv(io.StringIO(response.text))

            if not chunk_df.empty:
                all_fires.append(chunk_df)
                print(f"  -> {len(chunk_df)} rows", flush=True)
            else:
                print(f"  -> empty", flush=True)

        except requests.exceptions.HTTPError as http_err:
            print(f"  -> HTTP error: {http_err}", flush=True)
            failed_chunks.append({"date": current.isoformat(), "reason": f"HTTP error: {http_err}"})
        except Exception as err:
            print(f"  -> other error: {err}", flush=True)
            failed_chunks.append({"date": current.isoformat(), "reason": str(err)})

        current += timedelta(days=chunk_days)
        time.sleep(1)  # pace requests, respect rate limit

    if not all_fires:
        return jsonify({
            "rows": 0,
            "message": "No fire data returned for entire range",
            "failed_chunks": failed_chunks
        }), 200

    fires_df = pd.concat(all_fires, ignore_index=True).drop_duplicates()
    fires_df.to_csv("fire_hotspots.csv", index=False)

    print(f"Done! {len(fires_df)} total rows saved, {len(failed_chunks)} chunks failed", flush=True)

    return jsonify({
        "rows": len(fires_df),
        "failed_chunks_count": len(failed_chunks),
        "failed_chunks": failed_chunks,
        "data": fires_df.to_dict(orient="records")
    })

# @bp.route("/getfire")
# def getFireData():
#     try:
#         response = requests.get(f"https://firms.modaps.eosdis.nasa.gov/api/area/csv/{map_key}/VIIRS_SNPP_SP/{bbox}/5/2025-11-05",timeout=15)
#         response.raise_for_status()
#         fires_df = pd.read_csv(io.StringIO(response.text))
#         fires_df.to_csv("fire_hotspots.csv", index=False)
#     except requests.exceptions.HTTPError as http_err:
#         return jsonify({'error': f'HTTP error occurred: {http_err}'}), 500
#     except Exception as err:
#         return jsonify({'error': f'Other error occurred: {err}'}), 500
#     return jsonify({
#             "rows": len(fires_df),
#             "data": fires_df.to_dict(orient="records")
#             })
