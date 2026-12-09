"""Prospective capture coordinator. Disabled until independent qualification accepted."""
import argparse,json,hashlib,os,subprocess,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
from .archive import ROOT,CONFIG
from .contracts import canonical,digest,iso,utc,issue_time,prediction_id,validate_prediction_set,HORIZONS,MODELS
from .schema import validate
from .ledger import read_issues,append_issue
from .ingestion.qualify import collect,atomic_append
from .qualification_audit import audit_all,WINDOW

def check_admission(root,config,now):
    if config.get("capture_enabled") is not True or config.get("registration_status")!="NOT_REGISTERED":
        raise ValueError("capture not authorized for exploratory cohort")
    qualification=config.get("qualification",{})
    if qualification.get("status")!="PASS" or qualification.get("publication_basis")!="observed_contemporaneous_retrieval":
        raise ValueError("qualification not accepted")
    cycles=audit_all(root)
    approved=set(qualification.get("accepted_issue_times",[]))
    if len(approved)<4 or not approved.issubset({x["issue_time"] for x in cycles}):
        raise ValueError("four audited cycles required")
    if not qualification.get("evidence_url") or not qualification.get("approved_at"):
        raise ValueError("missing independent approval")
    if utc(qualification["approved_at"])>now:
        raise ValueError("future approval")
    return cycles

def historical_prefix(root,envelopes):
    rows=[]
    for env in sorted(envelopes,key=lambda e:e["issue"]["issue_time"]):
        i=env["issue"]
        key=i["issue_id"];p=Path(root)/"features"/i["issue_time"][:4]/i["issue_time"][5:7]/(key+".json")
        x=json.loads(p.read_bytes())
        if digest(x)!=i["feature_hash"] or x["issue_time"]!=i["issue_time"] or x["receipt_ids"]!=sorted(i["source_receipt_ids"]):
            raise ValueError("historic prospective prefix integrity failure")
        rows.append(x)
    return rows

def verify_previous(result,envelopes):
    from .inference import compare_predictions
    import pandas as pd
    previous=[{k:p[k] for k in ("model","horizon","issue_time","p","alert","warmup")} for e in envelopes for p in e["predictions"]]
    if not previous:return
    expected=pd.DataFrame(previous)
    times=set(pd.to_datetime(expected.issue_time,utc=True,format="mixed"))
    got=result[pd.to_datetime(result.issue_time,utc=True,format="mixed").isin(times)]
    compare_predictions(got,expected)

def build_transaction(bundle,features,result,previous,config,recorded_at,code_sha,environment_sha):
    issue=bundle["issue_time"];t=issue_time(issue)
    if not t<=utc(recorded_at)<t+WINDOW:raise ValueError("recording outside qualified window")
    if utc(bundle["observed_end"])>utc(recorded_at):raise ValueError("future receipt")
    release=CONFIG["archive_sha256"];policy=CONFIG["policy_sha256"]
    key=digest([config["cohort_id"],release,issue]);warmup=len(previous)<config["warmup_issues"]
    import pandas as pd
    selected=result[pd.to_datetime(result.issue_time,utc=True,format="mixed")==t]
    preds=[]
    for row in selected.itertuples():
        if bool(row.warmup)!=warmup:raise ValueError("frozen warmup mismatch")
        pred=dict(schema_version=1,prediction_id=prediction_id(release,issue,int(row.horizon),row.model),issue_id=key,model=row.model,horizon=int(row.horizon),issue_time=issue,valid_start=issue,valid_end=iso(t+timedelta(hours=int(row.horizon))),p=float(row.p),alert=bool(row.alert),warmup=warmup,threshold_policy_id=policy,recorded_at=recorded_at,release_sha256=release,provenance_receipt=bundle["workflow_url"],origin="prospective")
        preds.append(validate("prediction",pred))
    validate_prediction_set(preds)
    issue_row=validate("issue",dict(schema_version=1,issue_id=key,issue_time=issue,recorded_at=recorded_at,source_receipt_ids=bundle["receipt_ids"],feature_hash=digest(features),release_sha256=release,policy_sha256=policy,code_sha=code_sha,environment_sha256=environment_sha,status="valid",reason=None,warmup=warmup,cohort_id=config["cohort_id"],prediction_ids=sorted(p["prediction_id"] for p in preds)))
    return issue_row,preds

