"""Versioned calibration candidates for the original model probabilities.
No fitting of a new predictive family; no automatic promotion from retrospective data.
All eligible independent labels accumulated, not a fixed 96-hour window.
"""
import argparse,json,math
from pathlib import Path
from datetime import datetime,timedelta,timezone
from .archive import ROOT,CONFIG
from .contracts import canonical,digest,utc,iso,HORIZONS,finite_number
from .labels import labels_as_of,label_id
from .ledger import read_issues
from .metrics import episode_metrics
from .ingestion.qualify import atomic_append

MODELS=("lightgbm","hybrid")
def calibrated(p,shift):
    finite_number(p,0,1)
    if p in (0,1):return p
    return 1/(1+math.exp(-(math.log(p/(1-p))+shift)))

def candidate(rows,h,settings):
    # rows: (issue, probability, frozen decision, outcome, label_available_at, label_id)
    rows=sorted(rows,key=lambda r:utc(r[0]))
    if len({r[0] for r in rows})!=len(rows):raise ValueError("duplicate issue")
    if len(rows)<settings["min_train"]+settings["min_validation"]:
        return {"status":"INSUFFICIENT_DATA","n":len(rows)}
    nval=max(settings["min_validation"],len(rows)//4)
    val=rows[-nval:];boundary=utc(val[0][0])
    # Train only on outcomes already available before first validation forecast.
    train=[r for r in rows[:-nval] if utc(r[0])+timedelta(hours=max(h,settings["embargo_hours"]))<=boundary and utc(r[4])<=boundary]
    if len(train)<settings["min_train"] or sum(r[3] for r in train)<settings["min_positive_train"] or len(train)-sum(r[3] for r in train)<settings["min_positive_train"] or sum(r[3] for r in val)<settings["min_positive_validation"] or len(val)-sum(r[3] for r in val)<settings["min_positive_validation"]:
        return {"status":"INSUFFICIENT_DATA","n":len(rows),"train":len(train),"validation":len(val)}
    # Bounded monotone intercept recalibration; frozen family, ranking and alerts unchanged.
    bound=settings["maximum_logit_shift"]
    grid=[bound*i/20 for i in range(-20,21)]
    def loss(s):return sum((calibrated(r[1],s)-r[3])**2 for r in train)/len(train)
    shift=min(grid,key=lambda s:(loss(s),abs(s)))
    baseline=episode_metrics([(t,p,a,y) for t,p,a,y,*_ in val])
    revised=episode_metrics([(t,calibrated(p,shift),a,y) for t,p,a,y,*_ in val])
    keys=("precision","recall_issue","recall_episode","AP","score")
    adequate=baseline["n_episodes"]>=settings["min_episodes_validation"] and all(baseline[k] is not None and revised[k] is not None for k in keys)
    pass_gate=adequate and baseline["Brier"]-revised["Brier"]>=settings["minimum_brier_improvement"] and all(revised[k]>=baseline[k]-1e-12 for k in keys) and revised["fp"]<=baseline["fp"] and revised["tp"]>=baseline["tp"]
    return {"status":"SHADOW_CANDIDATE" if pass_gate else "REJECTED_OR_INSUFFICIENT","train":len(train),"validation":len(val),"validation_start":val[0][0],"validation_end":val[-1][0],"shift":shift,"baseline":baseline,"candidate":revised,"train_digest":digest(train),"validation_digest":digest(val),"alerts":"unchanged; frozen policy","promotion":False}

def evaluate(root,as_of,settings=None):
    settings=settings or json.loads((ROOT/"config/evolution.json").read_text())
    config=json.loads((ROOT/"config/cohort.json").read_text())
    cutoff=utc(as_of)
    labels=labels_as_of(root,as_of,settings["source"])
    pairs={(m,h):[] for m in MODELS for h in HORIZONS}
    for e in read_issues(root):
        i=e["issue"]
        if i["cohort_id"]!=config["cohort_id"] or i["release_sha256"]!=CONFIG["archive_sha256"] or i["warmup"] or utc(i["recorded_at"])>cutoff:continue
        for p in e["predictions"]:
            k=(p["model"],p["horizon"])
            if k not in pairs:continue
            l=labels.get((i["issue_time"],p["horizon"]))
            if not l:continue
            if utc(l["available_at"])<=utc(i["recorded_at"]):raise ValueError("outcome available before recording")
            pairs[k].append((i["issue_time"],p["p"],p["alert"],l["y"],l["available_at"],label_id(l)))
    result=[{"model":m,"horizon":h,**candidate(pairs[m,h],h,settings)} for m,h in pairs]
    return {"schema_version":1,"as_of":as_of,"release_sha256":CONFIG["archive_sha256"],"source":settings["source"],"status":"SHADOW_ONLY","promotion":False,"settings_sha256":digest(settings),"results":result}

def run(root,as_of):
    r=evaluate(root,as_of)
    if any(x["status"]!="INSUFFICIENT_DATA" for x in r["results"]):
        path=Path(root)/"evolution"/as_of[:4]/as_of[5:7]/(digest(r)+".json")
        atomic_append(path,canonical(r)+b"\n")
    print("EVOLUTION_SHADOW",json.dumps(r,allow_nan=False))
    return r

def main():
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True);a=p.parse_args()
    run(a.data_dir,iso(datetime.now(timezone.utc)))
if __name__=="__main__":main()
