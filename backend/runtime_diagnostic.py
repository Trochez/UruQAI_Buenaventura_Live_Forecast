"""Diagnostic only: compare frozen direct and wrapper runs without changing bytes or tolerance."""
import json,os,subprocess,sys,tempfile,platform
from pathlib import Path
import pandas as pd
import numpy as np
from .archive import verified_release

CONFIGS={
 "baseline":{},
 "avx2":{"ATEN_CPU_CAPABILITY":"avx2","MKL_CBWR":"AVX2","OPENBLAS_CORETYPE":"Haswell"},
 "scalar":{"ATEN_CPU_CAPABILITY":"default","MKL_CBWR":"COMPATIBLE","OPENBLAS_CORETYPE":"Nehalem"},
 "avx2_compatible":{"ATEN_CPU_CAPABILITY":"avx2","MKL_CBWR":"COMPATIBLE","OPENBLAS_CORETYPE":"Haswell"},
}
KEYS=["model","horizon","issue_time"]
def compare(got,expected):
    a=pd.read_csv(got);b=expected.copy()
    for f in (a,b):f["issue_time"]=pd.to_datetime(f.issue_time,utc=True,format="mixed")
    j=a.merge(b,on=KEYS,suffixes=("_a","_b"),validate="one_to_one")
    assert len(j)==len(a)==len(b)
    j["error"]=(j.p_a-j.p_b).abs()
    groups={f"{m}/{h}":float(v.error.max()) for (m,h),v in j.groupby(["model","horizon"])}
    return {"rows":len(j),"max_error":float(j.error.max()),"alerts":int((j.alert_a!=j.alert_b).sum()),"warmup":int((j.warmup_a!=j.warmup_b).sum()),"groups":groups}

def main():
    print("HOST",platform.platform(),flush=True)
    subprocess.run(["lscpu"],check=True)
    with tempfile.TemporaryDirectory() as folder:
        root=Path(folder);verified_release(root/"archive");release=root/"archive/release"
        smoke=pd.read_csv(release/"smoke_A.csv")
        for name,config in CONFIGS.items():
            env=os.environ.copy()
            for k in ("ATEN_CPU_CAPABILITY","MKL_CBWR","OPENBLAS_CORETYPE"):env.pop(k,None)
            env.update(OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",NUMEXPR_NUM_THREADS="1",PYTHONHASHSEED="0",**config)
            subprocess.run([sys.executable,"-c","import torch,numpy;print('TORCH_CAPABILITY',torch.backends.cpu.get_cpu_capability());print(torch.__config__.show());numpy.show_runtime()"],env=env,check=True,cwd=release)
            out=root/(name+".csv")
            subprocess.run([sys.executable,"inference.py","--base","development_A.csv","--ecmwf","features_verified.csv","--gefs","gefs_verified.csv","--out",str(out)],cwd=release,env=env,check=True,timeout=1500)
            direct=compare(out,smoke)
            print("RUNTIME_DIRECT",name,json.dumps(direct),flush=True)
            out2=root/(name+"-wrapper.csv")
            subprocess.run([sys.executable,"-c","from backend.inference import replay_archived_a;import sys; replay_archived_a(1399).to_csv(sys.argv[1],index=False)",str(out2)],env=env,check=True,timeout=1500)
            wrapped=compare(out2,smoke)
            print("RUNTIME_WRAPPER",name,json.dumps(wrapped),flush=True)
            print("RUNTIME_ROUNDTRIP",name,json.dumps(compare(out2,pd.read_csv(out))),flush=True)
    print("DIAGNOSTIC_ONLY_NO_GATE_PASS",flush=True)
if __name__=="__main__":main()
