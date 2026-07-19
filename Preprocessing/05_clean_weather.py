import pandas as pd
from config import *
from utils import *

def main():
    print("\nReading Weather Dataset...")
    df=pd.read_csv(WEATHER_FILE,low_memory=False)

    df=remove_duplicates(df)

    df=convert_datetime(df,'date')

    df=df[['date','latitude','longitude','temperature','humidity','wind_speed','wind_direction','rainfall','surface_pressure']]

    df=df.dropna(subset=['date','latitude','longitude'])

    df=df[(df['humidity']>=0)&(df['humidity']<=100)]
    df=df[df['wind_speed']>=0]
    df=df[df['surface_pressure']>0]
    df=df[df['rainfall']>=0]

    df['latitude']=df['latitude'].astype('float32').round(6)
    df['longitude']=df['longitude'].astype('float32').round(6)

    float_cols=['temperature','humidity','wind_speed','wind_direction','rainfall','surface_pressure']

    for col in float_cols:
        df[col]=pd.to_numeric(df[col],errors='coerce').astype('float32')

    df=optimize_dataframe(df)

    dataframe_info(df,"Cleaned Weather")

    save_parquet(df,WEATHER_CLEAN)

    clean_memory()

    print("\nWeather preprocessing completed successfully.")

if __name__=="__main__":
    main()