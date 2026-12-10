"""Build a static, checksum-verified snapshot from real append-only data only."""
import argparse,hashlib,json,re
from datetime import datetime,timedelta,timezone
from pathlib import Path
from .archive import CONFIG,ROOT
from .contracts import canonical,digest,utc,iso,HORIZONS,MODELS
from .schema import validate
from .ledger import read_issues
from .labels import labels_as_of
from .metrics import evaluate_common,aggregate_horizons,episode_metrics
from .evaluation import csv_bytes,PRED_FIELDS,LABEL_FIELDS
from .qualification_audit import audit_all
from .historical_replay import build_replay
from .rolling_forecast import latest as rolling_latest
from .rolling_evaluation import evaluate as rolling_evaluate
from .model_lifecycle import decision as model_decision,published_rows,published_version
from .ingestion.qualify import atomic_append

MAX_SNAPSHOT=50_000_000
MAX_DATA=500_000_000
REPO="https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast"
WINDOWS=(7,30,90,180,365,"all")
SOURCES=("ERA5-Land","IMERG Early")
HISTORICAL={"cohort":"A","reference":"LightGBM V8.3","alternative":"ATQCE V8.5","source":"ERA5-Land","issues_per_horizon":700,"predictions_per_model":2100,"refit":False,"rows":[{"metric":"precision","reference":.3611,"alternative":.5469},{"metric":"recall_issue","reference":.0683,"alternative":.1222},{"metric":"recall_episode","reference":.1722,"alternative":.3643},{"metric":"AP","reference":.1679,"alternative":.2639},{"metric":"Brier","reference":.0817,"alternative":.077},{"metric":"fp","reference":15,"alternative":20},{"metric":"tp","reference":15,"alternative":25},{"metric":"score","reference":.3887,"alternative":.491}],"evidence":REPO+"/blob/main/PLAN_URUQAI_LIVE_FORECAST_V1.md"}

def accumulated_comparison(replay,history):
    """Pure aggregation shared by live publication and isolated replay verification.
    Admission of real prospective records remains the responsibility of rolling_evaluate.
    """
    pooled=[];by_version=[]
    for h in HORIZONS:
        for model in ("lightgbm","hybrid"):
            a=[(i["issue_time"],p["p"],p["alert"],p["event"]) for i in replay["issues"] for p in i["predictions"] if p["model"]==model and p["horizon"]==h]
            actual=[p for p in history if p["source"]=="ERA5-Land" and p["canonical"] and p["model"]==model and p["horizon"]==h and p["event"] is not None]
            b=[(p["issue_time"],p["p"],p["alert"],p["event"]) for p in actual]
            if {x[0] for x in a}&{x[0] for x in b}:raise ValueError("replay/live overlap")
            pooled.append({"model":model,"horizon":h,"n_historical":len(a),"n_new":len(b),"n_warmup_historical":sum(p["warmup"] for i in replay["issues"] for p in i["predictions"] if p["model"]==model and p["horizon"]==h),"n_warmup_new":sum(p["warmup"] for p in actual),**episode_metrics(a+b)})
            for version in sorted({p["release_sha256"] for p in actual}):
                sample=[(p["issue_time"],p["p"],p["alert"],p["event"]) for p in actual if p["release_sha256"]==version]
                by_version.append({"model":model,"horizon":h,"version":version,"n_warmup_new":sum(p["warmup"] for p in actual if p["release_sha256"]==version),**episode_metrics(sample)})
    return pooled,by_version

