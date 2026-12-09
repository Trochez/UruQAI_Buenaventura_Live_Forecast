from pathlib import Path
import hashlib
import pytest
from backend.ingestion.qualify import atomic_append,receipt

def test_immutable_receipt(tmp_path):
    p=tmp_path/"raw"/"file"
    atomic_append(p,b"abc")
    atomic_append(p,b"abc")
    with pytest.raises(ValueError):atomic_append(p,b"def")
    assert p.read_bytes()==b"abc"

def test_receipt_window_and_hash():
    raw=b"{}"
    meta={"original_sha256":hashlib.sha256(raw).hexdigest(),"bytes":len(raw),"request_sha256":"a"*64,"fetched_at":"2026-12-09T07:00:00Z"}
    args=("Open-Meteo","ecmwf_ifs","2026-12-09T06:00:00Z","2026-12-09T00:00:00Z",raw,meta,3.9015815,-77.03824,None,"https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/1")
    r=receipt(*args)
    assert r["publication_verified"] is False and r["provider_published_at"] is None
    meta["fetched_at"]="2026-12-09T09:00:00Z"
    with pytest.raises(ValueError):receipt(*args)
    meta["fetched_at"]="2026-12-09T07:00:00Z"
    meta["original_sha256"]="b"*64
    with pytest.raises(ValueError):receipt(*args)
