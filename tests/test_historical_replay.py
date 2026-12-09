from backend.historical_replay import build_replay
def test_replay_actual_archive():
    r=build_replay()
    assert r["kind"]=="HISTORICAL_REPLAY_A_IN_SAMPLE"
    assert r["issue_count"]==1399 and r["prediction_count"]==20985 and r["label_count"]==4197
    assert len(r["issues"][-1]["predictions"])==15
    assert len(r["metrics"])==15
