import math
import pytest
from backend.brier_updates import brier_direction,nondegrade,METHOD

@pytest.mark.parametrize("p,y,w,slope",[(.2,0.,.5,1.5),(.8,1.,.5,1.5),(.3,1.,.2,-.8)])
def test_brier_gradient_through_calibration(p,y,w,slope):
    z=math.log(p/(1-p))/slope;eps=1e-6
    sigmoid=lambda x:1/(1+math.exp(-slope*x))
    finite=w*((sigmoid(z+eps)-y)**2-(sigmoid(z-eps)-y)**2)/(2*eps)
    assert brier_direction(p,y,slope,w)==pytest.approx(finite,abs=1e-8)

def test_gate_rejects_any_brier_increase_and_lost_alert():
    old=dict(precision=.5,recall_issue=.5,recall_episode=.5,AP=.5,score=.5,tp=4,Brier=.1,fp=4)
    assert nondegrade(old,old)
    assert not nondegrade(old,dict(old,Brier=.1001))
    assert not nondegrade(old,dict(old,tp=3))

def test_empty_daily_refit_without_model_dependencies(tmp_path):
    from backend.refit_guard import run
    assert METHOD=="BRIER_CONSTRAINED_V1"
    r=run(tmp_path,"2026-12-10T00:00:00Z")
    assert r["status"]=="INSUFFICIENT_CLOSED_REAL_DATA"
    assert r["available_complete_issues"]==0
    assert r["promotion"] is False
    assert not list(tmp_path.glob("refit_candidates/*"))
