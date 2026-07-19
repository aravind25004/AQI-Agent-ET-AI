import osmnx as ox
import numpy as np
from shapely.geometry import box
import geopandas as gpd
import pandas as pd
ox.settings.log_console = True
ox.settings.use_cache = True
north, south, east, west = 28.9, 28.2, 77.6, 76.8

bbox = (west, south, east, north)   # note this exact order for v2.x
G = ox.graph_from_bbox(bbox, network_type="drive")
nodes, edges = ox.graph_to_gdfs(G)
print("module")
cell_size = 0.01  # ~1km in degrees at this latitude
lons = np.arange(west, east, cell_size)
lats = np.arange(south, north, cell_size)

grid_cells = []
for lon in lons:
    for lat in lats:
        grid_cells.append({
            "lon": lon, "lat": lat,
            "geometry": box(lon, lat, lon + cell_size, lat + cell_size)
        })


grid_gdf = gpd.GeoDataFrame(grid_cells, crs="EPSG:4326")
print("stage 1")
edges = edges.to_crs(grid_gdf.crs)
print("stage 2")
road_density = []
for idx, cell in grid_gdf.iterrows():
    roads_in_cell = edges[edges.intersects(cell["geometry"])]
    clipped = roads_in_cell.geometry.intersection(cell["geometry"])
    total_length_m = clipped.to_crs(epsg=32643).length.sum()  # UTM zone 43N for Delhi, meters
    road_density.append(total_length_m)

grid_gdf["road_density_m"] = road_density

nodes = nodes.to_crs(grid_gdf.crs)
print("stage 3")
junction_density = []
for idx, cell in grid_gdf.iterrows():
    nodes_in_cell = nodes[nodes.intersects(cell["geometry"])]
    junction_density.append(len(nodes_in_cell))

grid_gdf["junction_count"] = junction_density

grid_gdf["road_density_norm"] = grid_gdf["road_density_m"] / grid_gdf["road_density_m"].max()
grid_gdf["junction_norm"] = grid_gdf["junction_count"] / grid_gdf["junction_count"].max()
grid_gdf["congestion_score"] = 0.6 * grid_gdf["road_density_norm"] + 0.4 * grid_gdf["junction_norm"]

grid_gdf.drop(columns="geometry").to_csv("traffic_proxy_grid.csv", index=False)
print("stage 4")
def hourly_multiplier(hour):
    if 8 <= hour <= 10 or 18 <= hour <= 21:
        return 1.5   # peak
    elif 23 <= hour or hour <= 5:
        return 0.3   # night
    else:
        return 1.0   # normal

# usage when building features for a given timestamp:
all_hourly_rows = []
print("stage final")
for hour in range(24):
    multiplier = hourly_multiplier(hour)
    temp_df = grid_gdf.drop(columns="geometry").copy()
    temp_df["hour"] = hour
    temp_df["adjusted_congestion"] = temp_df["congestion_score"] * multiplier
    all_hourly_rows.append(temp_df)

hourly_congestion_df = pd.concat(all_hourly_rows, ignore_index=True)
hourly_congestion_df.to_csv("traffic_proxy_hourly.csv", index=False)
print(f"Saved {len(hourly_congestion_df)} rows (grid cells × 24 hours)")