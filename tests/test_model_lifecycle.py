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


def test_gate_positive_and_negative_cases(monkeypatch):
    from backend import model_lifecycle as m
    monkeypatch.setattr(m,'MIN_PAIRS',12);monkeypatch.setattr(m,'MIN_EVENTS',2)
    v='a'*64;start=utc('2026-01-01T00:00:00Z');first={};labels={}
    for i in range(12):
        t=start+timedelta(hours=6*i);ts=iso(t);y=i%2==0
        def rows(p):return [{'model':model,'horizon':h,'p':p,'alert':y,'warmup':False,'valid_end':iso(t+timedelta(hours=h))} for model in MODELS for h in HORIZONS]
        first[ts]={'valid_start':ts,'recorded_at':iso(t-timedelta(hours=1)),'frozen_preview':{'rows':rows(.6 if y else .4)},'variants':{v:{'version':v,'ready_at':'2025-12-01T00:00:00Z','rows':rows(.9 if y else .1)}}}
        for h in HORIZONS:labels[ts,h]={'y':y,'available_at':iso(t+timedelta(days=8))}
    rs=m.compare(first,labels,FROZEN,v,'2025-12-01T00:00:00Z')
    assert all(x['adequate'] and x['no_degradation'] and x['improved'] for x in rs)
    for o in first.values():
        for p in o['variants'][v]['rows']:p['p']=1-p['p']
    rs=m.compare(first,labels,FROZEN,v,'2025-12-01T00:00:00Z')
    assert all(x['adequate'] and not x['no_degradation'] for x in rs)


def test_promotion_and_rollback_persist_chain(tmp_path,monkeypatch):
    from backend import model_lifecycle as m
    from datetime import datetime,timezone
    v='a'*64;ready='2026-01-01T00:00:00Z'
    available={v:{'version':v,'ready_at':ready,'report_id':'test-only'}}
    monkeypatch.setattr(m,'candidates',lambda *a:available)
    monkeypatch.setattr('backend.rolling_evaluation.canonical_issues',lambda *a:([],{}))
    monkeypatch.setattr(m,'labels_as_of',lambda *a:{})
    old={k:0.5 for k in m.UP+m.DOWN};new=dict(old,score=.6,Brier=.4)
    gate=[{'adequate':True,'no_degradation':True,'improved':True,'baseline':old,'challenger':new}]
    monkeypatch.setattr(m,'compare',lambda *a:gate)
    now=iso(datetime.now(timezone.utc))
    assert m.decision(tmp_path,now,persist=True)['status']=='PROMOTE'
    after=iso(datetime.now(timezone.utc)+timedelta(seconds=1))
    assert m.state(tmp_path,after)['active']==v
    # The frozen reference outperforms the active candidate on the same later pairs.
    monkeypatch.setattr(m,'compare',lambda *a:gate)
    assert m.decision(tmp_path,after,persist=True)['status']=='ROLLBACK'
    after=iso(datetime.now(timezone.utc)+timedelta(seconds=2))
    s=m.state(tmp_path,after)
    assert s['active']==FROZEN and s['challenger'] is None and len(s['events'])==2
