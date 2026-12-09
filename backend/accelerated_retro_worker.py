"""Isolated exploratory refit on real post-A archive; no live artifact/promotion."""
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
cfg=json.loads((repo/"config/accelerated-retro.json").read_text())
policy=json.loads((release/"policy.json").read_text())
schema=json.loads((release/"input_schema.json").read_text())

def load():
    allrows=[];manifest=[]
    for month in cfg["shards"]:
        p=src/("retro-"+month)/"shard.json";doc=json.loads(p.read_bytes())
        if doc["cohort"]!=cfg["cohort_id"] or doc["month"]!=month or doc["origin"]!=cfg["origin"] or doc["complete"]/doc["expected"]<cfg["minimum_coverage"]:raise ValueError("shard contract")
        for x in doc["items"]:
            t=utc(x["issue_time"])
            if x["issue_time"][:7]!=month:raise ValueError("shard date")
            for receipt in x["receipts"]+([x["label_receipt"]] if "label_receipt" in x else []):
                q=Path(receipt["raw_file"])
                if q.is_absolute() or ".." in q.parts or q.parts[0]!="raw":raise ValueError("raw path")
                raw=gzip.decompress((p.parent/q).read_bytes())
                if hashlib.sha256(raw).hexdigest()!=receipt["original_sha256"] or len(raw)!=receipt["bytes"] or receipt["publication_verified"] is not False:raise ValueError("receipt mismatch")
            for l in x.get("labels",[]):
                validate_label(l)
                if l["issue_time"]!=x["issue_time"] or l["source"]!="ERA5-Land" or utc(l["available_at"])<=t+timedelta(hours=l["horizon"]):raise ValueError("label timing")
            allrows.append(x)
        manifest.append({"month":month,"sha256":digest(doc),"expected":doc["expected"],"features":doc["features"],"complete":doc["complete"]})
    allrows.sort(key=lambda x:x["issue_time"])
    if len({x["issue_time"] for x in allrows})!=len(allrows):raise ValueError("duplicate archive issue")
    return allrows,manifest

def metrics(pred,times,ys,h,model):
    p=pred[(pred.model==model)&(pred.horizon==h)].set_index("issue_time")
    return episode_metrics([(iso(t.to_pydatetime()),float(p.loc[t,"p"]),bool(p.loc[t,"alert"]),bool(y)) for t,y in zip(times,ys,strict=True)])
def safe_gate(a,b):
    up=("precision","recall_issue","recall_episode","AP","score","tp");down=("Brier","fp")
    return a["n_episodes"]>=cfg["minimum_validation_episodes"] and all(a[k] is not None and b[k] is not None and b[k]>=a[k]-1e-12 for k in up) and all(a[k] is not None and b[k] is not None and b[k]<=a[k]+1e-12 for k in down)

