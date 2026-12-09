"""Historical A demonstration only: no prospective ledger writes, no new evaluation cohort."""
import csv,io,math,zipfile
from collections import defaultdict
from datetime import timedelta
from .archive import ROOT,CONFIG,verified_release
from .contracts import HORIZONS,MODELS,utc,iso,event_label,finite_number
from .metrics import episode_metrics
def time(s):return iso(utc(s.replace(" ","T").replace("+00:00","Z") if s.endswith(("+00:00","Z")) else s.replace(" ","T")+"Z"))
def boolean(s):
    if str(s).lower() in ("true","1"):return True
    if str(s).lower() in ("false","0"):return False
    raise ValueError("unexpected archived boolean")
def build_replay():
    verified_release()
    with zipfile.ZipFile(ROOT/CONFIG["archive"]) as z:
        def rows(name):
            return list(csv.DictReader(io.TextIOWrapper(z.open("release/"+name),encoding="utf-8-sig")))
        a=rows("development_A.csv");smoke=rows("smoke_A.csv")
    assert len(a)==1399 and len(smoke)==20985
    labels={}
    for row in a:
        t=time(row["issue_time"])
        for h in HORIZONS:
            mm=finite_number(float(row[f"observed_rain_next_{h}h"]),0)
            y=event_label(h,mm)
            if y!=boolean(row[f"y{h}"]):raise ValueError("archive label mismatch")
            labels[t,h]={"rain_mm":mm,"event":y}
    issues=defaultdict(list);metrics=defaultdict(list)
    for row in smoke:
        t=time(row["issue_time"]);h=int(row["horizon"]);m=row["model"]
        if m not in MODELS or h not in HORIZONS:raise ValueError("invalid replay model")
        p=finite_number(float(row["p"]),0,1);alert=boolean(row["alert"]);warmup=boolean(row["warmup"])
        obs=labels[t,h]
        issues[t].append({"model":m,"horizon":h,"p":p,"alert":alert,"warmup":warmup,"valid_end":iso(utc(t)+timedelta(hours=h)),**obs})
        if not warmup:metrics[m,h].append((t,p,alert,obs["event"]))
    all_issues=[]
    for t,rows in sorted(issues.items()):
        if len(rows)!=15 or {(r["model"],r["horizon"]) for r in rows}!={(m,h) for m in MODELS for h in HORIZONS}:raise ValueError("archive completeness")
        all_issues.append({"issue_time":t,"predictions":sorted(rows,key=lambda x:(x["horizon"],x["model"]))})
    assert len(all_issues)==1399
    return {"kind":"HISTORICAL_REPLAY_A_IN_SAMPLE","source":"ERA5-Land","release":"V8.8-F","archive_sha256":CONFIG["archive_sha256"],"issue_count":1399,"prediction_count":20985,"label_count":4197,"start":all_issues[0]["issue_time"],"end":all_issues[-1]["issue_time"],"issues":all_issues,"metrics":[{"model":m,"horizon":h,**episode_metrics(rows)} for (m,h),rows in sorted(metrics.items())],"evidence":"https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48263666526","warning":"Refit trained on development A; retrospective replay, not forecasts recorded before outcomes; not independent validation, no GO credit."}
