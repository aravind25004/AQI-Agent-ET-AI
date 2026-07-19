"""
=========================================================
Project : Smart Air Quality Intelligence Platform
Module  : Extract Buildings
=========================================================
"""

from config import *
from utils import *

print_title("Building Extraction")

gdf = load_gpkg(MULTIPOLYGONS_GPKG)

gdf = filter_not_null(gdf, "building")
gdf = representative_points(gdf)
gdf = geometry_to_latlon(gdf)

gdf = keep_columns(
    gdf,
    ["latitude", "longitude", "name", "building"]
)

gdf = finalize_dataset(gdf)

save_parquet(gdf, BUILDINGS_CLEAN)

report(gdf, "Buildings")