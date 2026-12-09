"""Read-only validation of durable qualification records and raw data."""
import gzip,hashlib,json,re
from datetime import timedelta
from pathlib import Path
from .contracts import canonical,digest,issue_time,utc
from .schema import validate
from .ingestion.forecasts import ecmwf_features,gefs_features,gefs_run
from .ingestion.base import base_features

RUN_URL=r"https://github\.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/[0-9]+"
WINDOW=timedelta(hours=3)
def load_receipt(root,issue,ref,workflow_url):
    t=issue_time(issue)
    shard=Path(issue[:4])/issue[5:7]
    rid=ref["receipt_id"]
    if not re.fullmatch(r"[0-9a-f]{64}",rid):raise ValueError("invalid receipt ID")
    expected=Path("receipts")/shard/(rid+".json")
    if ref["receipt_path"]!=str(expected):raise ValueError("receipt path mismatch")
    rec=validate("receipt",json.loads((root/expected).read_bytes()))
    if digest({k:v for k,v in rec.items() if k!="receipt_id"})!=rid or rec["receipt_id"]!=rid:
        raise ValueError("receipt hash mismatch")
    if rec["issue_time"]!=issue or rec["status"]!="valid" or rec["evidence_uri"]!=workflow_url:
        raise ValueError("receipt context mismatch")
    if not t<=utc(rec["first_seen_at"])<=utc(rec["fetched_at"])<t+WINDOW:
        raise ValueError("receipt outside admissible window")
    if not utc(rec["run_time"])<t:raise ValueError("future run")
    rawpath=Path("raw")/shard/(rec["original_sha256"]+".json.gz")
    if ref["raw_path"]!=str(rawpath):raise ValueError("raw path mismatch")
    with gzip.open(root/rawpath,"rb") as f:raw=f.read(5*1024*1024+1)
    if len(raw)!=rec["bytes"] or hashlib.sha256(raw).hexdigest()!=rec["original_sha256"]:
        raise ValueError("raw hash mismatch")
    meta=ref["retrieval"]
    if meta["http_status"]!=200 or meta["original_sha256"]!=rec["original_sha256"] or meta["request_sha256"]!=rec["request_hash"] or meta["fetched_at"]!=rec["fetched_at"] or meta["bytes"]!=len(raw) or not t<=utc(meta["request_started_at"])<=utc(meta["fetched_at"]):
        raise ValueError("retrieval evidence mismatch")
    return rec,json.loads(raw)

def audit_cycle(root,report):
    root=Path(root)
    issue=report["issue_time"];t=issue_time(issue)
    url=report["workflow_url"]
    if report["kind"]!="qualification_not_forecast" or report["status"]!="contract_pass" or not re.fullmatch(RUN_URL,url):
        raise ValueError("not a successful qualification record")
    if len(report["receipts"])!=2 or not t<=utc(report["observed_start"])<=utc(report["observed_end"])<t+WINDOW:
        raise ValueError("invalid qualification timing or count")
    rows={};receipts=[]
    for ref in report["receipts"]:
        rec,doc=load_receipt(root,issue,ref,url)
        if not utc(report["observed_start"])<=utc(ref["retrieval"]["request_started_at"])<=utc(rec["fetched_at"])<=utc(report["observed_end"]):
            raise ValueError("retrieval outside workflow interval")
        provider=rec["provider"]
        if provider in rows:raise ValueError("duplicate provider")
        if provider=="Open-Meteo" and rec["product"]=="ecmwf_ifs":
            if (rec["selected_lat"],rec["selected_lon"])!=(doc["latitude"],doc["longitude"]):raise ValueError("ECMWF receipt grid mismatch")
            rows[provider]=ecmwf_features(issue,rec["run_time"],doc)
        elif provider=="dynamical.org" and rec["product"]=="noaa-gefs-forecast-35-day":
            if rec["run_time"]!=gefs_run(issue) or (rec["selected_lat"],rec["selected_lon"])!=(4.0,-77.0):raise ValueError("GEFS receipt run/grid mismatch")
            rows[provider]=gefs_features(issue,doc,rec["snapshot_id"])
        else:raise ValueError("unexpected source")
        receipts.append(rec)
    if set(rows)!={"Open-Meteo","dynamical.org"}:raise ValueError("missing provider")
    e,g=rows["Open-Meteo"],rows["dynamical.org"]
    return {"issue_time":issue,"receipt_ids":sorted(r["receipt_id"] for r in receipts),"receipts":receipts,"base":base_features(issue,e),"ecmwf":e,"gefs":g,"workflow_url":url,"observed_end":report["observed_end"]}

def audit_all(root):
    out=[]
    for p in sorted(Path(root).glob("qualification/*/*/*.json")):
        out.append(audit_cycle(root,json.loads(p.read_bytes())))
    if len({r["issue_time"] for r in out})!=len(out):raise ValueError("duplicate cycle")
    return out
