from datetime import datetime,timezone
import pytest
from backend.capture import check_admission
from backend.qualification_audit import audit_all,audit_cycle
def test_capture_disabled(tmp_path):
    with pytest.raises(ValueError,match="not authorized"):check_admission(tmp_path,{"capture_enabled":False},datetime.now(timezone.utc))
def test_no_cycles(tmp_path):
    assert audit_all(tmp_path)==[]
    with pytest.raises(ValueError,match="four audited"):check_admission(tmp_path,{"capture_enabled":True,"registration_status":"NOT_REGISTERED","qualification":{"status":"PASS","publication_basis":"observed_contemporaneous_retrieval"}},datetime.now(timezone.utc))
def test_invalid_report(tmp_path):
    with pytest.raises(ValueError,match="not a successful"):audit_cycle(tmp_path,{"issue_time":"2026-12-09T06:00:00Z","workflow_url":"https://example.invalid","kind":"qualification_not_forecast","status":"contract_pass"})
