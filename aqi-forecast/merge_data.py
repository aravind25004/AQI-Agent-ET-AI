import pandas as pd
import numpy as np


#base aqi
measurements_df = pd.read_csv("measurements_wide.csv")
# measurements_df["timestamp"] = pd.to_datetime(measurements_df["timestamp"])
measurements_df["timestamp"] = pd.to_datetime(measurements_df["timestamp"]).dt.tz_localize(None)
measurements_df["timestamp_hour"] = measurements_df["timestamp"].dt.floor("h")

print("basic done")
#weather
weather_df = pd.read_csv("weather.csv")
# weather_df["timestamp"] = pd.to_datetime(weather_df["timestamp"])
weather_df["timestamp"] = pd.to_datetime(weather_df["timestamp"]).dt.tz_localize(None)
weather_df["timestamp_hour"] = weather_df["timestamp"].dt.floor("h")

merged = measurements_df.merge(
    weather_df.drop(columns=["lat", "lon", "timestamp"]),
    on=["station_id", "timestamp_hour"],
    how="left"
)
merged["hour"] = merged["timestamp"].dt.hour
print("weather done")
#traffic
traffic_df = pd.read_csv("traffic_proxy_hourly.csv")

# nearest traffic cell per station (simple nearest-neighbor join)
def nearest_congestion(lat, lon, hour, traffic_df):
    subset = traffic_df[traffic_df["hour"] == hour]
    dists = np.sqrt((subset["lat"] - lat)**2 + (subset["lon"] - lon)**2)
    return subset.loc[dists.idxmin(), "adjusted_congestion"] if not dists.empty else np.nan

# NOTE: doing this row-by-row is slow for large data — fine for hackathon scale,
# but if this is too slow, pre-build a lookup table indexed by (rounded_lat, rounded_lon, hour)
merged["congestion_nearby"] = merged.apply(
    lambda r: nearest_congestion(r["lat"], r["lon"], r["hour"], traffic_df), axis=1
)
print("traffic done")
#fire
fires_df = pd.read_csv("fire_hotspots.csv")
fires_df["acq_date"] = pd.to_datetime(fires_df["acq_date"]).dt.tz_localize(None)

def fire_activity_nearby(lat, lon, date, fires_df, radius_deg=1.0, days_window=3):
    recent_fires = fires_df[
        (fires_df["acq_date"] >= date - pd.Timedelta(days=days_window)) &
        (fires_df["acq_date"] <= date)
    ]
    dists = np.sqrt((recent_fires["latitude"] - lat)**2 + (recent_fires["longitude"] - lon)**2)
    nearby = recent_fires[dists <= radius_deg]
    return nearby["frp"].sum() if not nearby.empty else 0

merged["fire_activity_score"] = merged.apply(
    lambda r: fire_activity_nearby(r["lat"], r["lon"], r["timestamp"].normalize(), fires_df), axis=1
)
print("fire done")
#shape
print("SHAPE:")
print(merged.shape)
#missing
print("MISSING:")
print(merged.isna().sum())

merged = merged.drop(columns=["pm1", "um003"])
merged = merged.drop(columns=["wind_direction", "wind_speed", "temperature_x"])
merged = merged.rename(columns={"temperature_y": "temperature"})

def pm25_to_aqi(pm25):
    breakpoints = [
        (0, 30, 0, 50), (31, 60, 51, 100), (61, 90, 101, 200),
        (91, 120, 201, 300), (121, 250, 301, 400), (251, 500, 401, 500)
    ]
    if pd.isna(pm25):
        return np.nan
    for bl, bh, il, ih in breakpoints:
        if bl <= pm25 <= bh:
            return round((ih - il) / (bh - bl) * (pm25 - bl) + il)
    return 500

merged["aqi"] = merged["pm25"].apply(pm25_to_aqi)
merged.to_csv("training_data_merged.csv", index=False)
print(merged.shape)
print(merged["aqi"].isna().sum())
# print(measurements_df["station_id"].dtype, weather_df["station_id"].dtype)
# print("AQI range:", measurements_df["timestamp_hour"].min(), "to", measurements_df["timestamp_hour"].max())
# print("Weather range:", weather_df["timestamp_hour"].min(), "to", weather_df["timestamp_hour"].max())