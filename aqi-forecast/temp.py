import pandas as pd
import joblib

model_24h = joblib.load("model_24h.pkl")
model_48h = joblib.load("model_48h.pkl")
model_72h = joblib.load("model_72h.pkl")

weather_df = pd.read_csv("weather.csv")
weather_df["timestamp"] = pd.to_datetime(weather_df["timestamp"]).dt.tz_localize(None)

now = pd.Timestamp.now()

for hours in [24, 48, 72]:
    target_time = now + pd.Timedelta(hours=hours)
    idx = (weather_df["timestamp"] - target_time).abs().idxmin()
    w = weather_df.loc[idx]
    print(f"\n--- {hours}h ahead ({target_time}) ---")
    print(f"windspeed={w['windspeed']}, winddirection={w['winddirection']}, "
          f"temp={w['temperature']}, blh={w['boundary_layer_height']}, "
          f"hour={target_time.hour}, dow={target_time.dayofweek}")

# weather_df = pd.read_csv("weather.csv")
# weather_df["timestamp"] = pd.to_datetime(weather_df["timestamp"]).dt.tz_localize(None)
# print(weather_df["timestamp"].max())
# print(pd.Timestamp.now() + pd.Timedelta(hours=72))