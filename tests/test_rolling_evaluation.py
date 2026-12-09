from backend.rolling_evaluation import evaluate,canonical_issues
from backend.archive import CONFIG
from backend.contracts import HORIZONS,MODELS,iso,utc,digest
from datetime import timedelta
import pytest
def test_empty_no_fake_scores(tmp_path):
    r=evaluate(tmp_path,"2026-12-09T12:00:00Z")
    assert r["distinct_issues"]==0 and not r["history"]
    assert all(x["Brier"] is None for s in r["sources"] for x in s["rows"])
def test_actual_attempts_dedup_and_pending(tmp_path,monkeypatch):
    t="2026-12-09T12:00:00Z"
    def attempt(recorded):
        return {"valid_start":t,"recorded_at":recorded,"workflow_url":"test-only","frozen_preview":{"issue_time":t,"release_sha256":CONFIG["archive_sha256"],"rows":[{"model":m,"horizon":h,"p":.2,"alert":False,"warmup":True,"valid_end":iso(utc(t)+timedelta(hours=h))} for m in MODELS for h in HORIZONS]}}
    rows=[attempt("2026-12-09T09:00:00Z"),attempt("2026-12-09T10:00:00Z")]
    monkeypatch.setattr("backend.rolling_evaluation.records",lambda *a:rows)
    r=evaluate(tmp_path,"2026-12-09T11:00:00Z")
    assert r["attempts"]==2 and r["distinct_issues"]==1 and len(r["history"])==24
    assert sum(x["canonical"] for x in r["history"])==12
    assert all(x["rain_mm"] is None for x in r["history"])
    assert all(x["n_eligible"]==1 and x["n_evaluated"]==0 for s in r["sources"] for x in s["rows"])
def test_paired_actual_label_math(tmp_path,monkeypatch):
    t="2026-12-09T12:00:00Z";o={"valid_start":t,"recorded_at":"2026-12-09T09:00:00Z","workflow_url":"test-only","frozen_preview":{"issue_time":t,"release_sha256":CONFIG["archive_sha256"],"rows":[{"model":m,"horizon":h,"p":.8 if m=="hybrid" else .2,"alert":m=="hybrid","warmup":True,"valid_end":iso(utc(t)+timedelta(hours=h))} for m in MODELS for h in HORIZONS]}}
    monkeypatch.setattr("backend.rolling_evaluation.records",lambda *a:[o])
    monkeypatch.setattr("backend.rolling_evaluation.labels_as_of",lambda *a:{(t,24):{"rain_mm":90,"y":True,"available_at":"2026-12-15T12:00:00Z"}})
    r=evaluate(tmp_path,"2026-12-16T12:00:00Z")
    rows=r["sources"][0]["rows"]
    assert next(x for x in rows if x["model"]=="hybrid" and x["horizon"]==24)["Brier"]==pytest.approx(.04)
    assert next(x for x in rows if x["model"]=="lightgbm" and x["horizon"]==24)["fn"]==1
