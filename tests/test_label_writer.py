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
