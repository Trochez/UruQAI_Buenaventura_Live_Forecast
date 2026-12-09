from backend.refit_dataset import partition,collect
from backend.contracts import utc,iso
from datetime import timedelta
def test_no_fit_without_complete_real_data(tmp_path):
    assert collect(tmp_path,"2026-12-09T12:00:00Z")==[]
    assert partition([])==([],[])
def test_embargo_and_delayed_labels():
    start=utc("2025-01-01T00:00:00Z")
    samples=[]
    for i in range(500):
        t=start+i*timedelta(hours=6)
        samples.append({"issue_time":iso(t),"labels":[{"horizon":h,"available_at":iso(t+timedelta(days=8)),"y":i%3==0} for h in (24,48,72)]})
    tr,val=partition(samples)
    assert len(tr)>=240 and len(val)>=120
    boundary=utc(val[0]["issue_time"])
    assert all(utc(l["available_at"])<=boundary for s in tr for l in s["labels"])


def test_original_records_reconstruct(tmp_path):
    # Empty store cannot invent any accumulated context.
    from backend.rolling_forecast import persisted_context
    assert persisted_context(tmp_path,utc("2026-12-09T12:00:00Z"),"2026-12-09T18:00:00Z")=={}
