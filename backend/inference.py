"""Frozen inference wrapper. Input acceptance is not source qualification."""
import json
import subprocess
import sys
from pathlib import Path
import tempfile
import pandas as pd
import numpy as np
from .archive import verified_release, CONFIG
from .runtime import inference_environment
from .contracts import HORIZONS, MODELS

def _times(series):
    if not series.astype(str).str.contains(r"(?:Z|\+00:00)$",regex=True).all():
        raise ValueError("explicit UTC timestamps required")
    t=pd.to_datetime(series,utc=True,errors="raise",format="mixed")
    if t.isna().any() or not t.dt.hour.isin([0,6,12,18]).all() or not (t.dt.minute.eq(0)&t.dt.second.eq(0)&t.dt.microsecond.eq(0)).all():
        raise ValueError("invalid six-hour issue grid")
    return t

def _validate_inputs(base,ecmwf,gefs,schema,*,historical_archive=False):
    frames=[base.copy(),ecmwf.copy(),gefs.copy()]
    for key,x in zip(("base","ecmwf","gefs"),frames,strict=True):
        if list(x.columns)!=schema[key] or x.empty:
            raise ValueError("exact input columns required: "+key)
        x["issue_time"]=_times(x["issue_time"])
        idx=["issue_time"] if key=="base" else ["issue_time","horizon"]
        if x.duplicated(idx).any():
            raise ValueError("duplicate input rows")
        if key!="base":
            if not x["horizon"].isin(HORIZONS).all() or not x.groupby("issue_time")["horizon"].nunique().eq(3).all():
                raise ValueError("three horizons required")
            verified=x["publication_verified"].map(lambda v: isinstance(v,(bool,np.bool_)) and bool(v))
            if not historical_archive and not verified.all():
                raise ValueError("unverified source: "+key)
            if historical_archive and not x["publication_verified"].map(lambda v: isinstance(v,(bool,np.bool_))).all():
                raise ValueError("invalid historical publication flag: "+key)
        excluded={"issue_time","horizon","gefs_run","snapshot_id","publication_verified"}
        for col in set(x.columns)-excluded:
            if not np.isfinite(pd.to_numeric(x[col],errors="raise")).all():
                raise ValueError("nonfinite feature: "+col)
    a,e,g=frames
    issues=set(a.issue_time)
    if set(e.issue_time)!=issues or set(g.issue_time)!=issues:
        raise ValueError("incomplete issue intersection")
    for h in HORIZONS:
        ar=a.set_index("issue_time")["forecast_rain_next_"+str(h)+"h"].sort_index()
        er=e[e.horizon.eq(h)].set_index("issue_time")["rain_sum"].sort_index()
        if (ar<0).any() or not np.allclose(ar,er,atol=.01,rtol=0):
            raise ValueError("base / ECMWF rain mismatch")
    if (e.rain_peak<0).any() or not g.gefs_members.eq(31).all() or not g.gefs_age_h.between(12,30).all() or not g.gefs_prob_exceed.between(0,1).all():
        raise ValueError("invalid forecast constraints")
    for col in ["gefs_mean_mm","gefs_sd_mm","gefs_min_mm","gefs_max_mm","gefs_p10_mm","gefs_p50_mm","gefs_p90_mm"]:
        if (g[col]<0).any():
            raise ValueError("negative ensemble feature")
    if g.snapshot_id.isna().any() or g.snapshot_id.astype(str).str.strip().eq("").any():
        raise ValueError("missing snapshot")
    runs=pd.to_datetime(g.gefs_run,utc=True,errors="raise",format="mixed")
    if not np.allclose((g.issue_time-runs).dt.total_seconds()/3600,g.gefs_age_h,rtol=0,atol=1e-8):
        raise ValueError("ensemble age mismatch")
    return [x.sort_values(["issue_time"]+(["horizon"] if "horizon" in x else [])) for x in frames]

