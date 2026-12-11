from datetime import timezone,datetime
from backend import recovery
from backend.contracts import utc

def test_empty_no_labels_but_capture_needed(tmp_path):
    r=recovery.plan(tmp_path,utc("2026-12-10T21:00:00Z"))
    assert r["forecast"] is True and r["eligible"] is False
    assert len(r["cadence"]["missed"])==4

def test_closed_eligible_labels_without_backdating(tmp_path,monkeypatch):
    issues=[{"issue":{"issue_time":"2026-12-09T12:00:00Z"}},{"issue":{"issue_time":"2026-12-10T18:00:00Z"}}]
    monkeypatch.setattr(recovery,"label_issues",lambda *_:issues)
    assert recovery.label_due(tmp_path,utc("2026-12-10T16:59:59Z"))=={"ERA5-Land":0,"IMERG Early":0}
    assert recovery.label_due(tmp_path,utc("2026-12-10T17:00:00Z"))=={"ERA5-Land":0,"IMERG Early":1}
    assert recovery.label_due(tmp_path,utc("2026-12-17T12:00:00Z"))["ERA5-Land"]==4

def test_cadence_counts_missing_slots(tmp_path,monkeypatch):
    monkeypatch.setattr(recovery,"canonical_issues",lambda *_:([],{"2026-12-10T06:00:00Z":{},"2026-12-10T18:00:00Z":{}}))
    r=recovery.cadence(tmp_path,utc("2026-12-10T21:00:00Z"))
    assert r["coverage"]==.5 and r["missed"]==["2026-12-10T00:00:00Z","2026-12-10T12:00:00Z"]
