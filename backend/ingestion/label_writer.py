"""Read closed prospective intervals from the independently qualified target.

Actual retrieval timestamps, immutable point extract and provenance; never use A
or fabricate provider publication time. Provider chunks are not claimed as raw
HTTP responses: the ERA5 point extract is a canonical lossless numeric export.
"""
import argparse,hashlib,json,math,os,re,urllib.request,urllib.error
from datetime import datetime,timedelta,timezone
from pathlib import Path
from .observations import parse_era5_hourly,parse_imerg,imerg_query,label_from_series,IMERG_URL
from .qualify import atomic_append
from ..archive import ROOT,CONFIG
from ..contracts import canonical,digest,utc,iso,HORIZONS
from ..ledger import read_issues
from ..labels import append_label,label_id,validate_label
from ..schema import validate
from ..qualification_audit import audit_all

ARCO="https://arco.datastores.ecmwf.int/cadl-arco-geo-009/arco/reanalysis_era5_land/sfc-pressure-precipitation/geoChunked.zarr"
ERA5_GRID=(3.9,-77.0)
IMERG_GRID=(3.950000000000003,-77.05)
MAX_ISSUES=24
LATENCY={"ERA5-Land":timedelta(days=5),"IMERG Early":timedelta(hours=5)}
def eligible(envelopes,now,source,existing):
    """Prioritize missing labels, never open outcomes still in progress."""
    result=[]
    for e in sorted(envelopes,key=lambda e:e["issue"]["issue_time"]):
        i=e["issue"];t=utc(i["issue_time"])
        for h in HORIZONS:
            end=t+timedelta(hours=h)
            prior=existing.get((i["issue_time"],h,source))
            if now<end+LATENCY[source]:continue
            # Recheck existing provisional ERA5 once after 90 days, never rewrite.
            if prior and prior["quality_status"]=="valid":
                if source!="ERA5-Land" or now<end+timedelta(days=90) or utc(prior["available_at"])>=end+timedelta(days=90):
                    continue
            result.append((i["issue_time"],h,prior))
            if len(result)>=MAX_ISSUES:return result
    return result

def prior_labels(root):
    selected={}
    for path in Path(root).glob("labels/*/*/*.json"):
        r=validate("label",validate_label(json.loads(path.read_bytes())))
        if label_id(r)!=path.stem:raise ValueError("label ID mismatch")
        k=(r["issue_time"],r["horizon"],r["source"])
        if k not in selected or utc(r["available_at"])>utc(selected[k]["available_at"]):selected[k]=r
    return selected

def era5(issues,key,contract):
    if not key:raise ValueError("missing CDS_API_KEY")
    import pandas as pd
    import xarray as xr
    headers={"Authorization":"Bearer "+key}
    start=min(utc(t)+timedelta(hours=1) for t,_,_ in issues)
    end=max(utc(t)+timedelta(hours=h) for t,h,_ in issues)
    # Bound the point read to 31 days. No search over cells.
    if end-start>timedelta(days=31):raise ValueError("label batch too wide")
    begun=iso(datetime.now(timezone.utc))
    with urllib.request.urlopen(urllib.request.Request(ARCO+"/.zmetadata",headers=headers),timeout=30) as response:
        if response.geturl()!=ARCO+"/.zmetadata" or response.status!=200:raise ValueError("unexpected ARCO metadata response")
        metadata=response.read(2*1024*1024+1)
        if len(metadata)>2*1024*1024:raise ValueError("metadata size guard")
    meta_sha=hashlib.sha256(metadata).hexdigest()
    with xr.open_zarr(ARCO,consolidated=True,storage_options={"headers":headers},chunks=None) as ds:
        p=ds["tp"]
        if p.attrs.get("long_name")!="Total precipitation" or p.attrs.get("units")!="m" or tuple(p.dims)!=("time","latitude","longitude"):raise ValueError("target metadata mismatch")
        lon=ERA5_GRID[1] if float(ds.longitude.min())<0 else ERA5_GRID[1]%360
        a=p.sel(latitude=ERA5_GRID[0],longitude=lon,method="nearest").sel(time=slice(iso(start)[:-1],iso(end)[:-1])).load()
        lat=float(a.latitude);lng=(float(a.longitude)+180)%360-180
        if abs(lat-ERA5_GRID[0])>1e-6 or abs(lng-ERA5_GRID[1])>1e-6:raise ValueError("target grid mismatch")
        rows=[{"time":iso(pd.Timestamp(t).tz_localize("UTC").to_pydatetime()),"total_precipitation":float(v) if math.isfinite(float(v)) else None} for t,v in zip(a.time.values,a.values,strict=True)]
    if not rows:return None
    meta={"product":"reanalysis-era5-land-timeseries","unit":"m","aggregation":"deaccumulated_hourly","timestamp_convention":"end","grid":list(ERA5_GRID),"revision":meta_sha}
    point=canonical({"metadata":meta,"rows":rows})
    return parse_era5_hourly(rows,meta,contract),point,{"kind":"canonical_point_extract","source_metadata_sha256":meta_sha,"endpoint":ARCO,"request_started_at":begun,"fetched_at":iso(datetime.now(timezone.utc))}

