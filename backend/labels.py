"""Append-only label revisions; independent observations only."""
from datetime import timedelta
from pathlib import Path
import os
import tempfile
import json
from .contracts import issue_time, utc, canonical, digest, finite_number, HORIZONS, event_label

def validate_label(row):
    if row["schema_version"]!=1 or row["horizon"] not in HORIZONS:
        raise ValueError("invalid label schema or horizon")
    t=issue_time(row["issue_time"])
    end=t+timedelta(hours=row["horizon"])
    if utc(row["interval_start"])!=t or utc(row["interval_end"])!=end or utc(row["available_at"])<end:
        raise ValueError("invalid label window or availability")
    if row["certification"] not in ("proxy","ground"):
        raise ValueError("invalid certification")
    if row["source"] in ("ERA5-Land","IMERG Early") and row["certification"]!="proxy":
        raise ValueError("proxy cannot be ground")
    if not all(row[k] for k in ("source","source_revision","grid_station_id","provenance_receipt")):
        raise ValueError("missing provenance")
    if row["quality_status"]=="valid":
        y=event_label(row["horizon"],row["rain_mm"])
        if type(row["y"]) is not bool or row["y"]!=y:
            raise ValueError("label mismatch")
    elif row["quality_status"] in ("missing","rejected","pending"):
        if row["y"] is not None:
            raise ValueError("invalid label must be null")
        if row["rain_mm"] is not None:
            finite_number(row["rain_mm"],0)
    else:
        raise ValueError("invalid quality")
    canonical(row)
    return row

def label_id(row):
    return digest([row["issue_time"],row["horizon"],row["source"],row["source_revision"]])

def append_label(root,row):
    validate_label(row)
    key=label_id(row)
    y,m=row["issue_time"][:7].split("-")
    path=Path(root)/"labels"/y/m/(key+".json")
    path.parent.mkdir(parents=True,exist_ok=True)
    payload=canonical(row)+b"\n"
    previous=row.get("supersedes")
    if previous:
        if len(previous)!=64 or any(c not in "0123456789abcdef" for c in previous):
            raise ValueError("invalid supersedes ID")
        previous_path=path.parent/(previous+".json")
        if not previous_path.exists():
            raise ValueError("unknown predecessor")
        prior=json.loads(previous_path.read_bytes())
        if any(prior[k]!=row[k] for k in ("source","issue_time","horizon","grid_station_id","certification")) or utc(prior["available_at"])>=utc(row["available_at"]):
            raise ValueError("invalid revision chain")
    fd,name=tempfile.mkstemp(dir=path.parent,prefix=".pending-")
    try:
        with os.fdopen(fd,"wb") as f:
            f.write(payload);f.flush();os.fsync(f.fileno())
        try:
            os.link(name,path)
        except FileExistsError:
            if path.read_bytes()!=payload:
                raise ValueError("immutable label conflict")
            return False
        return True
    finally:
        os.unlink(name)

def labels_as_of(root,as_of,source):
    cutoff=utc(as_of)
    selected={}
    for p in Path(root).glob("labels/*/*/*.json"):
        row=validate_label(json.loads(p.read_bytes()))
        if row["source"]!=source or utc(row["available_at"])>cutoff:
            continue
        k=(row["issue_time"],row["horizon"])
        if k in selected and utc(row["available_at"])==utc(selected[k]["available_at"]) and row!=selected[k]:
            raise ValueError("ambiguous revisions")
        if k not in selected or utc(row["available_at"])>utc(selected[k]["available_at"]):
            selected[k]=row
    return {k:r for k,r in selected.items() if r["quality_status"]=="valid"}
