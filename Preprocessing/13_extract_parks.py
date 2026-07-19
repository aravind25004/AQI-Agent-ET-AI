"""
=========================================================
Project : Smart Air Quality Intelligence Platform
Module  : Extract Parks
=========================================================
"""

from config import *
from utils import *

print_title("Park Extraction")

gdf = load_gpkg(MULTIPOLYGONS_GPKG)

gdf = filter_equals(gdf, "leisure", "park")

gdf = representative_points(gdf)
gdf = geometry_to_latlon(gdf)

gdf = keep_columns(
    gdf,
    ["latitude", "longitude", "name"]
)

gdf = finalize_dataset(gdf)

save_parquet(gdf, PARKS_CLEAN)

report(gdf, "Parks")