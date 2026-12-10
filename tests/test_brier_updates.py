import numpy as np
from backend.brier_updates import brier_direction,nondegrade
def test_brier_gradient_through_calibration():
    p=np.array([.2,.8]);y=np.array([0.,1.]);w=np.array([.5,.5]);slope=1.5
    z=np.log(p/(1-p))/slope;eps=1e-6
    sigmoid=lambda x:1/(1+np.exp(-slope*x))
    finite=w*((sigmoid(z+eps)-y)**2-(sigmoid(z-eps)-y)**2)/(2*eps)
    assert np.allclose(brier_direction(p,y,slope,w),finite,atol=1e-8)
def test_gate_rejects_any_brier_increase_and_lost_alert():
    old=dict(precision=.5,recall_issue=.5,recall_episode=.5,AP=.5,score=.5,tp=4,Brier=.1,fp=4)
    assert nondegrade(old,old)
    assert not nondegrade(old,dict(old,Brier=.1001))
    assert not nondegrade(old,dict(old,tp=3))
