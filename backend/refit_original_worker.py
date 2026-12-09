"""Isolated worker imports the exact archive's training and inference code.
Never accepts external pickles. Candidate uses A experience replay plus closed new data.
"""
import sys,json
from pathlib import Path
release,inp,out=map(Path,sys.argv[1:4])
sys.path.insert(0,str(release))
# Import verified, unmodified original classes and fit functions.
import frozen as f
import inference as engine
import build
import numpy as np
import pandas as pd
import joblib

def matrices(sample):
    x=sample["inputs"]
    d=pd.DataFrame(x["base"]);e=pd.DataFrame(x["ecmwf"]);g=pd.DataFrame(x["gefs"])
    schema=json.loads((release/"input_schema.json").read_text())
    t,B,X=f.feature_matrices(d[schema["base"]],e[schema["ecmwf"]],g[schema["gefs"]])
    assert t[-1]==pd.Timestamp(sample["issue_time"])
    return B,X,t

def evaluate_metrics(pred,times,labels,h,model):
    # Original metric definition, but use the current application's explicit undefined semantics.
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
    from backend.metrics import episode_metrics
    from backend.contracts import iso
    rows=pred[(pred.model==model)&(pred.horizon==h)].set_index("issue_time")
    return episode_metrics([(iso(t.to_pydatetime()),float(rows.loc[t,"p"]),bool(rows.loc[t,"alert"]),bool(y)) for t,y in zip(times,labels,strict=True)])

def guard(old,new):
    up=("precision","recall_issue","recall_episode","AP","score","tp")
    down=("Brier","fp")
    return old["n_episodes"]>=10 and all(old[k] is not None and new[k] is not None and new[k]>=old[k]-1e-12 for k in up) and all(old[k] is not None and new[k] is not None and new[k]<=old[k]+1e-12 for k in down)

def main():
    data=json.loads(inp.read_bytes());train=data["train"];val=data["validation"]
    d=f.load(release/"development_A.csv");e=pd.read_csv(release/"features_verified.csv");g=pd.read_csv(release/"gefs_verified.csv")
    ta,ba,xa=f.feature_matrices(d,e,g)
    cfg=json.loads((release/"policy.json").read_text());champion=joblib.load(release/"models.joblib");candidate=champion.copy()
    # Build each new row from its own as-recorded input prefix, not future records.
    train_m=[matrices(x) for x in train];valid_m=[matrices(x) for x in val]
    tt=ta.append(pd.DatetimeIndex([x[2][-1] for x in train_m]))
    assert tt.is_monotonic_increasing and not tt.has_duplicates
    for h in f.H:
        b=np.vstack([ba[h],*[v[0][h][-1:] for v in train_m]])
        x=np.vstack([xa[h],*[v[1][h][-1:] for v in train_m]])
        y=np.concatenate([d[f"y{h}"].to_numpy(),np.array([next(l["y"] for l in s["labels"] if l["horizon"]==h) for s in train],dtype=int)])
        rain=np.concatenate([d[f"observed_rain_next_{h}h"].to_numpy(),np.array([next(l["rain_mm"] for l in s["labels"] if l["horizon"]==h) for s in train])])
        kinds=set()
        for family in ("hybrid","lightgbm"):
            c=cfg[str(h)][family];kinds.add(c["branch"])
            if c["base"]:kinds.add(c["base"])
            if c["mode"]=="same":kinds.add(c["confirm"])
        for k in sorted(kinds):
            features=b if k in ("QSVC_GEFS","LightGBM_GEFS","LGBM_base") else x
            candidate[h,k]=f.train(k,features,y,tt,rain,h,np.arange(len(tt)),h if k in ("QSVC_GEFS","LightGBM_GEFS") else 72)
            print("ORIGINAL_REFIT",h,k,len(tt),flush=True)
    # Retention diagnostic over A (in-sample for champion and candidate); not independent.
    olda=engine.predict(champion,cfg,ta,ba,xa);newa=engine.predict(candidate,cfg,ta,ba,xa)
    # Re-evaluate each validation issue using exactly the prefix available at its recording.
    def predict_val(bundle):
        allrows=[]
        for B,X,t in valid_m:
            p=engine.predict(bundle,cfg,t,B,X)
            allrows.append(p[p.issue_time==t[-1]])
        return pd.concat(allrows,ignore_index=True)
    oldv=predict_val(champion);newv=predict_val(candidate);tv=pd.DatetimeIndex([m[2][-1] for m in valid_m])
    rows=[]
    for h in f.H:
        ys=[next(l["y"] for l in s["labels"] if l["horizon"]==h) for s in val]
        for m in ("lightgbm","hybrid"):
            ov=evaluate_metrics(oldv,tv,ys,h,m);nv=evaluate_metrics(newv,tv,ys,h,m)
            oa=evaluate_metrics(olda,ta,d[f"y{h}"].to_numpy(),h,m);na=evaluate_metrics(newa,ta,d[f"y{h}"].to_numpy(),h,m)
            passed=guard(ov,nv) and guard(oa,na) and nv["score"]>ov["score"]
            rows.append({"model":m,"horizon":h,"validation_baseline":ov,"validation_candidate":nv,"retention_baseline":oa,"retention_candidate":na,"pass":bool(passed)})
    passed=all(r["pass"] for r in rows)
    if passed:joblib.dump(candidate,out/"models.joblib",compress=3)
    (out/"report.json").write_text(json.dumps({"status":"SHADOW_CANDIDATE" if passed else "REJECTED","training_new":len(train),"training_A":len(ta),"validation_new":len(val),"results":rows,"promotion":False},allow_nan=False))
if __name__=="__main__":main()
