"""Immutable champion/challenger decisions for the experimental rolling stream.
Never changes the frozen archive, qualified cohort, or historical predictions.
"""
import hashlib,json,re
from pathlib import Path
from datetime import datetime,timezone
from .archive import CONFIG
from .contracts import canonical,digest,utc,iso,HORIZONS,MODELS,finite_number
from .labels import labels_as_of
from .metrics import episode_metrics
from .ingestion.qualify import atomic_append

FROZEN=CONFIG["archive_sha256"]
PRIMARY=("lightgbm","hybrid")
MIN_PAIRS=120
MIN_EVENTS=10
UP=("precision","recall_issue","recall_episode","AP","score","tp")
DOWN=("Brier","fp")

def candidates(root,as_of):
    root=Path(root);out={}
    for p in root.glob("refit_reports/*.json"):
        report=json.loads(p.read_bytes())
        if p.stem!=digest(report):raise ValueError("refit report integrity")
        if report["status"]!="SHADOW_CANDIDATE":continue
        if report.get("archive_sha256")!=FROZEN or report.get("promotion") is not False:raise ValueError("candidate origin")
        if not report.get("ready_at") or utc(report["ready_at"])>utc(as_of):continue
        if utc(report["ready_at"])<utc(report["as_of"]):raise ValueError("candidate timing")
        rows=report["results"]
        if len(rows)!=6 or {(x["model"],x["horizon"]) for x in rows}!={(m,h) for m in PRIMARY for h in HORIZONS} or not all(x["pass"] is True for x in rows):raise ValueError("candidate acceptance report")
        version=report["artifact_sha256"]
        if not re.fullmatch("[a-f0-9]{64}",version) or version==FROZEN:raise ValueError("candidate version")
        artifact=root/"refit_candidates"/(version+".joblib")
        if not artifact.is_file() or artifact.is_symlink() or artifact.stat().st_size>80_000_000 or hashlib.sha256(artifact.read_bytes()).hexdigest()!=version:raise ValueError("candidate artifact integrity")
        item={"version":version,"ready_at":report["ready_at"],"report_id":p.stem,"artifact":artifact}
        if version not in out or utc(item["ready_at"])<utc(out[version]["ready_at"]):out[version]=item
    return out

def state(root,as_of,available=None):
    available=candidates(root,as_of) if available is None else available
    events=[]
    for p in Path(root).glob("model_decisions/*.json"):
        e=json.loads(p.read_bytes())
        if p.stem!=digest(e):raise ValueError("decision integrity")
        if utc(e["recorded_at"])<=utc(as_of):events.append(e)
    events.sort(key=lambda e:utc(e["recorded_at"]))
    active=FROZEN;since=None;used=set()
    for e in events:
        v=e["candidate"];action=e["action"]
        if e["from_version"]!=active or v not in available or utc(available[v]["ready_at"])>=utc(e["recorded_at"]):raise ValueError("decision chain")
        if action=="PROMOTE":
            if e["to_version"]!=v or v in used:raise ValueError("invalid promotion")
            active=v;since=e["recorded_at"];used.add(v)
        elif action=="REJECT":
            if e["to_version"]!=active or v in used:raise ValueError("invalid rejection")
            used.add(v)
        elif action=="ROLLBACK":
            if v!=active or e["to_version"]!=FROZEN:raise ValueError("invalid rollback")
            active=FROZEN;since=e["recorded_at"]
        else:raise ValueError("invalid decision")
    waiting=sorted((x for v,x in available.items() if v not in used and v!=active),key=lambda x:(utc(x["ready_at"]),x["version"]))
    return {"active":active,"active_since":since,"challenger":waiting[0]["version"] if waiting else None,"events":events}

def variant_plan(root,as_of):
    available=candidates(root,as_of);s=state(root,as_of,available)
    selected={v:available[v] for v in (s["active"],s["challenger"]) if v and v!=FROZEN}
    return s,selected

def validate_variant(rows,t):
    if len(rows)!=15 or {(r["model"],r["horizon"]) for r in rows}!={(m,h) for m in MODELS for h in HORIZONS}:raise ValueError("variant prediction set")
    from datetime import timedelta
    for r in rows:
        finite_number(r["p"],0,1)
        if type(r["alert"]) is not bool or type(r["warmup"]) is not bool or utc(r["valid_end"])!=utc(t)+timedelta(hours=r["horizon"]):raise ValueError("variant prediction window")
    return rows

