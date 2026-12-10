"""Separate same-architecture refit job. Original archive is never changed."""
import argparse,json,os,subprocess,sys,tempfile,hashlib
from datetime import datetime,timezone
from pathlib import Path
from .archive import ROOT,CONFIG,verified_release
from .contracts import canonical,digest,iso
from .runtime_profile import PORTABLE_ENV
from .refit_dataset import collect,next_partition,last_validation_end
from .brier_updates import METHOD
from .ingestion.qualify import atomic_append

def run(root,as_of):
    from .model_lifecycle import state
    if state(root,as_of)['challenger']:
        print('REFIT_STATUS SHADOW_ALREADY_PENDING');return {'status':'SHADOW_ALREADY_PENDING','promotion':False}
    samples=collect(root,as_of);train,val=next_partition(root,samples)
    if not train:
        report={"status":"INSUFFICIENT_CLOSED_REAL_DATA","available_complete_issues":len(samples),"required_train":240,"required_validation":120,"required_validation_episodes":10,"last_validation_end":last_validation_end(root),"promotion":False}
        print("REFIT_STATUS",json.dumps(report));return report
    dataset_sha=digest([train,val])
    for path in Path(root).glob('refit_reports/*.json'):
        prior=json.loads(path.read_bytes())
        if prior.get('dataset_sha256')==dataset_sha and prior.get('archive_sha256')==CONFIG['archive_sha256'] and prior.get('method')==METHOD:
            print('REFIT_ALREADY_EVALUATED',dataset_sha,prior['status']);return prior
    # A replay is for retention; never counted as independent performance.
    with tempfile.TemporaryDirectory(prefix="uruqai-refit-") as tmp:
        p=Path(tmp);verified_release(p/"verified");release=p/"verified/release"
        inp=p/"new_samples.json";inp.write_bytes(canonical({"train":train,"validation":val}))
        out=p/"candidate";out.mkdir()
        subprocess.run([sys.executable,str(ROOT/"backend/refit_brier_worker.py"),str(release),str(inp),str(out)],cwd=release,env={**os.environ,**PORTABLE_ENV},check=True,timeout=2400)
        report=json.loads((out/"report.json").read_bytes())
        report.update({"as_of":as_of,"ready_at":iso(datetime.now(timezone.utc)),"archive_sha256":CONFIG["archive_sha256"],"dataset_sha256":dataset_sha,"validation_start":val[0]["issue_time"],"validation_end":val[-1]["issue_time"],"promotion":False,"code_sha":os.environ.get("GITHUB_SHA","local")})
        artifact=out/"models.joblib"
        if report["status"]=="SHADOW_CANDIDATE":
            raw=artifact.read_bytes()
            if len(raw)>80_000_000:raise ValueError("candidate size exceeds guard")
            report["artifact_sha256"]=hashlib.sha256(raw).hexdigest()
            atomic_append(Path(root)/"refit_candidates"/(report["artifact_sha256"]+".joblib"),raw)
        atomic_append(Path(root)/"refit_reports"/(digest(report)+".json"),canonical(report)+b"\n")
        print("REFIT_STATUS",json.dumps(report,allow_nan=False))
        return report

def main():
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True);a=p.parse_args()
    run(a.data_dir,iso(datetime.now(timezone.utc)))
if __name__=="__main__":main()
