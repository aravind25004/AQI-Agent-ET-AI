import json
import pandas as pd
from pathlib import Path
import sys

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))
from config import MODEL_DATASET

SOURCE_WEIGHTS_PATH = PROJECT_ROOT / "training" / "source_weights.json"
with open(SOURCE_WEIGHTS_PATH, "r") as f:
    SOURCE_WEIGHTS = json.load(f)

df=pd.read_parquet(MODEL_DATASET)

FEATURE_STATS={
    c:{
        "min":float(df[c].min()),
        "max":float(df[c].max())
    }
    for group in SOURCE_WEIGHTS.values()
    for c in group
}


def normalize(feature,value):
    stats=FEATURE_STATS[feature]
    mn,mx=stats["min"],stats["max"]
    if mx==mn:
        return 0
    return (value-mn)/(mx-mn)


def calculate_sources(features):
    scores={}

    for source,weights in SOURCE_WEIGHTS.items():

        score=0

        for feature,weight in weights.items():

            value=normalize(feature,features[feature])

            score+=value*weight

        scores[source]=score

    total=sum(scores.values())

    if total==0:
        return {k:0 for k in scores}

    return {
        k:round(v/total*100,2)
        for k,v in sorted(scores.items(),key=lambda x:x[1],reverse=True)
    }


if __name__=="__main__":
    from services.feature_builder import build_features

    features=build_features(13.0827,80.2707)

    print(calculate_sources(features))