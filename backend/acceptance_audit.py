"""Read-only four-requirement acceptance audit; no synthetic data or promotion."""
import argparse,hashlib,json,re,urllib.request
from datetime import datetime,timezone,timedelta
from pathlib import Path
from .contracts import iso,utc,digest,HORIZONS
from .rolling_evaluation import canonical_issues,evaluate,PRIMARY,SOURCES
from .model_lifecycle import state,candidates,FROZEN,published_version,compare
from .labels import labels_as_of
from .metrics import episode_metrics

SITE="https://trochez.github.io/UruQAI_Buenaventura_Live_Forecast/data/"
RECEIPT="https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/blob/data/"
def read_public(name,sha=None):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+\.json",name):raise ValueError("unsafe public path")
    req=urllib.request.Request(SITE+name,headers={"User-Agent":"UruQAI-acceptance-audit/1.0","Cache-Control":"no-cache"})
    with urllib.request.urlopen(req,timeout=30) as response:
        if response.geturl()!=SITE+name:raise ValueError("unexpected public redirect")
        raw=response.read(50_000_001)
    if len(raw)>50_000_000 or sha and hashlib.sha256(raw).hexdigest()!=sha:raise ValueError("public checksum")
    return json.loads(raw)

def label_receipt(root,row):
    url=row["provenance_receipt"]
    if not url.startswith(RECEIPT):raise ValueError("unexpected label provenance")
    q=Path(url[len(RECEIPT):])
    if q.is_absolute() or ".." in q.parts or q.parts[:1]!=("label_receipts",):raise ValueError("label receipt path")
    rec=json.loads((root/q).read_bytes())
    rawpath=Path(rec["payload_path"])
    if rawpath.is_absolute() or ".." in rawpath.parts or rawpath.parts[:1]!=("label_raw",):raise ValueError("label payload path")
    raw=(root/rawpath).read_bytes()
    if q.stem!=digest({k:v for k,v in rec.items() if k!="payload_path"}) or hashlib.sha256(raw).hexdigest()!=rec["payload_sha256"] or len(raw)!=rec["bytes"]:raise ValueError("label receipt integrity")
    if any(rec[k]!=row[k] for k in ("source","issue_time","horizon")) or rec["retrieval"]["fetched_at"]!=row["available_at"]:raise ValueError("label receipt mismatch")
    return True

def published():
    manifest=read_public("manifest.json");checks=manifest["checksums"]
    metrics=read_public(manifest["metrics"],checks[manifest["metrics"]])
    latest=read_public(manifest["latest"],checks[manifest["latest"]])
    history=read_public(metrics["rolling"]["history_path"],checks[metrics["rolling"]["history_path"]])
    return manifest,metrics,latest,history

