import pandas as pd
from config import *
from utils import *

def clean_month(file):
    print(f"\nReading : {file.name}")
    df=pd.read_csv(file,low_memory=False)
    df=df[['datetime','latitude','longitude','parameter','value','unit','location_name','country']]
    df=remove_duplicates(df)
    df=df.dropna(subset=['datetime','latitude','longitude','parameter','value'])
    df['datetime']=pd.to_datetime(df['datetime'],utc=True,errors='coerce')
    df=df.dropna(subset=['datetime'])
    df['parameter']=df['parameter'].str.lower().str.strip()
    df=df[df['parameter'].isin(POLLUTANTS)]
    df=df[df['value']>=0]
    df['year']=df['datetime'].dt.year
    df['month']=df['datetime'].dt.month
    df['day']=df['datetime'].dt.day
    df['hour']=df['datetime'].dt.hour
    df['date']=df['datetime'].dt.floor("D")
    return optimize_dataframe(df)

def main():
    data=[]
    for file in OPENAQ_FILES:
        data.append(clean_month(file))
    print("\nMerging Monthly Data...")
    df=pd.concat(data,ignore_index=True)
    clean_memory()
    print("Creating Pollutant Columns...")
    df=df.pivot_table(index=['datetime','date','year','month','day','hour','latitude','longitude','location_name','country'],columns='parameter',values='value',aggfunc='mean').reset_index()
    df.columns.name=None
    for pollutant in ['pm25','pm10','co','no2','so2','o3']:
        if pollutant not in df.columns:
            df[pollutant]=pd.NA
    df.rename(columns={'pm25':'PM25','pm10':'PM10','co':'CO','no2':'NO2','so2':'SO2','o3':'O3'},inplace=True)
    df=optimize_dataframe(df)
    dataframe_info(df,"Cleaned OpenAQ")
    save_parquet(df,OPENAQ_CLEAN)
    print("\nOpenAQ preprocessing completed successfully.")

if __name__=="__main__":
    main()