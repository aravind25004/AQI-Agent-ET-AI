import pandas as pd
import numpy as np

measurements_df = pd.read_csv("measurements_wide.csv")
measurements_df["timestamp"] = pd.to_datetime(measurements_df["timestamp"]).dt.tz_localize(None)
measurements_df["timestamp_hour"] = measurements_df["timestamp"].dt.floor("h")

# --- add this: compute AQI from pm25 ---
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

measurements_df["aqi"] = measurements_df["pm25"].apply(pm25_to_aqi)

def idw_interpolate(grid_df, stations_df, value_col, power=2, k=None):
    values = []
    for _, cell in grid_df.iterrows():
        dists = np.sqrt((stations_df["lat"] - cell["center_lat"])**2 +
                         (stations_df["lon"] - cell["center_lon"])**2)
        dists = dists.replace(0, 1e-6)

        if k:
            nearest_idx = dists.nsmallest(k).index
            dists = dists[nearest_idx]
            vals = stations_df.loc[nearest_idx, value_col]
        else:
            vals = stations_df[value_col]

        weights = 1 / (dists ** power)
        interpolated = np.sum(weights * vals) / np.sum(weights)
        values.append(interpolated)

    return values

latest_df = measurements_df.sort_values("timestamp").groupby("station_id").tail(1)

# --- also worth checking: drop stations where latest reading has no aqi ---
latest_df = latest_df.dropna(subset=["aqi"])
print(f"{len(latest_df)} stations with valid latest AQI")

grid_df = pd.read_csv("traffic_proxy_grid.csv")
grid_df["center_lon"] = grid_df["lon"] + 0.005
grid_df["center_lat"] = grid_df["lat"] + 0.005
grid_df["aqi_interpolated"] = idw_interpolate(grid_df, latest_df, "aqi", power=2, k=5)
grid_df.to_csv("grid_aqi_idw.csv", index=False)

print(grid_df["aqi_interpolated"].describe())