from flask import Blueprint, jsonify
import pandas as pd
import joblib
import numpy as np

bp = Blueprint('forecast', __name__)

# load once at startup, not per-request
model_24h = joblib.load("model_24h.pkl")
model_48h = joblib.load("model_48h.pkl")
model_72h = joblib.load("model_72h.pkl")

grid_df = pd.read_csv("traffic_proxy_grid.csv")  # has lon, lat, congestion_score per cell

feature_cols = [
    "aqi_lag_1h", "aqi_lag_3h", "aqi_lag_24h", "aqi_rolling_6h",
    "windspeed", "winddirection", "temperature", "boundary_layer_height", "precipitation",
    "hour", "dayofweek", "month",
    "congestion_nearby", "fire_activity_score"
]

@bp.route("/api/grid_forecast")
def grid_forecast():
    now = pd.Timestamp.now()
    weather_df = pd.read_csv("weather.csv")
    weather_df["timestamp"] = pd.to_datetime(weather_df["timestamp"]).dt.tz_localize(None)

    latest_grid = pd.read_csv("grid_aqi_idw.csv")

    def get_weather_at(target_time):
        # nearest available weather row to the target future timestamp
        idx = (weather_df["timestamp"] - target_time).abs().idxmin()
        return weather_df.loc[idx]

    def build_features(target_time):
        w = get_weather_at(target_time)
        return pd.DataFrame({
            "aqi_lag_1h": latest_grid["aqi_interpolated"],
            "aqi_lag_3h": latest_grid["aqi_interpolated"],
            "aqi_lag_24h": latest_grid["aqi_interpolated"],
            "aqi_rolling_6h": latest_grid["aqi_interpolated"],
            "windspeed": w["windspeed"],
            "winddirection": w["winddirection"],
            "temperature": w["temperature"],
            "boundary_layer_height": w["boundary_layer_height"],
            "precipitation": w["precipitation"],
            "hour": target_time.hour,
            "dayofweek": target_time.dayofweek,
            "month": target_time.month,
            "congestion_nearby": grid_df["congestion_score"],
            "fire_activity_score": 0
        })

    features_24h = build_features(now + pd.Timedelta(hours=24))
    features_48h = build_features(now + pd.Timedelta(hours=48))
    features_72h = build_features(now + pd.Timedelta(hours=72))

    result = pd.DataFrame({
        "lon": grid_df["lon"],
        "lat": grid_df["lat"],
        "aqi_now": latest_grid["aqi_interpolated"],
        "aqi_24h": model_24h.predict(features_24h[feature_cols]),
        "aqi_48h": model_48h.predict(features_48h[feature_cols]),
        "aqi_72h": model_72h.predict(features_72h[feature_cols]),
        # add these so the frontend can show them
        "windspeed": features_24h["windspeed"],
        "winddirection": features_24h["winddirection"],
        "temperature": features_24h["temperature"],
        "boundary_layer_height": features_24h["boundary_layer_height"],
        "congestion_nearby": features_24h["congestion_nearby"],
        "fire_activity_score": features_24h["fire_activity_score"],
    })

    return jsonify({
        "cells": result.to_dict(orient="records"),
        "stations_used": int(latest_grid["aqi_interpolated"].notna().sum())
    })