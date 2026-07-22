import json
from pathlib import Path
from typing import Any, Dict, List


class CityDataRepository:
    def __init__(self, data_path: Path) -> None:
        self._data_path = data_path
        self._cache: Dict[str, Any] = {}

    def _load(self) -> Dict[str, Any]:
        if not self._cache:
            with self._data_path.open("r", encoding="utf-8") as file:
                self._cache = json.load(file)
        return self._cache

    def list_cities(self) -> List[str]:
        return list(self._load().keys())

    def list_wards(self, city: str) -> List[Dict[str, Any]]:
        city_data = self._load().get(city)
        if not city_data:
            return []
        return city_data.get("wards", [])

    def get_ward(self, city: str, ward_id: str) -> Dict[str, Any]:
        wards = self.list_wards(city)
        for ward in wards:
            if ward.get("ward_id") == ward_id:
                return ward
        return {}

