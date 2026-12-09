"""Separate experimental rolling forecasts. Never enters the certified V8.8-F ledger.

Rolling models fit 96 complete hourly IMERG Early proxy targets, using recently
retrieved ECMWF model features. No future labels or backdating. Frozen V8.8-F
preview is an unchanged inference, NOT a 96h refit or a certified emission.
"""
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

def forecast_rows(doc):
    if doc.get("utc_offset_seconds")!=0 or abs(finite_number(doc["latitude"])-LOCATION["latitude"])>.15 or abs(finite_number(doc["longitude"])-LOCATION["longitude"])>.15:raise ValueError("forecast UTC/grid")
    hr=doc["hourly"];ts=[parse(x) for x in hr["time"]]
    if not ts or any(b-a!=HOUR for a,b in zip(ts,ts[1:])):raise ValueError("forecast hour grid")
    for v,u in zip(VARS,UNITS,strict=True):
        if doc["hourly_units"][v]!=u or len(hr[v])!=len(ts):raise ValueError("forecast units/length")
    out={}
    for i,t in enumerate(ts):
        vs=[hr[v][i] for v in VARS]
        if any(v is None for v in vs):continue
        vs=[finite_number(v) for v in vs]
        if vs[0]<0 or not 0<=vs[2]<=100 or vs[4]<0:raise ValueError("weather range")
        a=2*math.pi*t.hour/24
        out[t]=vs+[math.sin(a),math.cos(a)]
    return out

def training_pairs(weather,series,start,end):
    if end-start!=96*HOUR:raise ValueError("96 hours required")
    by={utc(x["start"]):x for x in series["series"]}
    if len(by)!=len(series["series"]):raise ValueError("duplicate observation")
    x=[];y=[]
    for i in range(1,97):
        t=start+i*HOUR
        a=by.get(t-HOUR);b=by.get(t-timedelta(minutes=30))
        if t not in weather or any(z is None or z["rain_mm"] is None or z["quality_index"] is None for z in (a,b)):raise ValueError("incomplete 96-hour training window")
        x.append(weather[t]);y.append(finite_number(a["rain_mm"],0)+finite_number(b["rain_mm"],0))
    return x,y

def quantum_state(x):
    """Exact CPU simulation of a fixed two-qubit RY / CNOT / RZ feature map."""
    import numpy as np
    x=np.asarray(x,dtype=float)
    a=np.arctan(np.maximum(x[:,0],0))*2
    b=np.pi*np.clip(x[:,2]/100,0,1)
    ca,sa=np.cos(a/2),np.sin(a/2);cb,sb=np.cos(b/2),np.sin(b/2)
    z=np.stack([ca*cb,ca*sb,sa*sb,sa*cb],axis=1).astype(complex)
    phase=np.pi*np.tanh((x[:,1]-25)/10)+np.pi*np.tanh((x[:,3]-1000)/30)
    z*=np.exp(1j*phase[:,None]*np.array([-1,-.5,.5,1])[None,:])
    return z

def fit_predict(x,y,future):
    import numpy as np
    from lightgbm import LGBMRegressor
    x=np.asarray(x,float);y=np.asarray(y,float);future=np.asarray(future,float)
    if len(x)<24 or not np.isfinite(x).all() or not np.isfinite(y).all() or not np.isfinite(future).all():raise ValueError("insufficient fit")
    model=LGBMRegressor(objective="regression_l1",n_estimators=48,max_depth=3,num_leaves=7,min_child_samples=8,learning_rate=.05,random_state=42,n_jobs=1,verbosity=-1)
    model.fit(x,y)
    base=np.maximum(0,model.predict(future));res=y-np.maximum(0,model.predict(x))
    z=quantum_state(x);q=quantum_state(future)
    k=np.abs(z@z.conj().T)**2
    weights=np.linalg.solve(k+np.eye(len(x)),res)
    hybrid=np.maximum(0,base+(np.abs(q@z.conj().T)**2)@weights)
    if not np.isfinite(base).all() or not np.isfinite(hybrid).all():raise ValueError("invalid fitted output")
    return base,hybrid