def validate_inputs(base,ecmwf,gefs,schema):
    """Strict prospective contract; a historical override is not exposed."""
    return _validate_inputs(base,ecmwf,gefs,schema)

def _invoke_verified_release(root, release, frames):
    paths=[]
    for name,frame in zip(("base","ecmwf","gefs"),frames,strict=True):
        path=root/(name+".csv")
        frame.to_csv(path,index=False)
        paths.append(path)
    out=root/"output.csv"
    subprocess.run([sys.executable,"inference.py","--base",str(paths[0]),"--ecmwf",str(paths[1]),"--gefs",str(paths[2]),"--out",str(out)],cwd=release,check=True,timeout=1500,env=inference_environment())
    result=pd.read_csv(out)
    if len(result)!=15*len(frames[0]) or set(result.model)!=set(MODELS) or set(result.horizon)!=set(HORIZONS) or result.duplicated(["model","horizon","issue_time"]).any() or not result.p.between(0,1).all():
        raise ValueError("incomplete or invalid frozen output")
    return result

def run_frozen(base,ecmwf,gefs):
    """Strict prospective candidate inference; never writes a ledger."""
    with tempfile.TemporaryDirectory(prefix="uruqai-frozen-") as folder:
        root=Path(folder)
        verified_release(root/"archive")
        release=root/"archive/release"
        schema=json.loads((release/"input_schema.json").read_text())
        frames=validate_inputs(base,ecmwf,gefs,schema)
        return _invoke_verified_release(root,release,frames)

def replay_archived_a(n):
    """Replay only the hash-verified bundled A prefix, with flags unchanged.
    No external inputs, no prospective receipt and no ledger writes.
    """
    if type(n) is not int or not 1<=n<=1399:
        raise ValueError("invalid archived prefix length")
    with tempfile.TemporaryDirectory(prefix="uruqai-historical-only-") as folder:
        root=Path(folder)
        verified_release(root/"archive")
        release=root/"archive/release"
        schema=json.loads((release/"input_schema.json").read_text())
        a=pd.read_csv(release/"development_A.csv")[schema["base"]]
        e=pd.read_csv(release/"features_verified.csv")[schema["ecmwf"]]
        g=pd.read_csv(release/"gefs_verified.csv")[schema["gefs"]]
        for x in (a,e,g):
            x["issue_time"]=pd.to_datetime(x.issue_time,utc=True,format="mixed").dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        a=a.sort_values("issue_time").head(n)
        if len(a)!=n:
            raise ValueError("missing archived prefix")
        issues=set(a.issue_time)
        frames=_validate_inputs(a,e[e.issue_time.isin(issues)],g[g.issue_time.isin(issues)],schema,historical_archive=True)
        result=_invoke_verified_release(root,release,frames)
        result.attrs["origin"]="historical_replay_A"
        return result

def compare_predictions(got,expected,tolerance=1e-7):
    keys=["model","horizon","issue_time"]
    a=got.copy();b=expected.copy()
    for frame in (a,b):
        frame["issue_time"]=pd.to_datetime(frame.issue_time,utc=True,format="mixed")
    j=a.merge(b,on=keys,suffixes=("_got","_expected"),validate="one_to_one")
    if len(j)!=len(a) or len(j)!=len(b):
        raise ValueError("prediction rows differ")
    err=float(np.max(np.abs(j.p_got-j.p_expected))) if len(j) else 0.
    alerts=int((j.alert_got!=j.alert_expected).sum())
    warmup=int((j.warmup_got!=j.warmup_expected).sum())
    if not np.isfinite(err) or err>tolerance or alerts or warmup:
        detail=j.assign(abs_error=(j.p_got-j.p_expected).abs()).groupby(["model","horizon"]).abs_error.max().sort_values(ascending=False).head(8).to_dict()
        raise ValueError(f"frozen mismatch: {err}, {alerts}, {warmup}; by model/horizon: {detail}")
    return {"rows":len(j),"max_probability_error":err,"alert_mismatches":alerts,"warmup_mismatches":warmup}
