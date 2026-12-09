"""Retrospective independent-source feature/label reconstruction, never live records.
Actual retrieval times retained. No invented publication or label availability timestamp.
Each shard is bounded, explicit-run only; raw bytes retained in short-lived CI artifact.
"""
import argparse,calendar,gzip,hashlib,json,os,time,urllib.error
from datetime import timedelta,datetime,timezone
from pathlib import Path
from .archive import ROOT
from .contracts import canonical,digest,iso,utc,HORIZONS
from .ingestion.forecasts import ecmwf_request,ecmwf_features,gefs_request,gefs_features,gefs_run,fetch_json,GEFS_URL
from .ingestion.base import base_features
from .ingestion.label_writer import era5
from .ingestion.observations import label_from_series

CFG=json.loads((ROOT/"config/accelerated-retro.json").read_text())
STOP=(401,402,403,429,503)
def save_raw(root,raw,meta):
    sha=hashlib.sha256(raw).hexdigest()
    if meta.get("original_sha256",sha)!=sha or meta.get("bytes",len(raw))!=len(raw):raise ValueError("raw integrity")
    path=root/"raw"/(sha+".json.gz");path.parent.mkdir(exist_ok=True)
    if not path.exists():path.write_bytes(gzip.compress(raw,mtime=0))
    receipt={**meta,"original_sha256":sha,"bytes":len(raw),"raw_file":str(path.relative_to(root)),"publication_verified":False}
    return receipt

def slots(month):
    y,m=map(int,month.split("-"));start=utc(month+"-01T00:00:00Z");n=calendar.monthrange(y,m)[1]*4
    return [iso(start+timedelta(hours=6*i)) for i in range(n)]

def run(month,root):
    if month not in CFG["shards"]:raise ValueError("window not preregistered")
    root.mkdir(parents=True,exist_ok=True)
    ts=slots(month);cache={};items=[];errors=[];contract=json.loads((ROOT/"config/era5_target.json").read_text())
    if utc(ts[-1])+timedelta(hours=72,days=5)>=datetime.now(timezone.utc):raise ValueError("unclosed shard")
    for i,t in enumerate(ts):
        try:
            # Prefer the original 6h age; only use the original 12h fallback.
            for age in (6,12):
                run=iso(utc(t)-timedelta(hours=age))
                try:
                    doc,raw,meta=fetch_json(ecmwf_request(t,run));e=ecmwf_features(t,run,doc)
                    er=save_raw(root,raw,meta);break
                except (ValueError,KeyError,TypeError,urllib.error.URLError,TimeoutError) as ex:
                    if getattr(ex,"code",None) in STOP:raise
            else:raise ValueError("no exact ECMWF run")
            gr=gefs_run(t)
            if gr not in cache:
                d,raw,meta=fetch_json(GEFS_URL,gefs_request(t))
                cache[gr]=(d,save_raw(root,raw,meta))
            d,greceipt=cache[gr];g=gefs_features(t,d)
            items.append({"issue_time":t,"base":base_features(t,e),"ecmwf":e,"gefs":g,"ecmwf_run":run,"gefs_run":gr,"receipts":[er,greceipt]})
        except (ValueError,KeyError,TypeError,urllib.error.URLError,TimeoutError) as ex:
            errors.append({"issue_time":t,"type":type(ex).__name__,"http":getattr(ex,"code",None)})
            print("ARCHIVE_SLOT_MISSING",t,type(ex).__name__,getattr(ex,"code",None),flush=True)
            if getattr(ex,"code",None) in STOP:break
        if (i+1)%16==0:print("ARCHIVE_PROGRESS",month,i+1,len(ts),"valid",len(items),flush=True)
        time.sleep(.20)
    # Preserve real source retrieval times, not synthetic simulated times.
    for start in range(0,len(items),56):
        batch=items[start:start+56];req=[(x["issue_time"],h,None) for x in batch for h in HORIZONS]
        result=era5(req,os.environ.get("CDS_API_KEY",""),contract)
        if result is None:continue
        series,raw,meta=result;receipt=save_raw(root,raw,meta)
        for x in batch:
            ls=[]
            for h in HORIZONS:
                l=label_from_series(x["issue_time"],h,series,meta["fetched_at"],"isolated-ci-artifact:"+receipt["original_sha256"],receipt["original_sha256"])
                if l["quality_status"]=="valid":ls.append(l)
            x["labels"]=ls;x["label_receipt"]=receipt
    complete=[x for x in items if len(x.get("labels",[]))==3]
    report={"cohort":CFG["cohort_id"],"month":month,"origin":CFG["origin"],"expected":len(ts),"features":len(items),"complete":len(complete),"errors":errors,"items":items}
    (root/"shard.json").write_bytes(canonical(report)+b"\n")
    print("ARCHIVE_SHARD",month,len(ts),len(items),len(complete),"sha256",digest(report),flush=True)
    if len(complete)/len(ts)<CFG["minimum_coverage"]:raise ValueError("coverage gate not met")
def main():
    p=argparse.ArgumentParser();p.add_argument("--month",required=True);p.add_argument("--out",required=True);a=p.parse_args();run(a.month,Path(a.out))
if __name__=="__main__":main()
