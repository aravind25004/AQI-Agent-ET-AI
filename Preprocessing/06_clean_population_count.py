import pandas as pd
from config import *
from utils import *

def main():
    print("\nReading Population Count Dataset...")
    df=pd.read_csv(POPULATION_COUNT_FILE,low_memory=False)

    df=remove_duplicates(df)

    df=df[['latitude','longitude','population_count']]

    df=df.dropna()

    df=df[df['population_count']>=0]

    df['latitude']=df['latitude'].astype('float32').round(6)
    df['longitude']=df['longitude'].astype('float32').round(6)
    df['population_count']=df['population_count'].astype('float32')

    df=optimize_dataframe(df)

    dataframe_info(df,"Cleaned Population Count")

    save_parquet(df,POPULATION_COUNT_CLEAN)

    clean_memory()

    print("\nPopulation Count preprocessing completed successfully.")

if __name__=="__main__":
    main()