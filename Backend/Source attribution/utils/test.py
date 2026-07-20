import warnings
warnings.filterwarnings("ignore")

from pathlib import Path
import sys 
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))
from utils.spatial import spatial_engine

print(
    spatial_engine.get_features(
        13.0827,
        80.2707
    )
)