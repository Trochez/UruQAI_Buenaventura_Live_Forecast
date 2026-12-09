# Buenaventura — entrega reproducible V8.8-F / ATQCE

## 1. Qué descargar

- `Buenaventura_V88_Cierre_Tecnico_NO_GO.zip`: implementación íntegra (255 archivos), binario congelado, datos curados A, configuración, evidencia V8.3–V8.7, evaluador y pruebas.
- `Buenaventura_Cierre_Academico_Evidencias.zip`: informe editable, auditoría independiente de métricas históricas y CSV.
- `Cierre_Academico_Buenaventura_V88.docx`: documento para incorporar al TFM.
- `Fuentes_Meteorologicas_A_y_Adquisicion.zip`: respuestas y paquetes de adquisición ECMWF, GEFS e IMERG de A, pilotos y scripts originales. Conserva los ZIP internos; no necesita descargarlos nuevamente para reproducir la inferencia.
- `SHA256SUMS_ENTREGA.txt`: hashes de los paquetes y esta guía.

## 2. Instalación desde cero (CPU, sin MCP)

Descargar los archivos en un directorio nuevo. Usar Python 3.13.5 de 64 bits, acceso a PyPI y a la distribución CPU de PyTorch. Entorno original Linux; los comandos siguientes para Windows PowerShell son una adaptación, no una certificación de ejecución en Windows. En Linux/macOS usar `python3.13` y `.venv/bin/python`; instalar PyTorch 2.10.0 CPU según plataforma. En macOS puede requerirse `libomp` para LightGBM. No cargar binarios joblib de procedencia no confiable.

```powershell
Expand-Archive .\Buenaventura_V88_Cierre_Tecnico_NO_GO.zip .\BV88
Expand-Archive .\Buenaventura_Cierre_Academico_Evidencias.zip .\Academico
py -3.13 -m venv .venv
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m pip install numpy==2.3.5 pandas==2.2.3 scipy==1.17.0 scikit-learn==1.8.0 lightgbm==4.6.0 joblib==1.5.3
& $py -m pip install torch==2.10.0 --index-url https://download.pytorch.org/whl/cpu
```

Verificar hashes internos antes de ejecutar (desde el directorio que contiene BV88):

```powershell
& $py -c "import pathlib,hashlib; r=pathlib.Path('BV88'); lines=(r/'SHA256SUMS.txt').read_text().splitlines(); assert all(hashlib.sha256((r/n.strip().lstrip('*')).read_bytes()).hexdigest()==h for h,n in (l.split(maxsplit=1) for l in lines)); print('HASH PASS',len(lines))"
```

## 3. Reproducir inferencia y auditoría

```powershell
Push-Location .\BV88\release
& $py inference.py --base development_A.csv --ecmwf features_verified.csv --gefs gefs_verified.csv --out demo.csv
& $py verify.py
& $py test_evaluate.py
Pop-Location
& $py .\Academico\auditar_cierre.py .\Buenaventura_V88_Cierre_Tecnico_NO_GO.zip .\AuditoriaReproducida
```

Resultados esperados: 20.985 filas de inferencia; replay histórico 4.200 decisiones sin discrepancias; tres pruebas de prefijo; 6.300 predicciones históricas auditadas en nueve grupos. La demo usa A entrenado, no mide generalización. `verify.py` escribe CSV de auditoría; ejecutar en una copia extraída, no modificar el ZIP original.

## 4. Reentrenamiento opcional

```powershell
Copy-Item .\BV88 .\BV88_REBUILD -Recurse
Push-Location .\BV88_REBUILD\release
& $py build.py
& $py verify.py
Pop-Location
```

`build.py` depende de los directorios históricos hermanos v83–v87 y sobrescribe modelos.joblib, policy.json y otros archivos. No ejecutar sobre el original. El refit QBM puede presentar diferencias numéricas; no se promete identidad binaria entre plataformas. Consultar `replay_audit.csv` y `CIERRE_TFM.md`. Registrar nuevos hashes si se cambia el modelo. Para reproducir V8.5 se usa el replay histórico, no el refit V8.8-F.

## 5. Validación confirmatoria (pendiente)

Consultar `BV88/release/CIERRE_TFM.md`, `input_schema.json` y `registration_TEMPLATE.json`. Requiere fuentes cualificadas, captura contemporánea de predicciones y etiquetas independientes, registro previo de versión y periodo, recibos verificables, 112 emisiones de calentamiento, 600 de evaluación y cola de 72 h. No usar A, C ni D retrospectivos como prueba independiente. No cambiar parámetros tras conocer resultados.

```powershell
# Solo después de satisfacer los requisitos documentales y cerrar el periodo:
& $py .\BV88\release\evaluate.py --registration registration.json --predictions ledger.csv --labels labels.csv --out confirmatory_results
```

El paquete no incluye colector prospectivo certificado ni etiquetas terrestres certificadas. Los datos de referencia históricos son proxy ERA5-Land; IMERG es sensibilidad secundaria. V8.5 supera seis de siete métricas frente al LightGBM seleccionado, pero tiene 20 vs 15 falsas alarmas. No se ha demostrado dominancia conjunta generalizable ni ventaja cuántica computacional. Estado NO-GO confirmatorio/operativo; simulación CPU, sin hardware cuántico.

## 6. Documentación y procedencia

Leer `BV88/README.md`, `BV88/release/CIERRE_TFM.md`, los README de v83–v87 y `Academico/CIERRE_ACADEMICO.md`. Las fuentes brutas se conservan separadas para evitar confundir los pilotos con el dataset completo. Los scripts antiguos de adquisición contienen rutas Windows originales y no son necesarios para reproducir el modelo desde datos curados. No incluir credenciales ni datos reservados C/D en esta entrega compartida. 
