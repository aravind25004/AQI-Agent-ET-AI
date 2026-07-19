import warnings
warnings.filterwarnings("ignore")
import json,time,sys
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import timedelta
from tqdm import tqdm
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score,mean_squared_error
from sklearn.ensemble import RandomForestRegressor,ExtraTreesRegressor
try:
    from xgboost import XGBRegressor
    XGB_AVAILABLE=True
except:
    XGB_AVAILABLE=False
SCRIPT_DIR=Path(__file__).resolve().parent
PROJECT_ROOT=SCRIPT_DIR.parent
sys.path.insert(0,str(PROJECT_ROOT))
from config import MODEL_DATASET,SOURCE_WEIGHTS,TARGET_COLUMN,RANDOM_STATE,TEST_SIZE,SOURCE_GROUPS
FEATURE_CSV=SCRIPT_DIR/"feature_importance.csv"
MODEL_STATS=SCRIPT_DIR/"model_statistics.json"
IGNORE_COLUMNS=[TARGET_COLUMN,"latitude","longitude","datetime","date","location_name","country"]
EXCLUDE_FEATURES=["PM10","NO2","SO2","CO","O3"]
class Logger:
    def __init__(self):self.start=time.time()
    def line(self):print("="*70)
    def stage(self,no,msg):
        self.line()
        print(f"[{no}/7] {msg}")
        self.line()
    def log(self,msg):
        print(f"[{time.strftime('%H:%M:%S')}] {msg}")
    def done(self,start):
        print(f"Completed in {timedelta(seconds=int(time.time()-start))}")
    def total(self):
        self.line()
        print(f"TOTAL TIME : {timedelta(seconds=int(time.time()-self.start))}")
        self.line()
