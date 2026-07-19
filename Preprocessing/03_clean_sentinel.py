import json
import pandas as pd
from tqdm import tqdm
from config import *
from utils import *

CHUNK_SIZE=100000

def extract_centroid(geo):
    try:
        coords=json.loads(geo)["coordinates"][0][:-1]
        lon=sum(p[0] for p in coords)/len(coords)
        lat=sum(p[1] for p in coords)/len(coords)
        return lat,lon
    except:
        return None,None

def process_chunk(chunk):
    latitudes=[]
    longitudes=[]
    for geo in chunk[".geo"]:
        lat,lon=extract_centroid(geo)
        latitudes.append(lat)
        longitudes.append(lon)
    chunk["latitude"]=latitudes
    chunk["longitude"]=longitudes
    chunk.drop(columns=[".geo","system:index"],inplace=True,errors="ignore")
    chunk.rename(columns={
        "CO_column_number_density":"CO_satellite",
        "O3_column_number_density":"O3_satellite",
        "absorbing_aerosol_index":"Aerosol_Index"
    },inplace=True)
    chunk["date"]=pd.to_datetime(chunk["date"])
    chunk=chunk.dropna(subset=["latitude","longitude"])
    chunk["latitude"]=chunk["latitude"].astype("float32").round(6)
    chunk["longitude"]=chunk["longitude"].astype("float32").round(6)
    chunk=optimize_dataframe(chunk)
    return chunk

def main():
    print("\nReading Sentinel Dataset...")
    total_rows=sum(1 for _ in open(SENTINEL_FILE))-1
    total_chunks=(total_rows//CHUNK_SIZE)+1
    dfs=[]
    reader=pd.read_csv(SENTINEL_FILE,chunksize=CHUNK_SIZE,low_memory=False)
    for chunk in tqdm(reader,total=total_chunks,desc="Processing Sentinel"):
        dfs.append(process_chunk(chunk))
    print("\nMerging Chunks...")
    df=pd.concat(dfs,ignore_index=True)
    dataframe_info(df,"Cleaned Sentinel")
    save_parquet(df,SENTINEL_CLEAN)
    clean_memory()
    print("\nSentinel preprocessing completed successfully.")

if __name__=="__main__":
    main()