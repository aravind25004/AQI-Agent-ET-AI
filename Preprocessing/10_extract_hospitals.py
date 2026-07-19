"""
=========================================================
Project : Smart Air Quality Intelligence Platform
Module  : Extract Hospitals
=========================================================
"""

from config import *
from utils import *

print_title("Hospital Extraction")

poly = load_gpkg(MULTIPOLYGONS_GPKG)
poly = filter_equals(poly, "amenity", "hospital")
poly = representative_points(poly)
poly = geometry_to_latlon(poly)

poly = keep_columns(
    poly,
    ["latitude", "longitude", "name"]
)

points = load_gpkg(POINTS_GPKG)
points = filter_contains(points, "other_tags", '"amenity"=>"hospital"')
points = geometry_to_latlon(points)

points = keep_columns(
    points,
    ["latitude", "longitude", "name"]
)

gdf = merge_datasets(poly, points)

gdf = finalize_dataset(gdf)

save_parquet(gdf, HOSPITALS_CLEAN)

report(gdf, "Hospitals")