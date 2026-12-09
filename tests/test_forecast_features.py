import pytest
from datetime import timedelta
from backend.ingestion.forecasts import *
from backend.contracts import utc

ISSUE="2026-12-09T12:00:00Z"
RUN="2026-12-09T06:00:00Z"

def efixture():
    start=utc(RUN)
    return {"latitude":LOCATION["latitude"],"longitude":LOCATION["longitude"],"utc_offset_seconds":0,"hourly_units":dict(zip(VARS,UNITS)),"hourly":{"time":[iso(start+timedelta(hours=i)) for i in range(80)],**{k:[1.0]*80 for k in VARS}}}

def gfixture():
    run=utc(gefs_run(ISSUE))
    leads=list(range(0,103,3))
    return {"results":[{"dataProduct":{"id":PRODUCT,"version":"0.2.0"},"snapshotId":"fixture","point":{"selected":{"latitude":4.0,"longitude":-77.0,"grid":{"latitudeIndex":344,"longitudeIndex":412}}},"variables":{VAR:{"unit":"kg m-2 s-1"}},"forecasts":[{"initTime":iso(run),"leadTimeHours":leads,"validTimes":[iso(run+timedelta(hours=l)) for l in leads],"ensembleMembers":[{"member":m,"data":{VAR:[None]+[1/3600]*34}} for m in range(31)]}]}]}

def test_ecmwf_window():
    d=efixture()
    rows=ecmwf_features(ISSUE,RUN,d)
    assert [r["rain_sum"] for r in rows]==[24,48,72]
    assert not any(r["publication_verified"] for r in rows)
    assert rows[0]["wind_u_mean"]==pytest.approx(-math.sin(math.radians(1)))
    d["hourly"]["time"][0]=ISSUE
    with pytest.raises(ValueError):ecmwf_features(ISSUE,RUN,d)

def test_ecmwf_fail_closed():
    d=efixture();d["hourly"]["cape"][20]=None
    with pytest.raises(ValueError):ecmwf_features(ISSUE,RUN,d)
    d=efixture();d["hourly_units"]["surface_pressure"]="Pa"
    with pytest.raises(ValueError):ecmwf_features(ISSUE,RUN,d)
    d=efixture();d["latitude"]+=.01
    with pytest.raises(ValueError):ecmwf_features(ISSUE,RUN,d)

def test_gefs():
    d=gfixture();rows=gefs_features(ISSUE,d)
    assert [r["gefs_mean_mm"] for r in rows]==pytest.approx([24,48,72])
    assert [r["gefs_sd_mm"] for r in rows]==[0,0,0]
    assert [r["gefs_p90_mm"] for r in rows]==pytest.approx([24,48,72])
    assert not any(r["publication_verified"] for r in rows)
    assert gefs_run("2026-12-09T06:00:00Z")=="2026-12-08T00:00:00Z"
    d["results"][0]["forecasts"][0]["ensembleMembers"].pop()
    with pytest.raises(ValueError):gefs_features(ISSUE,d)

def test_gefs_missing_and_grid():
    d=gfixture();d["results"][0]["forecasts"][0]["ensembleMembers"][0]["data"][VAR][6]=None
    with pytest.raises(ValueError):gefs_features(ISSUE,d)
    d=gfixture();d["results"][0]["point"]["selected"]["grid"]["longitudeIndex"]=413
    with pytest.raises(ValueError):gefs_features(ISSUE,d)
