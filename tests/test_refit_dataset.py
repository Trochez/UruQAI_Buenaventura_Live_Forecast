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


def test_no_reuse_of_attempted_validation(tmp_path):
    import json
    from backend.contracts import digest
    from backend.refit_dataset import next_partition,last_validation_end
    start=utc("2025-01-01T00:00:00Z")
    samples=[]
    for i in range(650):
        t=start+i*timedelta(hours=6)
        samples.append({"issue_time":iso(t),"labels":[{"horizon":h,"available_at":iso(t+timedelta(days=8)),"y":i%3==0} for h in (24,48,72)]})
    a,v=next_partition(tmp_path,samples[:500])
    assert len(v)>=120
    report={"status":"REJECTED","validation_new":len(v),"validation_start":v[0]["issue_time"],"validation_end":v[-1]["issue_time"],"as_of":iso(start+timedelta(days=200))}
    p=tmp_path/"refit_reports";p.mkdir();(p/(digest(report)+".json")).write_text(json.dumps(report))
    assert last_validation_end(tmp_path)==v[-1]["issue_time"]
    assert next_partition(tmp_path,samples[:550])==([],[])
    a2,v2=next_partition(tmp_path,samples)
    assert len(a2)>=240 and len(v2)>=120
    assert utc(v2[0]["issue_time"])>utc(v[-1]["issue_time"])
    assert all(utc(l["available_at"])<=utc(v2[0]["issue_time"]) for s in a2 for l in s["labels"])

def test_validation_requires_distinct_episodes():
    start=utc("2025-01-01T00:00:00Z")
    samples=[]
    for i in range(500):
        t=start+i*timedelta(hours=6)
        samples.append({"issue_time":iso(t),"labels":[{"horizon":h,"available_at":iso(t+timedelta(days=8)),"y":(i%3==0 if i<375 else i<410)} for h in (24,48,72)]})
    assert partition(samples)==([],[])
