import pytest
from backend import archive

def test_modified_archive_rejected_before_extraction(tmp_path,monkeypatch):
    original=archive.ROOT/archive.CONFIG["archive"]
    p=tmp_path/"tampered.zip"
    p.write_bytes(original.read_bytes()+b"tamper")
    monkeypatch.setitem(archive.CONFIG,"archive",str(p))
    out=tmp_path/"must-not-exist"
    with pytest.raises(ValueError,match="SHA256 mismatch"):
        archive.verified_release(out)
    assert not out.exists()
