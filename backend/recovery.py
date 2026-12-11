"""Read-only admission for an independent recovery signal, never backdate."""
import argparse,json
from datetime import datetime,timezone,timedelta
from pathlib import Path
from .contracts import iso,utc
from .rolling_forecast import due
from .rolling_evaluation import canonical_issues,label_issues
from .ledger import read_issues
from .ingestion.label_writer import eligible,prior_labels,LATENCY

def label_due(root,now):
    by_time={e["issue"]["issue_time"]:e for e in read_issues(root)}
    for e in label_issues(root,iso(now)):by_time.setdefault(e["issue"]["issue_time"],e)
    existing=prior_labels(root)
    return {s:len(eligible(list(by_time.values()),now,s,existing)) for s in LATENCY}

def cadence(root,now):
    _,first=canonical_issues(root,iso(now))
    end=now.replace(hour=now.hour//6*6,minute=0,second=0,microsecond=0)
    slots=[iso(end-timedelta(hours=6*i)) for i in range(3,-1,-1)]
    captured=[t for t in slots if t in first]
    return {"closed_nominal_slots":slots,"captured":captured,"missed":[t for t in slots if t not in first],"coverage":len(captured)/len(slots)}

def plan(root,now):
    pending=label_due(root,now)
    return {"forecast":due(root,now),"eligible":any(pending.values()),"pending_labels":pending,"cadence":cadence(root,now)}

def main():
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True);p.add_argument("--mode",choices=("all","labels"),default="all");p.add_argument("--github-output");a=p.parse_args()
    now=datetime.now(timezone.utc)
    if a.mode=="labels":
        pending=label_due(a.data_dir,now);report={"eligible":any(pending.values()),"pending_labels":pending}
    else:report=plan(a.data_dir,now)
    print("RECOVERY_ADMISSION",json.dumps(report),flush=True)
    if a.github_output:
        with open(a.github_output,"a") as f:
            for k in ("forecast","eligible"):
                if k in report:f.write(k+"="+str(report[k]).lower()+"\n")
if __name__=="__main__":main()
