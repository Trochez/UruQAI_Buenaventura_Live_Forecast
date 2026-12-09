"""Persist bounded, contemporaneously retrieved source evidence, NOT forecasts."""
import argparse
from datetime import datetime,timedelta,timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import tempfile
import urllib.error
from .forecasts import ecmwf_request,ecmwf_features,gefs_request,gefs_features,fetch_json,GEFS_URL,LOCATION,PRODUCT
from ..contracts import canonical,digest,iso,utc
from ..schema import validate

REPO="Trochez/UruQAI_Buenaventura_Live_Forecast"
MAX_AGE_H=3
MAX_DATA_BYTES=500_000_000

def atomic_append(path,data):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    if path.exists():
        if path.read_bytes()!=data:
            raise ValueError("immutable evidence collision")
        return
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix=".pending-")
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(data);f.flush();os.fsync(f.fileno())
        try:os.link(tmp,path)
        except FileExistsError:
            if path.read_bytes()!=data:raise ValueError("immutable evidence collision")
    finally:
        os.unlink(tmp)

def save_json(path,obj):
    atomic_append(path,canonical(obj)+b"\n")

def receipt(provider,product,issue,run,raw,meta,lat,lon,snapshot,url):
    if meta["original_sha256"]!=hashlib.sha256(raw).hexdigest() or meta["bytes"]!=len(raw):
        raise ValueError("raw receipt integrity")
    first=meta["fetched_at"]
    if not utc(issue)<=utc(first)<utc(issue)+timedelta(hours=MAX_AGE_H):
        raise ValueError("outside qualification window")
    r=dict(schema_version=1,provider=provider,product=product,run_time=run,issue_time=issue,selected_lat=lat,selected_lon=lon,request_hash=meta["request_sha256"],original_sha256=meta["original_sha256"],bytes=meta["bytes"],first_seen_at=first,fetched_at=first,provider_published_at=None,publication_verified=False,snapshot_id=snapshot,status="valid",evidence_uri=url)
    r["receipt_id"]=digest(r)
    return validate("receipt",r)

def collect(root,now,url,attempt):
    root=Path(root)
    if not re.fullmatch(r"[0-9]+-[0-9]+",attempt) or not re.fullmatch(r"https://github\.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/[0-9]+",url):
        raise ValueError("qualification must be attributed to a GitHub workflow run")
    issue_dt=now.replace(hour=now.hour//6*6,minute=0,second=0,microsecond=0)
    issue=iso(issue_dt)
    shard=Path(issue[:4])/issue[5:7]
    key=issue_dt.strftime("%Y%m%dT%H%MZ")
    target=root/"qualification"/shard/(key+".json")
    if target.exists():
        print("QUALIFICATION_ALREADY_RECORDED",issue)
        return 0
    if now-issue_dt>=timedelta(hours=MAX_AGE_H):
        print("QUALIFICATION_WINDOW_CLOSED",issue)
        return 0
    if sum(p.stat().st_size for p in root.rglob("*") if p.is_file() and ".git" not in p.parts)>MAX_DATA_BYTES:
        raise ValueError("data size guard")
    report={"schema_version":1,"kind":"qualification_not_forecast","issue_time":issue,"observed_start":iso(now),"workflow_url":url,"attempt":attempt,"status":"blocked","errors":[],"receipts":[]}
    successful=[]
    for age in (6,12):
        run=iso(issue_dt-timedelta(hours=age))
        try:
            doc,raw,meta=fetch_json(ecmwf_request(issue,run))
            rows=ecmwf_features(issue,run,doc)
            assert len(rows)==3
            rec=receipt("Open-Meteo","ecmwf_ifs",issue,run,raw,meta,doc["latitude"],doc["longitude"],None,url)
            successful.append((rec,raw,meta))
            break
        except (ValueError,KeyError,TypeError,AssertionError,urllib.error.URLError,TimeoutError) as e:
            report["errors"].append({"source":"ecmwf","age":age,"error":type(e).__name__,"http":getattr(e,"code",None),"detail":str(e)[:150]})
            if getattr(e,"code",None) in (401,402,403,429,503):break
    try:
        doc,raw,meta=fetch_json(GEFS_URL,gefs_request(issue))
        rows=gefs_features(issue,doc)
        assert len(rows)==3
        rec=receipt("dynamical.org",PRODUCT,issue,rows[0]["gefs_run"],raw,meta,4.0,-77.0,rows[0]["snapshot_id"],url)
        successful.append((rec,raw,meta))
    except (ValueError,KeyError,TypeError,AssertionError,urllib.error.URLError,TimeoutError) as e:
        report["errors"].append({"source":"gefs","error":type(e).__name__,"http":getattr(e,"code",None),"detail":str(e)[:150]})
    for rec,raw,meta in successful:
        raw_path=Path("raw")/shard/(rec["original_sha256"]+".json.gz")
        atomic_append(root/raw_path,gzip.compress(raw,mtime=0))
        receipt_path=Path("receipts")/shard/(rec["receipt_id"]+".json")
        save_json(root/receipt_path,rec)
        report["receipts"].append({"receipt_id":rec["receipt_id"],"receipt_path":str(receipt_path),"raw_path":str(raw_path),"provider":rec["provider"],"run_time":rec["run_time"],"retrieval":meta})
    report["observed_end"]=iso(datetime.now(timezone.utc))
    report["status"]="contract_pass" if len(successful)==2 else "blocked"
    report["attribution"]="ECMWF IFS via Open-Meteo; NOAA NWS NCEP GEFS processed by dynamical.org; data CC BY 4.0. No modification to raw bytes (gzip transport)."
    save_json(root/"qualification_attempts"/shard/(key+"-"+attempt+".json"),report)
    if len(successful)==2:
        save_json(target,report)
    print("QUALIFICATION",json.dumps(report,sort_keys=True))
    return 0 if len(successful)==2 else 2

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--data-dir",required=True)
    args=p.parse_args()
    if os.environ.get("GITHUB_ACTIONS")!="true" or os.environ.get("GITHUB_REPOSITORY")!=REPO:
        raise ValueError("qualification writer restricted to target repository Actions")
    run=os.environ["GITHUB_RUN_ID"]
    attempt=run+"-"+os.environ["GITHUB_RUN_ATTEMPT"]
    return collect(args.data_dir,datetime.now(timezone.utc),"https://github.com/"+REPO+"/actions/runs/"+run,attempt)

if __name__=="__main__":raise SystemExit(main())