class SourceWeightTrainer:
    def __init__(self):
        self.log=Logger()
        self.df=None
        self.features=[]
        self.feature_table=None
        self.source_weights={}
        self.models={}
        self.importances={}
        self.model_scores={}
    def load_dataset(self):
        t=time.time()
        self.log.stage(1,"Loading Dataset")
        self.df=pd.read_parquet(MODEL_DATASET)
        fcols=self.df.select_dtypes(include="float").columns
        icols=self.df.select_dtypes(include="int").columns
        self.df[fcols]=self.df[fcols].astype("float32")
        self.df[icols]=self.df[icols].astype("int16")
        mem=self.df.memory_usage(deep=True).sum()/1024**2
        print(f"Rows           : {len(self.df):,}")
        print(f"Columns        : {len(self.df.columns)}")
        print(f"Memory Usage   : {mem:.2f} MB")
        self.log.done(t)

    def preprocess(self):
        t=time.time()
        self.log.stage(2,"Preprocessing Dataset")
        before=len(self.df)
        self.df=self.df.dropna(subset=[TARGET_COLUMN]).reset_index(drop=True)
        removed=before-len(self.df)
        numeric=self.df.select_dtypes(include=np.number).columns
        medians=self.df[numeric].median()
        self.df[numeric]=self.df[numeric].fillna(medians)
        self.features=[c for c in numeric if c not in IGNORE_COLUMNS and c not in EXCLUDE_FEATURES]
        self.X=self.df[self.features]
        self.y=self.df[TARGET_COLUMN]
        self.X_train,self.X_test,self.y_train,self.y_test=train_test_split(self.X,self.y,test_size=TEST_SIZE,random_state=RANDOM_STATE)
        print(f"Rows Removed   : {removed:,}")
        print(f"Training Rows  : {len(self.X_train):,}")
        print(f"Testing Rows   : {len(self.X_test):,}")
        print(f"Features       : {len(self.features)}")
        print(f"Excluded       : {', '.join(EXCLUDE_FEATURES)}")
        self.log.done(t)

    def dataset_report(self):
        self.log.stage(3,"Dataset Report")
        report=pd.DataFrame({
            "Missing":self.df.isna().sum(),
            "Dtype":self.df.dtypes.astype(str)
        })
        report=report[report["Missing"]>0]
        if len(report)==0:
            print("No Missing Values Remaining")
        else:
            print(report)
        print("\nTop Numerical Features")
        print(self.df[self.features].describe().T[["mean","std","min","max"]].head(10))
    def build_models(self):
        self.log.stage(4,"Initializing Models")
        self.models={
            "RandomForest":RandomForestRegressor(
                n_estimators=250,
                max_depth=20,
                min_samples_leaf=2,
                random_state=RANDOM_STATE,
                n_jobs=-1
            ),
            "ExtraTrees":ExtraTreesRegressor(
                n_estimators=300,
                max_depth=20,
                min_samples_leaf=2,
                random_state=RANDOM_STATE,
                n_jobs=-1
            )
        }
        if XGB_AVAILABLE:
            self.models["XGBoost"]=XGBRegressor(
                n_estimators=300,
                learning_rate=0.05,
                max_depth=8,
                subsample=0.8,
                colsample_bytree=0.8,
                objective="reg:squarederror",
                tree_method="hist",
                random_state=RANDOM_STATE,
                n_jobs=-1
            )
        print(f"Models Loaded : {len(self.models)}")
        print(" | ".join(self.models.keys()))

    def train_model(self,name,model):
        t=time.time()
        print("-"*70)
        print(f"Training : {name}")
        model.fit(self.X_train,self.y_train)
        pred=model.predict(self.X_test)
        r2=r2_score(self.y_test,pred)
        rmse=np.sqrt(mean_squared_error(self.y_test,pred))
        self.model_scores[name]=max(float(r2),0.001)
        self.importances[name]=model.feature_importances_
        print(f"R2 Score       : {r2:.5f}")
        print(f"RMSE           : {rmse:.5f}")
        print(f"Features Used  : {len(self.features)}")
        print(f"Train Time     : {timedelta(seconds=int(time.time()-t))}")

    def train_models(self):
        self.log.stage(5,"Training Models")
        overall=time.time()
        for name,model in self.models.items():
            self.train_model(name,model)
        print("-"*70)
        print("Model Comparison")
        compare=pd.DataFrame({
            "Model":list(self.model_scores.keys()),
            "R2 Score":[round(v,5) for v in self.model_scores.values()]
        }).sort_values("R2 Score",ascending=False).reset_index(drop=True)
        print(compare.to_string(index=False))
        best=compare.iloc[0]
        print("-"*70)
        print(f"Best Model     : {best['Model']}")
        print(f"Best R2        : {best['R2 Score']:.5f}")
        print(f"Total Training : {timedelta(seconds=int(time.time()-overall))}")

    def build_feature_table(self):
        t=time.time()
        self.log.stage(6,"Building Feature Importance")
        table=pd.DataFrame({"Feature":self.features})
        total=sum(self.model_scores.values())
        weighted=np.zeros(len(self.features),dtype=np.float32)
        for name in self.models:
            table[name]=self.importances[name]
            weighted+=self.importances[name]*(self.model_scores[name]/total)
        table["Average"]=weighted
        table=table.sort_values("Average",ascending=False,ignore_index=True)
        table["Rank"]=np.arange(1,len(table)+1)
        cols=["Rank","Feature"]+list(self.models.keys())+["Average"]
        self.feature_table=table[cols]
        print("\nTop 20 Features")
        print(self.feature_table.head(20).to_string(index=False))
        self.log.done(t)

    def save_feature_table(self):
        self.feature_table.to_csv(FEATURE_CSV,index=False,float_format="%.6f")
        print(f"\nSaved : {FEATURE_CSV.name}")

    def save_statistics(self):
        total=sum(self.model_scores.values())
        stats={
            "Dataset":{
                "Rows":int(len(self.df)),
                "Features":len(self.features)
            },
            "Models":{
                name:{
                    "R2":round(float(score),6),
                    "Weight":round(float(score/total),6)
                }
                for name,score in self.model_scores.items()
            }
        }
        with open(MODEL_STATS,"w") as f:
            json.dump(stats,f,indent=4)
        print(f"Saved : {MODEL_STATS.name}")

    def build_source_weights(self):
        weights={}
        lookup=self.feature_table.set_index("Feature")["Average"].to_dict()
        for source,features in SOURCE_GROUPS.items():
            values={f:lookup[f] for f in features if f in lookup}
            s=sum(values.values())
            if s>0:
                values={k:round(v/s,6) for k,v in values.items()}
            weights[source]=dict(sorted(values.items(),key=lambda x:x[1],reverse=True))
        self.source_weights=weights

    def save_source_weights(self):
        with open(SOURCE_WEIGHTS,"w") as f:
            json.dump(self.source_weights,f,indent=4)
        print(f"Saved : {Path(SOURCE_WEIGHTS).name}")

    def summary(self):
        self.log.stage(7,"Training Summary")
        print("\nTop 10 Features")
        print(self.feature_table[["Rank","Feature","Average"]].head(10).to_string(index=False))
        print("\nSource Contributions")
        for source,features in self.source_weights.items():
            print(f"\n{source}")
            if not features:
                print("  No mapped features")
                continue
            for f,v in features.items():
                print(f"  {f:<25}{v:.4f}")
        print("\nGenerated Files")
        print(f"✓ {FEATURE_CSV.name}")
        print(f"✓ {MODEL_STATS.name}")
        print(f"✓ {Path(SOURCE_WEIGHTS).name}")

    def run(self):
        try:
            self.load_dataset()
            self.preprocess()
            self.dataset_report()
            self.build_models()
            self.train_models()
            self.build_feature_table()
            self.save_feature_table()
            self.save_statistics()
            self.build_source_weights()
            self.save_source_weights()
            self.summary()
            self.log.total()
        except KeyboardInterrupt:
            print("\nTraining Interrupted By User")
        except Exception as e:
            print("\nTraining Failed")
            print(type(e).__name__,":",e)
            raise
if __name__=="__main__":
    SourceWeightTrainer().run()