import json
from pathlib import Path
import pytest
from backend.capture import historical_prefix
from backend.contracts import digest,canonical

def test_prefix_readback_and_tamper(tmp_path):
    t="2026-12-09T12:00:00Z";key="a"*64
    x={"issue_time":t,"receipt_ids":["b"*64,"c"*64],"base":{"issue_time":t},"ecmwf":[],"gefs":[]}
    env={"issue":{"issue_time":t,"issue_id":key,"feature_hash":digest(x),"source_receipt_ids":list(reversed(x["receipt_ids"]))}}
    p=tmp_path/"features"/"2026"/"12"/(key+".json")
    p.parent.mkdir(parents=True);p.write_bytes(canonical(x))
    assert historical_prefix(tmp_path,[env])==[x]
    x["base"]["issue_time"]="2026-12-09T18:00:00Z"
    p.write_bytes(canonical(x))
    with pytest.raises(ValueError,match="integrity"):historical_prefix(tmp_path,[env])
