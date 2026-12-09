"""Read-only acceptance of actual stored input receipts plus archived-A training smoke."""
import argparse,json,subprocess,sys,tempfile,os
from datetime import datetime,timezone
from pathlib import Path
from .archive import verified_release
from .contracts import iso
from .runtime_profile import PORTABLE_ENV
from .rolling_evaluation import canonical_issues
from .refit_dataset import reconstruct,collect
from .inference import _validate_inputs,_invoke_verified_release,compare_predictions

def main():
    import pandas as pd
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True);a=p.parse_args()
    root=Path(a.data_dir);now=iso(datetime.now(timezone.utc))
    attempts,first=canonical_issues(root,now)
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);verified_release(tmp/"verified");release=tmp/"verified/release"
        schema=json.loads((release/"input_schema.json").read_bytes())
        for o in attempts:
            x=reconstruct(root,o)
            frames=_validate_inputs(*[pd.DataFrame(x[k],columns=schema[k]) for k in ("base","ecmwf","gefs")],schema,historical_archive=True)
            pred=_invoke_verified_release(tmp,release,frames)
            selected=pred[pd.to_datetime(pred.issue_time,utc=True,format="mixed")==pd.Timestamp(o["valid_start"])]
            expected=pd.DataFrame([{"issue_time":o["valid_start"],**r} for r in o["frozen_preview"]["rows"]])
            print("RECORDED_FEATURE_PARITY",o["valid_start"],json.dumps(compare_predictions(selected,expected)),flush=True)
        print("REAL_INPUT_RECONSTRUCTION",len(attempts),"DISTINCT",len(first),"COMPLETE_LABELLED",len(collect(root,now)),flush=True)
        # Exercise original classifier and QBM/QSVC training on A only, without
        # retaining weights or claiming performance on independent new samples.
        code="""from frozen import *
import json
d=load('development_A.csv');f=pd.read_csv('features_verified.csv');g=pd.read_csv('gefs_verified.csv');t,B,X=feature_matrices(d,f,g);cfg=json.load(open('policy.json'))
h=24;a=np.arange(len(t));y=d['y24'].to_numpy();rain=d['observed_rain_next_24h'].to_numpy()
for k in sorted({cfg['24']['lightgbm']['branch'],cfg['24']['hybrid']['branch'],cfg['24']['hybrid']['base'],cfg['24']['hybrid']['confirm']}):
 x=B[h] if k=='QSVC_GEFS' else X[h]
 model=train(k,x,y,t,rain,h,a,h if k=='QSVC_GEFS' else 72)
 p=model.predict(x[-10:]);assert np.isfinite(p).all() and ((p>=0)&(p<=1)).all()
 print('ORIGINAL_TRAIN_SMOKE',k,type(model.branch.model).__name__,len(a),flush=True)
"""
        subprocess.run([sys.executable,"-c",code],cwd=release,env={**os.environ,**PORTABLE_ENV},timeout=1200,check=True)
if __name__=="__main__":main()
