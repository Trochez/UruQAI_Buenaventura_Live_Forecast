from backend.evaluation import evaluate
from backend.metrics import aggregate_horizons,evaluate_common
from backend.contracts import MODELS,HORIZONS

def test_empty_evaluation_is_not_a_go(tmp_path):
    result,p,l=evaluate(tmp_path,"2026-12-09T12:00:00Z","prospective-v88f-001","ERA5-Land")
    assert result["eligible_issues"]==result["fully_labeled_issues"]==0
    assert result["scientific_status"]=="NO_GO"
    for part in result["partitions"]:
        assert len(part["rows"])==15 and len(part["aggregate"])==5
        for row in part["rows"]:
            assert row["coverage"] is None and row["AP"] is None and row["score"] is None
    assert p.count(b"\n")==l.count(b"\n")==1

def test_paired_metrics_aggregate():
    rows=evaluate_common([],{},"ERA5-Land","2026-12-09T12:00:00Z","test",True)
    assert all(r["CI"] is None and r["schema_version"]==1 for r in rows)
    assert all(x["micro"]["precision"] is None for x in aggregate_horizons(rows))
