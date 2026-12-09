"""Independent proxy transforms; no predictor use and no automatic live writes."""
from datetime import timedelta
from .forecasts import LOCATION
from ..contracts import utc,iso,issue_time,finite_number,HORIZONS,event_label,digest
from ..labels import validate_label
from ..schema import validate

IMERG_URL="https://api.dynamical.org/v1/analyses"
IMERG_PRODUCT="nasa-imerg-analysis-early"
RAIN="precipitation_surface"
QI="precipitation_quality_index_surface"

def imerg_query(start,end,key):
    a=utc(start);b=utc(end)
    if not a<b or (b-a).total_seconds()%1800 or a.minute%30 or a.second or a.microsecond or b-a>timedelta(days=28):
        raise ValueError("invalid IMERG window")
    return {"queryId":key,"dataProductId":IMERG_PRODUCT,"location":LOCATION,"variables":[RAIN,QI],"startTime":start,"endTime":end}

def parse_imerg(doc,query,expected_grid=None):
    results=doc["results"]
    if len(results)!=1:raise ValueError("IMERG response count")
    r=results[0];p=r["dataProduct"];g=r["point"]["selected"]
    if r.get("queryId")!=query["queryId"] or p["id"]!=IMERG_PRODUCT or not p["version"] or not r["snapshotId"]:
        raise ValueError("IMERG product/identity")
    grid=(finite_number(g["latitude"]),finite_number(g["longitude"]))
    if any(abs(a-b)>.051 for a,b in zip(grid,(LOCATION["latitude"],LOCATION["longitude"]))) or (expected_grid is not None and grid!=tuple(expected_grid)):
        raise ValueError("IMERG grid")
    if r["variables"][RAIN]["unit"]!="kg m-2 s-1":raise ValueError("IMERG rate units")
    start,end=utc(query["startTime"]),utc(query["endTime"])
    times=r["analysisTimes"];n=int((end-start).total_seconds()/1800)
    if [utc(t) for t in times]!=[start+timedelta(minutes=30*i) for i in range(n)]:
        raise ValueError("IMERG half-hour axis")
    a=r["data"][RAIN];q=r["data"][QI]
    if len(a)!=n or len(q)!=n:raise ValueError("IMERG array count")
    series=[]
    for t,v,z in zip(times,a,q,strict=True):
        series.append({"start":t,"rain_mm":None if v is None else finite_number(v,0)*1800,"quality_index":None if z is None else finite_number(z,0,1)})
    return {"source":"IMERG Early","grid":grid,"version":p["version"],"snapshot_id":r["snapshotId"],"interval_minutes":30,"timestamp_convention":"start","series":series}

def parse_era5_hourly(rows,metadata,contract):
    """Accept only explicitly qualified, deaccumulated, hourly ERA5-Land point data.
    ARCO reports deaccumulated precipitation in m. No cumulative-to-hourly guess.
    """
    if contract.get("status")!="PASS" or contract.get("historical_parity") is not True:
        raise ValueError("ERA5-Land exact original target grid/window not qualified")
    if metadata.get("product")!="reanalysis-era5-land-timeseries" or metadata.get("unit")!="m" or metadata.get("aggregation")!="deaccumulated_hourly" or metadata.get("timestamp_convention")!="end":
        raise ValueError("ERA5-Land product/unit/window")
    if list(metadata["grid"])!=list(contract["grid"]) or not metadata.get("revision"):
        raise ValueError("ERA5-Land grid/revision")
    times=[utc(x["time"]) for x in rows]
    if not times or any(b-a!=timedelta(hours=1) for a,b in zip(times,times[1:])):raise ValueError("ERA5-Land hourly axis")
    # Negative deaccumulated values can arise from numerical packing artifacts.
    # Accept only sub-millimetre-roundoff (<=0.001 mm); larger negatives are missing,
    # never converted into observed dry hours. Raw values remain in the point receipt.
    series=[];clamped=0;rejected=0;negative=[]
    for t,r in zip(times,rows,strict=True):
        raw=r["total_precipitation"];v=None if raw is None else finite_number(raw)*1000
        if v is not None and v<0:
            negative.append(v)
            if v>=-0.001:v=0.0;clamped+=1
            else:v=None;rejected+=1
        series.append({"start":iso(t-timedelta(hours=1)),"rain_mm":v,"quality_index":None})
    if negative:print("ERA5_NEGATIVE_QC",len(negative),"min_mm",min(negative),"clamped",clamped,"rejected",rejected,flush=True)
    return {"source":"ERA5-Land","grid":tuple(metadata["grid"]),"version":metadata["revision"],"snapshot_id":metadata["revision"],"interval_minutes":60,"timestamp_convention":"start","series":series,"negative_qc":{"clamped":clamped,"rejected":rejected,"minimum_mm":min(negative) if negative else None}}

def label_from_series(issue,horizon,series,available_at,provenance_receipt,raw_sha256,supersedes=None):
    """Pure conversion; availability must come from an independently verified receipt."""
    if horizon not in HORIZONS:raise ValueError("horizon")
    t=issue_time(issue);end=t+timedelta(hours=horizon)
    if utc(available_at)<end:raise ValueError("outcome not closed")
    if series["source"] not in ("ERA5-Land","IMERG Early") or series["timestamp_convention"]!="start":
        raise ValueError("unexpected observation source")
    step=timedelta(minutes=series["interval_minutes"])
    if step!=(timedelta(minutes=30) if series["source"]=="IMERG Early" else timedelta(hours=1)):
        raise ValueError("unexpected observation interval")
    by_time={utc(x["start"]):x for x in series["series"]}
    if len(by_time)!=len(series["series"]):raise ValueError("duplicate observation")
    n=int((end-t)/step);values=[by_time.get(t+i*step) for i in range(n)]
    valid=all(x is not None and x["rain_mm"] is not None and (series["source"]!="IMERG Early" or x["quality_index"] is not None) for x in values)
    rain=sum(finite_number(x["rain_mm"],0) for x in values) if valid else None
    row=dict(schema_version=1,issue_time=issue,horizon=horizon,source=series["source"],source_revision=digest([series["version"],series["snapshot_id"],raw_sha256]),rain_mm=rain,available_at=available_at,grid_station_id=f'{series["source"]}:{series["grid"][0]},{series["grid"][1]}',interval_start=issue,interval_end=iso(end),quality_status="valid" if valid else "missing",provenance_receipt=provenance_receipt,y=event_label(horizon,rain) if valid else None,certification="proxy",supersedes=supersedes)
    return validate("label",validate_label(row))
