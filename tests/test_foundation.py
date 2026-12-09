import pytest
from backend.contracts import canonical, digest, event_label, issue_time, prediction_id, validate_prediction_set, MODELS,HORIZONS
from backend.ledger import append_issue, read_issues
from backend.archive import safe_name, manifest

def fixture():
    t="2026-12-09T00:00:00Z"
    release="f"*64
    cohort="fixture-not-live"
    issue={"issue_id":digest([cohort,release,t]),"issue_time":t,"recorded_at":"2026-12-09T01:00:00Z","release_sha256":release,"cohort_id":cohort,"status":"valid","source_receipt_ids":["fixture"],"warmup":True}
    from datetime import timedelta
    from backend.contracts import iso,utc
    rows=[]
    for h in HORIZONS:
        for m in MODELS:
            rows.append(dict(schema_version=1,origin="prospective",model=m,horizon=h,issue_id=issue["issue_id"],issue_time=t,recorded_at=issue["recorded_at"],release_sha256=release,warmup=True,valid_start=t,valid_end=iso(utc(t)+timedelta(hours=h)),p=.25,alert=False,provenance_receipt="fixture",prediction_id=prediction_id(release,t,h,m)))
    return issue, rows

def test_strict_event():
    assert not event_label(24,80)
    assert event_label(24,80.001)
    with pytest.raises(ValueError): event_label(48,float("nan"))

def test_grid():
    issue_time("2026-12-09T06:00:00Z")
    with pytest.raises(ValueError): issue_time("2026-12-09T06:01:00Z")

def test_canonical():
    assert digest({"b":1,"a":2})==digest({"a":2,"b":1})
    with pytest.raises(ValueError): canonical({"p":float("nan")})

def test_atomic_ledger(tmp_path):
    issue, rows=fixture()
    assert append_issue(tmp_path,issue,rows)
    assert not append_issue(tmp_path,issue,list(reversed(rows)))
    assert len(list(read_issues(tmp_path)))==1
    rows[0]["p"]=.7
    with pytest.raises(ValueError): append_issue(tmp_path,issue,rows)
    assert len(list(read_issues(tmp_path)))==1

def test_incomplete_rejected():
    _,rows=fixture()
    with pytest.raises(ValueError): validate_prediction_set(rows[:-1])

def test_bad_time():
    _,rows=fixture()
    rows[0]["recorded_at"]="2026-12-10T01:00:00Z"
    with pytest.raises(ValueError): validate_prediction_set(rows)

def test_archive_traversal():
    for p in ["../file","/etc/passwd","C:/file","x\\y"]:
        with pytest.raises(ValueError): safe_name(p)
    with pytest.raises(ValueError): manifest("0"*64+"  ../x")
