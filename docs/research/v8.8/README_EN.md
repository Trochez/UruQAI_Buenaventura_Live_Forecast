# Buenaventura — reproducible V8.8-F / ATQCE release

## 1. What to download

- `Buenaventura_V88_Cierre_Tecnico_NO_GO.zip`: complete implementation (255 files), frozen binary, curated A data, configuration, V8.3–V8.7 evidence, evaluator and tests.
- `Buenaventura_Cierre_Academico_Evidencias.zip`: editable report, independent audit of historical metrics and CSV files.
- `Cierre_Academico_Buenaventura_V88.docx`: document for inclusion in the master's thesis.
- `Fuentes_Meteorologicas_A_y_Adquisicion.zip`: original ECMWF, GEFS and IMERG responses and acquisition packages for A, pilots and scripts. It preserves the internal ZIP files; they do not need to be downloaded again to reproduce inference.
- `SHA256SUMS_ENTREGA.txt`: hashes of the packages and the original Spanish guide.

## 2. Installation from scratch (CPU, no MCP)

Download the files into a new directory. Use 64-bit Python 3.13.5, access to PyPI and the CPU distribution of PyTorch. The original environment was Linux; the following Windows PowerShell commands are an adaptation, not certification of execution on Windows. On Linux/macOS, use `python3.13` and `.venv/bin/python`; install PyTorch 2.10.0 CPU for the relevant platform. On macOS, LightGBM may require `libomp`. Do not load joblib binaries from untrusted sources.

```powershell
Expand-Archive .\Buenaventura_V88_Cierre_Tecnico_NO_GO.zip .\BV88
Expand-Archive .\Buenaventura_Cierre_Academico_Evidencias.zip .\Academico
py -3.13 -m venv .venv
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m pip install numpy==2.3.5 pandas==2.2.3 scipy==1.17.0 scikit-learn==1.8.0 lightgbm==4.6.0 joblib==1.5.3
& $py -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
```

Verify the internal hashes before running (from the directory containing BV88):

```powershell
& $py -c "import pathlib,hashlib; r=pathlib.Path('BV88'); lines=(r/'SHA256SUMS.txt').read_text().splitlines(); assert all(hashlib.sha256((r/n.strip().lstrip('*')).read_bytes()).hexdigest()==h for h,n in (l.split(maxsplit=1) for l in lines)); print('HASH PASS',len(lines))"
```

## 3. Reproduce inference and auditing

```powershell
Push-Location .\BV88\release
& $py inference.py --base development_A.csv --ecmwf features_verified.csv --gefs gefs_verified.csv --out demo.csv
& $py verify.py
& $py test_evaluate.py
Pop-Location
& $py .\Academico\auditar_cierre.py .\Buenaventura_V88_Cierre_Tecnico_NO_GO.zip .\AuditoriaReproducida
```

Expected results: 20,985 inference rows; historical replay of 4,200 decisions without discrepancies; three prefix tests; 6,300 historical predictions audited in nine groups. The demo uses training set A and does not measure generalization. `verify.py` writes audit CSV files; run it in an extracted copy, without modifying the original ZIP.

## 4. Optional retraining

```powershell
Copy-Item .\BV88 .\BV88_REBUILD -Recurse
Push-Location .\BV88_REBUILD\release
& $py build.py
& $py verify.py
Pop-Location
```

`build.py` depends on the sibling historical directories v83–v87 and overwrites models.joblib, policy.json and other files. Do not run it on the original. QBM refitting may exhibit numerical differences; binary identity across platforms is not promised. See `replay_audit.csv` and `CIERRE_TFM.md`. Record new hashes if the model changes. To reproduce V8.5, use the historical replay, not the V8.8-F refit.

## 5. Confirmatory validation (pending)

See `BV88/release/CIERRE_TFM.md`, `input_schema.json` and `registration_TEMPLATE.json`. This requires qualified sources, contemporaneous recording of predictions and independent labels, advance registration of the version and period, verifiable receipts, 112 warm-up issues, 600 evaluation issues and a 72-hour observation tail. Do not use retrospective A, C or D as an independent test. Do not change parameters after results are known.

```powershell
# Only after the documentary requirements are satisfied and the period has closed:
& $py .\BV88\release\evaluate.py --registration registration.json --predictions ledger.csv --labels labels.csv --out confirmatory_results
```

The package does not include a certified prospective collector or certified ground-observation labels. Historical reference data are ERA5-Land proxies; IMERG is a secondary sensitivity analysis. V8.5 improves six of seven metrics compared with the selected LightGBM, but has 20 versus 15 false alarms. Generalizable joint dominance and quantum computational advantage have not been demonstrated. Confirmatory/operational status: NO-GO; CPU simulation, no quantum hardware.

## 6. Documentation and provenance

Read `BV88/README.md`, `BV88/release/CIERRE_TFM.md`, the v83–v87 README files and `Academico/CIERRE_ACADEMICO.md`. Raw sources are preserved separately to avoid confusing pilots with the complete dataset. Earlier acquisition scripts contain their original Windows paths and are not necessary to reproduce the model from curated data. Do not include credentials or reserved C/D data in this shared release.
