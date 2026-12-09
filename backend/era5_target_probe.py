"""Bounded ERA5-Land target-equivalence diagnostic against immutable development A.

No C/D, no live labels, no model changes. Credentials are optional GitHub secrets;
never print tokens or provider error response bodies.
"""
import csv,io,json,math,os,sys,urllib.request,urllib.error,zipfile
from datetime import timedelta
from .archive import ROOT,CONFIG,verified_release,sha
from .contracts import utc,iso,HORIZONS

URL="https://arco.datastores.ecmwf.int/cadl-arco-geo-009/arco/reanalysis_era5_land/sfc-pressure-precipitation/geoChunked.zarr"
CANDIDATE=(3.9,-77.0)
# One cell, two documented hourly timestamp conventions; no search over grids.
START="2024-06-11T00:00:00Z"
END="2025-06-11T00:00:00Z"
TOL_MM=.01

def compare(rows,values):
    output={}
    for convention in ("end","start"):
        errors=[];matches=0;missing=0;labels=0;count=0
        for row in rows:
            t=utc(row["issue_time"] if row["issue_time"].endswith("Z") else row["issue_time"].replace("+00:00","")+"Z")
            for h in HORIZONS:
                interval=[values.get(t+timedelta(hours=i)) for i in range(1 if convention=="end" else 0,h+1 if convention=="end" else h)]
                if any(x is None or not math.isfinite(x) or x<0 for x in interval):
                    missing+=1;continue
                estimate=sum(interval)
                expected=float(row[f"observed_rain_next_{h}h"])
                e=abs(estimate-expected);errors.append(e);matches+=e<=TOL_MM
                labels+=int((estimate>{24:80,48:120,72:160}[h])!=bool(int(float(row[f"y{h}"]))))
                count+=1
        output[convention]={"rows":count,"missing":missing,"max_error_mm":max(errors,default=None),"mean_error_mm":sum(errors)/len(errors) if errors else None,"within_0.01_mm":matches,"label_disagreements":labels}
    return output

def main():
    verified_release()
    key=os.environ.get("CDS_API_KEY","").strip()
    headers={"Authorization":"Bearer "+key} if key else {}
    request=urllib.request.Request(URL+"/.zmetadata",headers=headers)
    try:
        with urllib.request.urlopen(request,timeout=30) as response:
            if response.geturl().split("/")[2]!="arco.datastores.ecmwf.int":raise ValueError("unexpected metadata redirect")
            metadata=response.read(2*1024*1024+1)
            if len(metadata)>2*1024*1024:raise ValueError("metadata size limit")
            print("ERA5_METADATA_HTTP",response.status,"sha256",sha(metadata),"authenticated",bool(key),flush=True)
            md=json.loads(metadata)["metadata"]
            for name,attrs in sorted(md.items()):
                if name.endswith("/.zattrs"):
                    print("ERA5_ARRAY_METADATA",json.dumps({"path":name,"dimensions":attrs.get("_ARRAY_DIMENSIONS"),"units":attrs.get("units"),"standard_name":attrs.get("standard_name"),"long_name":attrs.get("long_name")}),flush=True)
    except urllib.error.HTTPError as e:
        print("BLOCKED_ERA5_ACCESS",e.code,"CDS_API_KEY_CONFIGURED",bool(key),flush=True);return 2
    except (urllib.error.URLError,TimeoutError,ValueError) as e:
        print("BLOCKED_ERA5_METADATA",type(e).__name__,flush=True);return 2
    import xarray as xr
    import pandas as pd
    try:
        ds=xr.open_zarr(URL,consolidated=True,storage_options={"headers":headers},chunks=None)
        print("ERA5_DATASET",json.dumps({"variables":list(ds.data_vars),"coordinates":list(ds.coords),"sizes":dict(ds.sizes)}),flush=True)
        # ARCO uses the ECMWF short name tp; authenticated metadata identifies it as Total precipitation in m.
        p=ds["tp"]
        if p.attrs.get("long_name")!="Total precipitation" or tuple(p.dims)!=("time","latitude","longitude"):
            raise ValueError("unexpected precipitation metadata")
        if p.attrs.get("units") not in ("m","m of water equivalent"):raise ValueError("unit mismatch")
        lon=CANDIDATE[1] if float(ds.longitude.min())<0 else CANDIDATE[1]%360
        selected=p.sel(latitude=CANDIDATE[0],longitude=lon,method="nearest").sel(time=slice(START[:-1],END[:-1]))
        lat=float(selected.latitude);lng=float(selected.longitude);lng=(lng+180)%360-180
        if abs(lat-CANDIDATE[0])>1e-6 or abs(lng-CANDIDATE[1])>1e-6 or selected.size>8800 or selected.size<8700:
            raise ValueError("point/window mismatch")
        arr=selected.load()
        values={pd.Timestamp(t).tz_localize("UTC").to_pydatetime():float(v)*1000 for t,v in zip(arr.time.values,arr.values,strict=True)}
        if len(values)!=selected.size:raise ValueError("duplicate time")
    except KeyError as e:
        missing=str(e.args[0]) if e.args else ""
        print("BLOCKED_ERA5_READ","KeyError",missing if missing in ("total_precipitation","latitude","longitude","time","metadata") else "[unlisted key]",flush=True);return 2
    except Exception as e:
        print("BLOCKED_ERA5_READ",type(e).__name__,flush=True);return 2
    with zipfile.ZipFile(ROOT/CONFIG["archive"]) as z:
        rows=list(csv.DictReader(io.TextIOWrapper(z.open("release/development_A.csv"))))
    assert len(rows)==1399
    result=compare(rows,values)
    print("ERA5_TARGET_DIAGNOSTIC",json.dumps({"candidate_grid":[lat,lng],"hourly_rows":len(values),"original_archive_sha256":CONFIG["archive_sha256"],"comparison":result,"historical_only":True,"tolerance_mm":TOL_MM}),flush=True)
    qualified=[k for k,v in result.items() if v["rows"]==4197 and v["missing"]==0 and v["within_0.01_mm"]==4197 and v["label_disagreements"]==0]
    print("ERA5_TARGET_CANDIDATE",json.dumps(qualified),flush=True)
    # A candidate requires independent source/rights and original target contract review.
    return 0 if len(qualified)==1 else 2
if __name__=="__main__":raise SystemExit(main())
