import numpy as np
import pandas as pd

merged = pd.read_csv("training_data_merged.csv")
merged["timestamp"] = pd.to_datetime(merged["timestamp"])
merged["timestamp_hour"] = pd.to_datetime(merged["timestamp_hour"])
merged = merged.sort_values(["station_id", "timestamp"]).reset_index(drop=True)

# lag features — corrected: 1h=4 rows, 3h=12 rows, 24h=96 rows
for lag_hours, lag_rows in [(1, 4), (3, 12), (24, 96)]:
    merged[f"aqi_lag_{lag_hours}h"] = merged.groupby("station_id")["aqi"].shift(lag_rows)

# rolling average — 6h window = 24 rows
merged["aqi_rolling_6h"] = merged.groupby("station_id")["aqi"].transform(
    lambda x: x.rolling(24, min_periods=1).mean()
)

merged["dayofweek"] = merged["timestamp"].dt.dayofweek
merged["month"] = merged["timestamp"].dt.month

# forecast targets — corrected: 24h=96 rows, 48h=192 rows, 72h=288 rows
merged["target_aqi_24h"] = merged.groupby("station_id")["aqi"].shift(-96)
merged["target_aqi_48h"] = merged.groupby("station_id")["aqi"].shift(-192)
merged["target_aqi_72h"] = merged.groupby("station_id")["aqi"].shift(-288)

merged.to_csv("training_data_final_2.csv", index=False)
print(merged.shape)
print(merged[["aqi_lag_1h","aqi_lag_3h","aqi_lag_24h","aqi_rolling_6h",
              "target_aqi_24h","target_aqi_48h","target_aqi_72h"]].isna().sum())