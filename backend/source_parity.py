"""Compare raw A archives to frozen feature matrices; no prospective writes."""
import csv,io,json,math,zipfile
from .archive import ROOT,CONFIG,ORIGINALS,audit,sha
from .ingestion.forecasts import ecmwf_features,gefs_features,parse
from .ingestion.base import base_features
from .contracts import iso,HORIZONS

def read_csv(z,name):
    return list(csv.DictReader(io.TextIOWrapper(z.open(name),encoding="utf-8-sig")))

def compare(got,ref):
    if list(got)!=list(ref):
        raise ValueError("column order mismatch")
    for k,v in got.items():
        if k in ("issue_time","gefs_run"):
            assert parse(v)==parse(ref[k]),k
        elif isinstance(v,bool):
            assert ref[k].lower()==str(v).lower(),k
        elif isinstance(v,(int,float)):
            assert math.isclose(v,float(ref[k]),rel_tol=1e-10,abs_tol=1e-8),(k,v,ref[k])
        else:
            assert v==ref[k],k

def main():
    audit()
    with zipfile.ZipFile(ROOT/CONFIG["archive"]) as frozen, zipfile.ZipFile(ORIGINALS/"Fuentes_Meteorologicas_A_y_Adquisicion.zip") as src:
        base=read_csv(frozen,"release/development_A.csv")
        schema=json.loads(frozen.read("release/input_schema.json"))
        ec={(iso(parse(r["issue_time"])),int(r["horizon"])):r for r in read_csv(frozen,"release/features_verified.csv")}
        gf={(iso(parse(r["issue_time"])),int(r["horizon"])):r for r in read_csv(frozen,"release/gefs_verified.csv")}
        with zipfile.ZipFile(io.BytesIO(src.read("Buenaventura_V76b_Resultado_A.zip"))) as a, zipfile.ZipFile(io.BytesIO(src.read("Buenaventura_V77_Recuperacion_A.zip"))) as b, zipfile.ZipFile(io.BytesIO(src.read("Buenaventura_V80_GEFS_A.zip"))) as g:
            contract=json.loads(a.read("input_contract.json"))
            original={iso(parse(x["issue_time"])):x for x in contract["issues"]}
            m1={iso(parse(x["issue_time"])):x for x in json.loads(a.read("manifest.json"))}
            m2={iso(parse(x["issue_time"])):x for x in json.loads(b.read("manifest_recovery.json"))}
            gm={iso(parse(x["run"])):x for x in json.loads(g.read("manifest.json"))}
            for r in base:
                t=iso(parse(r["issue_time"]));o=original[t];run=iso(parse(o["selected_run"]))
                z,rec=(a,m1[t]) if m1[t]["status"]=="valid" else (b,m2[t])
                raw=z.read("raw/"+parse(t).strftime("%Y%m%dT%H%M")+".json")
                assert sha(raw)==rec["sha256"]
                rows=ecmwf_features(t,run,json.loads(raw),o["rain"])
                compare(base_features(t,rows),{k:r[k] for k in schema["base"]})
                for row in rows:
                    compare(row,ec[t,row["horizon"]])
                gr=gf[t,24]["gefs_run"];run=iso(parse(gr));meta=gm[run]
                raw=g.read("raw/"+parse(run).strftime("%Y%m%d")+".json")
                assert sha(raw)==meta["sha256"]
                for row in gefs_features(t,json.loads(raw),meta["snapshot_id"]):
                    compare(row,gf[t,row["horizon"]])
            assert len(base)==1399 and len(ec)==len(gf)==4197
            print("SOURCE_PARITY_PASS",json.dumps({"base":len(base),"ecmwf":len(ec),"gefs":len(gf),"historical_only":True}))
if __name__=="__main__":main()
