from backend.rolling_forecast import historical_slots,latest
from backend.contracts import utc
from datetime import timedelta
def test_96h_prefix_grid():
    t="2026-12-09T12:00:00Z";slots=historical_slots(t)
    assert len(slots)==16 and len(set(slots))==16
    assert utc(t)-utc(slots[0])==timedelta(hours=96)
    assert utc(t)-utc(slots[-1])==timedelta(hours=6)
    assert all(utc(b)-utc(a)==timedelta(hours=6) for a,b in zip(slots,slots[1:]))
def test_no_rolling_fabrication(tmp_path):
    assert latest(tmp_path,"2026-12-09T12:00:00Z") is None
