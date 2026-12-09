"""Deterministic descriptive evaluation and export; never certify scientific GO."""
import argparse,csv,io,json
from pathlib import Path
from .contracts import canonical,utc,HORIZONS,MODELS
from .ledger import read_issues
from .labels import labels_as_of
from .metrics import evaluate_common,aggregate_horizons
from .ingestion.qualify import atomic_append

PRED_FIELDS="model,horizon,issue_time,p,alert,recorded_at,release_sha256,provenance_receipt".split(",")
LABEL_FIELDS="horizon,issue_time,rain_mm,available_at,source,provenance_receipt".split(",")

def csv_bytes(rows,fields):
    buf=io.StringIO(newline="")
    w=csv.DictWriter(buf,fieldnames=fields,extrasaction="ignore",lineterminator="\n")
    w.writeheader()
    for r in rows:w.writerow({k:(int(v) if isinstance(v,bool) else v) for k,v in r.items()})
    return buf.getvalue().encode()

def evaluate(root,as_of,cohort_id,source):
    cutoff=utc(as_of)
    envelopes=[e for e in read_issues(root) if e["issue"]["cohort_id"]==cohort_id and utc(e["issue"]["recorded_at"])<=cutoff]
    labels=labels_as_of(root,as_of,source)
    result={"schema_version":1,"as_of":as_of,"cohort_id":cohort_id,"source":source,"registration_status":"NOT_REGISTERED","scientific_status":"NO_GO","partitions":[]}
    for warmup in (True,False):
        rows=evaluate_common(envelopes,labels,source,as_of,cohort_id,warmup)
        result["partitions"].append({"warmup":warmup,"rows":rows,"aggregate":aggregate_horizons(rows)})
    complete=[e["issue"]["issue_time"] for e in envelopes if all((e["issue"]["issue_time"],h) in labels for h in HORIZONS)]
    result["fully_labeled_issues"]=len(complete)
    result["eligible_issues"]=len(envelopes)
    result["status"]="DESCRIPTIVE_INSUFFICIENT" if not complete else "DESCRIPTIVE_AVAILABLE"
    predictions=sorted((p for e in envelopes for p in e["predictions"]),key=lambda r:(r["issue_time"],r["horizon"],r["model"]))
    times={e["issue"]["issue_time"] for e in envelopes}
    selected=sorted((r for (t,h),r in labels.items() if t in times),key=lambda r:(r["issue_time"],r["horizon"]))
    return result,csv_bytes(predictions,PRED_FIELDS),csv_bytes(selected,LABEL_FIELDS)

def main():
    p=argparse.ArgumentParser();p.add_argument("--data-dir",required=True);p.add_argument("--as-of",required=True);p.add_argument("--source",choices=["ERA5-Land","IMERG Early"],default="ERA5-Land");p.add_argument("--cohort",default="prospective-v88f-001");p.add_argument("--out",required=True)
    a=p.parse_args();result,preds,labels=evaluate(a.data_dir,a.as_of,a.cohort,a.source)
    out=Path(a.out)
    atomic_append(out/"evaluation.json",canonical(result)+b"\n")
    atomic_append(out/"ledger.csv",preds);atomic_append(out/"labels.csv",labels)
    print("DESCRIPTIVE_EVALUATION",json.dumps({"eligible":result["eligible_issues"],"complete":result["fully_labeled_issues"],"status":result["status"]}))
if __name__=="__main__":main()
