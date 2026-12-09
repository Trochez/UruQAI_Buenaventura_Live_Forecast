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


def test_workflow_pattern_and_persistence(tmp_path,monkeypatch):
    from backend import rolling_forecast as mod
    from datetime import datetime,timezone
    import json
    t=mod.iso(datetime.now(timezone.utc)+timedelta(hours=2))
    p={"issue_time":t,"rows":[]}
    monkeypatch.setattr(mod,"frozen_preview",lambda now,root=None:(p,[],[]))
    monkeypatch.setattr(mod,"observation_context",lambda now,raws:{"status":"UNAVAILABLE","hours":0})
    result=mod.run(tmp_path,datetime.now(timezone.utc),"https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/1")
    path=next(tmp_path.glob("rolling/*/*/*.json"))
    assert json.loads(path.read_bytes())==result
