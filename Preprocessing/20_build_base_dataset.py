"""
=========================================================
Project : Smart Air Quality Intelligence Platform
Module  : 20 - Build Base Dataset
Author  : Aravind
=========================================================
"""

import gc
import time
import warnings

import numpy as np
import pandas as pd

from tqdm import tqdm
from scipy.spatial import cKDTree

from config import (
    OPENAQ_CLEAN,
    SENTINEL_CLEAN,
    WEATHER_CLEAN,
    POPULATION_COUNT_CLEAN,
    POPULATION_DENSITY_CLEAN,
    PROCESSED_DIR,
)

from utils import (
    load_parquet,
    save_parquet,
    report,
    clean_memory,
)

warnings.filterwarnings("ignore")

BASE_DATASET = PROCESSED_DIR / "base_dataset.parquet"

start = time.time()

# ==========================================================
# Helper Functions
# ==========================================================

def normalize_date(series):
    """
    Convert datetime column into timezone-naive date.
    """

    return (
        pd.to_datetime(series, utc=True)
        .dt.tz_localize(None)
        .dt.date
    )


def build_tree(df):
    """
    Build KDTree using latitude & longitude.
    """

    coords = np.column_stack(
        (
            df["latitude"].astype(np.float32),
            df["longitude"].astype(np.float32),
        )
    )

    return cKDTree(coords)


def optimize_dataframe(df):

    for col in df.select_dtypes("float64"):

        df[col] = df[col].astype(np.float32)

    for col in df.select_dtypes("int64"):

        df[col] = df[col].astype(np.int32)

    return df

# ==========================================================
# Load Datasets
# ==========================================================

print("\nLoading datasets...\n")

openaq = load_parquet(OPENAQ_CLEAN)

sentinel = load_parquet(SENTINEL_CLEAN)

weather = load_parquet(WEATHER_CLEAN)

population_count = load_parquet(
    POPULATION_COUNT_CLEAN
)

population_density = load_parquet(
    POPULATION_DENSITY_CLEAN
)

print("Datasets Loaded Successfully\n")

report(openaq, "OpenAQ")
report(sentinel, "Sentinel")
report(weather, "Weather")
report(population_count, "Population Count")
report(population_density, "Population Density")

# ==========================================================
# Standardize Dates
# ==========================================================

print("\nStandardizing dates...\n")

openaq["date"] = normalize_date(
    openaq["date"]
)

sentinel["date"] = normalize_date(
    sentinel["date"]
)

weather["date"] = normalize_date(
    weather["date"]
)

print("Dates Standardized\n")

# ==========================================================
# Optimize Memory
# ==========================================================

openaq = optimize_dataframe(openaq)

sentinel = optimize_dataframe(sentinel)

weather = optimize_dataframe(weather)

population_count = optimize_dataframe(
    population_count
)

population_density = optimize_dataframe(
    population_density
)

# ==========================================================
# Build Population Trees
# ==========================================================

print("Building Population KD Trees...")

population_count_tree = build_tree(
    population_count
)

population_density_tree = build_tree(
    population_density
)

print("Population Trees Ready\n")


# ==========================================================
# Cache Daily Groups
# ==========================================================

print("Caching Daily Groups...\n")

sentinel_groups = {
    date: group.reset_index(drop=True)
    for date, group in sentinel.groupby("date")
}

weather_groups = {
    date: group.reset_index(drop=True)
    for date, group in weather.groupby("date")
}

print(
    f"Sentinel Days : {len(sentinel_groups)}"
)

print(
    f"Weather Days  : {len(weather_groups)}"
)

# ==========================================================
# Prepare Dates
# ==========================================================

dates = sorted(
    openaq["date"].unique()
)

print(
    f"\nProcessing {len(dates)} days\n"
)

master = []

# ==========================================================
# Main Processing Loop
# ==========================================================

