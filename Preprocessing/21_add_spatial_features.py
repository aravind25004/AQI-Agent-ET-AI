"""
=========================================================
Project : Smart Air Quality Intelligence Platform
Module  : 21 - Add Spatial Features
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
    MODEL_DATASET,
    BASE_DATASET,
    ROADS_CLEAN,
    BUILDINGS_CLEAN,
    HOSPITALS_CLEAN,
    SCHOOLS_CLEAN,
    INDUSTRIES_CLEAN,
    PARKS_CLEAN,
    FIRMS_CLEAN
)
from utils import (
    load_parquet,
    save_parquet,
    report,
    clean_memory
)

warnings.filterwarnings("ignore")

ROAD_RADIUS = 0.01
BUILDING_RADIUS = 0.01
FIRE_RADIUS = 0.05

start = time.time()

print("\nLoading datasets...\n")

base = load_parquet(BASE_DATASET)
roads = load_parquet(ROADS_CLEAN)
buildings = load_parquet(BUILDINGS_CLEAN)
hospitals = load_parquet(HOSPITALS_CLEAN)
schools = load_parquet(SCHOOLS_CLEAN)
industries = load_parquet(INDUSTRIES_CLEAN)
parks = load_parquet(PARKS_CLEAN)
firms = load_parquet(FIRMS_CLEAN)

print("Datasets Loaded Successfully\n")

report(base, "Base Dataset")
report(roads, "Roads")
report(buildings, "Buildings")
report(hospitals, "Hospitals")
report(schools, "Schools")
report(industries, "Industries")
report(parks, "Parks")
report(firms, "FIRMS")

print("\nStandardizing Dates...\n")

base["date"] = (
    pd.to_datetime(base["date"], utc=True)
    .dt.tz_localize(None)
    .dt.date
)

firms["date"] = (
    pd.to_datetime(firms["date"], utc=True)
    .dt.tz_localize(None)
    .dt.date
)

def build_tree(df):
    coords = np.column_stack((
        df["latitude"].astype(np.float32),
        df["longitude"].astype(np.float32)
    ))
    return cKDTree(coords)

def optimize(df):
    for col in df.select_dtypes("float64"):
        df[col] = df[col].astype(np.float32)
    for col in df.select_dtypes("int64"):
        df[col] = df[col].astype(np.int32)
    return df

base = optimize(base)
roads = optimize(roads)
buildings = optimize(buildings)
hospitals = optimize(hospitals)
schools = optimize(schools)
industries = optimize(industries)
parks = optimize(parks)
firms = optimize(firms)

print("\nBuilding Static Spatial Trees...\n")

road_tree = build_tree(roads)
building_tree = build_tree(buildings)
hospital_tree = build_tree(hospitals)
school_tree = build_tree(schools)
industry_tree = build_tree(industries)
park_tree = build_tree(parks)

print("Static Trees Ready\n")

print("Caching FIRMS By Date...\n")

fire_groups = {
    d: g.reset_index(drop=True)
    for d, g in firms.groupby("date")
}

print(f"Fire Days : {len(fire_groups)}")

dates = sorted(base["date"].unique())

print(f"\nProcessing {len(dates)} Days\n")

master = []

# ==========================================================
# Spatial Helper Functions
# ==========================================================

def nearest_distance(tree, coords):

    distance, _ = tree.query(
        coords,
        workers=-1
    )

    return distance.astype(np.float32)


def density(tree, coords, radius):

    neighbours = tree.query_ball_point(
        coords,
        r=radius,
        workers=-1
    )

    return np.array(
        [len(x) for x in neighbours],
        dtype=np.int32
    )


def fire_features(df):

    if len(df) == 0:

        return None, None

    tree = build_tree(df)

    coords = np.column_stack((
        df["latitude"].values.astype(np.float32),
        df["longitude"].values.astype(np.float32)
    ))

    return tree, coords


def nearest_fire(tree, coords):

    if tree is None:

        return np.full(
            len(coords),
            np.nan,
            dtype=np.float32
        )

    distance, _ = tree.query(
        coords,
        workers=-1
    )

    return distance.astype(np.float32)


def fire_density(tree, coords):

    if tree is None:

        return np.zeros(
            len(coords),
            dtype=np.int32
        )

    neighbours = tree.query_ball_point(
        coords,
        r=FIRE_RADIUS,
        workers=-1
    )

    return np.array(
        [len(x) for x in neighbours],
        dtype=np.int32
    )


# ==========================================================
# Static Coordinates
# ==========================================================

road_coords = np.column_stack((
    roads["latitude"].values.astype(np.float32),
    roads["longitude"].values.astype(np.float32)
))

building_coords = np.column_stack((
    buildings["latitude"].values.astype(np.float32),
    buildings["longitude"].values.astype(np.float32)
))

hospital_coords = np.column_stack((
    hospitals["latitude"].values.astype(np.float32),
    hospitals["longitude"].values.astype(np.float32)
))

school_coords = np.column_stack((
    schools["latitude"].values.astype(np.float32),
    schools["longitude"].values.astype(np.float32)
))

industry_coords = np.column_stack((
    industries["latitude"].values.astype(np.float32),
    industries["longitude"].values.astype(np.float32)
))

park_coords = np.column_stack((
    parks["latitude"].values.astype(np.float32),
    parks["longitude"].values.astype(np.float32)
))

print("\nStatic Spatial Index Ready\n")
print(f"Roads      : {len(roads):,}")
print(f"Buildings  : {len(buildings):,}")
print(f"Hospitals  : {len(hospitals):,}")
print(f"Schools    : {len(schools):,}")
print(f"Industries : {len(industries):,}")
print(f"Parks      : {len(parks):,}")
print(f"Fire Days  : {len(fire_groups):,}")

clean_memory()

# ==========================================================
# Main Processing Loop
# ==========================================================

for current_date in tqdm(
    dates,
    desc="Adding Spatial Features",
    colour="green",
    ncols=100
):

    day_df = base.loc[
        base["date"] == current_date
    ].copy()

    if day_df.empty:
        continue

    coords = np.column_stack((
        day_df["latitude"].values.astype(np.float32),
        day_df["longitude"].values.astype(np.float32)
    ))

    # ------------------------------------------------------
    # Roads
    # ------------------------------------------------------

    day_df["distance_to_road"] = nearest_distance(
        road_tree,
        coords
    )

    day_df["road_density"] = density(
        road_tree,
        coords,
        ROAD_RADIUS
    )

    # ------------------------------------------------------
    # Buildings
    # ------------------------------------------------------

    day_df["building_density"] = density(
        building_tree,
        coords,
        BUILDING_RADIUS
    )

    # ------------------------------------------------------
    # Hospitals
    # ------------------------------------------------------

    day_df["distance_to_hospital"] = nearest_distance(
        hospital_tree,
        coords
    )

    # ------------------------------------------------------
    # Schools
    # ------------------------------------------------------

    day_df["distance_to_school"] = nearest_distance(
        school_tree,
        coords
    )

    # ------------------------------------------------------
    # Industries
    # ------------------------------------------------------

    day_df["distance_to_industry"] = nearest_distance(
        industry_tree,
        coords
    )

    # ------------------------------------------------------
    # Parks
    # ------------------------------------------------------

    day_df["distance_to_park"] = nearest_distance(
        park_tree,
        coords
    )

    # ------------------------------------------------------
    # FIRMS (Daily)
    # ------------------------------------------------------

    fire_day = fire_groups.get(
        current_date,
        None
    )

    if fire_day is not None and not fire_day.empty:

        fire_tree, _ = fire_features(
            fire_day
        )

        day_df["distance_to_fire"] = nearest_fire(
            fire_tree,
            coords
        )

        day_df["fire_count"] = fire_density(
            fire_tree,
            coords
        )

    else:

        day_df["distance_to_fire"] = np.full(
            len(day_df),
            np.nan,
            dtype=np.float32
        )

        day_df["fire_count"] = np.zeros(
            len(day_df),
            dtype=np.int32
        )

    master.append(day_df)

    del day_df

    if fire_day is not None and not fire_day.empty:
        del fire_tree

    gc.collect()

# ==========================================================
# Merge All Days
# ==========================================================

print("\nCombining all processed days...\n")

dataset = pd.concat(
    master,
    ignore_index=True
)

del master

clean_memory()

# ==========================================================
# Optimize Dataset
# ==========================================================

dataset = optimize(
    dataset
)

clean_memory()

# ==========================================================
# Sort Dataset
# ==========================================================

dataset = dataset.sort_values(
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
# Validate Features
# ==========================================================

required = [

    "distance_to_road",
    "road_density",
    "building_density",

    "distance_to_hospital",
    "distance_to_school",
    "distance_to_industry",
    "distance_to_park",

    "distance_to_fire",
    "fire_count"

]

missing = [

    col
    for col in required
    if col not in dataset.columns

]

if len(missing):

    raise ValueError(
        f"\nMissing Columns : {missing}"
    )

print("\nSpatial Features Added Successfully\n")

# ==========================================================
# Dataset Summary
# ==========================================================

print("="*80)

print("Spatial Feature Summary")

print("="*80)

summary = dataset[
    required
].describe()

print(summary)

print("\nMissing Values\n")

print(
    dataset[
        required
    ].isna().sum()
)

# ==========================================================
# Save Dataset
# ==========================================================

print("\nSaving Model Dataset...\n")

save_parquet(
    dataset,
    MODEL_DATASET
)

print("\nSaved Successfully\n")

print(MODEL_DATASET)

report(
    dataset,
    "Training Dataset"
)

# ==========================================================
# Execution Time
# ==========================================================

end = time.time()

print("\n" + "="*80)

print("STEP 21 COMPLETED")

print("="*80)

print(
    f"Rows        : {len(dataset):,}"
)

print(
    f"Columns     : {len(dataset.columns)}"
)

print(
    f"Output File : {MODEL_DATASET}"
)

print(
    f"Time Taken  : {(end-start)/60:.2f} minutes"
)

print("="*80)

