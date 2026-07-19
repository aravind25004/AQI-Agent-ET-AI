import warnings
warnings.filterwarnings("ignore")

from pathlib import Path
import sys
import pandas as pd
import numpy as np

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

from config import MODEL_DATASET, TARGET_COLUMN


class FeatureAnalyzer:

    def __init__(self):
        self.df = None

    def load_dataset(self):
        print("=" * 70)
        print("Loading Dataset...")
        print("=" * 70)

        self.df = pd.read_parquet(MODEL_DATASET)

        print(f"Rows    : {len(self.df):,}")
        print(f"Columns : {len(self.df.columns)}")
        print()

    def dataset_summary(self):
        print("=" * 70)
        print("DATASET SUMMARY")
        print("=" * 70)

        print(f"Shape            : {self.df.shape}")
        print(f"Memory Usage     : {self.df.memory_usage(deep=True).sum()/1024**2:.2f} MB")
        print(f"Target Column    : {TARGET_COLUMN}")
        print()

    def feature_types(self):

        numeric = self.df.select_dtypes(include=np.number).columns.tolist()

        categorical = self.df.select_dtypes(
            include=["object", "category", "bool"]
        ).columns.tolist()

        datetime_cols = self.df.select_dtypes(
            include=["datetime64[ns]", "datetime64", "datetimetz"]
        ).columns.tolist()

        print("=" * 70)
        print("FEATURE TYPES")
        print("=" * 70)

        print(f"Numeric Features ({len(numeric)})")
        print("-" * 50)

        for c in numeric:
            print(c)

        print()

        print(f"Categorical Features ({len(categorical)})")
        print("-" * 50)

        for c in categorical:
            print(c)

        print()

        print(f"Datetime Features ({len(datetime_cols)})")
        print("-" * 50)

        for c in datetime_cols:
            print(c)

        print()

    def missing_values(self):

        missing = self.df.isna().sum()

        missing = missing[missing > 0].sort_values(ascending=False)

        print("=" * 70)
        print("MISSING VALUES")
        print("=" * 70)

        if len(missing) == 0:
            print("No Missing Values\n")
            return

        report = pd.DataFrame({
            "Missing": missing,
            "Percent": (missing / len(self.df) * 100).round(3)
        })

        print(report)
        print()

    def descriptive_statistics(self):

        print("=" * 70)
        print("NUMERIC STATISTICS")
        print("=" * 70)

        desc = self.df.describe().T

        print(desc)

        print()

    def correlation_with_target(self):

        print("=" * 70)
        print(f"CORRELATION WITH {TARGET_COLUMN}")
        print("=" * 70)

        numeric = self.df.select_dtypes(include=np.number)

        if TARGET_COLUMN not in numeric.columns:
            print("Target column not numeric.")
            return

        corr = numeric.corr()[TARGET_COLUMN]

        corr = corr.drop(TARGET_COLUMN)

        corr = corr.reindex(corr.abs().sort_values(ascending=False).index)

        report = pd.DataFrame({
            "Correlation": corr,
            "AbsCorrelation": corr.abs()
        })

        print(report)

        print()

    def unique_values(self):

        print("=" * 70)
        print("LOW CARDINALITY FEATURES")
        print("=" * 70)

        for col in self.df.columns:

            unique = self.df[col].nunique()

            if unique <= 15:

                print(f"{col:30s} -> {unique}")

        print()

    def suggested_features(self):

        print("=" * 70)
        print("SUGGESTED MODEL FEATURES")
        print("=" * 70)

        ignore = {
            TARGET_COLUMN,
            "latitude",
            "longitude",
            "date",
            "datetime",
            "location_name",
            "country"
        }

        numeric = self.df.select_dtypes(include=np.number).columns.tolist()

        features = [c for c in numeric if c not in ignore]

        for f in features:
            print(f)

        print()
        print(f"Total Features : {len(features)}")

    def run(self):

        self.load_dataset()

        self.dataset_summary()

        self.feature_types()

        self.missing_values()

        self.descriptive_statistics()

        self.correlation_with_target()

        self.unique_values()

        self.suggested_features()


if __name__ == "__main__":

    analyzer = FeatureAnalyzer()

    analyzer.run()