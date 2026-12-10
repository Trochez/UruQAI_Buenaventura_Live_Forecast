from backend.acceptance_audit import audit
def test_empty_ledger_cannot_pass(tmp_path):
    result=audit(tmp_path,"2026-12-10T00:30:00Z",glossary_verified=True)
    assert result["passed"]==1
    assert result["goal"]=="PENDING"
    assert result["matched_intervals"]=={"ERA5-Land":0,"IMERG Early":0}
    assert result["promotion_verified"] is False
