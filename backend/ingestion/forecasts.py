"""Exact V76/V77 ECMWF and V80 GEFS feature transformations."""
from datetime import datetime,timedelta,timezone
import hashlib
import json
import math
import statistics
import urllib.parse
import urllib.request
from ..contracts import HORIZONS,THRESHOLDS,iso,issue_time,finite_number

ECMWF_URL="https://single-runs-api.open-meteo.com/v1/forecast"
GEFS_URL="https://api.dynamical.org/v1/forecasts"
VARS="precipitation relative_humidity_2m temperature_2m dew_point_2m surface_pressure wind_speed_10m wind_direction_10m cloud_cover cape total_column_integrated_water_vapour".split()
UNITS=["mm","%","°C","°C","hPa","km/h","°","%","J/kg","kg/m²"]
PRODUCT="noaa-gefs-forecast-35-day"
VAR="precipitation_surface"
LOCATION={"latitude":3.9015815,"longitude":-77.03824}
GRID=(344,412)

def parse(value):
    t=datetime.fromisoformat(value.replace("Z","+00:00"))
    if t.tzinfo is None:
        t=t.replace(tzinfo=timezone.utc)
    if t.utcoffset()!=timedelta(0):
        raise ValueError("non-UTC time")
    return t

def ecmwf_request(issue,run):
    t=issue_time(issue);r=parse(run)
    age=(t-r).total_seconds()/3600
    if age not in (6,12):
        raise ValueError("ECMWF must use original 6/12h age")
    query={**LOCATION,"models":"ecmwf_ifs","hourly":",".join(VARS),"timezone":"GMT","forecast_hours":80 if age==6 else 85,"run":r.strftime("%Y-%m-%dT%H:%M")}
    return ECMWF_URL+"?"+urllib.parse.urlencode(query)

def ecmwf_features(issue,run,doc,expected_rain=None):
    t=issue_time(issue);r=parse(run)
    ecmwf_request(issue,run)
    if doc.get("utc_offset_seconds")!=0 or abs(finite_number(doc["latitude"])-LOCATION["latitude"])>.002 or abs(finite_number(doc["longitude"])-LOCATION["longitude"])>.002:
        raise ValueError("ECMWF UTC/grid mismatch")
    hr=doc["hourly"];units=doc["hourly_units"];times=[parse(x) for x in hr["time"]]
    if not times or times[0]!=r or len(set(times))!=len(times) or any(b-a!=timedelta(hours=1) for a,b in zip(times,times[1:])):
        raise ValueError("ECMWF run origin/hourly axis mismatch")
    index={x:i for i,x in enumerate(times)}
    try: ids=[index[t+timedelta(hours=j)] for j in range(1,73)]
    except KeyError as e: raise ValueError("incomplete ECMWF window") from e
    data={}
    for k,unit in zip(VARS,UNITS,strict=True):
        if units.get(k)!=unit or len(hr[k])!=len(times):
            raise ValueError("ECMWF unit/length: "+k)
        data[k]=[finite_number(hr[k][i]) for i in ids]
    if min(data["precipitation"])<0:
        raise ValueError("negative precipitation")
    if expected_rain is not None and any(abs(sum(data["precipitation"][:h])-p)>.01000001 for h,p in zip(HORIZONS,expected_rain,strict=True)):
        raise ValueError("archived rainfall mismatch")
    rows=[]
    for h in HORIZONS:
        x={k:v[:h] for k,v in data.items()}
        row={"issue_time":issue,"horizon":h,"publication_verified":False,"rain_sum":sum(x["precipitation"]),"rain_peak":max(x["precipitation"])}
        for k in VARS[1:]:
            if k=="wind_direction_10m":continue
            row.update({k+"_mean":statistics.mean(x[k]),k+"_max":max(x[k]),k+"_min":min(x[k])})
        row["dewpoint_depression_mean"]=statistics.mean(a-b for a,b in zip(x["temperature_2m"],x["dew_point_2m"]))
        row["surface_pressure_change"]=x["surface_pressure"][-1]-x["surface_pressure"][0]
        row["wind_u_mean"]=statistics.mean(-a*math.sin(math.radians(b)) for a,b in zip(x["wind_speed_10m"],x["wind_direction_10m"]))
        row["wind_v_mean"]=statistics.mean(-a*math.cos(math.radians(b)) for a,b in zip(x["wind_speed_10m"],x["wind_direction_10m"]))
        rows.append(row)
    return rows

