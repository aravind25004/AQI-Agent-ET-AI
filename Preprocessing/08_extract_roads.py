"""
=========================================================
Project : Smart Air Quality Intelligence Platform
Module  : Extract Roads
=========================================================
"""

from config import *
from utils import *

print_title("Road Extraction")

gdf = load_gpkg(LINES_GPKG)

gdf = filter_not_null(gdf, "highway")
gdf = centroid_points(gdf)
gdf = geometry_to_latlon(gdf)

gdf = keep_columns(
    gdf,
    ["latitude", "longitude", "name", "highway"]
)

gdf = finalize_dataset(gdf)

save_parquet(gdf, ROADS_CLEAN)

report(gdf, "Roads")