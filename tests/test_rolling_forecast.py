from datetime import timedelta
from backend.contracts import utc,iso
from backend.rolling_forecast import forecast_rows,training_pairs,latest,VARS,UNITS
import pytest

def test_96_hour_training_complete_and_future_excluded():
    start=utc("2026-12-01T00:00:00Z");hour=timedelta(hours=1)
    weather={start+i*hour:[1,25,90,1000,5,0,1] for i in range(1,169)}
    s={"series":[{"start":iso(start+i*hour/2),"rain_mm":.5,"quality_index":.8} for i in range(192)]}
    x,y=training_pairs(weather,s,start,start+96*hour)
    assert len(x)==len(y)==96 and sum(y)==96
    s["series"].pop()
    with pytest.raises(ValueError,match="incomplete"):training_pairs(weather,s,start,start+96*hour)
def test_no_rolling_fabrication(tmp_path):
    assert latest(tmp_path,"2026-12-09T12:00:00Z") is None
