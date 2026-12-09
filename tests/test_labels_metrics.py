import pytest
from backend.labels import append_label, label_id, labels_as_of, validate_label
from backend.metrics import binary_metrics, average_precision

def row(**kwargs):
    r=dict(schema_version=1,issue_time="2026-12-09T00:00:00Z",horizon=24,interval_start="2026-12-09T00:00:00Z",interval_end="2026-12-10T00:00:00Z",available_at="2026-12-10T01:00:00Z",source="ERA5-Land",source_revision="1",grid_station_id="fixture",provenance_receipt="fixture-not-live",certification="proxy",quality_status="valid",rain_mm=80.,y=False,supersedes=None)
    r.update(kwargs)
    return r

def test_revision(tmp_path):
    r=row()
    assert append_label(tmp_path,r)
    assert not append_label(tmp_path,r)
    updated=row(source_revision="2",available_at="2026-12-11T01:00:00Z",rain_mm=81.,y=True,supersedes=label_id(r))
    assert append_label(tmp_path,updated)
    assert list(labels_as_of(tmp_path,"2026-12-10T03:00:00Z","ERA5-Land").values())[0]["y"] is False
    assert list(labels_as_of(tmp_path,"2026-12-11T03:00:00Z","ERA5-Land").values())[0]["y"] is True
    assert not labels_as_of(tmp_path,"2026-12-11T03:00:00Z","IMERG Early")

def test_label_rejects():
    for r in [row(y=True),row(available_at="2026-12-09T02:00:00Z"),row(certification="ground"),row(rain_mm=-1)]:
        with pytest.raises(ValueError): validate_label(r)

def test_metrics():
    m=binary_metrics([(.9,True,True),(.8,True,False),(.7,False,True),(.1,False,False)])
    assert [m[k] for k in ("tp","fp","tn","fn")]==[1,1,1,1]
    assert m["precision"]==m["recall_issue"]==.5
    assert m["AP"]==pytest.approx(5/6)
    assert m["Brier"]==pytest.approx(.1875)
    assert average_precision([.5,.5],[True,False])==.5
    assert binary_metrics([])["Brier"] is None
    assert binary_metrics([(.1,False,False)])["AP"] is None
