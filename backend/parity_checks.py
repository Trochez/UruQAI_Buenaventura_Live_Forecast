"""Extra parity and CPU timings on historical A only; never prospective data."""
import json
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
import time
import zipfile
import stat
import pandas as pd
from .archive import ORIGINALS, audit, verified_release, safe_name
from .inference import compare_predictions, replay_archived_a, validate_inputs

def main():
    audit()
    with tempfile.TemporaryDirectory(prefix="uruqai-parity-") as tmp:
        root=Path(tmp)
        verified_release(root/"frozen")
        release=root/"frozen/release"
        schema=json.loads((release/"input_schema.json").read_text())
        subprocess.run([sys.executable,"-c","import joblib; x=joblib.load('models.joblib'); print('MODEL_CONTAINER',type(x).__name__); print('MODEL_COUNT',len(x)); assert len(x)==17"],cwd=release,check=True,timeout=60)
        smoke=pd.read_csv(release/"smoke_A.csv")
        base=pd.read_csv(release/"development_A.csv")[schema["base"]]
        e=pd.read_csv(release/"features_verified.csv")[schema["ecmwf"]]
        g=pd.read_csv(release/"gefs_verified.csv")[schema["gefs"]]
        base=base.sort_values("issue_time")
        # Input timestamps canonicalized for the UTC contract; no A labels reach inference.
        for x in (base,e,g):
            x["issue_time"]=pd.to_datetime(x.issue_time,utc=True,format="mixed").dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        smoke["issue_time"]=pd.to_datetime(smoke.issue_time,utc=True,format="mixed").dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        for name,frame in (("ecmwf",e),("gefs",g)):
            assert frame["publication_verified"].eq(False).all()
            print("HISTORICAL_UNVERIFIED",name,len(frame),flush=True)
        try:
            validate_inputs(base,e,g,schema)
        except ValueError as exc:
            assert "unverified source" in str(exc)
            print("PROSPECTIVE_REJECTS_ARCHIVED_A",str(exc),flush=True)
        else:
            raise AssertionError("prospective input contract accepted archived A")
        for n in (112,712,1399):
            a=base.head(n)
            t=set(a.issue_time)
            start=time.monotonic()
            result=replay_archived_a(n)
            assert result.attrs["origin"]=="historical_replay_A"
            elapsed=time.monotonic()-start
            comparison=compare_predictions(result,smoke[smoke.issue_time.isin(t)])
            print("PARITY_BENCHMARK",json.dumps({"issues":n,"seconds":elapsed,"peak_child_rss_kb":resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,**comparison}),flush=True)
            assert elapsed<1800
        path=ORIGINALS/"Buenaventura_Cierre_Academico_Evidencias.zip"
        dest=root/"academic";dest.mkdir()
        with zipfile.ZipFile(path) as z:
            for info in z.infolist():
                safe_name(info.filename)
                if stat.S_ISLNK(info.external_attr>>16): raise ValueError("archive symlink")
            z.extractall(dest)
        scripts=list(dest.rglob("auditar_cierre.py"))
        if len(scripts)!=1: raise ValueError("missing academic audit")
        subprocess.run([sys.executable,str(scripts[0]),str(ORIGINALS/"Buenaventura_V88_Cierre_Tecnico_NO_GO.zip"),str(root/"academic_results")],cwd=scripts[0].parent,check=True,timeout=300)
        print("ACADEMIC_AUDIT_EXECUTED",flush=True)

if __name__=="__main__": main()
