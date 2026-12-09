from backend.model_lifecycle import compare,state,published_rows,FROZEN,PRIMARY
from backend.contracts import HORIZONS,MODELS,utc,iso
from datetime import timedelta
import pytest

def test_no_candidate_no_promotion(tmp_path):
    s=state(tmp_path,"2026-12-09T12:00:00Z")
    assert s["active"]==FROZEN and s["challenger"] is None
def test_pairing_requires_same_record_and_closed_label():
    t="2026-12-09T12:00:00Z";end=utc(t);v="a"*64
    def rows(p):
        return [{"model":m,"horizon":h,"p":p,"alert":True,"warmup":False,"valid_end":iso(end+timedelta(hours=h))} for m in MODELS for h in HORIZONS]
    o={"valid_start":t,"recorded_at":"2026-12-09T11:00:00Z","frozen_preview":{"rows":rows(.2)},"variants":{v:{"version":v,"ready_at":"2026-12-09T09:00:00Z","rows":rows(.8)}}}
    labels={(t,24):{"y":True,"available_at":"2026-12-15T12:00:00Z"}}
    result=compare({t:o},labels,FROZEN,v,"2026-12-09T09:00:00Z")
    x=next(x for x in result if x["model"]=="hybrid" and x["horizon"]==24)
    assert x["baseline"]["Brier"]==pytest.approx(.64)
    assert x["challenger"]["Brier"]==pytest.approx(.04)
    assert not x["adequate"]
    o["published_version"]=v
    assert published_rows(o)[0]["p"]==.8
    assert all(x["baseline"]["n_evaluated"]==0 for x in compare({t:o},labels,FROZEN,v,"2026-12-09T09:00:00Z"))