def build(root,out,data_commit,as_of,config=None):
    root=Path(root);out=Path(out)
    if not re.fullmatch(r"[a-f0-9]{40}",data_commit):raise ValueError("data commit SHA required")
    if out.exists() and any(out.iterdir()):raise ValueError("snapshot output must be empty")
    cutoff=utc(as_of);config=config or json.loads((ROOT/"config/cohort.json").read_text())
    cohort=config["cohort_id"]
    cycles=audit_all(root)
    data_size=sum(p.stat().st_size for p in root.rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts)
    if data_size>MAX_DATA:raise ValueError("data size guard")
    envs=sorted((e for e in read_issues(root) if e["issue"]["cohort_id"]==cohort and utc(e["issue"]["recorded_at"])<=cutoff),key=lambda e:e["issue"]["issue_time"])
    seen=set()
    for e in envs:
        i=validate("issue",e["issue"])
        if i["issue_time"] in seen or i["release_sha256"]!=CONFIG["archive_sha256"] or i["policy_sha256"]!=CONFIG["policy_sha256"]:
            raise ValueError("invalid or duplicate issue")
        seen.add(i["issue_time"])
        for p in e["predictions"]:validate("prediction",p)
    checksums={};out.mkdir(parents=True,exist_ok=True)
    def put(name,obj=None,raw=None):
        payload=raw if raw is not None else canonical(obj)+b"\n"
        sha=hashlib.sha256(payload).hexdigest()
        stem,suffix=name.rsplit(".",1)
        path=f"{stem}-{sha[:16]}.{suffix}"
        atomic_append(out/path,payload);checksums[path]=sha
        return path
    replay=build_replay()
    replay_path=put("historical_replay.json",replay)
    latest=envs[-1] if envs else None
    rolling=rolling_latest(root,as_of)
    if rolling is not None:
        rolling={**rolling,"published_rows":published_rows(rolling),"published_version":published_version(rolling)}
    latest_path=put("latest.json",{"issue":latest["issue"] if latest else None,"predictions":latest["predictions"] if latest else [],"status":"AVAILABLE" if latest else "NO_PROSPECTIVE_FORECASTS","cohort_id":cohort,"rolling":rolling})
    all_labels={s:labels_as_of(root,as_of,s) for s in SOURCES}
    index=[];groups={}
    for e in envs:groups.setdefault(e["issue"]["issue_time"][:7],[]).append(e)
    for month,es in sorted(groups.items()):
        subset={e["issue"]["issue_time"] for e in es}
        labels=[r for s in SOURCES for (t,h),r in all_labels[s].items() if t in subset]
        path=put("history-"+month+".json",{"issues":es,"labels":labels})
        index.append({"month":month,"path":path,"issues":len(es)})
    predictions=[p for e in envs for p in e["predictions"]]
    ledger_csv=put("ledger.csv",raw=csv_bytes(predictions,PRED_FIELDS))
    label_csv=put("labels.csv",raw=csv_bytes([r for s in SOURCES for (t,h),r in all_labels[s].items() if t in seen],LABEL_FIELDS))
    history=put("history_index.json",{"issues":len(envs),"shards":index,"ledger_csv":ledger_csv,"labels_csv":label_csv})
    metrics=[]
    for s in SOURCES:
        for w in WINDOWS:
            selected=envs if w=="all" else [e for e in envs if utc(e["issue"]["issue_time"])>=cutoff-timedelta(days=w)]
            for warmup in (True,False):
                rows=evaluate_common(selected,all_labels[s],s,as_of,cohort,warmup)
                metrics.append({"source":s,"window":str(w),"warmup":warmup,"rows":rows,"aggregate":aggregate_horizons(rows)})
    rolling_result=rolling_evaluate(root,as_of)
    rolling_history=put("rolling_history.json",rolling_result["history"])
    rolling_summary={k:v for k,v in rolling_result.items() if k!="history"}
    rolling_summary["history_path"]=rolling_history
    # Separate descriptive pooled comparison: original A refit replay plus actual
    # published ERA5 outcomes; never a scientific independent performance claim.
    pooled,by_version=accumulated_comparison(replay,rolling_result['history'])
    rolling_summary["pooled_descriptive"]=pooled
    rolling_summary["by_version"]=by_version
    metrics_path=put("metrics.json",{"lifecycle":model_decision(root,as_of),"rolling":rolling_summary,"historical":HISTORICAL,"historical_replay":replay_path,"prospective":metrics,"scientific_status":"NO_GO","registration_status":"NOT_REGISTERED"})
    # Only actual issue records; qualification cycles are separate, never forecast events.
    events=put("events.json",{"issues":[{"issue_time":e["issue"]["issue_time"],"alerts":[{"model":p["model"],"horizon":p["horizon"]} for p in e["predictions"] if p["alert"]],"warmup":e["issue"]["warmup"]} for e in envs],"qualification":[{"issue_time":c["issue_time"],"workflow_url":c["workflow_url"],"receipt_ids":c["receipt_ids"]} for c in cycles]})
    sid=digest([data_commit,as_of,cohort])
    labels=[r for s in SOURCES for r in all_labels[s].values() if r["issue_time"] in seen]
    expected=iso(cutoff.replace(hour=cutoff.hour//6*6,minute=0,second=0,microsecond=0))
    last=latest["issue"]["recorded_at"] if latest else None
    health=validate("health",dict(schema_version=1,snapshot_id=sid,generated_at=as_of,last_success_at=last,expected_issue=expected,last_label_at=max((r["available_at"] for r in labels),default=None),missing_reason=None if latest else config.get("reason","No prospective forecast"),model_hashes={"release":CONFIG["archive_sha256"],"policy":CONFIG["policy_sha256"]},source_status={"qualification":f"{len(cycles)}/4 distinct cycles audited","capture":"enabled" if config["capture_enabled"] else "disabled","primary_proxy":"historical equivalence passed; prospective labels pending","scientific":"NO_GO"},schedule_lag=max(0,(cutoff-utc(last)).total_seconds()) if last else None,data_size=data_size,workflow_url=cycles[-1]["workflow_url"] if cycles else None,deployment_status="SNAPSHOT_BUILT"))
    health_path=put("health.json",health)
    methodology=put("methodology.json",{"release":"V8.8-F","scientific_status":"NO_GO","registration_status":"NOT_REGISTERED","models":{"hybrid":"Adaptive Temporal Quantum-Classical Ensemble (ATQCE)","lightgbm":"LightGBM V8.3 selected configuration, refit V8.8-F","classical":"Classical control","lightgbm_pca":"LightGBM PCA","ablation":"Inference ablation"},"threshold_mm":{"24":80,"48":120,"72":160},"sources":[{"name":"ECMWF IFS via Open-Meteo","url":"https://open-meteo.com/en/docs/single-runs-api"},{"name":"NOAA NWS NCEP GEFS via dynamical.org","url":"https://dynamical.org/catalog/noaa-gefs-forecast-35-day/"},{"name":"ERA5-Land (proxy)","url":"https://cds.climate.copernicus.eu/"},{"name":"IMERG Early (secondary proxy)","url":"https://gpm.nasa.gov/data/imerg"}],"license_url":"https://creativecommons.org/licenses/by/4.0/","protocol_url":REPO+"/blob/main/PLAN_URUQAI_LIVE_FORECAST_V1.md","limitations":["Experimental probabilities, not official alerts","Historical A is separate from prospective evaluation","No ground validation or quantum advantage claimed","Warm-up: 112 real issues"]})
    manifest=validate("snapshot",dict(schema_version=1,snapshot_id=sid,generated_at=as_of,data_commit=data_commit,latest=latest_path,history_index=history,metrics=metrics_path,events=events,health=health_path,methodology=methodology,checksums=checksums))
    atomic_append(out/"manifest.json",canonical(manifest)+b"\n")
    verify(out)
    return manifest

def verify(out):
    out=Path(out);m=validate("snapshot",json.loads((out/"manifest.json").read_bytes()))
    size=0
    for path,sha in m["checksums"].items():
        if not re.fullmatch(r"[a-zA-Z0-9_-]+\.(json|csv)",path):raise ValueError("unsafe public path")
        p=out/path
        if p.is_symlink():raise ValueError("snapshot symlink")
        raw=p.read_bytes();size+=len(raw)
        if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("snapshot checksum mismatch")
    if size>MAX_SNAPSHOT:raise ValueError("snapshot size limit")
    if {p.name for p in out.iterdir()}!=set(m["checksums"])|{"manifest.json"}:raise ValueError("unexpected public files")
    if any(m[k] not in m["checksums"] for k in ("latest","history_index","metrics","events","health","methodology")):raise ValueError("unlisted manifest reference")
    return m

def main():
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True);p.add_argument("--out",required=True);p.add_argument("--data-commit",required=True);p.add_argument("--as-of",default=None);a=p.parse_args()
    m=build(a.data_dir,a.out,a.data_commit,a.as_of or iso(datetime.now(timezone.utc)))
    print("PUBLIC_SNAPSHOT",m["snapshot_id"],len(m["checksums"]))
if __name__=="__main__":main()
