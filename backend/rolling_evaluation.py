"""Independent descriptive evaluation of forecasts actually published before their windows.
First recorded forecast per nominal issue avoids repeated retries overweighting a storm.
All attempts remain in the audit history; historical replay is not prospective evidence.
"""
from datetime import timedelta
from .rolling_forecast import records
from .contracts import utc,iso,digest,HORIZONS,MODELS,finite_number
from .archive import CONFIG
from .model_lifecycle import published_rows,published_version,validate_variant
from .labels import labels_as_of
from .metrics import episode_metrics
from .ledger import read_issues
from .ingestion.qualify import atomic_append
from pathlib import Path

PRIMARY=("lightgbm","hybrid")
SOURCES=("ERA5-Land","IMERG Early")

def canonical_issues(root,as_of):
    attempts=records(root,as_of)
    first={}
    for o in attempts:
        t=o["valid_start"];p=o["frozen_preview"]
        if p["issue_time"]!=t or p["release_sha256"]!=CONFIG["archive_sha256"]:raise ValueError("rolling release/issue mismatch")
        rows=p["rows"]
        if len(rows)!=15 or {(r["model"],r["horizon"]) for r in rows}!={(m,h) for m in MODELS for h in HORIZONS}:raise ValueError("rolling prediction set")
        for r in rows:
            finite_number(r["p"],0,1)
            if type(r["alert"]) is not bool or type(r["warmup"]) is not bool or utc(r["valid_end"])!=utc(t)+timedelta(hours=r["horizon"]):raise ValueError("rolling window")
        published_rows(o)
        for v in o.get('variants',{}).values():validate_variant(v['rows'],t)
        first.setdefault(t,o)
    return attempts,first

def label_issues(root,as_of):
    _,first=canonical_issues(root,as_of)
    return [{"issue":{"issue_time":t}} for t in sorted(first)]

def evaluate(root,as_of):
    attempts,first=canonical_issues(root,as_of)
    sources=[];history=[]
    for source in SOURCES:
        labels=labels_as_of(root,as_of,source)
        rows=[]
        for h in HORIZONS:
            for model in PRIMARY:
                pairs=[]
                for t,o in sorted(first.items()):
                    lab=labels.get((t,h))
                    if lab is None:continue
                    if utc(lab["available_at"])<=utc(o["recorded_at"]):raise ValueError("outcome already available")
                    r=next(r for r in published_rows(o) if r["model"]==model and r["horizon"]==h)
                    pairs.append((t,r["p"],r["alert"],lab["y"]))
                m=episode_metrics(pairs)
                rows.append({"model":model,"horizon":h,"n_eligible":len(first),"coverage":len(pairs)/len(first) if first else None,**m})
        sources.append({"source":source,"rows":rows,"matched_intervals":sum((t,h) in labels for t in first for h in HORIZONS)})
        for o in attempts:
            t=o["valid_start"]
            for r in published_rows(o):
                if r["model"] not in PRIMARY:continue
                lab=labels.get((t,r["horizon"]))
                history.append({"forecast_id":digest(o),"canonical":digest(o)==digest(first[t]),"issue_time":t,"recorded_at":o["recorded_at"],"model":r["model"],"horizon":r["horizon"],"p":r["p"],"alert":r["alert"],"warmup":r["warmup"],"release_sha256":published_version(o),"source":source,"rain_mm":lab["rain_mm"] if lab else None,"event":lab["y"] if lab else None,"label_available_at":lab["available_at"] if lab else None,"workflow_url":o["workflow_url"]})
    return {"kind":"ROLLING_EXPERIMENTAL_DESCRIPTIVE","as_of":as_of,"attempts":len(attempts),"distinct_issues":len(first),"sources":sources,"history":history,"rule":"first recorded forecast per nominal issue; all attempts retained; labels never inferred","scientific_status":"NO_GO"}

def persist_evaluation(root,as_of):
    r=evaluate(root,as_of)
    if not r["attempts"]:return r
    from .contracts import canonical
    summary={k:v for k,v in r.items() if k not in ("history","as_of")}
    key=digest(summary)
    # Same evidence generates same file; no redundant daily snapshots.
    atomic_append(Path(root)/"rolling_metrics"/(key+".json"),canonical(summary)+b"\n")
    return r
