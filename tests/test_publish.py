import json,pytest
from backend.publish import build,verify
def test_empty_snapshot_truthful(tmp_path):
    root=tmp_path/"data";root.mkdir();out=tmp_path/"public"
    m=build(root,out,"a"*40,"2026-12-09T12:00:00Z")
    latest=json.loads((out/m["latest"]).read_bytes())
    assert latest["issue"] is None and latest["predictions"]==[]
    assert latest["status"]=="NO_PROSPECTIVE_FORECASTS"
    health=json.loads((out/m["health"]).read_bytes())
    assert health["last_success_at"] is None and health["source_status"]["capture"]=="disabled"
    assert verify(out)==m
    (out/m["latest"]).write_text("{}")
    with pytest.raises(ValueError,match="checksum"):verify(out)
