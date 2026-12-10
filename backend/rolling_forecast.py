"""Forward-looking original V8.8-F models with a rolling 96h archived forecast-input prefix. No refit, no new model, no certified ledger writes."""
import argparse,hashlib,json,math,os,re,tempfile,urllib.request,urllib.parse,urllib.error
from datetime import datetime,timedelta,timezone
from pathlib import Path
from .contracts import canonical,digest,finite_number,iso,utc,HORIZONS,MODELS
from .archive import ROOT,CONFIG,verified_release
from .ingestion.forecasts import LOCATION,ecmwf_request,ecmwf_features,gefs_request,gefs_features,fetch_json,GEFS_URL,parse
from .ingestion.base import base_features
from .ingestion.observations import imerg_query,parse_imerg,IMERG_URL
from .ingestion.qualify import atomic_append
from .ingestion.label_writer import IMERG_GRID

FORECAST_URL="https://api.open-meteo.com/v1/forecast"
VARS=["precipitation","temperature_2m","relative_humidity_2m","surface_pressure","wind_speed_10m"]
UNITS=["mm","°C","%","hPa","km/h"]
REPO="https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast"
HOUR=timedelta(hours=1)
HISTORY=96

def retrieve(url,body=None):
    if url.split("?")[0] not in (FORECAST_URL,IMERG_URL):raise ValueError("unexpected endpoint")
    data=canonical(body) if body else None
    request=urllib.request.Request(url,data=data,headers={"User-Agent":"UruQAI-academic-research/1.0","Accept":"application/json","Content-Type":"application/json"})
    begun=iso(datetime.now(timezone.utc))
    with urllib.request.urlopen(request,timeout=60) as resp:
        if resp.status!=200 or resp.geturl().split("?")[0]!=url.split("?")[0]:raise ValueError("unexpected response")
        raw=resp.read(5*1024*1024+1)
    if len(raw)>5*1024*1024:raise ValueError("response limit")
    return json.loads(raw),raw,{"endpoint":url.split("?")[0],"request_sha256":hashlib.sha256(url.encode()+b"\n"+(data or b"")).hexdigest(),"original_sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"request_started_at":begun,"fetched_at":iso(datetime.now(timezone.utc))}

def historical_slots(issue):
    """Six-hour forecast inputs in the 96h leading up to the next nominal issue."""
    t=utc(issue)
    return [iso(t-timedelta(hours=6*i)) for i in range(16,0,-1)]

def persisted_context(root,now,issue):
    """Earliest recorded pair per nominal slot, only receipts available before now."""
    from .ingestion.forecasts import gefs_run
    result={}
    for o in records(root,iso(now)):
        p=o["frozen_preview"];ctx=p["context"];t=o["valid_start"]
        slots=ctx.get("input_issue_times") or [iso(utc(t)-timedelta(hours=6*i)) for i in range(ctx["used_input_issues"],0,-1)]+[t]
        by={r["name"]:r for r in o["receipt_refs"]}
        for s in slots:
            if s>=issue or s in result:continue
            e=by.get("ecmwf:"+s);g=by.get("gefs_for:"+s) or by.get("gefs:"+gefs_run(s))
            if e is None or g is None:raise ValueError("missing persisted input pair")
            result[s]=(e,g)
    return result

def frozen_preview(now,root=None):
    import pandas as pd
    from .inference import _validate_inputs,_invoke_verified_release
    from .ingestion.forecasts import gefs_run
    t=now.replace(hour=now.hour//6*6,minute=0,second=0,microsecond=0)+timedelta(hours=6)
    issue=iso(t);raws=[];cache={}
    def fetch_gefs(i):
        q=gefs_request(i);key=canonical(q)
        if key not in cache:
            d,raw,m=fetch_json(GEFS_URL,q);cache[key]=(d,raw,m)
        d,raw,m=cache[key]
        raws.append(("gefs_for:"+i,raw,m))
        return gefs_features(i,d)
    def fetch_issue(i):
        for age in (6,12):
            run=iso(utc(i)-timedelta(hours=age))
            if utc(run)>now:continue
            try:
                d,raw,meta=fetch_json(ecmwf_request(i,run));e=ecmwf_features(i,run,d)
                break
            except (ValueError,KeyError,TypeError,urllib.error.URLError,TimeoutError) as err:
                if getattr(err,"code",None) in (401,402,403,429,503):raise
        else:raise ValueError("no ECMWF single run for "+i)
        g=fetch_gefs(i);raws.append(("ecmwf:"+i,raw,meta))
        return base_features(i,e),e,g,run
    def reuse(i,pair):
        e,g=pair
        eraw=(Path(root)/e["path"]).read_bytes();graw=(Path(root)/g["path"]).read_bytes()
        doc=json.loads(eraw);run=iso(parse(doc["hourly"]["time"][0]))
        ef=ecmwf_features(i,run,doc);gf=gefs_features(i,json.loads(graw))
        # Same original bytes and retrieval timestamps; preserve stored payload paths.
        raws.extend([("ecmwf:"+i,eraw,{k:v for k,v in e.items() if k!="name"}),("gefs_for:"+i,graw,{k:v for k,v in g.items() if k!="name"})])
        return base_features(i,ef),ef,gf,run
    current=fetch_issue(issue)
    saved=persisted_context(root,now,issue) if root is not None else {}
    past={}
    # Accumulate previous recorded inputs, then fill missing recent seed slots.
    for i,pair in sorted(saved.items()):past[i]=reuse(i,pair)
    seed=historical_slots(issue)
    for i in seed:
        if i in past:continue
        try:past[i]=fetch_issue(i)
        except (ValueError,KeyError,TypeError,urllib.error.URLError,TimeoutError) as err:
            print("ROLLING_CONTEXT_SLOT_UNAVAILABLE",i,type(err).__name__,getattr(err,"code",None),flush=True)
            if getattr(err,"code",None) in (401,402,403,429,503):break
    slots=sorted(past)+[issue]
    prefix=[past[i] for i in sorted(past)]+[current]
    from .model_lifecycle import variant_plan,FROZEN
    state,versions=variant_plan(root,iso(now)) if root is not None else ({"active":FROZEN,"challenger":None},{})
    variants={}
    with tempfile.TemporaryDirectory(prefix="uruqai-preview-") as tmp:
        root_tmp=Path(tmp);verified_release(root_tmp/"archive");release=root_tmp/"archive/release"
        schema=json.loads((release/"input_schema.json").read_text())
        frames=[pd.DataFrame([v[0] for v in prefix],columns=schema["base"]),pd.DataFrame([r for v in prefix for r in v[1]],columns=schema["ecmwf"]),pd.DataFrame([r for v in prefix for r in v[2]],columns=schema["gefs"])]
        assert all(not bool(v) for frame in frames[1:] for v in frame.publication_verified)
        checked=_validate_inputs(*frames,schema,historical_archive=True)
        pred=_invoke_verified_release(root_tmp,release,checked)
        selected=pred[pd.to_datetime(pred.issue_time,utc=True,format="mixed")==t]
        rows=[{"model":v.model,"horizon":int(v.horizon),"p":finite_number(float(v.p),0,1),"alert":bool(v.alert),"warmup":bool(v.warmup),"valid_end":iso(t+int(v.horizon)*HOUR)} for v in selected.itertuples()]
        for version,item in versions.items():
            # Only verified artifacts produced by the repository's own refit worker.
            # Replace the model file in this temporary extraction, never in the archive.
            (release/"models.joblib").write_bytes(item["artifact"].read_bytes())
            vp=_invoke_verified_release(root_tmp,release,checked)
            vs=vp[pd.to_datetime(vp.issue_time,utc=True,format="mixed")==t]
            vr=[{"model":v.model,"horizon":int(v.horizon),"p":finite_number(float(v.p),0,1),"alert":bool(v.alert),"warmup":bool(v.warmup),"valid_end":iso(t+int(v.horizon)*HOUR)} for v in vs.itertuples()]
            from .model_lifecycle import validate_variant
            variants[version]={"version":version,"ready_at":item["ready_at"],"report_id":item["report_id"],"rows":validate_variant(vr,issue)}

    if len(rows)!=15 or {(v["model"],v["horizon"]) for v in rows}!={(m,h) for m in MODELS for h in HORIZONS} or any(v["warmup"]!=(len(past)<112) for v in rows):raise ValueError("preview incomplete")
    if datetime.now(timezone.utc)>=t:raise ValueError("preview issue no longer future")
    amounts=[{"horizon":e["horizon"],"valid_end":iso(t+e["horizon"]*HOUR),"ecmwf_mm":e["rain_sum"],"gefs_mean_mm":g["gefs_mean_mm"]} for e,g in zip(current[1],current[2],strict=True)]
    context={"status":"COMPLETE" if all(i in past for i in seed) else "INCOMPLETE","requested_hours":96,"input_issues":len(past),"used_input_issues":len(past),"input_issue_times":slots,"start":slots[0],"end":issue,"source":"accumulated previously retrieved ECMWF/GEFS runs plus recent missing slots","publication_verified":False,"warmup_required_issues":112}
    return {"status":"EXPERIMENTAL_UNQUALIFIED","issue_time":issue,"ecmwf_run":current[3],"gefs_run":current[2][0]["gefs_run"],"release_sha256":CONFIG["archive_sha256"],"rows":rows,"variants":variants,"published_version":state["active"],"training":"original architecture; versioned candidates only","publication_verified":False,"context":context},amounts,raws

def observation_context(now,raws):
    clock=now.replace(minute=0,second=0,microsecond=0)
    for lag in (6,10):
        end=clock-lag*HOUR;begin=end-96*HOUR
        try:
            q=imerg_query(iso(begin),iso(end),"uruqai-context-96h")
            d,raw,m=retrieve(IMERG_URL,{"queries":[q]})
            series=parse_imerg(d,q,IMERG_GRID)
            by={utc(x["start"]):x for x in series["series"]}
            values=[]
            for i in range(96):
                t=begin+i*HOUR
                a,b=by.get(t),by.get(t+timedelta(minutes=30))
                if any(x is None or x["rain_mm"] is None or x["quality_index"] is None for x in (a,b)):raise ValueError("incomplete observed context")
                values.append({"end":iso(t+HOUR),"rain_mm":finite_number(a["rain_mm"],0)+finite_number(b["rain_mm"],0)})
            raws.append(("imerg_context",raw,m))
            return {"status":"COMPLETE","hours":96,"source":"IMERG Early satellite proxy","start":iso(begin),"end":iso(end),"lag_hours":lag,"rain_mm":sum(v["rain_mm"] for v in values),"hourly":values,"used_as_model_feature":False}
        except (ValueError,KeyError,TypeError,AssertionError,urllib.error.URLError,TimeoutError) as err:
            print("OBSERVATION_CONTEXT_UNAVAILABLE",lag,type(err).__name__,getattr(err,"code",None),flush=True)
            if getattr(err,"code",None) in (401,402,403,429,503):break
    return {"status":"UNAVAILABLE","hours":0,"source":"IMERG Early satellite proxy","used_as_model_feature":False}

def run(root,now,workflow,persist=True):
    root=Path(root)
    if not re.fullmatch(r"https://github\.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/[0-9]+",workflow):raise ValueError("workflow")
    preview,amounts,raws=frozen_preview(now,root)
    variants=preview.pop("variants",{})
    from .model_lifecycle import FROZEN
    active=preview.pop("published_version",FROZEN)
    observations=observation_context(now,raws)
    recorded=datetime.now(timezone.utc)
    start=utc(preview["issue_time"])
    if recorded>=start:raise ValueError("future window expired before recording")
    shard=Path(iso(recorded)[:4])/iso(recorded)[5:7]
    receipts=[]
    for name,raw,meta in raws:
        sha=hashlib.sha256(raw).hexdigest()
        if sha!=meta["original_sha256"] or len(raw)!=meta["bytes"] or utc(meta["fetched_at"])>recorded:raise ValueError("retrieval integrity")
        path=Path(meta.get("path",str(Path("rolling_raw")/shard/(sha+".json"))))
        receipts.append({**meta,"name":name,"path":str(path)})
        if persist:atomic_append(root/path,raw)
    out={"schema_version":2,"origin":"EXPERIMENTAL_ROLLING_FORECAST","recorded_at":iso(recorded),"valid_start":iso(start),"amounts":amounts,"observations":observations,"frozen_preview":preview,"variants":variants,"published_version":active,"receipt_refs":receipts,"workflow_url":workflow,"code_sha":os.environ.get("GITHUB_SHA","local-test"),"scientific_status":"NO_GO","qualified_prospective":False}
    if persist:atomic_append(root/"rolling"/shard/(digest(out)+".json"),canonical(out)+b"\n")
    print("ROLLING_FORECAST",json.dumps({"recorded_at":out["recorded_at"],"valid_start":out["valid_start"],"observations":{k:v for k,v in observations.items() if k!="hourly"},"amounts":amounts,"frozen_preview":preview},allow_nan=False),flush=True)
    return out

def records(root,as_of):
    cutoff=utc(as_of);records=[]
    for p in Path(root).glob("rolling/*/*/*.json"):
        o=json.loads(p.read_bytes())
        if o.get("schema_version")!=2:continue
        if p.stem!=digest(o) or o["origin"]!="EXPERIMENTAL_ROLLING_FORECAST" or o["qualified_prospective"] is not False or not utc(o["recorded_at"])<utc(o["valid_start"]):raise ValueError("rolling record integrity")
        for r in o["receipt_refs"]:
            q=Path(r["path"])
            if q.parts[:1]!=("rolling_raw",) or ".." in q.parts or q.is_absolute():raise ValueError("unsafe rolling receipt")
            raw=(Path(root)/q).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=r["original_sha256"] or len(raw)!=r["bytes"]:raise ValueError("rolling receipt mismatch")
        if utc(o["recorded_at"])<=cutoff:records.append(o)
    return sorted(records,key=lambda o:(utc(o["recorded_at"]),digest(o)))

def latest(root,as_of):
    history=records(root,as_of)
    return history[-1] if history else None

def due(root,now):
    target=now.replace(hour=now.hour//6*6,minute=0,second=0,microsecond=0)+timedelta(hours=6)
    return not any(utc(o['valid_start'])==target for o in records(root,iso(now)))

def main():
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True);p.add_argument("--probe",action="store_true");a=p.parse_args()
    if os.environ.get("GITHUB_ACTIONS")!="true" or os.environ.get("GITHUB_REPOSITORY")!="Trochez/UruQAI_Buenaventura_Live_Forecast":raise ValueError("repository actions only")
    if not a.probe and os.environ.get("GITHUB_REF")!="refs/heads/main":raise ValueError("main writer only")
    root=Path(a.data_dir)
    if sum(p.stat().st_size for p in root.rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts)>500_000_000:raise ValueError("data size guard")
    now=datetime.now(timezone.utc)
    if not a.probe and not due(root,now):
        print("ROLLING_ALREADY_CAPTURED_NEXT_ISSUE",iso(now),flush=True);return
    run(root,now,REPO+"/actions/runs/"+os.environ["GITHUB_RUN_ID"],not a.probe)
if __name__=="__main__":main()
