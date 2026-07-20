import pandas as pd
from pathlib import Path

def inspect_parquet(file_path):
    print("="*80)
    print(f"FILE : {Path(file_path).name}")
    print("="*80)

    df=pd.read_parquet(file_path)

    print(f"Rows            : {len(df):,}")
    print(f"Columns         : {len(df.columns)}")
    print(f"Memory Usage    : {df.memory_usage(deep=True).sum()/1024**2:.2f} MB")
    print(f"Duplicate Rows  : {df.duplicated().sum()}")

    print("\nColumns")
    print(df.columns.tolist())

    print("\nData Types")
    print(df.dtypes)

    print("\nMissing Values")
    print(df.isnull().sum())

    num_cols=df.select_dtypes(include=["number"])

    if not num_cols.empty:
        print("\nNumeric Statistics")
        print(num_cols.describe())

    obj_cols=df.select_dtypes(include=["object","category"])

    if not obj_cols.empty:
        print("\nCategorical Statistics")
        print(obj_cols.describe())

    dt_cols=df.select_dtypes(include=["datetime"])

    if not dt_cols.empty:
        print("\nDatetime Range")
        for col in dt_cols.columns:
            print(f"{col} : {df[col].min()} --> {df[col].max()}")

    print("\nFirst 5 Rows")
    print(df.head())

    print("\nLast 5 Rows")
    print(df.tail())

    return df

if __name__=="__main__":
    parquet_file=r"D:\Projects\AQI-Agent-ET-AI\Backend\Source attribution\data\model_dataset.parquet"
    inspect_parquet(parquet_file)