def main():
    samples,manifest=load()
    cutoff=utc(cfg["validation_start"])
    # Prespecified hypothetical information cutoff for archive simulation only.
    # Actual historical retrieval occurred now and is never called contemporaneous.
    train=[i for i,x in enumerate(samples) if len(x.get("labels",[]))==3 and utc(x["issue_time"])+timedelta(hours=cfg["embargo_hours"],days=cfg["assumed_label_latency_days"])<=cutoff]
    val=[i for i,x in enumerate(samples) if len(x.get("labels",[]))==3 and utc(x["issue_time"])>=cutoff]
    a=np.array(train,dtype=int);v=np.array(val,dtype=int)
    if len(a)<cfg["train_min"] or len(v)<cfg["validation_min"]:raise ValueError("insufficient complete retrospective samples")
    df=pd.DataFrame([x["base"] for x in samples],columns=schema["base"]);ec=pd.DataFrame([r for x in samples for r in x["ecmwf"]],columns=schema["ecmwf"]);ge=pd.DataFrame([r for x in samples for r in x["gefs"]],columns=schema["gefs"])
    frames=_validate_inputs(df,ec,ge,schema,historical_archive=True);t,B,X=f.feature_matrices(*frames)
    d=f.load(release/"development_A.csv");ef=pd.read_csv(release/"features_verified.csv");gf=pd.read_csv(release/"gefs_verified.csv");ta,ba,xa=f.feature_matrices(d,ef,gf)
    if t[0]<=ta[-1]:raise ValueError("overlaps original A")
    champion=joblib.load(release/"models.joblib");candidate=champion.copy()
    tr_t=ta.append(t[a])
    counts=[]
    for h in HORIZONS:
        def y(i):return next(l["y"] for l in samples[i]["labels"] if l["horizon"]==h)
        def rain(i):return next(l["rain_mm"] for l in samples[i]["labels"] if l["horizon"]==h)
        yt=np.array([y(i) for i in a],dtype=int);yv=np.array([y(i) for i in v],dtype=int)
        counts.append({"horizon":h,"train_positive":int(yt.sum()),"validation_positive":int(yv.sum())})
        if min(yt.sum(),len(yt)-yt.sum())<cfg["minimum_train_events"] or min(yv.sum(),len(yv)-yv.sum())<cfg["minimum_validation_events"]:
            print("RETRO_EVENT_INSUFFICIENCY",h,counts[-1],flush=True)
    # Train exact original branches once. Even if class counts are insufficient for
    # acceptance, the actual refit is useful engineering evidence, never promotion.
    for h in HORIZONS:
        ynew=np.array([next(l["y"] for l in samples[i]["labels"] if l["horizon"]==h) for i in a],dtype=int)
        rainnew=np.array([next(l["rain_mm"] for l in samples[i]["labels"] if l["horizon"]==h) for i in a])
        y=np.concatenate([d[f"y{h}"].to_numpy(),ynew]);rain=np.concatenate([d[f"observed_rain_next_{h}h"].to_numpy(),rainnew]);kinds=set()
        for family in ("hybrid","lightgbm"):
            c=policy[str(h)][family];kinds.add(c["branch"])
            if c["base"]:kinds.add(c["base"])
            if c["mode"]=="same":kinds.add(c["confirm"])
        for k in sorted(kinds):
            xx=np.vstack([ba[h],B[h][a]]) if k in ("QSVC_GEFS","LightGBM_GEFS","LGBM_base") else np.vstack([xa[h],X[h][a]])
            candidate[h,k]=f.train(k,xx,y,tr_t,rain,h,np.arange(len(tr_t)),h if k in ("QSVC_GEFS","LightGBM_GEFS") else 72)
            print("RETRO_ORIGINAL_REFIT",h,k,len(tr_t),flush=True)
    # Models fit solely on A plus train rows. Rank and cooldown evaluated with
    # full chronological feature prefix; policies never tuned to validation.
    old=engine.predict(champion,policy,t,B,X);new=engine.predict(candidate,policy,t,B,X)
    oa=engine.predict(champion,policy,ta,ba,xa);na=engine.predict(candidate,policy,ta,ba,xa)
    rows=[]
    for h in HORIZONS:
        yv=[next(l["y"] for l in samples[i]["labels"] if l["horizon"]==h) for i in v]
        c=next(x for x in counts if x["horizon"]==h);adequate=min(c["train_positive"],len(a)-c["train_positive"])>=cfg["minimum_train_events"] and min(c["validation_positive"],len(v)-c["validation_positive"])>=cfg["minimum_validation_events"]
        for m in ("lightgbm","hybrid"):
            before=metrics(old,t[v],yv,h,m);after=metrics(new,t[v],yv,h,m)
            retain_before=metrics(oa,ta,d[f"y{h}"].to_numpy(),h,m);retain_after=metrics(na,ta,d[f"y{h}"].to_numpy(),h,m)
            passed=adequate and safe_gate(before,after) and safe_gate(retain_before,retain_after) and after["score"]>before["score"]
            rows.append({"model":m,"horizon":h,"validation_baseline":before,"validation_candidate":after,"retention_baseline":retain_before,"retention_candidate":retain_after,"pass":bool(passed)})
    out.mkdir(parents=True,exist_ok=True)
    joblib.dump(candidate,out/"exploratory_candidate.joblib",compress=3)
    artifact=hashlib.sha256((out/"exploratory_candidate.joblib").read_bytes()).hexdigest()
    report={"cohort":cfg["cohort_id"],"origin":cfg["origin"],"archive_sha256":CONFIG["archive_sha256"],"candidate_sha256":artifact,"config_sha256":digest(cfg),"shards":manifest,"training_A":len(ta),"training_new":len(a),"validation_new":len(v),"training_last":iso(t[a[-1]].to_pydatetime()),"validation_first":iso(t[v[0]].to_pydatetime()),"counts":counts,"results":rows,"status":"RETROSPECTIVE_GATE_PASS" if all(x["pass"] for x in rows) else "RETROSPECTIVE_GATE_NOT_MET","promotion":False,"scientific_status":"EXPLORATORY_NOT_PROSPECTIVE"}
    (out/"report.json").write_bytes(canonical(report)+b"\n")
    print("ACCELERATED_REFIT_RESULT",json.dumps(report,allow_nan=False),flush=True)
if __name__=="__main__":main()