def capture(root,now,config,workflow_url,attempt,code_sha):
    root=Path(root)
    check_admission(root,config,now)
    issue=iso(now.replace(hour=now.hour//6*6,minute=0,second=0,microsecond=0))
    old=list(read_issues(root))
    if any(e["issue"]["issue_time"]==issue for e in old):
        print("ALREADY_CAPTURED",issue);return 0
    if now>=utc(issue)+WINDOW:raise ValueError("window closed; no backfill")
    if any(e["issue"]["cohort_id"]!=config["cohort_id"] or e["issue"]["release_sha256"]!=CONFIG["archive_sha256"] or utc(e["issue"]["issue_time"])>=utc(issue) for e in old):raise ValueError("mixed cohort or noncausal prefix")
    if collect(root,now,workflow_url,attempt)!=0:raise ValueError("source collection failed")
    bundle=next(x for x in audit_all(root) if x["issue_time"]==issue)
    if bundle["workflow_url"]!=workflow_url:raise ValueError("current-run receipt required; no reuse of qualification-only retrieval")
    # Observed retrieval is an upper bound on availability, not provider publication time.
    # Admission requires independent acceptance of the explicitly named evidence basis.
    features={k:bundle[k] for k in ("issue_time","receipt_ids","base","ecmwf","gefs")}
    for k in ("ecmwf","gefs"):
        features[k]=[{**r,"publication_verified":True} for r in features[k]]
    prefix=historical_prefix(root,old)+[features]
    import pandas as pd
    from .inference import run_frozen
    from .archive import verified_release
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/"release";verified_release(path)
        schema=json.loads((path/"release/input_schema.json").read_text())
    result=run_frozen(pd.DataFrame([x["base"] for x in prefix],columns=schema["base"]),pd.DataFrame([r for x in prefix for r in x["ecmwf"]],columns=schema["ecmwf"]),pd.DataFrame([r for x in prefix for r in x["gefs"]],columns=schema["gefs"]))
    verify_previous(result,old)
    env_hash=hashlib.sha256(subprocess.check_output([sys.executable,"-m","pip","freeze"])).hexdigest()
    i,p=build_transaction(bundle,features,result,old,config,iso(datetime.now(timezone.utc)),code_sha,env_hash)
    feature_path=root/"features"/issue[:4]/issue[5:7]/(i["issue_id"]+".json")
    atomic_append(feature_path,canonical(features)+b"\n")
    append_issue(root,i,p)
    print("PROSPECTIVE_CAPTURE",i["issue_id"],len(p))
    return 0

def main():
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True);p.add_argument("--verify-only",action="store_true");a=p.parse_args()
    if a.verify_only:
        print("AUDITED_CYCLES",len(audit_all(a.data_dir)));return 0
    if os.environ.get("GITHUB_ACTIONS")!="true" or os.environ.get("GITHUB_REPOSITORY")!="Trochez/UruQAI_Buenaventura_Live_Forecast" or os.environ.get("GITHUB_REF")!="refs/heads/main":
        raise ValueError("capture restricted to main GitHub Actions")
    run=os.environ["GITHUB_RUN_ID"]
    return capture(a.data_dir,datetime.now(timezone.utc),json.loads((ROOT/"config/cohort.json").read_text()),"https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/"+run,run+"-"+os.environ["GITHUB_RUN_ATTEMPT"],os.environ["GITHUB_SHA"])
if __name__=="__main__":raise SystemExit(main())
