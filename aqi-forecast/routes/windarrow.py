
from flask import Blueprint, jsonify
import pandas as pd
bp = Blueprint('windarrow', __name__)

@bp.route("/api/wind_grid")
def wind_grid():
    weather_df = pd.read_csv("weather.csv")
    weather_df["timestamp"] = pd.to_datetime(weather_df["timestamp"]).dt.tz_localize(None)

    # get the latest available wind reading per station
    latest_wind = weather_df.sort_values("timestamp").groupby(["lat", "lon"]).tail(1)

    result = latest_wind[["lat", "lon", "windspeed", "winddirection"]].dropna()

    return jsonify(result.to_dict(orient="records"))