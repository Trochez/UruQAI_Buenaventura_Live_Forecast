from backend.rolling_forecast import due
from backend.contracts import utc
def test_missing_next_issue_recovery(tmp_path,monkeypatch):
    now=utc("2026-12-09T19:30:00Z")
    assert due(tmp_path,now)
    monkeypatch.setattr("backend.rolling_forecast.records",lambda *args:[{"valid_start":"2026-12-10T00:00:00Z"}])
    assert not due(tmp_path,now)
    assert due(tmp_path,utc("2026-12-10T00:01:00Z"))
