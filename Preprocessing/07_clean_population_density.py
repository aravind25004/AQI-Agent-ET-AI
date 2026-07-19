import pandas as pd
from config import *
from utils import *

def main():
    print("\nReading Population Density Dataset...")
    df=pd.read_csv(POPULATION_DENSITY_FILE,low_memory=False)

    df=remove_duplicates(df)

    df=df[['latitude','longitude','population_density']]

    df=df.dropna()

    df=df[df['population_density']>=0]

    df['latitude']=df['latitude'].astype('float32').round(6)
    df['longitude']=df['longitude'].astype('float32').round(6)
    df['population_density']=df['population_density'].astype('float32')

    df=optimize_dataframe(df)

    dataframe_info(df,"Cleaned Population Density")

    save_parquet(df,POPULATION_DENSITY_CLEAN)

    clean_memory()

    print("\nPopulation Density preprocessing completed successfully.")

if __name__=="__main__":
    main()