def version_rows(o,v):
    if v==FROZEN:return o["frozen_preview"]["rows"]
    entry=o.get("variants",{}).get(v)
    if not entry:return None
    if entry["version"]!=v or utc(entry["ready_at"])>=utc(o["recorded_at"]):raise ValueError("variant availability")
    return validate_variant(entry["rows"],o["valid_start"])

def published_version(o):return o.get("published_version",FROZEN)

def published_rows(o):
    rows=version_rows(o,published_version(o))
    if rows is None:raise ValueError("missing published model variant")
    return rows

def compare(first,labels,baseline,challenger,since):
    results=[]
    for h in HORIZONS:
        for m in PRIMARY:
            a=[];b=[]
            for t,o in sorted(first.items()):
                if utc(o["recorded_at"])<utc(since):continue
                # Compare forecasts actually recorded together, using the then-current champion.
                if published_version(o)!=baseline:continue
                aa=version_rows(o,baseline);bb=version_rows(o,challenger)
                lab=labels.get((t,h))
                if aa is None or bb is None or lab is None:continue
                if utc(lab["available_at"])<=utc(o["recorded_at"]):raise ValueError("outcome timing")
                x=next(r for r in aa if r["model"]==m and r["horizon"]==h)
                y=next(r for r in bb if r["model"]==m and r["horizon"]==h)
                if x["warmup"] or y["warmup"]:continue
                a.append((t,x["p"],x["alert"],lab["y"]));b.append((t,y["p"],y["alert"],lab["y"]))
            old=episode_metrics(a);new=episode_metrics(b)
            adequate=len(a)>=MIN_PAIRS and old["n_episodes"]>=MIN_EVENTS and min(old["n_positive"],len(a)-old["n_positive"])>=MIN_EVENTS
            defined=all(old[k] is not None and new[k] is not None for k in UP+DOWN)
            no_degradation=defined and all(new[k]>=old[k]-1e-12 for k in UP) and all(new[k]<=old[k]+1e-12 for k in DOWN)
            results.append({"model":m,"horizon":h,"baseline":old,"challenger":new,"adequate":adequate,"no_degradation":no_degradation,"improved":bool(defined and new["score"]>old["score"]+1e-12),"pair_sha256":digest([a,b])})
    return results

def decision(root,as_of,persist=False):
    from .rolling_evaluation import canonical_issues
    _,first=canonical_issues(root,as_of);labels=labels_as_of(root,as_of,"ERA5-Land")
    available=candidates(root,as_of);s=state(root,as_of,available)
    active=s["active"];challenger=s["challenger"];event=None;rows=[]
    status="NO_CANDIDATE"
    if active!=FROZEN:
        # Active versus frozen on the same actual post-promotion predictions.
        guard=compare(first,labels,active,FROZEN,s["active_since"])
        if all(x["adequate"] for x in guard):
            # Roll back if active is worse than frozen on any tracked criterion.
            # Undefined active metrics are not accepted once sample adequate.
            worse=any(any(x["baseline"][k] is None or (x["challenger"][k] is not None and x["challenger"][k]>x["baseline"][k]+1e-12) for k in UP) or any(x["baseline"][k] is None or (x["challenger"][k] is not None and x["challenger"][k]<x["baseline"][k]-1e-12) for k in DOWN) for x in guard)
            if worse:
                event={"action":"ROLLBACK","candidate":active,"from_version":active,"to_version":FROZEN,"results":guard}
    if event is None and challenger:
        since=available[challenger]["ready_at"]
        if s["active_since"] and utc(s["active_since"])>utc(since):since=s["active_since"]
        rows=compare(first,labels,active,challenger,since)
        status="SHADOW_COLLECTING"
        if all(x["adequate"] for x in rows):
            passed=all(x["no_degradation"] for x in rows) and any(x["improved"] for x in rows)
            event={"action":"PROMOTE" if passed else "REJECT","candidate":challenger,"from_version":active,"to_version":challenger if passed else active,"results":rows}
    if event and persist:
        event.update({"recorded_at":iso(datetime.now(timezone.utc)),"evaluation_as_of":as_of,"source":"ERA5-Land","candidate_report":available[event["candidate"]]["report_id"]})
        atomic_append(Path(root)/"model_decisions"/(digest(event)+".json"),canonical(event)+b"\n")
        status=event["action"];active=event["to_version"]
    return {"status":status,"active_version":active,"challenger_version":challenger,"candidate_count":len(available),"minimum_pairs_per_horizon":MIN_PAIRS,"shadow_results":rows,"decision":event,"previous_decisions":len(s["events"])}
