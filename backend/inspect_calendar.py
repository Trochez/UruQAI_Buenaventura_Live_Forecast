"""Match calendar candidate formulas against all 1,399 archived issues."""
import math,calendar,csv,io,zipfile,json
from datetime import datetime
from .archive import ROOT,CONFIG,verified_release

def main():
    verified_release()
    with zipfile.ZipFile(ROOT/CONFIG["archive"]) as z:
        rows=list(csv.DictReader(io.TextIOWrapper(z.open("release/development_A.csv"))))
    candidates={}
    for denom in (365,365.25,366,"year"):
        for offset in (0,1):
            for fractional in (False,True):
                key=(denom,offset,fractional)
                error=0
                for row in rows:
                    t=datetime.fromisoformat(row["issue_time"].replace("Z","+00:00"))
                    d=(366 if calendar.isleap(t.year) else 365) if denom=="year" else denom
                    angle=2*math.pi*(t.timetuple().tm_yday-offset+(t.hour/24 if fractional else 0))/d
                    error=max(error,abs(math.sin(angle)-float(row["year_sin"])),abs(math.cos(angle)-float(row["year_cos"])))
                candidates[str(key)]=error
    hours=max(max(abs(math.sin(2*math.pi*datetime.fromisoformat(r["issue_time"].replace("Z","+00:00")).hour/24)-float(r["hour_sin"])),abs(math.cos(2*math.pi*datetime.fromisoformat(r["issue_time"].replace("Z","+00:00")).hour/24)-float(r["hour_cos"]))) for r in rows)
    print("CALENDAR_CANDIDATES",json.dumps(sorted(candidates.items(),key=lambda x:x[1])[:6]))
    print("HOUR_ERROR",hours)
if __name__=="__main__":main()
