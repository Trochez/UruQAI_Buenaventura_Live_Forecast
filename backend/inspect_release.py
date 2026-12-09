"""Auditable input inventory; no training, no raw provider values printed."""
import ast
import csv
import io
import json
import zipfile
from .archive import ROOT, ORIGINALS, CONFIG, verified_release

def inventory():
    verified_release()
    with zipfile.ZipFile(ROOT/CONFIG["archive"]) as z:
        schema=json.loads(z.read("release/input_schema.json"))
        print("INPUT_SCHEMA",json.dumps(schema,sort_keys=True))
        for n in ("development_A.csv","features_verified.csv","gefs_verified.csv","smoke_A.csv"):
            with z.open("release/"+n) as f:
                reader=csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig"))
                print("CSV_HEADER",n,reader.fieldnames)
                if "publication_verified" in reader.fieldnames:
                    from collections import Counter
                    counts=Counter(row["publication_verified"] for row in reader)
                    print("PUBLICATION_VALUES",n,dict(counts))
        for n in ("inference.py","core.py","experiment.py","frozen.py","evaluate.py"):
            tree=ast.parse(z.read("release/"+n))
            print("FUNCTIONS",n,[x.name for x in tree.body if isinstance(x,(ast.FunctionDef,ast.ClassDef))])
            if n=="inference.py":
                func=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="read_inputs")
                print("ORIGINAL_READ_INPUTS",ast.unparse(func))
    path=ORIGINALS/"Fuentes_Meteorologicas_A_y_Adquisicion.zip"
    def walk(z,prefix="",depth=0):
        if depth>3: return
        for info in z.infolist():
            name=info.filename
            if name.lower().endswith((".py",".md",".ps1",".json",".zip")):
                print("SOURCE_ENTRY",prefix+name,info.file_size)
            if name.lower().endswith(".zip") and info.file_size<30_000_000:
                with zipfile.ZipFile(io.BytesIO(z.read(info))) as inner:
                    walk(inner,prefix+name+"::",depth+1)
    with zipfile.ZipFile(path) as z:
        walk(z)

if __name__=="__main__":
    inventory()
