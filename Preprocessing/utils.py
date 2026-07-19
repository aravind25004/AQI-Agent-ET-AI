"""
=========================================================
Project : Smart Air Quality Intelligence Platform
Module  : Common Utility Functions
Author  : Aravind
=========================================================
"""

import gc
import pandas as pd
import geopandas as gpd


def print_title(title):
    print("\n" + "=" * 80)
    print(title.center(80))
    print("=" * 80)


def dataframe_info(df, name):
    print_title(name)
    print(f"Shape            : {df.shape}")
    print(f"Memory Usage     : {df.memory_usage(deep=True).sum()/1024**2:.2f} MB")
    print(f"Duplicate Rows   : {df.duplicated().sum()}")
    print("\nColumns")
    print(df.columns.tolist())
    print("\nMissing Values")
    print(df.isnull().sum())
    print("\nData Types")
    print(df.dtypes)
    print("\nFirst Five Rows")
    print(df.head())


def report(df, name):
    print_title(name)
    print(f"Rows        : {len(df):,}")
    print(f"Columns     : {len(df.columns)}")
    print(f"Memory      : {df.memory_usage(deep=True).sum()/1024**2:.2f} MB")
    print(f"Duplicates  : {df.duplicated().sum()}")
    print(df.head())


def load_csv(path):
    return pd.read_csv(path, low_memory=False)


def save_csv(df, path):
    df.to_csv(path, index=False)
    print(f"Saved : {path}")


def load_parquet(path):
    return pd.read_parquet(path)


def save_parquet(df, path):
    df.to_parquet(path, index=False)
    print(f"Saved : {path}")


def load_gpkg(path):
    return gpd.read_file(path)


def remove_duplicates(df):
    before = len(df)
    df = df.drop_duplicates()
    print(f"Duplicates Removed : {before-len(df)}")
    return df


def standardize_columns(df):
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df


def optimize_dataframe(df):
    for col in df.select_dtypes("int64"):
        df[col] = pd.to_numeric(df[col], downcast="integer")
    for col in df.select_dtypes("float64"):
        df[col] = pd.to_numeric(df[col], downcast="float")
    return df


def convert_datetime(df, column):
    df[column] = pd.to_datetime(df[column], errors="coerce", utc=True)
    return df


def remove_negative_values(df, column):
    return df[df[column] >= 0]


def remove_outliers_iqr(df, column):
    q1 = df[column].quantile(.25)
    q3 = df[column].quantile(.75)
    iqr = q3 - q1
    return df[(df[column] >= q1 - 1.5 * iqr) &
              (df[column] <= q3 + 1.5 * iqr)]


def missing_percentage(df):
    return (df.isnull().mean() * 100).sort_values(ascending=False)


def null_summary(df):
    return df.isnull().sum().to_frame("Missing Values")


def print_shape(df, name):
    print(f"{name} Shape : {df.shape}")


def clean_memory():
    gc.collect()


# =========================================================
# GeoSpatial Utilities
# =========================================================

def representative_points(gdf):
    print("Generating representative points...")

    gdf = gdf.to_crs(3857)
    gdf["geometry"] = gdf.geometry.representative_point()
    gdf = gdf.to_crs(4326)

    return gdf


def centroid_points(gdf):
    print("Generating centroids...")

    gdf = gdf.to_crs(3857)
    gdf["geometry"] = gdf.geometry.centroid
    gdf = gdf.to_crs(4326)

    return gdf


def geometry_to_latlon(gdf):
    gdf["longitude"] = gdf.geometry.x.astype("float32")
    gdf["latitude"] = gdf.geometry.y.astype("float32")
    return gdf


def keep_columns(df, columns):
    cols = [c for c in columns if c in df.columns]
    return df[cols].copy()


def filter_not_null(df, column):
    return df[df[column].notna()].copy()


def filter_equals(df, column, value):
    return df[df[column] == value].copy()


def filter_contains(df, column, text):
    return df[df[column].fillna("").str.contains(text, case=False, regex=False)].copy()


def merge_datasets(*dfs):
    return pd.concat(dfs, ignore_index=True)


def finalize_dataset(df):
    df = remove_duplicates(df)
    df = optimize_dataframe(df)
    df.reset_index(drop=True, inplace=True)
    return df