def rolling_amounts(weather,series,start,end,future_start):
    import numpy as np
    x,y=training_pairs(weather,series,start,end)
    future=[weather[future_start+i*HOUR] for i in range(1,73)]
    # Chronological holdout is diagnostic only; the current fit uses all 96 hours.
    a,b=fit_predict(x[:72],y[:72],x[72:])
    holdout={"hours":24,"lightgbm_mae_mm":float(np.mean(np.abs(a-y[72:]))),"hybrid_mae_mm":float(np.mean(np.abs(b-y[72:])))}
    a,b=fit_predict(x,y,future)
    return [{"horizon":h,"valid_end":iso(future_start+h*HOUR),"ecmwf_mm":sum(row[0] for row in future[:h]),"rolling_lightgbm_mm":float(sum(a[:h])),"rolling_quantum_kernel_mm":float(sum(b[:h]))} for h in HORIZONS],holdout

def frozen_preview(now):
    import pandas as pd
    from .inference import _validate_inputs,_invoke_verified_release
    t=now.replace(hour=now.hour//6*6,minute=0,second=0,microsecond=0)+timedelta(hours=6)
    issue=iso(t);raws=[]
    for age in (6,12):
        run=iso(t-timedelta(hours=age))
        if utc(run)>now:continue
        try:
            d,raw,meta=fetch_json(ecmwf_request(issue,run));e=ecmwf_features(issue,run,d)
            raws.append(("ecmwf_single_run",raw,meta));break
        except (ValueError,KeyError,TypeError,urllib.error.URLError,TimeoutError) as err:
            if getattr(err,"code",None) in (401,402,403,429,503):raise
    else:raise ValueError("no current ECMWF single run")
    d,raw,meta=fetch_json(GEFS_URL,gefs_request(issue));g=gefs_features(issue,d)
    raws.append(("gefs",raw,meta))
    with tempfile.TemporaryDirectory(prefix="uruqai-preview-") as tmp:
        root=Path(tmp);verified_release(root/"archive");release=root/"archive/release"
        schema=json.loads((release/"input_schema.json").read_text())
        # This is deliberately NOT run_frozen admission. All source flags stay false.
        frames=[pd.DataFrame([base_features(issue,e)],columns=schema["base"]),pd.DataFrame(e,columns=schema["ecmwf"]),pd.DataFrame(g,columns=schema["gefs"])]
        assert all(not bool(v) for frame in frames[1:] for v in frame.publication_verified)
        checked=_validate_inputs(*frames,schema,historical_archive=True)
        pred=_invoke_verified_release(root,release,checked)
        rows=[{"model":v.model,"horizon":int(v.horizon),"p":float(v.p),"alert":bool(v.alert),"warmup":bool(v.warmup),"valid_end":iso(t+int(v.horizon)*HOUR)} for v in pred.itertuples()]
    if len(rows)!=15 or any(not v["warmup"] for v in rows):raise ValueError("preview incomplete")
    if datetime.now(timezone.utc)>=t:raise ValueError("preview issue no longer future")
    return {"status":"EXPERIMENTAL_UNQUALIFIED","issue_time":issue,"ecmwf_run":run,"gefs_run":g[0]["gefs_run"],"release_sha256":CONFIG["archive_sha256"],"rows":rows,"training":"frozen original weights; no rolling refit","publication_verified":False},raws

def run(root,now,workflow,persist=True):
    root=Path(root);clock=now.replace(minute=0,second=0,microsecond=0)
    start=clock+HOUR
    if start-now<timedelta(minutes=5):start+=HOUR
    if not re.fullmatch(r"https://github\.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/[0-9]+",workflow):raise ValueError("workflow")
    query={**LOCATION,"models":"ecmwf_ifs","hourly":",".join(VARS),"timezone":"GMT","past_hours":120,"forecast_hours":84}
    doc,raw,meta=retrieve(FORECAST_URL+"?"+urllib.parse.urlencode(query))
    weather=forecast_rows(doc);raws=[("ecmwf_latest",raw,meta)]
    future=[weather[start+i*HOUR] for i in range(1,73)]
    amounts=[{"horizon":h,"valid_end":iso(start+h*HOUR),"ecmwf_mm":sum(row[0] for row in future[:h]),"rolling_lightgbm_mm":None,"rolling_quantum_kernel_mm":None} for h in HORIZONS]
    training={"status":"UNAVAILABLE","hours":0,"source":"IMERG Early proxy","reason":"complete 96h window not available"}
    # Try at most two recent complete windows (provider availability can vary).
    for lag in (6,10):
        end=clock-lag*HOUR;begin=end-96*HOUR
        try:
            q=imerg_query(iso(begin),iso(end),"uruqai-rolling-96h")
            d,raw,m=retrieve(IMERG_URL,{"queries":[q]})
            series=parse_imerg(d,q,IMERG_GRID)
            amounts,holdout=rolling_amounts(weather,series,begin,end,start)
            raws.append(("imerg_training",raw,m))
            training={"status":"FITTED","hours":96,"source":"IMERG Early satellite proxy","start":iso(begin),"end":iso(end),"lag_hours":lag,"holdout":holdout,"features":"recent ECMWF model estimates and hour of day","models":["LightGBM rolling regressor","LightGBM + simulated 2-qubit fidelity-kernel residual regressor"]}
            break
        except (ValueError,KeyError,TypeError,AssertionError,urllib.error.URLError,TimeoutError) as err:
            training["reason"]=type(err).__name__
            print("ROLLING_TRAINING_UNAVAILABLE",lag,type(err).__name__,getattr(err,"code",None),flush=True)
            if getattr(err,"code",None) in (401,402,403,429,503):break
    try:
        preview,praw=frozen_preview(datetime.now(timezone.utc));raws+=praw
    except (ValueError,KeyError,TypeError,AssertionError,urllib.error.URLError,TimeoutError) as err:
        preview={"status":"UNAVAILABLE","reason":type(err).__name__,"rows":[]}
        print("FROZEN_PREVIEW_UNAVAILABLE",type(err).__name__,getattr(err,"code",None),flush=True)
    recorded=datetime.now(timezone.utc)
    if recorded>=start:raise ValueError("future window expired before recording")
    if preview["status"]=="EXPERIMENTAL_UNQUALIFIED" and utc(preview["issue_time"])<=recorded:raise ValueError("frozen preview expired")
    shard=Path(iso(recorded)[:4])/iso(recorded)[5:7]
    receipts=[]
    for name,raw,meta in raws:
        sha=hashlib.sha256(raw).hexdigest()
        if sha!=meta["original_sha256"] or len(raw)!=meta["bytes"] or utc(meta["fetched_at"])>recorded:raise ValueError("retrieval integrity")
        path=Path("rolling_raw")/shard/(sha+".json")
        receipts.append({"name":name,"path":str(path),**meta})
        if persist:atomic_append(root/path,raw)
    out={"schema_version":1,"origin":"EXPERIMENTAL_ROLLING_FORECAST","recorded_at":iso(recorded),"valid_start":iso(start),"amounts":amounts,"training":training,"frozen_preview":preview,"receipt_refs":receipts,"workflow_url":workflow,"code_sha":os.environ.get("GITHUB_SHA","local-test"),"scientific_status":"NO_GO","qualified_prospective":False}
    if persist:atomic_append(root/"rolling"/shard/(digest(out)+".json"),canonical(out)+b"\n")
    print("ROLLING_FORECAST",json.dumps({"recorded_at":out["recorded_at"],"valid_start":out["valid_start"],"training":training,"amounts":amounts,"frozen_preview":preview},allow_nan=False),flush=True)
    return out

def latest(root,as_of):
    cutoff=utc(as_of);records=[]
    for p in Path(root).glob("rolling/*/*/*.json"):
        o=json.loads(p.read_bytes())
        if p.stem!=digest(o) or o["origin"]!="EXPERIMENTAL_ROLLING_FORECAST" or o["qualified_prospective"] is not False or not utc(o["recorded_at"])<utc(o["valid_start"]):raise ValueError("rolling record integrity")
        for r in o["receipt_refs"]:
            q=Path(r["path"])
            if q.parts[:1]!=("rolling_raw",) or ".." in q.parts or q.is_absolute():raise ValueError("unsafe rolling receipt")
            raw=(Path(root)/q).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=r["original_sha256"] or len(raw)!=r["bytes"]:raise ValueError("rolling receipt mismatch")
        if utc(o["recorded_at"])<=cutoff:records.append(o)
    if not records:return None
    out=max(records,key=lambda o:utc(o["recorded_at"]))
    # Public metadata, not raw response bodies.
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True);p.add_argument("--probe",action="store_true");a=p.parse_args()
    if os.environ.get("GITHUB_ACTIONS")!="true" or os.environ.get("GITHUB_REPOSITORY")!="Trochez/UruQAI_Buenaventura_Live_Forecast":raise ValueError("repository actions only")
    if not a.probe and os.environ.get("GITHUB_REF")!="refs/heads/main":raise ValueError("main writer only")
    root=Path(a.data_dir)
    if sum(p.stat().st_size for p in root.rglob("*") if p.is_file() and ".git" not in p.relative_to(root).parts)>500_000_000:raise ValueError("data size guard")
    run(root,datetime.now(timezone.utc),REPO+"/actions/runs/"+os.environ["GITHUB_RUN_ID"],not a.probe)
if __name__=="__main__":main()
