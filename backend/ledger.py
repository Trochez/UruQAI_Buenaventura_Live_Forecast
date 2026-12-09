"""Immutable issue transactions. Git writer serialization remains required."""
from pathlib import Path
import os
import tempfile
import json
from .contracts import canonical, digest, validate_prediction_set

def append_issue(root, issue, predictions):
    validate_prediction_set(predictions)
    if issue["status"] != "valid" or issue["issue_id"] != predictions[0]["issue_id"]:
        raise ValueError("invalid issue transaction")
    if any(issue[k] != predictions[0][k] for k in ("issue_time","recorded_at","release_sha256","warmup")):
        raise ValueError("issue and predictions mismatch")
    if not issue.get("source_receipt_ids"):
        raise ValueError("source receipt required")
    key = issue["issue_id"]
    if key != digest([issue["cohort_id"],issue["release_sha256"],issue["issue_time"]]):
        raise ValueError("invalid issue ID")
    y,m=issue["issue_time"][:7].split("-")
    directory=Path(root)/"issues"/y/m
    directory.mkdir(parents=True,exist_ok=True)
    path=directory/(key+".json")
    envelope={"issue":issue,"predictions":sorted(predictions,key=lambda r:r["prediction_id"])}
    payload=canonical(envelope)+b"\n"
    fd,name=tempfile.mkstemp(dir=directory,prefix=".pending-")
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        try:
            os.link(name,path)
        except FileExistsError:
            if path.read_bytes()!=payload:
                raise ValueError("immutable issue conflict")
            return False
        return True
    finally:
        os.unlink(name)

def read_issues(root):
    for p in sorted(Path(root).glob("issues/*/*/*.json")):
        envelope=json.loads(p.read_bytes())
        validate_prediction_set(envelope["predictions"])
        i=envelope["issue"];rows=envelope["predictions"]
        if i["issue_id"]!=p.stem or i["issue_id"]!=digest([i["cohort_id"],i["release_sha256"],i["issue_time"]]):
            raise ValueError("issue identity mismatch")
        if i["status"]!="valid" or any(i[k]!=rows[0][k] for k in ("issue_id","issue_time","recorded_at","release_sha256","warmup")):
            raise ValueError("issue/prediction consistency failure")
        if "prediction_ids" in i and sorted(i["prediction_ids"])!=sorted(r["prediction_id"] for r in rows):
            raise ValueError("prediction manifest mismatch")
        yield envelope
