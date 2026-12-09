"""Read-only historical A IMERG source parity and exact grid inventory."""
import io,zipfile,json,math,csv
from .archive import ORIGINALS,audit
from .ingestion.observations import parse_imerg
from .contracts import utc

def main():
    audit()
    with zipfile.ZipFile(ORIGINALS/"Fuentes_Meteorologicas_A_y_Adquisicion.zip") as outer:
        with zipfile.ZipFile(io.BytesIO(outer.read("Buenaventura_V86_Fuentes.zip"))) as z:
            raw=[n for n in z.namelist() if n.startswith("imerg_A_") and n.endswith(".json") and not n.endswith(".meta.json")]
            expected={}
            grid=set();snapshots=set();n=0
            for name in sorted(raw):
                meta=json.loads(z.read(name[:-5]+".meta.json"))
                result=parse_imerg(json.loads(z.read(name)),meta["query"])
                grid.add(result["grid"]);snapshots.add(result["version"])
                for row in result["series"]:
                    key=utc(row["start"])
                    if key in expected:raise ValueError("duplicate IMERG timestamp")
                    expected[key]=(row["rain_mm"],row["quality_index"])
                    n+=1
            assert len(grid)==1 and n>0
            with z.open("imerg_A_or_pilot.csv") as f:
                rows=list(csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig")))
            assert len(rows)==n
            for row in rows:
                rain,qi=expected[utc(row["analysis_time_utc"])]
                for a,b in ((rain,row["rain_mm_per_30min"]),(qi,row["quality_index"])):
                    assert (a is None and b=="") or (a is not None and math.isclose(a,float(b),rel_tol=1e-12,abs_tol=1e-12))
            print("IMERG_HISTORICAL_PARITY",json.dumps({"half_hours":n,"grid":list(grid),"versions":list(snapshots),"historical_only":True}))
if __name__=="__main__":main()
