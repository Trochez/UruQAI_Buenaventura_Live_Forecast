from datetime import timedelta
from backend.era5_target_probe import compare
from backend.contracts import utc
def test_candidate_windows():
    t=utc("2026-12-09T00:00:00Z")
    values={t+timedelta(hours=i):float(i) for i in range(73)}
    row={"issue_time":"2026-12-09T00:00:00Z"}
    for h,threshold in [(24,80),(48,120),(72,160)]:
        v=sum(range(1,h+1));row[f"observed_rain_next_{h}h"]=str(v);row[f"y{h}"]=str(int(v>threshold))
    r=compare([row],values)
    assert r["end"]["within_0.01_mm"]==3 and r["start"]["within_0.01_mm"]==0
