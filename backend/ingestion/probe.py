"""Read-only live source qualification probe, never emits model predictions."""
import json
from datetime import datetime,timedelta,timezone
import urllib.error
from .forecasts import ecmwf_request,ecmwf_features,gefs_request,gefs_features,fetch_json,GEFS_URL
from ..contracts import iso

def main():
    now=datetime.now(timezone.utc)
    issue=now.replace(hour=now.hour//6*6,minute=0,second=0,microsecond=0)
    result={"kind":"source_probe_not_forecast","issue_time":iso(issue),"started_at":iso(now),"sources":{}}
    for age in (6,12):
        key="ecmwf_"+str(age)
        run=iso(issue-timedelta(hours=age))
        try:
            doc,_,receipt=fetch_json(ecmwf_request(iso(issue),run))
            rows=ecmwf_features(iso(issue),run,doc)
            result["sources"][key]={"status":"contract_pass","run_time":run,"receipt":receipt,"rows":len(rows)}
            break
        except (ValueError,KeyError,TypeError,urllib.error.URLError,TimeoutError) as e:
            result["sources"][key]={"status":"blocked","error_type":type(e).__name__,"http_status":getattr(e,"code",None),"detail":str(e)[:200]}
            if getattr(e,"code",None) in (401,402,403,429):break
    try:
        doc,_,receipt=fetch_json(GEFS_URL,gefs_request(iso(issue)))
        rows=gefs_features(iso(issue),doc)
        result["sources"]["gefs"]={"status":"contract_pass","run_time":rows[0]["gefs_run"],"snapshot_id":rows[0]["snapshot_id"],"rows":len(rows),"receipt":receipt}
    except (ValueError,KeyError,TypeError,urllib.error.URLError,TimeoutError) as e:
        result["sources"]["gefs"]={"status":"blocked","error_type":type(e).__name__,"http_status":getattr(e,"code",None),"detail":str(e)[:200]}
    print("LIVE_SOURCE_PROBE",json.dumps(result,sort_keys=True))
    # This probe does not certify publication, redistribution, four cycles or source parity.
    return 0 if any(v["status"]=="contract_pass" for k,v in result["sources"].items() if k.startswith("ecmwf")) and result["sources"]["gefs"]["status"]=="contract_pass" else 2
if __name__=="__main__":raise SystemExit(main())
