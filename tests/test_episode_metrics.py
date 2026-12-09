from backend.metrics import episode_metrics
import pytest

def test_frozen_episode_score():
    rows=[("2026-12-09T00:00:00Z",.9,True,True),("2026-12-09T06:00:00Z",.8,True,False),("2026-12-09T12:00:00Z",.7,False,True),("2026-12-09T18:00:00Z",.1,False,False)]
    m=episode_metrics(rows)
    assert m["n_episodes"]==2 and m["episode_hits"]==1
    assert m["false_groups"]==1 and m["false_groups_30d"]==30
    assert m["false_duration"]==.25
    assert m["score"]==pytest.approx(.2*(5/6)+.2*.5+.15*.5+.2*.5+.1*(1-.1875)+.1*.75)

def test_gap_and_undefined():
    rows=[("2026-12-09T00:00:00Z",.9,True,True),("2026-12-09T12:00:00Z",.7,False,True)]
    assert episode_metrics(rows)["n_episodes"]==2
    assert episode_metrics([])["score"] is None
    assert episode_metrics([("2026-12-09T00:00:00Z",.1,False,False)])["score"] is None
