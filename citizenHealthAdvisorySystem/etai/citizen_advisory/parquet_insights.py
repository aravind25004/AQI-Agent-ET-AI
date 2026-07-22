from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

import math

import numpy as np
import pandas as pd


class ParquetInsightsEngine:
    """Loads parquet context and derives vulnerability signals for a clicked location."""

    def __init__(self, parquet_path: Path) -> None:
        self.parquet_path = parquet_path
        self._df = pd.read_parquet(parquet_path)
        self._lat = self._df["latitude"].to_numpy(dtype=float)
        self._lon = self._df["longitude"].to_numpy(dtype=float)
        self._numeric_cols = [
            col
            for col in self._df.columns
            if pd.api.types.is_numeric_dtype(self._df[col])
        ]

    def _nearest_index(self, latitude: float, longitude: float) -> int:
        # Fast planar approximation for nearest record lookup.
        d2 = (self._lat - latitude) ** 2 + (self._lon - longitude) ** 2
        return int(np.argmin(d2))

    @staticmethod
    def _as_plain_dict(row: pd.Series) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for key, value in row.items():
            if pd.isna(value):
                out[key] = None
            elif hasattr(value, "isoformat"):
                out[key] = value.isoformat()
            elif isinstance(value, np.generic):
                out[key] = value.item()
            else:
                out[key] = value
        return out

    @staticmethod
    def _bounded(value: float, lower: float, upper: float) -> float:
        return max(lower, min(value, upper))

    def _derive_vulnerability(self, row: Dict[str, Any]) -> Dict[str, float]:
        distance_to_hospital = float(row.get("distance_to_hospital") or 0.05)
        distance_to_school = float(row.get("distance_to_school") or 0.05)
        population_density = float(row.get("population_density") or 0)
        road_density = float(row.get("road_density") or 0)
        pm25 = float(row.get("PM25") or 35)
        fire_count = float(row.get("fire_count") or 0)
        co = float(row.get("CO") or 0)

        # Distances in this dataset are small coordinate-distance style values.
        hospitals = int(round(self._bounded((0.02 - distance_to_hospital) / 0.02, 0, 1) * 12)) + 1
        schools = int(round(self._bounded((0.03 - distance_to_school) / 0.03, 0, 1) * 50)) + 1

        elderly_percent = round(self._bounded(6.0 + math.log1p(max(population_density, 1)) / 2.1, 6.0, 15.0), 2)
        outdoor_workers_estimate = int(self._bounded((population_density / 1500) + (road_density * 1.3), 250, 3000))
        respiratory_cases_per_10k = int(
            self._bounded((pm25 * 1.5) + (co * 0.03) + (fire_count * 4), 70, 420)
        )

        return {
            "hospitals": hospitals,
            "schools": schools,
            "elderly_percent": elderly_percent,
            "outdoor_workers_estimate": outdoor_workers_estimate,
            "respiratory_cases_per_10k": respiratory_cases_per_10k,
        }

    def get_location_context(self, latitude: float, longitude: float) -> Dict[str, Any]:
        idx = self._nearest_index(latitude=latitude, longitude=longitude)
        row = self._df.iloc[idx]
        row_dict = self._as_plain_dict(row)

        return {
            "nearest_record_index": idx,
            "nearest_location_name": row_dict.get("location_name"),
            "record_datetime": row_dict.get("datetime"),
            "raw_features": row_dict,
            "vulnerability": self._derive_vulnerability(row_dict),
        }

    def get_metro_reference_aqi(self, city_name: str) -> Optional[float]:
        matches = self._df[self._df["location_name"].astype(str).str.contains(city_name, case=False, na=False)]
        if matches.empty:
            return None
        series = matches["PM25"].dropna()
        if series.empty:
            return None
        return float(series.median())

