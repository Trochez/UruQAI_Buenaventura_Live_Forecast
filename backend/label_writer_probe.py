"""Actual closed historical observations, isolated test directory only.
No historical observations added to the live ledger; no fabricated forecasts.
"""
import csv,io,json,os,tempfile,zipfile,hashlib
from datetime import datetime,timezone
from pathlib import Path
from .archive import ROOT,CONFIG,verified_release
from .contracts import utc,iso,HORIZONS
from .historical_replay import time
from .ingestion.label_writer import era5,imerg,persist
from .labels import labels_as_of

def main():
    verified_release()
    with zipfile.ZipFile(ROOT/CONFIG["archive"]) as z:
        rows=list(csv.DictReader(io.TextIOWrapper(z.open("release/development_A.csv"),encoding="utf-8-sig")))
    row=rows[10];t=time(row["issue_time"]);issues=[(t,h,None) for h in HORIZONS]
    contract=json.loads((ROOT/"config/era5_target.json").read_text())
    workflow="https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/"+os.environ["GITHUB_RUN_ID"]
    with tempfile.TemporaryDirectory(prefix="historical-observation-probe-") as temp:
        root=Path(temp)
        for source,result in (("ERA5-Land",era5(issues,os.environ.get("CDS_API_KEY",""),contract)),("IMERG Early",imerg(issues))):
            assert persist(root,source,result,issues,workflow)==3
            labels=labels_as_of(root,iso(datetime.now(timezone.utc)),source)
            for h in HORIZONS:
                l=labels[t,h]
                path=root/l["provenance_receipt"].split("/blob/data/")[1]
                receipt=json.loads(path.read_bytes());raw=(root/receipt["payload_path"]).read_bytes()
                assert hashlib.sha256(raw).hexdigest()==receipt["payload_sha256"]
                if source=="ERA5-Land":
                    assert abs(l["rain_mm"]-float(row[f"observed_rain_next_{h}h"]))<=.01
                print("HISTORICAL_LABEL_WRITER_PROBE",source,t,h,l["rain_mm"],l["y"],flush=True)
            retry=[(t,h,labels[t,h]) for h in HORIZONS]
            assert persist(root,source,result,retry,workflow)==0
        print("REAL_HISTORICAL_LABEL_WRITER_PASS 6/6; ISOLATED_ONLY; LIVE_LABELS_UNCHANGED",flush=True)
if __name__=="__main__":main()
