import requests
import pandas as pd
from tqdm import tqdm
import os


# =====================================================
# SETTINGS
# =====================================================

START_DATE = "2025-01-01"
END_DATE   = "2025-03-31"


OUTPUT = "India_weather_2025_Jan_Mar.csv"


# =====================================================
# INDIA 10 KM GRID
# Same as Sentinel grid
# =====================================================

latitudes = []
longitudes = []


# Approx 10 km spacing
# 0.09 degree ≈ 10 km

for lat in range(6,39):
    for lon in range(68,99):

        latitudes.append(
            round(lat + 0.045,3)
        )

        longitudes.append(
            round(lon + 0.045,3)
        )



grid = pd.DataFrame(
    {
        "latitude":latitudes,
        "longitude":longitudes
    }
)


print(
    "Grid points:",
    len(grid)
)



# =====================================================
# OPEN METEO FUNCTION
# =====================================================


def get_weather(lat,lon):


    url = "https://archive-api.open-meteo.com/v1/archive"


    params = {

        "latitude":lat,

        "longitude":lon,

        "start_date":START_DATE,

        "end_date":END_DATE,


        "daily":[

            "temperature_2m_mean",

            "relative_humidity_2m_mean",

            "wind_speed_10m_mean",

            "wind_direction_10m_dominant",

            "precipitation_sum",

            "surface_pressure_mean"

        ],


        "timezone":"Asia/Kolkata"

    }


    r=requests.get(
        url,
        params=params,
        timeout=60
    )


    data=r.json()



    if "daily" not in data:

        return []



    daily=data["daily"]


    rows=[]


    for i,date in enumerate(
        daily["time"]
    ):


        rows.append(

        {

        "date":date,

        "latitude":lat,

        "longitude":lon,


        "temperature":
        daily[
        "temperature_2m_mean"
        ][i],


        "humidity":
        daily[
        "relative_humidity_2m_mean"
        ][i],


        "wind_speed":
        daily[
        "wind_speed_10m_mean"
        ][i],


        "wind_direction":
        daily[
        "wind_direction_10m_dominant"
        ][i],


        "rainfall":
        daily[
        "precipitation_sum"
        ][i],


        "surface_pressure":
        daily[
        "surface_pressure_mean"
        ][i]

        }

        )


    return rows





# =====================================================
# DOWNLOAD
# =====================================================


all_rows=[]


for _,row in tqdm(
    grid.iterrows(),
    total=len(grid)
):


    result=get_weather(

        row.latitude,

        row.longitude

    )


    all_rows.extend(
        result
    )




# =====================================================
# SAVE
# =====================================================


df=pd.DataFrame(
    all_rows
)


df.to_csv(
    OUTPUT,
    index=False
)



print("====================")
print("COMPLETED")
print(OUTPUT)
print(df.shape)
print("====================")