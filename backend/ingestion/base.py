"""Calendar encoding reconstructed against all archived A issues."""
import math
from ..contracts import issue_time,HORIZONS

def base_features(issue,ecmwf):
    t=issue_time(issue)
    y=2*math.pi*t.timetuple().tm_yday/365.25
    h=2*math.pi*t.hour/24
    rows={r["horizon"]:r for r in ecmwf}
    if len(ecmwf)!=3 or set(rows)!=set(HORIZONS) or any(r["issue_time"]!=issue for r in ecmwf):
        raise ValueError("base requires matching three-horizon ECMWF rows")
    return {"issue_time":issue,"year_sin":math.sin(y),"year_cos":math.cos(y),"hour_sin":math.sin(h),"hour_cos":math.cos(h),**{f"forecast_rain_next_{h}h":rows[h]["rain_sum"] for h in HORIZONS}}
