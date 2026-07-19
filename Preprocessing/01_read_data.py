"""
=========================================================
Module : Read and Verify All Datasets
=========================================================
"""

import pandas as pd
from config import *

# ---------------------------------------------------------
# Helper Function
# ---------------------------------------------------------

def inspect_dataframe(df, name):
    print("=" * 80)
    print(f"DATASET : {name}")
    print("=" * 80)

    print(f"Rows    : {len(df):,}")
    print(f"Columns : {len(df.columns)}")

    print("\nColumns")
    print(df.columns.tolist())

    print("\nMissing Values")
    print(df.isnull().sum())

    print("\nData Types")
    print(df.dtypes)

    print("\nFirst 5 Rows")
    print(df.head())

    print("\n")


# ---------------------------------------------------------
# Read OpenAQ
# ---------------------------------------------------------

openaq = pd.concat(
    [pd.read_csv(file) for file in OPENAQ_FILES],
    ignore_index=True
)

inspect_dataframe(openaq, "OpenAQ")


# ---------------------------------------------------------
# Sentinel
# ---------------------------------------------------------

sentinel = pd.read_csv(SENTINEL_FILE)

inspect_dataframe(sentinel, "Sentinel 5P")


# ---------------------------------------------------------
# NASA FIRMS
# ---------------------------------------------------------

firms = pd.read_csv(NASA_FIRM_FILE)

inspect_dataframe(firms, "NASA FIRMS")


# ---------------------------------------------------------
# Weather
# ---------------------------------------------------------

weather = pd.read_csv(WEATHER_FILE)

inspect_dataframe(weather, "Weather")


# ---------------------------------------------------------
# Roads
# ---------------------------------------------------------

roads = pd.read_csv(ROADS_FILE)

inspect_dataframe(roads, "Roads")


# ---------------------------------------------------------
# Buildings
# ---------------------------------------------------------

buildings = pd.read_csv(BUILDINGS_FILE)

inspect_dataframe(buildings, "Buildings")


# ---------------------------------------------------------
# Industries
# ---------------------------------------------------------

industries = pd.read_csv(INDUSTRIES_FILE)

inspect_dataframe(industries, "Industries")


# ---------------------------------------------------------
# Hospitals
# ---------------------------------------------------------

hospitals = pd.read_csv(HOSPITALS_FILE)

inspect_dataframe(hospitals, "Hospitals")


# ---------------------------------------------------------
# Schools
# ---------------------------------------------------------

schools = pd.read_csv(SCHOOLS_FILE)

inspect_dataframe(schools, "Schools")


# ---------------------------------------------------------
# Population Density
# ---------------------------------------------------------

population_density = pd.read_csv(POPULATION_DENSITY_FILE)

inspect_dataframe(population_density, "Population Density")


# ---------------------------------------------------------
# Population Count
# ---------------------------------------------------------

population_count = pd.read_csv(POPULATION_COUNT_FILE)

inspect_dataframe(population_count, "Population Count")


print("=" * 80)
print("ALL DATASETS LOADED SUCCESSFULLY")
print("=" * 80)