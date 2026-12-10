"""Development-only conservative training experiment. Never read Oct/Nov outcomes.
Reuse verified successful archive artifacts without network acquisition.
"""
import json,sys,hashlib,gzip
from pathlib import Path
from datetime import timedelta
release,src,out=(Path(x).resolve() for x in sys.argv[1:4])
repo=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(repo));sys.path.insert(0,str(release))
import frozen as f
import inference as engine
import numpy as np
import pandas as pd
import joblib
from backend.contracts import utc,iso,canonical,digest,HORIZONS
from backend.metrics import episode_metrics
from backend.inference import _validate_inputs
from backend.labels import validate_label
from backend.archive import CONFIG
from backend.brier_updates import select,METHOD
cfg=json.loads((repo/"config/conservative-refit.json").read_text())
policy=json.loads((release/"policy.json").read_text())
schema=json.loads((release/"input_schema.json").read_text())
prior=json.loads((repo/"docs/accelerated-retro-result-20261209.json").read_text())["report"]

def load():
    rows=[];manifest=[]
    for month in cfg["development_shards"]:
        if month in cfg["holdout_forbidden"]:raise ValueError("holdout access prohibited")
        p=src/("retro-"+month)/"shard.json";d=json.loads(p.read_bytes())
        expected=next(x for x in prior["shards"] if x["month"]==month)
        if digest(d)!=expected["sha256"]:raise ValueError("archive shard differs from original experiment")
        for x in d["items"]:
            if x["issue_time"][:7]!=month or utc(x["issue_time"])>=utc(cfg["development_end_exclusive"]):raise ValueError("holdout access prohibited")
            for receipt in x["receipts"]+([x["label_receipt"]] if "label_receipt" in x else []):
                q=Path(receipt["raw_file"])
                if q.is_absolute() or ".." in q.parts or q.parts[0]!="raw":raise ValueError("raw path")
                raw=gzip.decompress((p.parent/q).read_bytes())
                if hashlib.sha256(raw).hexdigest()!=receipt["original_sha256"] or len(raw)!=receipt["bytes"]:raise ValueError("receipt mismatch")
            for l in x.get("labels",[]):validate_label(l)
            rows.append(x)
        manifest.append(expected)
    rows.sort(key=lambda x:x["issue_time"])
    if len({x["issue_time"] for x in rows})!=len(rows):raise ValueError("duplicate issue")
    return rows,manifest

UP=("precision","recall_issue","recall_episode","AP","score","tp")
DOWN=("Brier","fp")
def gate(a,b,require_sample=False):
    adequate=(a["n_evaluated"]>=cfg["minimum_pairs"] and min(a["n_positive"],a["n_evaluated"]-a["n_positive"])>=cfg["minimum_positives"] and a["n_episodes"]>=cfg["minimum_episodes"]) if require_sample else True
    defined=all(a[k] is not None and b[k] is not None for k in UP+DOWN)
    nondegrade=defined and all(b[k]>=a[k]-1e-12 for k in UP) and all(b[k]<=a[k]+1e-12 for k in DOWN)
    return {"adequate":adequate,"no_degradation":bool(nondegrade),"improved":bool(defined and b["score"]>a["score"]+1e-12),"pass":bool(adequate and nondegrade)}
def timed(pred,times,ys,h,m):
    r=pred[(pred.model==m)&(pred.horizon==h)].set_index("issue_time")
    return [(iso(t.to_pydatetime()),float(r.loc[t,"p"]),bool(r.loc[t,"alert"]),bool(y)) for t,y in zip(times,ys,strict=True)]
def main():
    rows,manifest=load()
    df=pd.DataFrame([x["base"] for x in rows],columns=schema["base"]);ec=pd.DataFrame([r for x in rows for r in x["ecmwf"]],columns=schema["ecmwf"]);ge=pd.DataFrame([r for x in rows for r in x["gefs"]],columns=schema["gefs"])
    t,B,X=f.feature_matrices(*_validate_inputs(df,ec,ge,schema,historical_archive=True))
    d=f.load(release/"development_A.csv");ef=pd.read_csv(release/"features_verified.csv");gf=pd.read_csv(release/"gefs_verified.csv")
    ta,ba,xa=f.feature_matrices(d,ef,gf)
    if t[0]<=ta[-1]:raise ValueError("A overlap")
    champion=joblib.load(release/"models.joblib")
    oa=engine.predict(champion,policy,ta,ba,xa)
    old=engine.predict(champion,policy,t,B,X)
    keys=[(m,h) for h in HORIZONS for m in ("lightgbm","hybrid")]
    complete=[i for i,x in enumerate(rows) if len(x.get("labels",[]))==3]
    def labels(h,ix,key):return np.array([next(l[key] for l in rows[i]["labels"] if l["horizon"]==h) for i in ix])
    def train(ix):
        a=np.array(ix,dtype=int)
        return select(engine,champion,policy,ta,ba,xa,{h:d[f"y{h}"].to_numpy(dtype=int) for h in HORIZONS},t[a],{h:B[h][a] for h in HORIZONS},{h:X[h][a] for h in HORIZONS},{h:labels(h,a,"y").astype(int) for h in HORIZONS})
    folds=[]
    for i,start in enumerate(cfg["fold_starts"]):
        end=cfg["fold_starts"][i+1] if i+1<len(cfg["fold_starts"]) else cfg["development_end_exclusive"]
        a=[j for j in complete if utc(rows[j]["issue_time"])+timedelta(hours=cfg["embargo_hours"],days=cfg["assumed_delay_days"])<=utc(start)]
        v=[j for j in complete if utc(start)<=utc(rows[j]["issue_time"])<utc(end)]
        if not a or not v:raise ValueError("empty fold")
        folds.append((a,np.array(v,dtype=int),start,end))
    reports=[]
    for a,v,start,end in folds:
        candidate,trials=train(a)
        rows_out=[]
        if candidate is not None:
            npred=engine.predict(candidate,policy,t,B,X)
            for m,h in keys:
                yv=labels(h,v,"y")
                p0=episode_metrics(timed(old,t[v],yv,h,m));p1=episode_metrics(timed(npred,t[v],yv,h,m))
                rows_out.append({"model":m,"horizon":h,"baseline":p0,"candidate":p1,**gate(p0,p1,True)})
        reports.append({"start":start,"end":end,"train":len(a),"validation":len(v),"selected":candidate is not None,"training_trials":trials,"development_results":rows_out})
        print("BRIER_DEVELOPMENT_FOLD",start,"selected",candidate is not None,"train_trials",len(trials),"validation_pass",sum(x["pass"] for x in rows_out),flush=True)
    result={"method":METHOD,"status":"DEVELOPMENT_DIAGNOSTIC_ONLY","holdout_read":False,"promotion":False,"development_issues":len(complete),"shards":manifest,"folds":reports}
    out.mkdir(parents=True,exist_ok=True);(out/"report.json").write_bytes(canonical(result)+b"\n")
    print("BRIER_RESULT",json.dumps(result,allow_nan=False),flush=True)
if __name__=="__main__":main()
