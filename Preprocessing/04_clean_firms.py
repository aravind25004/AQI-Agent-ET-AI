import pandas as pd
from config import *
from utils import *

def main():
    print("\nReading NASA FIRMS Dataset...")
    df=pd.read_csv(NASA_FIRM_FILE,low_memory=False)

    df=df[['latitude','longitude','brightness','frp','confidence','acq_date','acq_time']]

    df=remove_duplicates(df)

    df=convert_datetime(df,'acq_date')

    df['acq_time']=df['acq_time'].astype(str).str.zfill(4)
    df['hour']=df['acq_time'].str[:2].astype('int8')
    df['minute']=df['acq_time'].str[2:].astype('int8')

    df.rename(columns={'acq_date':'date','brightness':'Brightness','frp':'FRP','confidence':'Confidence'},inplace=True)

    df=df.drop(columns=['acq_time'])

    df=df[df['Brightness']>0]
    df=df[df['FRP']>=0]

    df['latitude']=df['latitude'].astype('float32').round(6)
    df['longitude']=df['longitude'].astype('float32').round(6)
    df['Brightness']=df['Brightness'].astype('float32')
    df['FRP']=df['FRP'].astype('float32')

    if df['Confidence'].dtype==object:
        df['Confidence']=df['Confidence'].replace({'l':25,'n':50,'h':100})
    df['Confidence']=pd.to_numeric(df['Confidence'],errors='coerce').astype('float32')

    df=optimize_dataframe(df)

    dataframe_info(df,"Cleaned NASA FIRMS")

    save_parquet(df,FIRMS_CLEAN)

    clean_memory()

    print("\nNASA FIRMS preprocessing completed successfully.")

if __name__=="__main__":
    main()