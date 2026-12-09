from backend.daily_evaluation import run

def test_empty_data_no_fabricated_evaluation(tmp_path):
    assert run(tmp_path,'2026-12-09T12:00:00Z')==0
    assert not (tmp_path/'metrics').exists()