for current_date in tqdm(
    dates,
    desc="Building Base Dataset",
    colour="green",
    ncols=100
):

    # ------------------------------------------------------
    # OpenAQ
    # ------------------------------------------------------

    openaq_day = openaq.loc[
        openaq["date"] == current_date
    ].copy()

    if openaq_day.empty:
        continue

    # ------------------------------------------------------
    # OpenAQ Coordinates (used by all joins)
    # ------------------------------------------------------

    aq_coords = np.column_stack(
    (
        openaq_day["latitude"].values.astype(np.float32),
        openaq_day["longitude"].values.astype(np.float32)
    )
    )

    # ------------------------------------------------------
    # Sentinel (Cached)
    # ------------------------------------------------------

    sentinel_day = sentinel_groups.get(
        current_date,
        None
    )

    if sentinel_day is not None:
        print(
            f"{current_date} -> Sentinel rows: {len(sentinel_day)}"
        )

    if sentinel_day is not None and not sentinel_day.empty:

        sentinel_tree = build_tree(
            sentinel_day
        )

        _, idx = sentinel_tree.query(
            aq_coords,
            workers=-1
        )

        sentinel_features = (
            sentinel_day.iloc[idx]
            [
                [
                    "CO_satellite",
                    "O3_satellite",
                    "Aerosol_Index"
                ]
            ]
            .reset_index(drop=True)
        )

    else:

        sentinel_features = pd.DataFrame({

            "CO_satellite":
                np.full(
                    len(openaq_day),
                    np.nan,
                    dtype=np.float32
                ),

            "O3_satellite":
                np.full(
                    len(openaq_day),
                    np.nan,
                    dtype=np.float32
                ),

            "Aerosol_Index":
                np.full(
                    len(openaq_day),
                    np.nan,
                    dtype=np.float32
                )

        })

    # ------------------------------------------------------
    # Weather (Cached)
    # ------------------------------------------------------

    weather_day = weather_groups.get(
        current_date,
        None
    )

    if weather_day is not None and not weather_day.empty:

        weather_tree = build_tree(
            weather_day
        )

        _, idx = weather_tree.query(
            aq_coords,
            workers=-1
        )

        weather_features = (
            weather_day.iloc[idx]
            [
                [
                    "temperature",
                    "humidity",
                    "wind_speed",
                    "wind_direction",
                    "rainfall",
                    "surface_pressure"
                ]
            ]
            .reset_index(drop=True)
        )

    else:

        weather_features = pd.DataFrame({

            "temperature":
                np.full(
                    len(openaq_day),
                    np.nan,
                    dtype=np.float32
                ),

            "humidity":
                np.full(
                    len(openaq_day),
                    np.nan,
                    dtype=np.float32
                ),

            "wind_speed":
                np.full(
                    len(openaq_day),
                    np.nan,
                    dtype=np.float32
                ),

            "wind_direction":
                np.full(
                    len(openaq_day),
                    np.nan,
                    dtype=np.float32
                ),

            "rainfall":
                np.full(
                    len(openaq_day),
                    np.nan,
                    dtype=np.float32
                ),

            "surface_pressure":
                np.full(
                    len(openaq_day),
                    np.nan,
                    dtype=np.float32
                )

        })

    # ------------------------------------------------------
    # Population Count
    # ------------------------------------------------------

    _, idx = population_count_tree.query(
        aq_coords,
        workers=-1
    )

    population_count_feature = (
        population_count
        .iloc[idx]
        [["population_count"]]
        .reset_index(drop=True)
    )

    # ------------------------------------------------------
    # Population Density
    # ------------------------------------------------------

    _, idx = population_density_tree.query(
        aq_coords,
        workers=-1
    )

    population_density_feature = (
        population_density
        .iloc[idx]
        [["population_density"]]
        .reset_index(drop=True)
    )

    # ------------------------------------------------------
    # Merge Features
    # ------------------------------------------------------

    openaq_day = openaq_day.reset_index(
        drop=True
    )

    merged = pd.concat(

        [

            openaq_day,

            sentinel_features,

            weather_features,

            population_count_feature,

            population_density_feature

        ],

        axis=1

    )

    master.append(merged)

    # ------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------

    del openaq_day

    del merged

    del sentinel_day

    del weather_day

    del sentinel_features

    del weather_features

    del population_count_feature

    del population_density_feature

    gc.collect()

# ==========================================================
# Merge All Days
# ==========================================================

print("\nCombining processed data...\n")

base_dataset = pd.concat(
    master,
    ignore_index=True
)

del master

clean_memory()

# ==========================================================
# Final Optimization
# ==========================================================

print("Optimizing dataset...\n")

base_dataset = optimize_dataframe(
    base_dataset
)

clean_memory()

# ==========================================================
# Sort Dataset
# ==========================================================

print("Sorting dataset...\n")

base_dataset = base_dataset.sort_values(
    [
        "datetime",
        "latitude",
        "longitude"
    ]
).reset_index(
    drop=True
)

clean_memory()

# ==========================================================
# Final Validation
# ==========================================================

print("\nValidating dataset...\n")

expected_columns = [

    "datetime",
    "date",

    "year",
    "month",
    "day",
    "hour",

    "latitude",
    "longitude",

    "location_name",
    "country",

    "CO",
    "NO2",
    "O3",
    "PM10",
    "PM25",
    "SO2",

    "CO_satellite",
    "O3_satellite",
    "Aerosol_Index",

    "temperature",
    "humidity",
    "wind_speed",
    "wind_direction",
    "rainfall",
    "surface_pressure",

    "population_count",
    "population_density"

]

missing_columns = [

    col
    for col in expected_columns
    if col not in base_dataset.columns

]

if missing_columns:

    raise ValueError(

        f"\nMissing Columns : {missing_columns}"

    )

print("Validation Passed")

# ==========================================================
# Dataset Statistics
# ==========================================================

print("\nDataset Summary\n")

print(
    f"Rows    : {len(base_dataset):,}"
)

print(
    f"Columns : {len(base_dataset.columns)}"
)

print("\nMissing Values\n")

print(

    base_dataset[
        [
            "PM25",
            "CO_satellite",
            "O3_satellite",
            "Aerosol_Index",
            "temperature",
            "population_count",
            "population_density"
        ]

    ].isna().sum()

)

# ==========================================================
# Save Dataset
# ==========================================================

print("\nSaving dataset...\n")

save_parquet(

    base_dataset,

    BASE_DATASET

)

print(

    f"\nSaved Successfully\n"

)

print(

    BASE_DATASET

)

# ==========================================================
# Report
# ==========================================================

report(

    base_dataset,

    "Base Dataset"

)

# ==========================================================
# Execution Summary
# ==========================================================

end = time.time()

print("\n" + "=" * 80)

print(
    "STEP 20 COMPLETED"
)

print("=" * 80)

print(
    f"Output File : {BASE_DATASET}"
)

print(
    f"Rows        : {len(base_dataset):,}"
)

print(
    f"Columns     : {len(base_dataset.columns)}"
)

print(
    f"Time Taken  : {(end-start)/60:.2f} minutes"
)

print("=" * 80)