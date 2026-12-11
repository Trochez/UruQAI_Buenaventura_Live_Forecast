# UruQAI — Buenaventura Live Forecast

[English](README.md) | **Español**

[Plataforma pública](https://trochez.github.io/UruQAI_Buenaventura_Live_Forecast/) · [GitHub Actions](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions) · [Evidencia de aceptación técnica](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/pull/23#issuecomment-7571289491)

Observatorio experimental de investigación de precipitación extrema en el puerto de Buenaventura, Colombia (3,9015815° N, 77,03824° O), desarrollado en el contexto UNIR/UruQAI. Compara LightGBM clásico con el **Adaptive Temporal Quantum-Classical Ensemble (ATQCE; ensamblado temporal adaptativo cuántico-clásico)** a 24, 48 y 72 horas. Los componentes cuánticos se simulan en CPU: no se afirma uso de hardware cuántico ni ventaja cuántica.

> Solo para investigación. No es un servicio oficial de alertas, un pronóstico de inundaciones ni una certificación operacional de seguridad. Una probabilidad no es una cantidad de precipitación. La plataforma pública funciona como sistema experimental; el estado científico sigue siendo **NO_GO / NOT_REGISTERED**.

## Contenido

- [Estado y evidencias](#estado-y-evidencias)
- [Cómo utilizar la plataforma online](#cómo-utilizar-la-plataforma-online)
- [Datos, modelos y arquitectura](#datos-modelos-y-arquitectura)
- [Automatización y evolución de modelos](#automatización-y-evolución-de-modelos)
- [Indicadores e interpretación](#indicadores-e-interpretación)
- [Replicar en otro computador](#replicar-en-otro-computador)
- [Ejecutar y verificar el dashboard local](#ejecutar-y-verificar-el-dashboard-local)
- [Desplegar y operar una copia propia](#desplegar-y-operar-una-copia-propia)
- [Mapa del repositorio, diagnóstico y evidencias](#mapa-del-repositorio-diagnóstico-y-evidencias)

## Estado y evidencias

Referencia verificada: 9 de diciembre de 2026 (Colombia), PR #23 integrada en `4425a290d9cd40ebb887f88e3c59475d2074817c`. Es un resultado fechado, no un contador en tiempo real. Consulta Actions y la plataforma para ver las ejecuciones posteriores.

| Requisito funcional | Resultado técnico | Evidencia / límite |
|---|---|---|
| Datos nuevos automáticamente | PASS | Captura real, registros inmutables y comprobación del snapshot público. |
| Evolución segura de ambos modelos | PASS (mecanismo) | Actualización real de pesos en todos los horizontes y rechazo del candidato inferior. No se ha demostrado un candidato mejor. |
| Desempeño acumulativo | PASS (prueba archivada) | 610 emisiones reales archivadas, 1.830 etiquetas proxy ERA5-Land verificadas, 3.660 predicciones primarias emparejadas; lotes de 305 y 610, métricas contrastadas independientemente. Primeras etiquetas en vivo pendientes al cierre. |
| Definiciones y nombres de indicadores | PASS | Pruebas del navegador de tablas bilingües, glosario e historial. |

**4/4 técnico; 2/4 prospectivo estricto en la auditoría fechada.** La prueba acelerada usó datos archivados ya examinados, de manera aislada; no se insertaron filas archivadas como pronósticos en vivo, no se inventaron fechas y no hubo promoción. Los modelos originales V8.8-F siguen activos. El objetivo general GO_PUBLIC_RESEARCH_PLATFORM y los controles de registro/admisión científica no se declaran completos por el 4/4 técnico.

Evidencias: [prueba funcional 48443732300](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48443732300), [auditoría en vivo 48445381136](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48445381136), [CI posterior al merge 48445381134](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48445381134), [navegador 48445381189](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48445381189), [despliegue 48445381135](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48445381135). El artefacto funcional 16353562329 está programado para expirar el 9 de enero de 2027 UTC; conserva una copia local autorizada si la necesitas. El comentario permanente de la PR conserva el resumen.

## Cómo utilizar la plataforma online

Abre el [dashboard](https://trochez.github.io/UruQAI_Buenaventura_Live_Forecast/). No requiere iniciar sesión, servidor local ni credenciales de API. El botón EN/ES alterna el idioma.

| Pestaña | Qué consultar |
|---|---|
| Pronóstico | Última emisión nominal futura registrada realmente, probabilidades y alertas a 24/48/72 h de ambas familias. Precipitación acumulada de ECMWF y media GEFS en mm por separado. IMERG muestra el contexto de las últimas 96 horas disponibles, no una característica de entrenamiento. El marco rojo indica que al menos un modelo disparó una alerta; no es una alerta oficial. |
| Simulación histórica | 1.399 emisiones reales del conjunto A, 20.985 predicciones de cinco familias, 4.197 etiquetas ERA5-Land. Reproducción V8.8-F dentro de muestra, no evidencia independiente. Selecciona la emisión para consultar pronósticos y resultados. |
| Desempeño | Comparación histórica V8.3/V8.5 (distinta de V8.8-F), métricas emparejadas en vivo, comparación descriptiva A + resultados ERA5 cerrados en vivo y desempeño por versión. Revisa tamaños de muestra, warm-up y cobertura. |
| Historial | Intentos registrados, primera emisión canónica, versión, fechas, resultado y enlaces de procedencia. Selecciona ERA5-Land o IMERG Early. Las etiquetas faltantes son N/D, no cero. |
| Estado | Snapshot y estado de fuentes/calificación; utiliza la última emisión rolling y Actions para verificar frescura. La salud de la cohorte calificada es distinta de la captura experimental. |
| Metodología | Umbrales, fuentes, licencias, límites científicos y terminología completa de modelos e indicadores. |

La fecha nominal es el inicio de la ventana futura; recorded_at es la fecha real de persistencia. El fin de validez es emisión + horizonte. Cada emisión rolling publicada se guarda antes de comenzar su ventana. El contexto histórico recuperado posteriormente no demuestra disponibilidad contemporánea en las fechas nominales antiguas. Cuatro emisiones nominales diarias no implican cuatro inicializaciones del proveedor GEFS.

## Datos, modelos y arquitectura

| Horizonte | Evento (excedencia estricta) |
|---|---|
| 24 h | Precipitación acumulada observada > 80 mm |
| 48 h | > 120 mm |
| 72 h | > 160 mm |

ECMWF IFS mediante [Open-Meteo Single Runs](https://open-meteo.com/en/docs/single-runs-api) suministra características deterministas. [NOAA GEFS mediante dynamical.org](https://dynamical.org/catalog/noaa-gefs-forecast-35-day/) suministra 31 miembros, con run diario nominal de 00 UTC seleccionado por el contrato archivado. Se conservan las transformaciones originales verificadas, incluyendo retardos y contexto. Se recuperan slots recientes faltantes desde archivos disponibles y se reutilizan recibos de entradas previas acumuladas. El panel IMERG de 96 horas es contextual; no se añade como característica del modelo.

Objetivo primario: ERA5-Land de precipitación horaria desacumulada en 3,9, −77,0 (m a mm). Proxy secundario: IMERG Early semihorario cerca de 3,95, −77,05 (integración de la tasa en cada media hora, índice de calidad obligatorio). Ninguno es un pluviómetro. Valores negativos de ERA5 de redondeo hasta −0,001 mm se ajustan a cero con auditoría; negativos mayores en magnitud o ventanas incompletas se marcan faltantes. Los proveedores no siempre proporcionan fechas de publicación: los tiempos reales de descarga y hashes no demuestran la fecha exacta de publicación del proveedor.

LightGBM es la arquitectura clásica V8.3 seleccionada y reajustada en V8.8-F; ATQCE combina ramas LightGBM, Boltzmann cuántica / red neuronal cuántica de episodios y confirmación QSVC cuando la política del horizonte lo exige. No es un servicio de cómputo cuántico. Tres controles internos (clásico, LightGBM PCA y ablación) acompañan las dos familias primarias: 15 filas por emisión. Archivo, esquema, políticas, transformaciones y warm-up originales verificados mediante hashes. Se necesitan 112 emisiones previas de entrada para completar el warm-up basado en ranking; se conserva e identifica ese estado.

```mermaid
flowchart LR
  A[ECMWF / GEFS] --> B[Adquirir y verificar recibos]
  B --> C[Características e inferencia V8.8-F]
  C --> D[Rama data inmutable]
  E[ERA5-Land / IMERG] --> F[Escritura de resultados cerrados]
  F --> D
  D --> G[Evaluación emparejada y métricas acumuladas]
  D --> H[Reajuste Brier y evaluación en sombra]
  H --> C
  G --> I[Snapshot verificado por hashes]
  C --> I
  I --> J[Dashboard GitHub Pages]
```

`main` contiene código, documentación y originales de investigación. `data` contiene registros rolling de solo anexado, bytes de entrada, recibos de calificación, revisiones de etiquetas, resúmenes de evaluación y artefactos/decisiones de versiones cuando sean aceptados. Un grupo de concurrencia compartido serializa escrituras; el dashboard se genera desde un commit de datos verificado y publica recursos estáticos React/TypeScript/Vite/ECharts. No hay servidor de aplicaciones ni base de datos de pago. Límites de protección: snapshot de 50 MB, contenido de rama data de 500 MB. Vigila cuotas y términos: no se garantiza disponibilidad gratuita ilimitada ni ausencia de costos futuros.

## Automatización y evolución de modelos

Cron en UTC; Colombia UTC−5. GitHub cron puede retrasarse u omitir ciclos. El PC no necesita permanecer encendido para los workflows alojados originales.

| Workflow | Horario UTC | Horario Colombia / comportamiento |
|---|---|---|
| Updated accumulated-context forecast | Cada hora al minuto 12 | Cada hora al minuto 12 verifica la siguiente emisión futura de seis horas y omite si ya existe. Slots nominales UTC 00/06/12/18; primeras comprobaciones nominales 01:12, 07:12, 13:12 y 19:12 COL para el siguiente slot. Máximo una nueva captura automática por slot; se conservan intentos antiguos. |
| Daily descriptive evaluation | 04:05, 10:05, 16:05, 22:05 | 23:05 del día anterior, 05:05, 11:05, 17:05; obtiene etiquetas cerradas y actualiza métricas/ciclo de vida. |
| Same-model weight refit | 03:10 diario | 22:10 del día anterior; omite ajuste costoso si faltan datos. |
| Real source qualification | :37 UTC 00/01/02, 06/07/08, 12/13/14, 18/19/20 | Flujo de calificación, no pronósticos rolling adicionales. |
| Deploy validated public dashboard | 04:15 diario, cambios código/datos o manual | 23:15 día anterior; publica snapshot validado. |
| Real 4-of-4 acceptance audit | 05:25 diario | 00:25; auditoría de solo lectura y artefacto de informe. |
| Independent recovery | Supervisión externa horaria, solo cuando sea necesario | Rama de señal separada activa workflow confiable main; ver [guía de recuperación](docs/independent-recovery.md). Independiente de cron GitHub, no garantiza disponibilidad de runners. |

La etiqueta es elegible al cerrar todo el horizonte y transcurrir la latencia del proveedor (ERA5-Land 5 días; IMERG Early 5 horas, la disponibilidad real puede tardar más). ERA5 se puede revisar después de 90 días; conservar revisiones y usar la versión correspondiente al corte. La primera predicción registrada por emisión nominal es canónica para evaluación; los reintentos son visibles pero no sobreponderan un evento. A histórico más resultados en vivo es **descriptivo**, no una prueba independiente.

Adaptación automática (BRIER_CONSTRAINED_V1): peso total de 80% de repetición histórica y 20% datos nuevos; gradientes Brier calibrados amortiguados actualizan hojas LightGBM existentes; pérdida Brier anclada actualiza pesos neuronales/QBM originales. QSVC, calibración, preprocesamiento y reglas de alerta se mantienen. Tres intensidades fijas seleccionadas solo en entrenamiento, preservando alertas verdaderas y métricas de A y protecciones Brier/TP/FP en entrenamiento. Cambios probabilísticos acotados en entradas de entrenamiento evaluadas. Se exigen 240 emisiones cerradas de entrenamiento, 120 de validación nuevas, 10 episodios de validación por horizonte, mínimos por clase, embargo 72 h y disponibilidad real de etiquetas al corte. No se reutiliza un intervalo de validación ya intentado como prueba independiente. Se evalúan prefijos exactos por registro, seis pares modelo/horizonte, no degradación estricta y mejora. El candidato aceptado necesita después al menos 120 predicciones en sombra reales emparejadas sin warm-up por horizonte, 10 episodios y mínimos de clase, aprobar controles prospectivos y ser promovido antes de publicar. Reversión automática al congelado si evidencia emparejada posterior demuestra degradación. Si ningún candidato pasa, conservar el campeón: rechazo correcto es una protección, no una mejora.

## Indicadores e interpretación

AP = Average Precision o precisión promedio (área bajo curva escalonada precisión-recall; mayor mejor); ROC AUC, cuando figure en la investigación original, mide discriminación por ranking (distinta de AP). Brier = error cuadrático medio de probabilidad, menor mejor. Precisión = TP/(TP+FP); recall por emisión = TP/(TP+FN); recall por episodio = proporción de episodios positivos contiguos de seis horas detectados al menos una vez. TP = alertas acertadas, FP = falsas alertas, TN = no alertas correctas, FN = alertas omitidas. Duración falsa = FP/N; grupos falsos por 30 días = grupos contiguos de falsas alertas × 120/N. Score global = 0,20 AP + 0,20 precisión + 0,15 recall emisión + 0,20 recall episodio + 0,10(1−Brier) + 0,10(1−duración falsa) + 0,05 max(0,1−grupos falsos/30d ÷ 10). Mayor mejor; denominador o componente indefinido da N/D. Revisar muestras y cobertura. No comparar sin aclaraciones fuentes, versiones, ventanas o inclusión de warm-up distintas.

## Replicar en otro computador

### 1. Requisitos

Entorno verificado recomendado: **Ubuntu 24.04 x86-64**, Python **3.13.5**, Node.js **22.21.1**, Git, npm, PyTorch solo CPU. Runners Linux Intel y AMD calificados. Windows: usar WSL2 Ubuntu 24.04 (ejecutar comandos en su consola Linux; clonar dentro del home Linux). macOS: para reproducción exacta usar VM Linux x86-64; compatibilidad de wheels y paridad numérica nativa Apple Silicon/macOS/Windows no certificadas. No sustituir silenciosamente versiones ni usar build GPU. Usar gestor de Python (p. ej., pyenv) o instalar Python 3.13.5 y Node 22.21.1 de sus distribuciones oficiales. Se aconsejan varios GB de disco para originales Git, dependencias, datos y navegador; el uso aumenta con el historial. Internet para instalación inicial y obtención de datos. No se necesita clave CDS para replay y dashboard local de lectura.

Comprueba `python --version` y `node --version` antes de continuar. Comandos Bash para Linux/WSL; ejecuta desde el directorio indicado. No ejecutar `build.py` original sobre el release congelado.

### 2. Clonar código y datos reales

```bash
git clone https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast.git
cd UruQAI_Buenaventura_Live_Forecast
git switch main
git fetch origin refs/heads/data:refs/remotes/origin/data
mkdir -p .runtime
git worktree add --detach .runtime/data origin/data
git rev-parse HEAD
git -C .runtime/data rev-parse HEAD
```

El worktree separado de datos es de solo lectura por convención; no enviar cambios. Para actualizar, con árbol limpio: `git pull --ff-only` en main, luego `git fetch origin refs/heads/data:refs/remotes/origin/data` y `git -C .runtime/data checkout --detach origin/data`. Guarda ambos SHAs para reproducir un estado. Para el cierre fechado, usa SHA de código indicado y commit de datos `bfcd3749626503a8708b151b778ee4d3571fe52a` para las entradas del snapshot exacto. Las fechas de snapshots pueden diferir; usa `--as-of` para fijar el corte histórico.

### 3. Pruebas base e integridad del archivo

```bash
python -m venv .venv
source .venv/bin/activate
python --version
python -m pip install -r requirements-ci.txt
python -m backend.archive
python -m backend.inspect_release
python -m backend.inspect_calendar
python -m backend.source_parity
python -m backend.observation_parity
python -m pytest -q
python -m backend.capture --verify-only --data-dir .runtime/data
```

La auditoría comprueba 12 originales, CRC, 255 entradas del ZIP técnico y 254 SHA-256 internos antes de cargar modelos. No deserialices pickle/joblib no confiables. Detente si fallan hashes o esquemas; no regeneres originales para que pasen las pruebas.

### 4. Reproducir predicciones originales y paridad

```bash
python -m pip install -c requirements-model-constraints.txt -r requirements-model.txt
python -m pip install -c requirements-model-constraints.txt torch==2.10.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip check
python -m backend.archive --extract .runtime/v88
python -c 'import os,subprocess,sys; from backend.runtime_profile import PORTABLE_ENV; subprocess.run([sys.executable,"-m","backend.parity_checks"],env={**os.environ,**PORTABLE_ENV},check=True)'
python -c 'import os,subprocess,sys; from backend.runtime_profile import PORTABLE_ENV; subprocess.run([sys.executable,"-m","backend.causality_checks"],env={**os.environ,**PORTABLE_ENV},check=True)'
```

La extracción exige un directorio nuevo; selecciona otro si existe `.runtime/v88`. El job Linux verifica prefijos de 112/712/1399 emisiones, 20.985 filas de A completo y cero discrepancias en alertas/warm-up; tolerancia numérica 1e-7 (máximo observado 2,22e-16 en CI aceptado). Para producir CSV local desde release verificado, en raíz:

```bash
python -c 'import os,subprocess,sys; from backend.runtime_profile import PORTABLE_ENV; subprocess.run([sys.executable,"inference.py","--base","development_A.csv","--ecmwf","features_verified.csv","--gefs","gefs_verified.csv","--out","local_demo.csv"],cwd=".runtime/v88/release",env={**os.environ,**PORTABLE_ENV},check=True)'
```

Salida: `.runtime/v88/release/local_demo.csv`, solo A histórico. Para reconstruir entradas rolling registradas y comparar las predicciones originales sin escribir el ledger, ejecuta `python -m backend.refit_smoke --data-dir .runtime/data` (también prueba entrenamiento sobre A, puede tardar más). La prueba acelerada se explica debajo. Versiones exactas en requirements y [workflow CI](.github/workflows/ci.yml).

## Ejecutar y verificar el dashboard local

Desde la raíz (entorno Python activo), generar snapshot en carpeta vacía. No sobrescribir originales; el borrado siguiente se limita a archivos generados y descartables del snapshot frontend:

```bash
rm -rf frontend/public/data
python -m backend.publish --data-dir .runtime/data --data-commit "$(git -C .runtime/data rev-parse HEAD)" --out frontend/public/data
cd frontend
npm ci
npm run build
npm run preview -- --host 127.0.0.1
```

Abrir **http://127.0.0.1:4173/UruQAI_Buenaventura_Live_Forecast/**. Detén preview con Ctrl+C antes de pruebas de navegador (Playwright inicia su servidor). En frontend:

```bash
npx playwright install --with-deps chromium
npm test
```

Para servidor de desarrollo editable, `npm run dev -- --host 127.0.0.1` y la misma ruta base en puerto 5173. Regenera el snapshot al actualizar datos. Desde raíz, `python -m backend.public_smoke` comprueba el sitio original y hashes del manifiesto. `python -m backend.acceptance_audit --data-dir .runtime/data --out .runtime/acceptance.json` contrasta ledger local contra el sitio público original; sin bandera de navegador el glosario no se marca verificado. Añade `--glossary-verified` solo tras ejecutar y superar pruebas correspondientes. Un proceso de auditoría exitoso puede reportar PENDING.

### Aceptación acelerada con archivos

El resultado verificado del 9-dic-2026 usó cinco artefactos mensuales reales de [ejecución 48380609584](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48380609584), no el ledger en vivo. Caducan; reproducir exactamente requiere copias de los cinco ZIP. Si están disponibles, extrae cada artefacto por nombre en `.runtime/retro-input/retro-2026-07` ... `retro-2026-11` (cada uno contiene shard.json y raw/). Con entorno de modelos y release extraído:

```bash
python -c 'import os,subprocess,sys; from backend.runtime_profile import PORTABLE_ENV; subprocess.run([sys.executable,"backend/functional_acceptance.py",".runtime/v88/release",".runtime/retro-input",".runtime/functional-result"],env={**os.environ,**PORTABLE_ENV},check=True)'
```

Salida `.runtime/functional-result/functional-report.json`; resultado original esperado: 610 emisiones completas, 1830 etiquetas verificadas, 3660 predicciones emparejadas, worker REJECTED, sin escritura en vivo. Si los artefactos originales caducaron, no se puede reproducir exactamente sin copia conservada; el replay A incluido y pruebas locales siguen siendo autocontenidos. Nunca sustituir datos por muestras sintéticas ni publicar artefactos de prueba como modelos en vivo.

## Desplegar y operar una copia propia

**La réplica local funciona desde el clon. Un fork alojado independiente no es un despliegue de un clic con el código actual.** Las guardas de workflows, URLs de procedencia, ruta base de publicación, validación de recibos y URLs públicas de auditoría/smoke identifican deliberadamente el repositorio Trochez original. No simules variables GITHUB_* para saltar la admisión. Un mantenedor autorizado del repositorio original no necesita personalización extra; otro propietario debe adaptar coherentemente identidad y allowlists de URLs y validar datos separados antes de habilitar escritores.

1. Usa repositorio bajo tu control (fork o copia tras revisar derechos de redistribución). Conserva archivo original inmutable e historial de lectura. Para despliegue independiente crea rama `data` propia a partir de árbol Git vacío o una copia verificada de historial explícitamente autorizada; no enviar al ledger original. Habilita Actions y Pages con origen **GitHub Actions**.
2. En copia independiente revisa apariciones de identidad original con `git grep -n -e 'Trochez/UruQAI_Buenaventura_Live_Forecast' -e 'trochez.github.io' -e 'UruQAI_Buenaventura_Live_Forecast' -- backend frontend .github config`. Adapta conjuntamente guardas de repositorio de workflows, controles escritor/procedencia, URLs públicas, allowlist de enlaces del frontend y ruta base Vite/Playwright. Conserva procedencia archivada como histórica del upstream; no reescribir fechas ni hashes. Reejecuta pruebas y calificación para identidad nueva. Estas adaptaciones no están implementadas por la documentación y no se ha calificado un fork independiente extremo a extremo.
3. Para etiquetas ERA5, crea cuenta gratuita Copernicus Climate Data Store, acepta términos del dataset, obtiene token API y configura **Settings → Secrets and variables → Actions → New repository secret → CDS_API_KEY**. Nunca pegar token en código, logs, README ni frontend. Sin token para dashboard, replay A o fuentes de pronóstico. Workflow de observaciones usa entorno Python separado (`requirements-observations.txt`); no mezclar su pin de fsspec con restricciones de modelos en un venv. Verifica acceso gratuito y límites antes de activar.
4. Revisa `config/cohort.json`. Mantén `capture_enabled: false` hasta cumplir requisitos independientes de fuentes, derechos y calificación temporal; deshabilita la cohorte certificada separada, no el rolling experimental. No es necesario habilitar captura certificada para replicar dashboard rolling. No modificar umbrales ni gates científicos para forzar pruebas.
5. En Actions: **Updated accumulated-context forecast** sobre main, comprobar captura/anexado; **Daily descriptive evaluation** sobre main, comprobar elegibilidad de etiquetas; **Same-model weight refit** verifica preparación y omite insuficiencia; **Deploy validated public dashboard** publica último commit; **Real 4-of-4 acceptance audit** emite evidencias. Hay dispatch manual para estos; no duplicar mientras otro escritor opera. Verifica HTTPS anónimo y hashes. En fork requieren adaptaciones y pruebas de identidad anteriores.
6. Privilegios mínimos: contents write solo escritores; pages write/id-token write solo deploy. Bloqueo compartido, commits inmutables, sin force push ni eliminar evidencia. Para rollback autorizado, workflow deploy acepta commit de datos anterior solo si ancestro del actual; reversión de modelo es un evento separado protegido. Volver a desplegar último tras investigar. Vigilar retrasos, cuotas, tamaños, errores de proveedores y elegibilidad. Actions/Pages gratuitos y fuentes no comerciales son infraestructura prevista; estos pasos no configuran servicios de pago. Cuotas y términos pueden cambiar.

## Mapa del repositorio, diagnóstico y evidencias

| Ruta | Propósito |
|---|---|
| `backend/` | Contratos, ingesta, inferencia, evaluación, reajuste, ciclo de vida, publicación, auditoría |
| `frontend/` | Dashboard React/Vite/TypeScript, UI bilingüe y pruebas |
| `config/`, `schemas/` | Puerto, umbrales, manifiesto congelado, cohorte, esquemas |
| `.github/workflows/` | CI con versiones fijadas, captura rolling, etiquetas, reajuste, Pages, calificación, auditorías |
| `tests/` | Pruebas unitarias, integridad, esquemas, ciclo de vida, evaluación, causalidad, admisión |
| `docs/research/v8.8/` | Proyecto original inmutable, informes técnico/académico, archivos y manifiesto |
| `docs/`, `evidence/gates/` | Decisiones de ingeniería, protocolos y evidencias históricas |
| Rama `data` | Bytes de fuentes, predicciones rolling, recibos, etiquetas y decisiones inmutables |

Diagnóstico: snapshot no vacío, eliminar solo snapshot generado local y reconstruir; preview timeout, construir antes de Playwright y detener otros servidores preview. Si falta NumPy en entorno ligero, instalar dependencias de modelo solo para tareas de modelos; reajuste sin datos no requiere NumPy. HTTP 401/403, revisar acceso/términos; 402/429/503, detener o respetar política de reintento, no usar servicio pago. Si etiquetas N/D, comprobar horizonte completo + latencia y log de evaluación. Si sitio desactualizado, revisar captura horaria, bloqueo y Pages; nunca retrofechar emisión omitida. Candidato rechazado, conservar campeón sin debilitar gates ni ajustar repetidamente una validación usada. Si dependencias no se instalan, usar entorno Linux verificado en vez de cambiar entorno congelado.

Referencias: [plan original](PLAN_URUQAI_LIVE_FORECAST_V1.md), [handoff vigente](HANDOFF.md), [cierre técnico](docs/research/v8.8/TECHNICAL_CLOSEOUT_EN.md), [cierre académico](docs/research/v8.8/ACADEMIC_CLOSEOUT_EN.md), [manifiesto original](docs/research/v8.8/manifest.sha256), [protocolo científico](docs/scientific-protocol.md), [derechos de fuentes](docs/source-rights.md), [ciclo de vida](docs/model-lifecycle.md), [adaptación Brier](docs/brier-constrained-refit.md), [validación nueva](docs/refit-fresh-validation.md), [aceptación funcional](docs/accelerated-functional-acceptance.md), [auditoría en vivo](docs/real-acceptance-audit.md). Plan/evidencias fechadas y documentos originales son registros históricos, no manual vigente. Se preservan en su idioma original; este README bilingüe sustituye descripciones operativas obsoletas.

Licencia software: [MIT](LICENSE). Datos de terceros y material académico conservan términos propios. Atribuir ECMWF/Open-Meteo, NOAA/GEFS/dynamical.org, Copernicus ERA5-Land y NASA GPM IMERG; revisar derechos antes de redistribuir material académico o payloads. El software no demuestra por sí solo reducción de riesgo científica u operacional.
