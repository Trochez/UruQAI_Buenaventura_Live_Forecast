from datetime import timedelta
from backend.ingestion.label_writer import eligible,LATENCY,run
from backend.contracts import utc
def test_eligibility_and_no_backfill():
    t="2026-12-09T12:00:00Z";d=utc(t)
    e=[{"issue":{"issue_time":t}}]
    assert eligible(e,d+timedelta(hours=23),"IMERG Early",{})==[]
    assert [h for _,h,_ in eligible(e,d+timedelta(hours=29),"IMERG Early",{})]==[24]
    assert [h for _,h,_ in eligible(e,d+timedelta(days=8),"ERA5-Land",{})]==[24,48,72]
def test_empty_no_network_or_fake_labels(tmp_path):
    assert run(tmp_path,utc("2026-12-09T12:00:00Z"),"https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/1")==0
    assert not list(tmp_path.iterdir())


def test_persist_receipt_links_real_path(tmp_path):
    from backend.ingestion.label_writer import persist
    from backend.contracts import iso
    from backend.labels import labels_as_of
    import json
    t="2026-12-09T12:00:00Z";d=utc(t)
    s={"source":"ERA5-Land","grid":(3.9,-77.0),"version":"fixture","snapshot_id":"fixture","interval_minutes":60,"timestamp_convention":"start","series":[{"start":iso(d+timedelta(hours=i)),"rain_mm":4.0,"quality_index":None} for i in range(24)]}
    result=s,b'fixture-bytes',{"fetched_at":"2026-12-16T12:00:00Z"}
    w="https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/1"
    assert persist(tmp_path,"ERA5-Land",result,[(t,24,None)],w)==1
    label=labels_as_of(tmp_path,"2026-12-16T12:00:00Z","ERA5-Land")[(t,24)]
    assert label["rain_mm"]==96 and label["y"] is True
    path=label["provenance_receipt"].split("/blob/data/")[1]
    receipt=json.loads((tmp_path/path).read_bytes())
    assert receipt["workflow_url"]==w and (tmp_path/receipt["payload_path"]).read_bytes()==b'fixture-bytes'
    assert persist(tmp_path,"ERA5-Land",result,[(t,24,label)],w)==0
