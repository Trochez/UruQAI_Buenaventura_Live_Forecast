"""Shared fail-closed primitives. Not a source qualification certificate."""
import hashlib
import json
import math
from datetime import datetime, timezone, timedelta

HORIZONS = (24, 48, 72)
MODELS = ("hybrid", "classical", "lightgbm", "lightgbm_pca", "ablation")
THRESHOLDS = {24:80, 48:120, 72:160}

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def utc(value):
    if not isinstance(value, str) or not value.endswith("Z"):
        raise ValueError("UTC RFC3339 Z required")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))

def iso(value):
    return value.astimezone(timezone.utc).isoformat().replace("+00:00","Z")

def issue_time(value):
    t = utc(value)
    if t.hour not in (0,6,12,18) or t.minute or t.second or t.microsecond:
        raise ValueError("issue must align to six-hour UTC grid")
    return t

def finite_number(value, low=None, high=None):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value):
        raise ValueError("finite number required")
    if low is not None and value < low or high is not None and value > high:
        raise ValueError("number outside bounds")
    return value

def event_label(horizon, rain_mm):
    return finite_number(rain_mm, 0) > THRESHOLDS[horizon]

def prediction_id(release, issue, horizon, model):
    return digest([release, issue, horizon, model])

def validate_prediction_set(rows):
    if len(rows) != 15 or {(r["horizon"],r["model"]) for r in rows} != {(h,m) for h in HORIZONS for m in MODELS}:
        raise ValueError("five families x three horizons required")
    shared = ("issue_id","issue_time","release_sha256","recorded_at","warmup","origin")
    for key in shared:
        if len({r[key] for r in rows}) != 1:
            raise ValueError("mixed issue: "+key)
    for r in rows:
        if r["schema_version"] != 1 or r["origin"] != "prospective":
            raise ValueError("prospective records only")
        t=issue_time(r["issue_time"])
        if not t <= utc(r["recorded_at"]) < t + timedelta(hours=24):
            raise ValueError("invalid recording time")
        if utc(r["valid_start"]) != t or utc(r["valid_end"]) != t+timedelta(hours=r["horizon"]):
            raise ValueError("invalid validity window")
        finite_number(r["p"], 0, 1)
        if type(r["alert"]) is not bool or type(r["warmup"]) is not bool:
            raise ValueError("boolean required")
        if r["prediction_id"] != prediction_id(r["release_sha256"], r["issue_time"],r["horizon"],r["model"]):
            raise ValueError("prediction ID mismatch")
        if not r["provenance_receipt"]:
            raise ValueError("missing provenance")
        canonical(r)
    return rows
