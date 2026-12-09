"""Recover exact per-record inputs and closed labels; no outcome or future feature leakage."""
import json,hashlib
from datetime import timedelta
from pathlib import Path
from .rolling_evaluation import canonical_issues
from .ingestion.forecasts import ecmwf_features,gefs_features,gefs_run,parse
from .ingestion.base import base_features
from .contracts import HORIZONS,iso,utc,digest
from .labels import labels_as_of,label_id

def reconstruct(root,record):
    root=Path(root);t=record["valid_start"];ctx=record["frozen_preview"]["context"]
    # Archived context was retrieved in the same original recorded run.
    expected=ctx.get("input_issue_times") or [iso(utc(t)-timedelta(hours=6*i)) for i in range(ctx["used_input_issues"],0,-1)]+[t]
    if expected!=sorted(set(expected)) or expected[-1]!=t or len(expected)!=ctx["used_input_issues"]+1:raise ValueError("input context sequence")
    refs={}
    for receipt in record["receipt_refs"]:
        if receipt["name"] in refs:raise ValueError("ambiguous receipt name")
        path=Path(receipt["path"])
        if path.parts[:1]!=("rolling_raw",) or ".." in path.parts or path.is_absolute():raise ValueError("unsafe receipt")
        raw=(root/path).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=receipt["original_sha256"] or len(raw)!=receipt["bytes"] or utc(receipt["fetched_at"])>utc(record["recorded_at"]):raise ValueError("receipt integrity/time")
        refs[receipt["name"]]=raw
    base=[];ec=[];ge=[]
    for issue in expected:
        doc=json.loads(refs["ecmwf:"+issue])
        run=iso(parse(doc["hourly"]["time"][0]))
        e=ecmwf_features(issue,run,doc)
        g=gefs_features(issue,json.loads(refs.get("gefs_for:"+issue) or refs["gefs:"+gefs_run(issue)]))
        if issue==t:
            if run!=record["frozen_preview"]["ecmwf_run"] or g[0]["gefs_run"]!=record["frozen_preview"]["gefs_run"]:raise ValueError("current run mismatch")
        base.append(base_features(issue,e));ec+=e;ge+=g
    return {"base":base,"ecmwf":ec,"gefs":ge}

def collect(root,as_of):
    _,first=canonical_issues(root,as_of);labels=labels_as_of(root,as_of,"ERA5-Land");samples=[]
    for t,o in sorted(first.items()):
        ls=[labels.get((t,h)) for h in HORIZONS]
        if any(x is None for x in ls):continue
        if any(utc(x["available_at"])<=utc(o["recorded_at"]) for x in ls):raise ValueError("label before prediction")
        inputs=reconstruct(root,o)
        samples.append({"issue_time":t,"forecast_id":digest(o),"recorded_at":o["recorded_at"],"labels":ls,"label_ids":[label_id(x) for x in ls],"inputs":inputs})
    return samples

def partition(samples,min_train=240,min_validation=120):
    samples=sorted(samples,key=lambda x:utc(x["issue_time"]))
    if len({x["issue_time"] for x in samples})!=len(samples):raise ValueError("duplicate nominal issue")
    if len(samples)<min_train+min_validation:return [],[]
    n=max(min_validation,len(samples)//4);val=samples[-n:];boundary=utc(val[0]["issue_time"])
    train=[x for x in samples[:-n] if utc(x["issue_time"])+timedelta(hours=72)<=boundary and all(utc(l["available_at"])<=boundary for l in x["labels"])]
    if len(train)<min_train:return [],[]
    for h in HORIZONS:
        for data,minimum in ((train,20),(val,10)):
            ys=[next(l["y"] for l in x["labels"] if l["horizon"]==h) for x in data]
            if min(sum(ys),len(ys)-sum(ys))<minimum:return [],[]
    return train,val