def gefs_run(issue):
    return iso((issue_time(issue)-timedelta(hours=12)).replace(hour=0,minute=0,second=0,microsecond=0))

def gefs_request(issue):
    return {"queries":[{"dataProductId":PRODUCT,"location":LOCATION,"variables":[VAR],"initTime":gefs_run(issue),"maxLeadTimeHours":102}]}

def gefs_features(issue,doc,expected_snapshot=None):
    t=issue_time(issue);r=parse(gefs_run(issue));age=int((t-r).total_seconds()/3600)
    if "results" in doc:
        if len(doc["results"])!=1: raise ValueError("GEFS result count")
        doc=doc["results"][0]
    product=doc["dataProduct"];snap=doc["snapshotId"];selected=doc["point"]["selected"];grid=selected["grid"]
    if product["id"]!=PRODUCT or product["version"]!="0.2.0" or not snap or (expected_snapshot is not None and snap!=expected_snapshot):
        raise ValueError("GEFS product/version/snapshot mismatch")
    if (grid["latitudeIndex"],grid["longitudeIndex"])!=GRID or (selected["latitude"],selected["longitude"])!=(4.0,-77.0):
        raise ValueError("GEFS grid mismatch")
    if doc["variables"][VAR]["unit"]!="kg m-2 s-1" or len(doc["forecasts"])!=1:
        raise ValueError("GEFS unit/forecast count")
    f=doc["forecasts"][0];leads=f["leadTimeHours"];times=f["validTimes"]
    if parse(f["initTime"])!=r or leads!=list(range(0,103,3)) or len(times)!=len(leads) or any(parse(v)!=r+timedelta(hours=l) for v,l in zip(times,leads)):
        raise ValueError("GEFS run/lead/time mismatch")
    members=f["ensembleMembers"]
    if sorted(m["member"] for m in members)!=list(range(31)) or any(len(m["data"][VAR])!=len(leads) for m in members):
        raise ValueError("GEFS member identity/array size")
    rows=[]
    for h in HORIZONS:
        vals=[]
        for m in members:
            x=[finite_number(v,0) for l,v in zip(leads,m["data"][VAR]) if age<l<=age+h]
            if len(x)!=h//3: raise ValueError("GEFS incomplete window")
            vals.append(sum(x)*10800)
        v=sorted(vals)
        rows.append(dict(issue_time=issue,horizon=h,gefs_run=iso(r),gefs_age_h=age,gefs_members=31,gefs_mean_mm=statistics.mean(v),gefs_sd_mm=statistics.pstdev(v),gefs_min_mm=v[0],gefs_max_mm=v[-1],gefs_p10_mm=v[3],gefs_p50_mm=v[15],gefs_p90_mm=v[27],gefs_prob_exceed=sum(x>THRESHOLDS[h] for x in v)/31,snapshot_id=snap,publication_verified=False))
    return rows

def fetch_json(url,body=None,limit=5*1024*1024):
    """Bounded HTTP, no paid credentials, no retry on billing/auth failures."""
    if url.split("?")[0] not in (ECMWF_URL,GEFS_URL):
        raise ValueError("unexpected endpoint")
    payload=None if body is None else json.dumps(body,allow_nan=False).encode()
    req=urllib.request.Request(url,data=payload,headers={"Accept":"application/json","Content-Type":"application/json","User-Agent":"UruQAI-academic-research/1.0"})
    start=datetime.now(timezone.utc)
    with urllib.request.urlopen(req,timeout=60) as response:
        if response.geturl().split("?")[0]!=url.split("?")[0]:
            raise ValueError("unexpected redirect")
        raw=response.read(limit+1)
        if len(raw)>limit:raise ValueError("response size limit")
        status=response.status
        headers={k.lower():v for k,v in response.headers.items() if k.lower() in ("date","content-type","retry-after","x-dynamical-work-units")}
    end=datetime.now(timezone.utc)
    doc=json.loads(raw)
    meta={"request_sha256":hashlib.sha256((url+"\n").encode()+(payload or b"")).hexdigest(),"original_sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"request_started_at":iso(start),"fetched_at":iso(end),"http_status":status,"headers":headers,"publication_verified":False}
    return doc,raw,meta
