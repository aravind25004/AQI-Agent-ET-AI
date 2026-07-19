import numpy as np
import pandas as pd
from pathlib import Path
from sklearn.neighbors import BallTree
from config import MODEL_DATASET

class SpatialEngine:
    def __init__(self):
        self.df=pd.read_parquet(MODEL_DATASET)
        self.coords=np.radians(self.df[["latitude","longitude"]].values)
        self.tree=BallTree(self.coords,metric="haversine")

    def nearest_row(self,lat,lon):
        point=np.radians([[lat,lon]])
        _,idx=self.tree.query(point,k=1)
        return self.df.iloc[idx[0][0]]

    def get_features(self,lat,lon):
        row=self.nearest_row(lat,lon)
        return{
            "population_count":float(row.population_count),
            "population_density":float(row.population_density),
            "road_density":int(row.road_density),
            "building_density":int(row.building_density),
            "distance_to_road":float(row.distance_to_road),
            "distance_to_school":float(row.distance_to_school),
            "distance_to_hospital":float(row.distance_to_hospital),
            "distance_to_industry":float(row.distance_to_industry),
            "distance_to_park":float(row.distance_to_park)
        }

spatial_engine=SpatialEngine()