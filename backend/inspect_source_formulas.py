"""Print only source-code formulas/contracts from frozen archives, not raw responses."""
import ast
import io
import re
import zipfile
from .archive import audit, ORIGINALS, ROOT, CONFIG

TARGETS={"Reanudar-Buenaventura.py","Recuperar-Buenaventura-V77.py","Adquirir-Buenaventura-V80.py","Adquirir-IMERG-V86.py"}
SENSITIVE=re.compile(r"(?:api[_-]?key|password|passwd|authorization|bearer|token|secret|credential|earthdata_login)",re.I)

def safe_print(label, text):
    print(label)
    for line in text.splitlines():
        if SENSITIVE.search(line):
            print("# [credential-related line omitted]")
        elif re.search(r"[A-Za-z0-9_/-]{48,}",line) and "https://" not in line:
            print("# [long literal omitted]")
        else:
            print(line)

def main():
    audit()
    seen=set()
    def scan(z,depth=0):
        for info in z.infolist():
            name=info.filename.rsplit("/",1)[-1]
            if name in TARGETS and name not in seen:
                seen.add(name)
                safe_print("SOURCE "+name,z.read(info).decode("utf-8-sig"))
            elif depth<1 and info.filename.endswith(".zip"):
                with zipfile.ZipFile(io.BytesIO(z.read(info))) as inner:
                    scan(inner,depth+1)
    with zipfile.ZipFile(ORIGINALS/"Fuentes_Meteorologicas_A_y_Adquisicion.zip") as z:
        scan(z)
    assert seen==TARGETS
    with zipfile.ZipFile(ROOT/CONFIG["archive"]) as z:
        for name in ("release/frozen.py","release/core.py","release/evaluate.py"):
            tree=ast.parse(z.read(name))
            for n in tree.body:
                if isinstance(n,ast.FunctionDef) and n.name in ("feature_matrices","metrics","runs","macro","weighted"):
                    safe_print(name+" "+n.name,ast.unparse(n))
if __name__=="__main__":
    main()
