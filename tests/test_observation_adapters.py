import pytest
from datetime import timedelta
from backend.ingestion.observations import *
from backend.contracts import iso,utc
T="2026-12-09T00:00:00Z"
E="2026-12-10T00:00:00Z"

def fixture():
    q=imerg_query(T,E,"fixture")
    r={"queryId":"fixture","dataProduct":{"id":IMERG_PRODUCT,"version":"fixture"},"snapshotId":"fixture","point":{"selected":{"latitude":3.95,"longitude":-77.05}},"variables":{RAIN:{"unit":"kg m-2 s-1"}},"analysisTimes":[iso(utc(T)+timedelta(minutes=30*i)) for i in range(48)],"data":{RAIN:[80/48/1800]*48,QI:[.8]*48}}
    return {"results":[r]},q

def test_imerg_window_and_proxy():
    d,q=fixture();s=parse_imerg(d,q)
    for x in s["series"]:x["rain_mm"]=80/48
    # Use exactly representable values for the equality threshold.
    for i,x in enumerate(s["series"]):x["rain_mm"]=2 if i<40 else 0
    row=label_from_series(T,24,s,E,"fixture","0"*64)
    assert row["rain_mm"]==80 and row["y"] is False and row["certification"]=="proxy"
    s["series"][0]["rain_mm"]=2.01
    assert label_from_series(T,24,s,E,"fixture","0"*64)["y"] is True
    s["series"][0]["rain_mm"]=None
    assert label_from_series(T,24,s,E,"fixture","0"*64)["y"] is None
    with pytest.raises(ValueError,match="not closed"):label_from_series(T,48,s,E,"fixture","0"*64)

def test_imerg_fail_closed():
    d,q=fixture();d["results"][0]["data"][QI][0]=2
    with pytest.raises(ValueError):parse_imerg(d,q)
    d,q=fixture();d["results"][0]["analysisTimes"][1]=T
    with pytest.raises(ValueError):parse_imerg(d,q)

def test_era5_requires_target_equivalence():
    with pytest.raises(ValueError,match="not qualified"):parse_era5_hourly([],{},{"status":"PENDING"})
    meta={"product":"reanalysis-era5-land-timeseries","unit":"m","aggregation":"deaccumulated_hourly","timestamp_convention":"end","grid":[3.9,-77.0],"revision":"fixture"}
    contract={"status":"PASS","historical_parity":True,"grid":[3.9,-77.0]}
    rows=[{"time":iso(utc(T)+timedelta(hours=i+1)),"total_precipitation":.002} for i in range(24)]
    s=parse_era5_hourly(rows,meta,contract)
    assert label_from_series(T,24,s,E,"fixture","0"*64)["rain_mm"]==48
    meta["unit"]="mm"
    with pytest.raises(ValueError):parse_era5_hourly(rows,meta,contract)
