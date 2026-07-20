from sklearn.model_selection import train_test_split
from xgboost import XGBRegressor
from sklearn.metrics import mean_absolute_error
import joblib
import pandas as pd

from pathlib import Path

# Load training CSV relative to this script; try several candidate filenames.
DATA_DIR = Path(__file__).resolve().parent
_candidates = [
    "training_data_final_2.csv",
    "training_data_final.csv",
    "training_data_merged.csv",
]
for _name in _candidates:
    _fp = DATA_DIR / _name
    if _fp.exists():
        merged = pd.read_csv(_fp)
        print(f"Loaded {_name}")
        break
else:
    raise FileNotFoundError(f"None of {_candidates} found in {DATA_DIR}")
feature_cols = [
    "aqi_lag_1h", "aqi_lag_3h", "aqi_lag_24h", "aqi_rolling_6h",
    "windspeed", "winddirection", "temperature", "boundary_layer_height", "precipitation",
    "hour", "dayofweek", "month",
    "congestion_nearby", "fire_activity_score"
]

def train_horizon_model(merged, target_col, feature_cols):
    model_df = merged.dropna(subset=feature_cols + [target_col])
    print(f"{target_col}: {len(model_df)} usable rows")

    X = model_df[feature_cols]
    y = model_df[target_col]

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, shuffle=False)

    model = XGBRegressor(n_estimators=200, max_depth=5, learning_rate=0.05)
    model.fit(X_train, y_train)

    preds = model.predict(X_test)
    mae = mean_absolute_error(y_test, preds)
    print(f"  MAE: {mae:.2f} AQI points")

    return model, mae

model_24h, mae_24h = train_horizon_model(merged, "target_aqi_24h", feature_cols)
model_48h, mae_48h = train_horizon_model(merged, "target_aqi_48h", feature_cols)
model_72h, mae_72h = train_horizon_model(merged, "target_aqi_72h", feature_cols)

# Persist trained models next to this script
joblib.dump(model_24h, str(DATA_DIR / "model_24h.pkl"))
joblib.dump(model_48h, str(DATA_DIR / "model_48h.pkl"))
joblib.dump(model_72h, str(DATA_DIR / "model_72h.pkl"))
print(f"Saved models to {DATA_DIR}")

# print(f"\nSummary — MAE by horizon: 24h={mae_24h:.2f}, 48h={mae_48h:.2f}, 72h={mae_72h:.2f}")

# print(merged["aqi"].describe())

# baseline_preds = merged["aqi_lag_1h"]  # naive: "AQI 24h from now = AQI right now"
# baseline_mae = mean_absolute_error(
#     merged.dropna(subset=["aqi_lag_1h", "target_aqi_24h"])["target_aqi_24h"],
#     merged.dropna(subset=["aqi_lag_1h", "target_aqi_24h"])["aqi_lag_1h"]
# )
# print(f"Naive persistence baseline MAE (24h): {baseline_mae:.2f}")

importance_df = pd.DataFrame({
    "feature": feature_cols,
    "importance": model_24h.feature_importances_
}).sort_values("importance", ascending=False)
print(importance_df)