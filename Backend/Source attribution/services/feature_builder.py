import sys
from pathlib import Path
from datetime import datetime

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

from utils.spatial import spatial_engine
from services.live_services import get_live_features


def build_features(lat, lon):
    now = datetime.now()

    features = {
        "year": now.year,
        "month": now.month,
        "day": now.day,
        "hour": now.hour
    }

    features.update(spatial_engine.get_features(lat, lon))
    features.update(get_live_features(lat, lon))

    return features


if __name__ == "__main__":
    from pprint import pprint

    pprint(build_features(13.0827, 80.2707))