import pandas as pd

files = [
    "roads.parquet",
    "buildings.parquet",
    "hospitals.parquet",
    "schools.parquet",
    "industries.parquet",
    "parks.parquet",
    "firms.parquet"
]

for file in files:
    df = pd.read_parquet(f"E:/AQI Agents ET/cleaned_data/{file}")
    print("\n" + "="*70)
    print(file)
    print(df.columns.tolist())
    print(df.head())