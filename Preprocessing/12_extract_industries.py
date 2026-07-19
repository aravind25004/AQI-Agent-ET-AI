"""
=========================================================
Project : Smart Air Quality Intelligence Platform
Module  : Extract Industries
=========================================================
"""

from config import *
from utils import *

print_title("Industry Extraction")

gdf = load_gpkg(MULTIPOLYGONS_GPKG)

gdf = gdf[
    (gdf["landuse"] == "industrial") |
    (gdf["building"] == "industrial") |
    (gdf["building"] == "factory") |
    (gdf["man_made"] == "works") |
    (gdf["other_tags"].fillna("").str.contains("industrial", case=False))
]

gdf = representative_points(gdf)
gdf = geometry_to_latlon(gdf)

gdf = keep_columns(
    gdf,
    ["latitude", "longitude", "name", "landuse", "building"]
)

gdf = finalize_dataset(gdf)

save_parquet(gdf, INDUSTRIES_CLEAN)

report(gdf, "Industries")