def imerg(issues):
    start=min(utc(t) for t,_,_ in issues);end=max(utc(t)+timedelta(hours=h) for t,h,_ in issues)
    query=imerg_query(iso(start),iso(end),"uruqai-closed-proxy")
    body=canonical({"queries":[query]})
    begun=iso(datetime.now(timezone.utc))
    req=urllib.request.Request(IMERG_URL,data=body,headers={"Content-Type":"application/json","Accept":"application/json","User-Agent":"UruQAI-academic-research/1.0"})
    with urllib.request.urlopen(req,timeout=60) as response:
        if response.geturl()!=IMERG_URL or response.status!=200:raise ValueError("unexpected IMERG response")
        raw=response.read(5*1024*1024+1)
        if len(raw)>5*1024*1024:raise ValueError("IMERG size guard")
    return parse_imerg(json.loads(raw),query,IMERG_GRID),raw,{"kind":"original_http_bytes","endpoint":IMERG_URL,"request_sha256":hashlib.sha256(body).hexdigest(),"request_started_at":begun,"fetched_at":iso(datetime.now(timezone.utc))}

def persist(root,source,result,issues,workflow):
    if result is None:return 0
    series,raw,meta=result
    sha=hashlib.sha256(raw).hexdigest();available=meta["fetched_at"];count=0
    for t,h,prior in issues:
        end=utc(t)+timedelta(hours=h)
        window=[x for x in series["series"] if utc(t)<=utc(x["start"])<end]
        revision=digest([series["source"],series["version"],series["snapshot_id"],t,h,window])
        # The receipt links actual retrieval and canonical point data to the exact issue.
        rec={"source":source,"issue_time":t,"horizon":h,"payload_sha256":sha,"bytes":len(raw),"grid":list(series["grid"]),"version":series["version"],"snapshot_id":series["snapshot_id"],"retrieval":meta,"workflow_url":workflow,"provider_publication_time":None,"certification":"proxy"}
        rid=digest(rec);shard=Path(t[:4])/t[5:7]
        receipt_path=Path("label_receipts")/shard/(rid+".json")
        rec["payload_path"]=str(Path("label_raw")/shard/(sha+".json"))
        row=label_from_series(t,h,series,available,"https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/blob/data/"+str(receipt_path),sha,label_id(prior) if prior else None)
        # Per-interval identity uses the retrieved payload hash; unchanged payloads do not add revisions.
        row["source_revision"]=revision
        if row["quality_status"]!="valid":continue
        if prior and prior["source_revision"]==revision:continue
        atomic_append(root/rec["payload_path"],raw)
        atomic_append(root/receipt_path,canonical(rec)+b"\n")
        count+=int(append_label(root,row))
    return count

def run(root,now,workflow):
    root=Path(root);contract=json.loads((ROOT/"config/era5_target.json").read_text())
    if not re.fullmatch(r"https://github\.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/[0-9]+",workflow):raise ValueError("invalid workflow provenance")
    config=json.loads((ROOT/"config/cohort.json").read_text())
    envs=list(read_issues(root))
    cycles={c["issue_time"]:c for c in audit_all(root)}
    for e in envs:
        i=validate("issue",e["issue"]);t=utc(i["issue_time"])
        if i["cohort_id"]!=config["cohort_id"] or i["release_sha256"]!=CONFIG["archive_sha256"] or not t<=utc(i["recorded_at"])<t+timedelta(hours=3) or i["issue_time"] not in cycles or sorted(i["source_receipt_ids"])!=cycles[i["issue_time"]]["receipt_ids"]:
            raise ValueError("unqualified prospective ledger")
    # Shared outcome for identical nominal issue/horizon; do not duplicate labels.
    from ..rolling_evaluation import label_issues
    by_time={e["issue"]["issue_time"]:e for e in envs}
    for e in label_issues(root,iso(now)):by_time.setdefault(e["issue"]["issue_time"],e)
    envs=list(by_time.values())
    if not envs:return 0
    existing=prior_labels(root);total=0;errors=[]
    for source in LATENCY:
        pending=eligible(envs,now,source,existing)
        if not pending:continue
        # Limit batch span even when a provider was down for a long interval.
        first=utc(pending[0][0]);pending=[x for x in pending if utc(x[0])-first<=timedelta(days=7)]
        try:
            result=era5(pending,os.environ.get("CDS_API_KEY",""),contract) if source=="ERA5-Land" else imerg(pending)
            n=persist(root,source,result,pending,workflow);total+=n
            print("LABEL_ACQUISITION",source,"eligible",len(pending),"written",n,flush=True)
        except (ValueError,KeyError,TypeError,AssertionError,urllib.error.URLError,TimeoutError) as e:
            errors.append(source)
            print("LABEL_SOURCE_BLOCKED",source,type(e).__name__,getattr(e,"code",None),flush=True)
    # Retain valid evidence from a working independent source even if the other
    # is temporarily unavailable. Record the failed sources explicitly.
    if errors:
        report={"workflow_url":workflow,"checked_at":iso(now),"blocked_sources":errors,"valid_labels_written":total}
        atomic_append(root/"label_attempts"/now.strftime('%Y/%m')/(digest(report)+'.json'),canonical(report)+b'\n')
        print('LABEL_PARTIAL_SOURCE_FAILURE',','.join(errors),flush=True)
    return total

def main():
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True);a=p.parse_args()
    if os.environ.get("GITHUB_ACTIONS")!="true" or os.environ.get("GITHUB_REF")!="refs/heads/main" or os.environ.get("GITHUB_REPOSITORY")!="Trochez/UruQAI_Buenaventura_Live_Forecast":raise ValueError("main Actions only")
    print("LABELS_WRITTEN",run(a.data_dir,datetime.now(timezone.utc),"https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/"+os.environ["GITHUB_RUN_ID"]))
if __name__=="__main__":main()
