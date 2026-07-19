from pathlib import Path

# ==========================================
# PROJECT PATHS
# ==========================================

ROOT_DIR = Path(__file__).resolve().parent

DATA_DIR = ROOT_DIR / "data"
TRAINING_DIR = ROOT_DIR / "training"
CACHE_DIR = ROOT_DIR / "cache"

MODEL_DATASET = DATA_DIR / "model_dataset.parquet"
SOURCE_WEIGHTS = TRAINING_DIR / "source_weights.json"

CACHE_DIR.mkdir(exist_ok=True)

# ==========================================
# TARGET
# ==========================================

TARGET_COLUMN = "PM25"

# ==========================================
# RANDOM STATE
# ==========================================

RANDOM_STATE = 42

# ==========================================
# TRAINING
# ==========================================

TEST_SIZE = 0.20

# ==========================================
# SEARCH RADII (meters)
# ==========================================

ROAD_RADIUS = 500
BUILDING_RADIUS = 500
PARK_RADIUS = 1000
FIRE_RADIUS = 2000
INDUSTRY_RADIUS = 1500
HOSPITAL_RADIUS = 1500
SCHOOL_RADIUS = 1000

# ==========================================
# SOURCE GROUPS
# ==========================================
SOURCE_GROUPS = {
    "Traffic": [
        "road_density", "distance_to_road", "population_density",
        "population_count", "NO2"
    ],
    "Industry": [
        "distance_to_industry", "SO2", "CO", "CO_satellite"
    ],
    "Fire": [
        "fire_count", "distance_to_fire",
        "CO_satellite", "Aerosol_Index"
    ],
    "Weather": [
        "temperature", "humidity", "wind_speed",
        "wind_direction", "rainfall", "surface_pressure"
    ],
    "Urban": [
        "building_density", "road_density",
        "population_density", "distance_to_school",
        "distance_to_hospital"
    ],
    "Green": [
        "distance_to_park"
    ],
    "Atmospheric": [
        "O3", "O3_satellite", "Aerosol_Index"
    ]
}