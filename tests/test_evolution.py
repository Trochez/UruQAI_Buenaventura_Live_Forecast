from backend.evolution import calibrated,candidate,evaluate
from backend.contracts import iso,utc
from datetime import timedelta
import json
from backend.archive import ROOT
def test_empty_no_candidate(tmp_path):
    r=evaluate(tmp_path,"2026-12-09T12:00:00Z")
    assert r["promotion"] is False and len(r["results"])==6
    assert all(x["status"]=="INSUFFICIENT_DATA" for x in r["results"])
def test_monotone_no_new_policy():
    assert calibrated(0,.5)==0 and calibrated(1,-.5)==1
    assert calibrated(.1,.5)<calibrated(.2,.5)
    assert abs(calibrated(.2,0)-.2)<1e-12
def test_delayed_labels_not_training():
    s=json.loads((ROOT/"config/evolution.json").read_text())
    t=utc("2025-01-01T00:00:00Z")
    rows=[(iso(t+i*timedelta(hours=6)),.2,False,i%5==0,iso(t+timedelta(days=400)),str(i)) for i in range(500)]
    r=candidate(rows,72,s)
    assert r["status"]=="INSUFFICIENT_DATA" and r["train"]==0
