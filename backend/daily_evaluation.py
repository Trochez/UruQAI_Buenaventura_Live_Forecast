"""Persist descriptive metrics only for real prospective issues; no synthetic data."""
import argparse,json
from pathlib import Path
from datetime import datetime,timezone
from .evaluation import evaluate
from .contracts import iso,canonical,digest
from .ingestion.qualify import atomic_append
from .archive import ROOT

def run(root,as_of):
    config=json.loads((ROOT/"config/cohort.json").read_text())
    total=0
    for source in ("ERA5-Land","IMERG Early"):
        result,_,_=evaluate(root,as_of,config["cohort_id"],source)
        if not result["eligible_issues"]:
            continue
        key=digest(result)
        path=Path(root)/"metrics"/as_of[:4]/as_of[5:7]/(key+".json")
        atomic_append(path,canonical(result)+b"\n")
        total+=1
    return total

def main():
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True);a=p.parse_args()
    print("DESCRIPTIVE_METRIC_PARTITIONS_WRITTEN",run(a.data_dir,iso(datetime.now(timezone.utc))))
if __name__=="__main__":main()
