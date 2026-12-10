"""Actual archived weather/labels, production worker and accumulation functions.
This is retrospective engineering qualification ONLY. Never write to data branch,
never create synthetic live records or change real retrieval timestamps.
"""
import sys,json,gzip,hashlib,subprocess
from pathlib import Path
from datetime import timedelta
release,src,out=(Path(x).resolve() for x in sys.argv[1:4])
repo=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(repo));sys.path.insert(0,str(release))
import accelerated_retro_worker as arc
import numpy as np
import pandas as pd
import joblib
from sklearn.metrics import average_precision_score,brier_score_loss
from backend.contracts import iso,utc,digest,canonical,HORIZONS
from backend.archive import CONFIG
from backend.historical_replay import build_replay
from backend.publish import accumulated_comparison
from backend.metrics import episode_metrics
from backend.ingestion.observations import parse_era5_hourly,label_from_series
from backend.runtime_profile import PORTABLE_ENV
import os

def main():
    out.mkdir(parents=True,exist_ok=True)
    samples,shards=arc.load()
    known=json.loads((repo/"docs/accelerated-retro-result-20261209.json").read_text())["report"]
    if shards!=known["shards"]:raise ValueError("archive changed")
    contract=json.loads((repo/"config/era5_target.json").read_text());cache={};nlabels=0
    for x in samples:
        if not x.get("labels"):continue
        receipt=x["label_receipt"];sha=receipt["original_sha256"]
        if sha not in cache:
            p=src/("retro-"+x["issue_time"][:7])/receipt["raw_file"]
            raw=gzip.decompress(p.read_bytes())
            if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("label raw checksum")
            doc=json.loads(raw);cache[sha]=parse_era5_hourly(doc["rows"],doc["metadata"],contract)
        for lab in x["labels"]:
            again=label_from_series(x["issue_time"],lab["horizon"],cache[sha],receipt["fetched_at"],lab["provenance_receipt"],sha)
            if again["quality_status"]!="valid" or abs(again["rain_mm"]-lab["rain_mm"])>1e-9 or again["y"]!=lab["y"]:raise ValueError("label parity")
            nlabels+=1
    complete=[x for x in samples if len(x.get("labels",[]))==3]
    if len(complete)!=610 or nlabels<1830:raise ValueError("archive count")
    df=pd.DataFrame([x["base"] for x in samples],columns=arc.schema["base"])
    ec=pd.DataFrame([r for x in samples for r in x["ecmwf"]],columns=arc.schema["ecmwf"])
    ge=pd.DataFrame([r for x in samples for r in x["gefs"]],columns=arc.schema["gefs"])
    t,B,X=arc.f.feature_matrices(*arc._validate_inputs(df,ec,ge,arc.schema,historical_archive=True))
    champion=joblib.load(release/"models.joblib")
    pred=arc.engine.predict(champion,arc.policy,t,B,X)
    # Replayed archive outputs, not a live forecast ledger. No recorded_at fabricated.
    lookup={x["issue_time"]:{l["horizon"]:l for l in x.get("labels",[])} for x in complete}
    hist=[]
    for p in pred.itertuples():
        ts=iso(p.issue_time.to_pydatetime())
        if p.model not in ("lightgbm","hybrid") or ts not in lookup:continue
        lab=lookup[ts][int(p.horizon)]
        hist.append({"origin":"ISOLATED_ARCHIVE_REPLAY","source":"ERA5-Land","canonical":True,"issue_time":ts,"model":p.model,"horizon":int(p.horizon),"p":float(p.p),"alert":bool(p.alert),"warmup":bool(p.warmup),"event":lab["y"],"rain_mm":lab["rain_mm"],"release_sha256":CONFIG["archive_sha256"]})
    if len(hist)!=3660:raise ValueError("paired count")
    replay=build_replay();split=complete[len(complete)//2]["issue_time"]
    batches=[[p for p in hist if p["issue_time"]<split],hist]
    snapshots=[]
    for records in batches:
        pooled,versions=accumulated_comparison(replay,records)
        for m in pooled:
            pairs=[(i["issue_time"],p["p"],p["alert"],p["event"]) for i in replay["issues"] for p in i["predictions"] if p["model"]==m["model"] and p["horizon"]==m["horizon"]]
            new=[p for p in records if p["model"]==m["model"] and p["horizon"]==m["horizon"]]
            allpairs=pairs+[(p["issue_time"],p["p"],p["alert"],p["event"]) for p in new]
            y=[p[3] for p in allpairs];prob=[p[1] for p in allpairs]
            if m["n_new"]!=len(new) or m["n_evaluated"]!=1399+len(new) or abs(m["Brier"]-brier_score_loss(y,prob))>1e-12 or abs(m["AP"]-average_precision_score(y,prob))>1e-12:raise ValueError("accumulation/independent metric parity")
            if m["tp"]+m["fp"]+m["tn"]+m["fn"]!=m["n_evaluated"]:raise ValueError("confusion count")
        snapshots.append({"new_issues":len(records)//6,"pooled":pooled,"by_version":versions})
        print("FUNCTIONAL_ACCUMULATION",len(records)//6,"six pairs verified",flush=True)
    if [s["new_issues"] for s in snapshots]!=[305,610]:raise ValueError("two batch growth")
    if not all(b["n_evaluated"]>a["n_evaluated"] for a,b in zip(snapshots[0]["pooled"],snapshots[1]["pooled"],strict=True)):raise ValueError("no metric growth")
    # Use exact production worker, fixed already-exposed archive split. Prefix inputs
    # are retrospective reconstructions; original label availability timestamps remain.
    cutoff=utc(arc.cfg["validation_start"]);train=[];val=[];prefix=[]
    for x in samples:
        prefix.append(x)
        if len(x.get("labels",[]))!=3:continue
        ts=utc(x["issue_time"])
        dest=train if ts+timedelta(hours=72,days=5)<=cutoff else val if ts>=cutoff else None
        if dest is None:continue
        dest.append({"issue_time":x["issue_time"],"origin":"ISOLATED_ARCHIVE_REPLAY","labels":x["labels"],"inputs":{"base":[p["base"] for p in prefix],"ecmwf":[z for p in prefix for z in p["ecmwf"]],"gefs":[z for p in prefix for z in p["gefs"]]}})
    if (len(train),len(val))!=(395,184):raise ValueError("fixed split")
    worker_input=out/"worker-input.json";worker_input.write_bytes(canonical({"train":train,"validation":val}))
    worker_out=out/"worker";worker_out.mkdir()
    subprocess.run([sys.executable,str(repo/"backend/refit_brier_worker.py"),str(release),str(worker_input),str(worker_out)],cwd=release,env={**os.environ,**PORTABLE_ENV},check=True,timeout=600)
    worker_input.unlink()
    report=json.loads((worker_out/"report.json").read_bytes())
    if report["method"]!="BRIER_CONSTRAINED_V1" or report["training_new"]!=395 or report["validation_new"]!=184 or report["promotion"] is not False:raise ValueError("worker report")
    trials=report["training_trials"]
    audit=[a for trial in trials for a in trial["audit"]]
    lgbm=all(any(a["changed"] and a["horizon"]==h and a["branch"].startswith("LGBM") for a in audit) for h in HORIZONS)
    atqce=all(any(a["changed"] and a["horizon"]==h and (a["branch"].startswith("QBM") or a["branch"]=="quantum_episode_net") for a in audit) for h in HORIZONS)
    if not lgbm or not atqce:raise ValueError("actual updates not exercised at all horizons")
    if report["status"]=="REJECTED" and (worker_out/"models.joblib").exists():raise ValueError("rejected artifact")
    # Even if archive smoke happened to pass a candidate, never publish it.
    if (worker_out/"models.joblib").exists():(worker_out/"models.joblib").unlink()
    result={"origin":"REAL_ARCHIVED_WEATHER_ISOLATED_FUNCTIONAL_TEST","prospective_credit":False,"promotion":False,"archive_shards":shards,"complete_issues":len(complete),"verified_real_labels":nlabels,"paired_predictions":len(hist),"accumulated_batches":snapshots,"refit_worker":{"status":report["status"],"actual_lgbm_all_horizons":lgbm,"actual_atqce_all_horizons":atqce,"training_new":len(train),"validation_new":len(val),"trials":len(trials),"published_candidate":False,"report":report},"technical_checks":{"archived_data_and_label_replay":True,"actual_retraining_and_safe_decision":True,"cumulative_metrics_two_batches":True}}
    (out/"functional-report.json").write_bytes(canonical(result)+b"\n")
    print("FUNCTIONAL_REAL_ARCHIVE_PASS",len(complete),nlabels,len(hist),"refit",report["status"],"NO_LIVE_WRITES",flush=True)
if __name__=="__main__":main()