def audit(root,as_of,public=None,glossary_verified=False):
    root=Path(root);attempts,first=canonical_issues(root,as_of);r=evaluate(root,as_of)
    labels={s:labels_as_of(root,as_of,s) for s in SOURCES}
    verified=0
    for s in SOURCES:
        for (t,h),l in labels[s].items():
            if t in first:verified+=int(label_receipt(root,l))
    active=state(root,as_of);available=candidates(root,as_of)
    promotion=next((e for e in reversed(active["events"]) if e["action"]=="PROMOTE" and e["to_version"]==active["active"]),None)
    evolution=False
    if promotion and active["active"]!=FROZEN and any(published_version(o)==active["active"] for o in first.values()):
        cut=promotion["evaluation_as_of"]
        _,before=canonical_issues(root,cut);lab=labels_as_of(root,cut,"ERA5-Land")
        since=available[active["active"]]["ready_at"]
        prev=[e for e in active["events"] if utc(e["recorded_at"])<utc(promotion["recorded_at"]) and e["action"] in ("PROMOTE","ROLLBACK")]
        if prev and utc(prev[-1]["recorded_at"])>utc(since):since=prev[-1]["recorded_at"]
        result=compare(before,lab,promotion["from_version"],active["active"],since)
        evolution=all(x["adequate"] and x["no_degradation"] for x in result) and any(x["improved"] for x in result) and result==promotion["results"]
    last=attempts[-1] if attempts else None
    target=utc(as_of).replace(hour=utc(as_of).hour//6*6,minute=0,second=0,microsecond=0)+timedelta(hours=6)
    cadence={"latest_issue":last["valid_start"] if last else None,"latest_recorded_at":last["recorded_at"] if last else None,"next_nominal_issue":iso(target),"next_captured":iso(target) in first,"distinct_issues":len(first),"attempts":len(attempts)}
    from .recovery import cadence as recent_cadence
    cadence["last_four_nominal_slots"]=recent_cadence(root,utc(as_of))
    primary=next(s for s in r["sources"] if s["source"]=="ERA5-Land")
    published_ok=False;accum=False;public_commit=None;public_error=None
    if public is not None:
        manifest,metrics,latest,history=public;public_commit=manifest["data_commit"]
        # Public may legitimately lag the data branch; never pass if evidence is absent.
        snap=metrics["rolling"];pr=latest.get("rolling")
        published_ok=bool(last and pr and pr["valid_start"]==last["valid_start"] and pr["recorded_at"]==last["recorded_at"] and snap["distinct_issues"]==len(first))
        keys={(x["model"],x["horizon"]) for x in primary["rows"]}
        pubrows=next(s["rows"] for s in snap["sources"] if s["source"]=="ERA5-Land")
        pooled=snap["pooled_descriptive"]
        def pick(rows,m,h):return next(x for x in rows if x["model"]==m and x["horizon"]==h)
        same=all(pick(primary["rows"],m,h)==pick(pubrows,m,h) for m,h in keys)
        matched=[p for p in history if p["source"]=="ERA5-Land" and p["canonical"] and p["event"] is not None]
        by_key={(m,h):[p for p in matched if p["model"]==m and p["horizon"]==h] for m,h in keys}
        accum=published_ok and same and all(pick(primary["rows"],m,h)["n_evaluated"]>0 and pick(pooled,m,h)["n_new"]==len(by_key[m,h])==pick(primary["rows"],m,h)["n_evaluated"] and pick(pooled,m,h)["n_evaluated"]==pick(pooled,m,h)["n_historical"]+len(by_key[m,h]) for m,h in keys)
    checks={"fresh_forecast_collection":bool(len(first)>=2 and cadence["next_captured"] and published_ok),"nondegrading_evolved_models":bool(evolution),"real_accumulated_evaluation":bool(accum),"metric_explanations":bool(glossary_verified)}
    return {"as_of":as_of,"checks":checks,"passed":sum(checks.values()),"goal":"4/4" if all(checks.values()) else "PENDING","cadence":cadence,"public_data_commit":public_commit,"public_latest_matches_ledger":published_ok,"label_receipts_verified":verified,"matched_intervals":{s["source"]:s["matched_intervals"] for s in r["sources"]},"active_version":active["active"],"challenger":active["challenger"],"promotion_verified":evolution,"scientific_status":"NO_GO","note":"Operational four-requirement audit, not scientific certification. ERA5/IMERG are proxy outcomes. A replay and fixtures cannot count as live evidence."}

def main():
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True);p.add_argument("--out",required=True);p.add_argument("--glossary-verified",action="store_true");a=p.parse_args()
    err=None
    try:public=published()
    except (OSError,ValueError,KeyError) as e:public=None;err=type(e).__name__
    result=audit(a.data_dir,iso(datetime.now(timezone.utc)),public,a.glossary_verified)
    result["public_read_error"]=err
    Path(a.out).write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("ACCEPTANCE_4_OF_4",json.dumps(result,allow_nan=False),flush=True)
if __name__=="__main__":main()
