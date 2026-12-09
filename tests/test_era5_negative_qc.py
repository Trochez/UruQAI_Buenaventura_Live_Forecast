from backend.ingestion.observations import parse_era5_hourly,label_from_series
from backend.contracts import utc,iso
from datetime import timedelta

def test_era5_negative_roundoff_and_invalid_hour():
    t=utc("2026-08-01T00:00:00Z")
    metadata={"product":"reanalysis-era5-land-timeseries","unit":"m","aggregation":"deaccumulated_hourly","timestamp_convention":"end","grid":[3.9,-77.0],"revision":"test"}
    contract={"status":"PASS","historical_parity":True,"grid":[3.9,-77.0]}
    rows=[{"time":iso(t+timedelta(hours=i+1)),"total_precipitation":v} for i,v in enumerate([-1e-7,-1e-4,.005])]
    s=parse_era5_hourly(rows,metadata,contract)
    assert [x["rain_mm"] for x in s["series"]]==[0.0,None,5.0]
    assert s["negative_qc"]["clamped"]==1 and s["negative_qc"]["rejected"]==1
    assert rows[0]["total_precipitation"]==-1e-7
