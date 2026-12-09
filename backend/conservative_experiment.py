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
from backend.conservative_updates import update_bundle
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
    def train(ix,s):
        a=np.array(ix,dtype=int)
        train_t=ta.append(t[a])
        BB={h:np.vstack([ba[h],B[h][a]]) for h in HORIZONS}
        XX={h:np.vstack([xa[h],X[h][a]]) for h in HORIZONS}
        yy={h:(np.concatenate([d[f"y{h}"].to_numpy(),labels(h,a,"y").astype(int)]),np.concatenate([d[f"observed_rain_next_{h}h"].to_numpy(),labels(h,a,"rain_mm")])) for h in HORIZONS}
        return update_bundle(f,champion,policy,train_t,BB,XX,yy,len(ta),s,cfg["max_probability_delta"])
    folds=[]
    for i,start in enumerate(cfg["fold_starts"]):
        end=cfg["fold_starts"][i+1] if i+1<len(cfg["fold_starts"]) else cfg["development_end_exclusive"]
        a=[j for j in complete if utc(rows[j]["issue_time"])+timedelta(hours=cfg["embargo_hours"],days=cfg["assumed_delay_days"])<=utc(start)]
        v=[j for j in complete if utc(start)<=utc(rows[j]["issue_time"])<utc(end)]
        if not a or not v:raise ValueError("empty fold")
        folds.append((a,np.array(v,dtype=int),start,end))
    reports=[];accepted=[]
    for strength in cfg["strengths"]:
        pairs={k:[[],[]] for k in keys};retention=[];audits=[]
        for a,v,start,end in folds:
            candidate,audit=train(a,strength);audits.extend(audit)
            npred=engine.predict(candidate,policy,t,B,X);na=engine.predict(candidate,policy,ta,ba,xa)
            for m,h in keys:
                ya=d[f"y{h}"].to_numpy();yv=labels(h,v,"y")
                # First August issue has 123 prior rows, beyond original warmup.
                if v[0]<112:raise ValueError("validation warmup")
                p0=episode_metrics(timed(oa,ta,ya,h,m));p1=episode_metrics(timed(na,ta,ya,h,m))
                retention.append({"fold":start,"model":m,"horizon":h,"baseline":p0,"candidate":p1,**gate(p0,p1)})
                pairs[m,h][0].extend(timed(old,t[v],yv,h,m));pairs[m,h][1].extend(timed(npred,t[v],yv,h,m))
        results=[]
        for m,h in keys:
            a,b=pairs[m,h];p0=episode_metrics(a);p1=episode_metrics(b)
            results.append({"model":m,"horizon":h,"baseline":p0,"candidate":p1,**gate(p0,p1,True)})
        passed=all(x["pass"] for x in retention+results) and all(x["within_bound"] for x in audits) and any(x["improved"] for x in results)
        # Fit once on all development data only for a passing strength, then recheck A.
        final_retention=[];final_audit=[]
        if passed:
            candidate,final_audit=train(complete,strength);na=engine.predict(candidate,policy,ta,ba,xa)
            for m,h in keys:
                ya=d[f"y{h}"].to_numpy()
                p0=episode_metrics(timed(oa,ta,ya,h,m));p1=episode_metrics(timed(na,ta,ya,h,m))
                final_retention.append({"model":m,"horizon":h,"baseline":p0,"candidate":p1,**gate(p0,p1)})
            passed=all(x["pass"] for x in final_retention) and all(x["within_bound"] for x in final_audit) and any(x["changed"] for x in final_audit if x["branch"].startswith("LGBM")) and any(x["changed"] for x in final_audit if x["branch"].startswith("QBM") or x["branch"]=="quantum_episode_net")
            if passed:
                out.mkdir(parents=True,exist_ok=True)
                p=out/(strength["name"]+".joblib");joblib.dump(candidate,p,compress=3)
                accepted.append({"strength":strength["name"],"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
        report={"strength":strength,"development":results,"retention":retention,"branch_audit":audits,"final_retention":final_retention,"final_audit":final_audit,"pass":bool(passed)}
        reports.append(report)
        print("CONSERVATIVE_TRIAL",strength["name"],"pass",passed,"dev_pass",sum(x["pass"] for x in results),"retention_pass",sum(x["pass"] for x in retention),"bounded",sum(x["within_bound"] for x in audits),"/",len(audits),flush=True)
    result={"method":cfg["method"],"config_sha256":digest(cfg),"archive_sha256":CONFIG["archive_sha256"],"shards":manifest,"development_issues":len(complete),"folds":[{"start":s,"end":e,"train":len(a),"validation":len(v)} for a,v,s,e in folds],"trials":reports,"accepted":accepted,"status":"DEVELOPMENT_CANDIDATE_ONLY" if accepted else "NO_CONSERVATIVE_CANDIDATE","promotion":False,"holdout_read":False}
    out.mkdir(parents=True,exist_ok=True);(out/"report.json").write_bytes(canonical(result)+b"\n")
    print("CONSERVATIVE_RESULT",json.dumps(result,allow_nan=False),flush=True)
if __name__=="__main__":main()
