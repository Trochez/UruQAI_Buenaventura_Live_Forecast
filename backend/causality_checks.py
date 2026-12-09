"""Offline frozen causal/restart/gap regression, historical A only."""
import json,tempfile
from pathlib import Path
import pandas as pd
from .archive import verified_release
from .inference import _validate_inputs,_invoke_verified_release,compare_predictions

def main():
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp);verified_release(root/"archive");release=root/"archive/release"
        schema=json.loads((release/"input_schema.json").read_text())
        frames=[pd.read_csv(release/f)[schema[k]] for k,f in (("base","development_A.csv"),("ecmwf","features_verified.csv"),("gefs","gefs_verified.csv"))]
        for x in frames:
            x["issue_time"]=pd.to_datetime(x.issue_time,utc=True,format="mixed").dt.strftime("%Y-%m-%dT%H:%M:%SZ")
        times=sorted(frames[0].issue_time)
        # Intentional gaps around the rank warm-up boundary and later cooldown intervals.
        selected=[t for j,t in enumerate(times[:150]) if j not in (17,109,110,126,127)]
        def replay(prefix):
            x=[f[f.issue_time.isin(prefix)].copy() for f in frames]
            for f in x:
                if "publication_verified" in f:assert f.publication_verified.eq(False).all()
            checked=_validate_inputs(*x,schema,historical_archive=True)
            with tempfile.TemporaryDirectory(dir=root) as new:
                return _invoke_verified_release(Path(new),release,checked)
        prefix=selected[:120]
        first=replay(prefix);restart=replay(prefix);longer=replay(selected)
        def restrict(frame):
            t=pd.to_datetime(frame.issue_time,utc=True,format="mixed").dt.strftime("%Y-%m-%dT%H:%M:%SZ")
            return frame[t.isin(prefix)]
        print("RESTART_GAP_PREFIX",json.dumps({"issues":len(prefix),"longer":len(selected),"restart":compare_predictions(first,restart),"future_invariance":compare_predictions(first,restrict(longer)),"historical_only":True}),flush=True)
        assert len(first)==15*len(prefix)
if __name__=="__main__":main()
