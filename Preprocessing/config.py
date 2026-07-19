from pathlib import Path

# -------------------------------------------------------
# PROJECT ROOT
# -------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# -------------------------------------------------------
# DATASET PATHS
# -------------------------------------------------------

DATASET_DIR = PROJECT_ROOT / "Datasets"

OPENAQ_DIR = DATASET_DIR / "OpenAQ"
SENTINEL_DIR = DATASET_DIR / "Sentinal 5P"
NASA_FIRM_DIR = DATASET_DIR / "Nasa Firm"
WEATHER_DIR = DATASET_DIR / "Weather"
LAND_DIR = DATASET_DIR / "Land"
POPULATION_DIR = DATASET_DIR / "Population"

# -------------------------------------------------------
# OUTPUT DIRECTORIES
# -------------------------------------------------------

CLEANED_DIR = PROJECT_ROOT / "cleaned_data"
PROCESSED_DIR = PROJECT_ROOT / "processed_data"

CLEANED_DIR.mkdir(parents=True, exist_ok=True)
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

# -------------------------------------------------------
# FILES
# -------------------------------------------------------

OPENAQ_FILES = [
    OPENAQ_DIR / "jan.csv",
    OPENAQ_DIR / "feb.csv",
    OPENAQ_DIR / "mar.csv"
]

SENTINEL_FILE = SENTINEL_DIR / "gas.csv"

NASA_FIRM_FILE = NASA_FIRM_DIR / "fire.csv"

WEATHER_FILE = WEATHER_DIR / "weather.csv"

POPULATION_DENSITY_FILE = POPULATION_DIR / "PD.csv"

POPULATION_COUNT_FILE = POPULATION_DIR / "PC.csv"

# ==============================
# OSM Extracted Layers
# ==============================

POINTS_GPKG=r"E:\AQI Agents ET\Datasets\Land\Extracted\points.gpkg"
LINES_GPKG=r"E:\AQI Agents ET\Datasets\Land\Extracted\lines.gpkg"
MULTIPOLYGONS_GPKG=r"E:\AQI Agents ET\Datasets\Land\Extracted\multipolygons.gpkg"

# -------------------------------------------------------
# OUTPUT FILES
# -------------------------------------------------------

OPENAQ_CLEAN = CLEANED_DIR / "openaq.parquet"

SENTINEL_CLEAN = CLEANED_DIR / "sentinel.parquet"

FIRMS_CLEAN = CLEANED_DIR / "firms.parquet"

WEATHER_CLEAN = CLEANED_DIR / "weather.parquet"

LAND_CLEAN = CLEANED_DIR / "land.parquet"

MASTER_DATASET = PROCESSED_DIR / "master_dataset.parquet"

POPULATION_COUNT_FILE=r"E:\AQI Agents ET\Datasets\Population\PC.csv"
POPULATION_DENSITY_FILE=r"E:\AQI Agents ET\Datasets\Population\PD.csv"

POPULATION_COUNT_CLEAN=r"E:\AQI Agents ET\cleaned_data\population_count.parquet"
POPULATION_DENSITY_CLEAN=r"E:\AQI Agents ET\cleaned_data\population_density.parquet"

ROADS_CLEAN=r"E:\AQI Agents ET\cleaned_data\roads.parquet"
BUILDINGS_CLEAN=r"E:\AQI Agents ET\cleaned_data\buildings.parquet"
HOSPITALS_CLEAN=r"E:\AQI Agents ET\cleaned_data\hospitals.parquet"
SCHOOLS_CLEAN=r"E:\AQI Agents ET\cleaned_data\schools.parquet"
INDUSTRIES_CLEAN=r"E:\AQI Agents ET\cleaned_data\industries.parquet"
PARKS_CLEAN=r"E:\AQI Agents ET\cleaned_data\parks.parquet"

MODELS_DIR = PROJECT_ROOT / "models"

MODELS_DIR.mkdir(parents=True, exist_ok=True)

VISUALIZATION_DIR = PROJECT_ROOT / "visualization"

VISUALIZATION_DIR.mkdir(parents=True, exist_ok=True)

RANDOM_STATE = 42

SEARCH_RADIUS = 1000      # meters

CRS = "EPSG:4326"

POLLUTANTS = [
    "pm25",
    "pm10",
    "co",
    "no2",
    "so2",
    "o3"
]

WEATHER_FEATURES = [
    "temperature",
    "humidity",
    "wind_speed",
    "wind_direction",
    "rainfall",
    "surface_pressure"
]

# =============================
# Processed Data
# =============================

BASE_DATASET = r"E:\AQI Agents ET\processed_data\base_dataset.parquet"
MODEL_DATASET = r"E:\AQI Agents ET\processed_data\model_dataset.parquet"

TRAIN_DATA = r"E:\AQI Agents ET\processed_data\train.parquet"

VALID_DATA = r"E:\AQI Agents ET\processed_data\validation.parquet"

TEST_DATA = r"E:\AQI Agents ET\processed_data\test.parquet"