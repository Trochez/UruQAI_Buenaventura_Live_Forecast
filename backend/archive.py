"""Verify originals before extracting/loading any pickle or joblib."""
import hashlib
import json
import re
import stat
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
ORIGINALS = ROOT / "docs/research/v8.8"
CONFIG = json.loads((ROOT / "config/release_manifest.json").read_text())

def sha(data):
    return hashlib.sha256(data).hexdigest()

def manifest(text):
    result = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        digest, name = line.split(maxsplit=1)
        name = name.lstrip("*").removeprefix("./")
        if not re.fullmatch(r"[0-9a-f]{64}", digest) or name in result:
            raise ValueError("invalid or duplicate manifest entry")
        safe_name(name)
        result[name] = digest
    return result

def safe_name(name):
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name or not path.parts or ":" in name:
        raise ValueError("unsafe archive path")
    return path

def audit():
    expected = manifest((ORIGINALS / "manifest.sha256").read_text())
    if len(expected) != 12:
        raise ValueError("expected 12 originals")
    for name, digest in expected.items():
        p = ORIGINALS / name
        if not p.is_file() or sha(p.read_bytes()) != digest:
            raise ValueError("original mismatch: " + name)
        if p.suffix == ".zip":
            with zipfile.ZipFile(p) as z:
                if z.testzip() is not None:
                    raise ValueError("CRC failure: " + name)
    return expected

def verified_release(destination=None):
    p = ROOT / CONFIG["archive"]
    if sha(p.read_bytes()) != CONFIG["archive_sha256"]:
        raise ValueError("release archive SHA256 mismatch")
    with zipfile.ZipFile(p) as z:
        names = [i.filename for i in z.infolist() if not i.is_dir()]
        if len(names) != len(set(names)) or len(names) != 255:
            raise ValueError("archive entry count")
        for i in z.infolist():
            safe_name(i.filename)
            if stat.S_ISLNK(i.external_attr >> 16):
                raise ValueError("archive symlink")
        if z.testzip() is not None:
            raise ValueError("release CRC failure")
        expected = manifest(z.read(CONFIG["internal_manifest"]).decode("utf-8"))
        if len(expected) != CONFIG["expected_internal_files"] or set(expected) | {CONFIG["internal_manifest"]} != set(names):
            raise ValueError("internal manifest coverage")
        for name, digest in expected.items():
            if sha(z.read(name)) != digest:
                raise ValueError("internal hash mismatch: " + name)
        if destination is not None:
            dest = Path(destination)
            if dest.exists():
                raise ValueError("extraction must target a new directory")
            dest.mkdir(parents=True)
            z.extractall(dest)
        return {"archive_sha256": CONFIG["archive_sha256"], "internal_hashes":len(expected),
                "release_files": sorted(n for n in expected if n.startswith("release/")),
                "policy_sha256": expected.get("release/policy.json"),
                "schema_sha256": expected.get("release/input_schema.json")}

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--extract")
    args = parser.parse_args()
    print(json.dumps({"originals":len(audit()), **verified_release(args.extract)}, indent=2))
