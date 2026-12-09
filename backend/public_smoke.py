"""Read-only anonymous HTTPS smoke check for the actual public site."""
import hashlib,json,re,urllib.request
from urllib.parse import urlsplit
from .schema import validate
URL="https://trochez.github.io/UruQAI_Buenaventura_Live_Forecast/"
def fetch(path,limit=50_000_000):
    req=urllib.request.Request(URL+path,headers={"User-Agent":"UruQAI-public-smoke/1.0","Cache-Control":"no-cache"})
    with urllib.request.urlopen(req,timeout=30) as resp:
        if resp.geturl()!=URL+path or resp.status!=200:raise ValueError("unexpected public response")
        data=resp.read(limit+1)
        if len(data)>limit:raise ValueError("public response too large")
        return data
def main():
    html=fetch("",1_000_000).decode()
    assert "UruQAI" in html and 'id="root"' in html
    m=validate("snapshot",json.loads(fetch("data/manifest.json",1_000_000)))
    size=0
    for p,h in m["checksums"].items():
        if not re.fullmatch(r"[a-zA-Z0-9_-]+\.(json|csv)",p):raise ValueError("unsafe path")
        raw=fetch("data/"+p)
        if hashlib.sha256(raw).hexdigest()!=h:raise ValueError("public hash mismatch")
        size+=len(raw)
    assert size<50_000_000
    latest=json.loads(fetch("data/"+m["latest"]))
    if latest["issue"] is None:
        assert latest["predictions"]==[] and latest["status"]=="NO_PROSPECTIVE_FORECASTS"
    else:
        from .contracts import validate_prediction_set
        validate_prediction_set(latest["predictions"])
    print("PUBLIC_HTTPS_PASS",json.dumps({"url":URL,"snapshot":m["snapshot_id"],"data_commit":m["data_commit"],"files":len(m["checksums"]),"bytes":size,"forecast_count":len(latest["predictions"])}))
if __name__=="__main__":main()
