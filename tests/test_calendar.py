import math
import pytest
from backend.ingestion.base import base_features

@pytest.mark.parametrize("issue,doy", [("2024-02-29T06:00:00Z",60),("2024-12-31T12:00:00Z",366),("2025-01-01T00:00:00Z",1)])
def test_leap_day(issue,doy):
    x=base_features(issue,[{"issue_time":issue,"horizon":h,"rain_sum":float(h)} for h in (24,48,72)])
    assert x["year_sin"]==pytest.approx(math.sin(2*math.pi*doy/365.25))
    assert x["year_cos"]==pytest.approx(math.cos(2*math.pi*doy/365.25))
    assert x["forecast_rain_next_72h"]==72
