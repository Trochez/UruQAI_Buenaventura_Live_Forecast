# PLAN_URUQAI_LIVE_FORECAST_V1
**Fecha:** 2026-12-09 | **Propietario:** Trochez | **Estado:** aprobado como propuesta de implementación; ningún gate operacional ejecutado por este plan.
**Repositorio:** https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast
**Sitio objetivo (no desplegado todavía):** https://trochez.github.io/UruQAI_Buenaventura_Live_Forecast/

## 1. Objetivo acotado y no objetivos

**GO_PUBLIC_RESEARCH_PLATFORM** = sitio HTTPS público y gratuito, con inferencia real automática a 24/48/72 h del LightGBM seleccionado y ATQCE congelado, historial auditable de pronósticos emitidos antes de los resultados, evaluación prospectiva automatizada con datos reales disponibles, y evidencia E2E de funcionamiento. Alcanzar este GO de ingeniería NO cambia el NO-GO científico/operacional V8.8. No exigir que ATQCE gane ni esperar 150 días para cerrar el MVP. No afirmar ventaja cuántica ni alertas oficiales. No reentrenar, ajustar umbrales, abrir C/D, usar datos sintéticos como reales, agregar puertos, hardware cuántico, aplicación móvil, alertas a terceros o infraestructura de pago.

Cerrar en dos hitos: GO_CAPTURE (fuentes cualificadas + captura automática + página pública); GO_PUBLIC_RESEARCH_PLATFORM (además, al menos una emisión real completamente verificada a los tres horizontes con etiquetas disponibles, evaluación emparejada y pruebas de continuidad). Si no hay etiquetas terrestres certificadas, se permite evaluación experimental proxy ERA5-Land claramente rotulada; si ninguna etiqueta admisible llega, GO_CAPTURE y bloqueo explícito del GO final. No usar A para satisfacer estos gates. No extrapolar un único caso a superioridad. La campaña confirmatoria se mantiene como etapa científica independiente.

## 2. Base verificada y decisiones

Entrega Drive: https://drive.google.com/drive/folders/1OZNtVuVMH-J24nmIfYdn8RmjsmF3O7Cr. 12 archivos, preservados byte a byte cuando se migren a docs/research/v8.8/. ZIP técnico de 15.837.466 bytes: SHA-256 fb07e99826d66830d28be12b70910c44329b86426f43bb6fd8722fd09c5a0b91; 255 entradas, CRC correcto y 254 hashes internos coincidentes en auditoría de preparación del plan. Consultar TECHNICAL_CLOSEOUT_EN.md, ACADEMIC_CLOSEOUT_EN.md, CONFIRMATORY_PROTOCOL_EN.md y README de entrega. Fuente de verdad: release/inference.py, models.joblib (17 objetos calibrados), policy.json, input_schema.json, frozen.py, environment.txt, evaluate.py, registration_TEMPLATE.json, verify.py, test_evaluate.py. Conservar ZIP sin reconstruir binarios. Validar derechos de publicación y ausencia de secretos antes de subir; conservar autores y atribuciones; no aplicar licencia nueva a material de terceros sin permiso. Los archivos originales no se publican como parte del sitio web.

La comparación histórica A (700 emisiones comunes por horizonte, 2.100 por modelo; ERA5-Land) es V8.5 frente a LightGBM V8.3, no el rendimiento de los binarios refit V8.8-F. A completo: 1.399 emisiones. Resultados de cierre:

| Indicador | LGBM V8.3 histórico | ATQCE V8.5 histórico |
|---|---:|---:|
| Macro precision | 36,11% | 54,69% |
| Macro recall emisión | 6,83% | 12,22% |
| Macro recall episodio | 17,22% | 36,43% |
| Macro AP | 0,1679 | 0,2639 |
| Macro Brier | 0,0817 | 0,0770 |
| FP | 15 | 20 |
| TP | 15 | 25 |
| Historical score | 38,87 | 49,10 |

6/7 mejoras puntuales, cinco FP adicionales, no dominancia conjunta. Ninguna de las 45 alertas V8.5 coincidió con las 21 etiquetas extremas IMERG. No afirmar validación terrestre. Refit tiene diferencias históricas QBM hasta 0,0046397; replay histórico exacto separado. Reload de V8.8-F: 20.985 filas idénticas en A, prueba de ingeniería, no generalización. No transferir score al refit.

### 2.1 Modelos publicados y controles
- Principal alternativo: Adaptive Temporal Quantum-Classical Ensemble (ATQCE), binario V8.8-F, familia hybrid. 24 h QBM_pca_True + LGBM_False_7 50/50; 48 h QBM_screened_False + LGBM_False_3 75/25; ambos con confirmación QSVC_GEFS; rank causal 112 emisiones previas y cooldown 1/3. 72 h quantum_episode_net, umbral absoluto. Usar los números exactos de policy.json, no transcribir/redondear umbrales a código. Simulación CPU Gibbs 2 qubits y kernel 7 qubits.
- Referencia pública: LightGBM V8.3 configuración seleccionada y reajustada V8.8-F, familia lightgbm, ramas LGBM_episode (24/72), LGBM_temporal (48), decisión absoluta congelada. La UI identifica versión completa.
- Ejecutar y conservar además classical, lightgbm_pca y ablation con el mismo motor; son controles científicos prespecificados, accesibles en panel avanzado/descarga y necesarios para evaluate.py. No mostrar como candidatos principales. El ablation no es control clásico reentrenado.
- Cargar únicamente artefactos confiables por hash. Python 3.13.5, numpy 2.3.5, pandas 2.2.3, scipy 1.17.0, scikit-learn 1.8.0, torch 2.10.0 CPU, lightgbm 4.6.0, joblib 1.5.3. Lock reproducible y acciones fijadas por SHA; no build.py sobre release original.

## 3. Arquitectura y costo cero

GitHub público en cuenta personal, main para código/documentación; rama data para ledger append-only y snapshots derivados, sin force push; GitHub Pages via workflow custom (actions/upload-pages-artifact + deploy-pages), React/TypeScript/Vite/ECharts, sin servidor API. Python batch en ubuntu-latest estándar, sin runners grandes/GPU ni servicios con facturación. La publicación usa el último commit data consistente, build estático con base /UruQAI_Buenaventura_Live_Forecast/, solo dist, JSON versionados. El browser nunca consulta proveedores ni expone credenciales. Pages se habilita en Settings > Pages > GitHub Actions y HTTPS. Mantener sitio aunque el colector falle; no reemplazar una predicción anterior por cero. No usar cuenta institucional como identidad propietaria ni créditos educativos temporales. Configurar presupuesto cero/denegar gasto adicional donde aplique.

Cron UTC: cron de captura a minutos desplazados (p.ej. 37 de 0,6,12,18), retry de disponibilidad a +60/+120 minutos mediante workflow limitado, hora de emisión real separada de ciclo nominal; calificar la ventana real antes de fijarla. Si corrida perdida, registrar missing; jamás backdate. Evaluación diaria y tras captura si existen etiquetas nuevas; despliegue explícito dentro de workflow tras commit data, porque pushes con GITHUB_TOKEN normalmente no disparan otros workflows. Un único escritor concurrency group sin cancel-in-progress; actualizar con fast-forward/lease y reintento acotado, nunca force. Serializar captura/evaluación/publicación. schedule puede retrasarse o desactivarse por inactividad: health y runbook manual; no SLA. Límites internos propuestos: 30 min timeout/job; 4 emisiones/día, 15 filas por emisión, 60 filas/día (24 visibles principales), ~21.900 filas/año (8.760 principales); snapshot web <50 MB, alertar repo a 500 MB, límite duro diseño 750 MB para sitio y <80 GB/mes tráfico; no LFS, artefactos efímeros ni recolección masiva de grids. Preservar bytes originales redistribuibles comprimidos en particiones mensuales de data, no en dist; medir tamaño antes de arrancar y proyectar 12 meses. Si excede presupuesto, reducir datos auxiliares o usar archivo gratuito permitido sin perder ledger/procedencia; no cambiar características. Si fuente deja de ser gratuita o accesible, pausar; no activar pago ni sustituir modelo silenciosamente.

Flujo: fuente -> raw+receipt -> validate -> feature builders -> inferencia congelada -> ledger persistente -> labels independientes -> evaluación -> snapshot público. CI PR sin secrets y sin ejecución de joblib no verificado; cron solo default branch. Secret mínimo CDS/Earthdata si requerido, GitHub Secrets, sin PAT en código. Permisos contents:read por defecto, contents:write solo escritor; pages:write/id-token:write solo deploy; sanitizar logs. Commit firmado/atestación si disponible y recibo independiente verificable; GitHub run creado en servidor y commit/evento observado son evidencias, no certificación automática de la hora del proveedor.

## 4. Fuentes y calificación temporal

Estas son las fuentes efectivamente usadas en el cierre, con conectores originales en Fuentes_Meteorologicas_A_y_Adquisicion.zip. Inventariar scripts y matrices antes de desarrollar; no usar API best_match ni mezcla de corridas ni GFS piloto. Coordenada solicitada 3.9015815,-77.03824; ECMWF valida tolerancia .002 grados, GEFS punto seleccionado 4.0,-77.0 con índices GRID del script. Confirmar contrato espacial del target ERA5-Land y estaciones; no sustituir punto por promedio de puerto sin versión nueva.

| Fuente | Acceso original / rol | Gate |
|---|---|---|
| ECMWF IFS | single-runs-api.open-meteo.com/v1/forecast, models=ecmwf_ifs, run explícito, UTC; Reanudar-Buenaventura.py y Recuperar-Buenaventura-V77.py | corrida y celdas exactas, 72 h desde issue, variables/unidades originales, bytes y publicación capturados |
| NOAA GEFS | api.dynamical.org/v1, noaa-gefs-forecast-35-day, precipitation_surface; Adquirir-Buenaventura-V80.py | 31 miembros, edad 12–30 h, ciclo original, punto 4,-77, integración de flujo exacta y snapshot ID |
| ERA5-Land | mecanismo de adquisición original; proxy primario de evaluación, confirmar endpoint/celda/unidades a partir de código | acumulados definidos por misma ventana, revisión y publicación real, distinguir provisional/final |
| IMERG Early | CMR/Earthdata, adquisición V86; SOLO sensibilidad de etiquetas | metadatos de granulo, QC, no mezclar con predictor ni etiqueta principal |
| IDEAM/CVC | fuentes deseables para observación terrestre, NO certificadas en cierre | solo tras autorización, estaciones, zona, unidades, intervalos y QC, separar nueva cohorte |

No presumir disponibilidad contemporánea por existir un archivo histórico. Open-Meteo Single Runs gratuito no comercial según pricing; dynamical ofrece rutas públicas, pero calificar límites/latencia de los ciclos y términos de redistribución. Si API actual no entrega corridas/campos equivalentes, investigar acceso directo abierto (ECMWF/NOAA) y demostrar paridad espacial, temporal, variable por variable contra matrices A antes de habilitar; si no hay paridad declarar BLOCKED_SOURCE_CONTRACT. No rellenar con observaciones futuras, ceros o datos de otra celda. Registrar fuente real, unit, grid, corrida nominal, fecha de publicación de proveedor cuando exista, first_seen_at, fetched_at, original bytes hash, response status, snapshot ID y URI permitida. No certificar publicación a partir de una marca autodeclarada. Probar 4 ciclos distintos y GEFS 31/31 con edad válida; confirmar frecuencia real del proveedor (catálogo dynamical puede indicar actualización diaria) antes de prometer 4 emisiones exitosas diarias. Usar timestamps RFC3339 UTC; mostrar America/Bogota en UI.

## 5. Contratos de datos versionados

Esquemas JSON Schema (additionalProperties false donde aplicable), Parquet/CSV para análisis, validación Python + TS generada. IDs deterministas SHA256 de versión + issue + horizonte + modelo; serialización canonical, UTF-8, finitos, no NaN/Infinity JSON; null solo donde explícito; sin etiquetas en inputs. Schema_version=1. Los valores de ejemplo en tests son fixtures, nunca registros públicos reales.

### 5.1 Input congelado
Autoridad: release/input_schema.json (orden exacto). base.csv: issue_time, year_sin, year_cos, hour_sin, hour_cos, forecast_rain_next_24h, forecast_rain_next_48h, forecast_rain_next_72h. Recuperar fórmula anual de siete features del código original y tests de años bisiestos; no asumir denominador. ecmwf.csv: issue_time,horizon,publication_verified,rain_sum,rain_peak, relative_humidity_2m_{mean,max,min}, temperature_2m_{mean,max,min}, dew_point_2m_{mean,max,min}, surface_pressure_{mean,max,min}, wind_speed_10m_{mean,max,min}, cloud_cover_{mean,max,min}, cape_{mean,max,min}, total_column_integrated_water_vapour_{mean,max,min},dewpoint_depression_mean,surface_pressure_change,wind_u_mean,wind_v_mean. GEFS CSV: issue_time,horizon,gefs_run,gefs_age_h,gefs_members,gefs_mean_mm,gefs_sd_mm,gefs_min_mm,gefs_max_mm,gefs_p10_mm,gefs_p50_mm,gefs_p90_mm,gefs_prob_exceed,snapshot_id,publication_verified. Comparar rain_sum vs base con atol .01, rtol 0; 3 filas por issue en cada fuente, H={24,48,72}; no duplicados; UTC múltiplos 6 h; lluvia no negativa; 31 miembros y edad 12–30 h; probability [0,1]. Usar definición exacta de ventanas, conversiones, desviación/percentiles y u/v de scripts. Capturar datos que cubran ventana tras issue y no confundir init time con issue. El wrapper aplica control extra de integridad y disponibilidad real porque inference.py por sí solo no verifica autenticidad ni todos los faltantes.

### 5.2 Contratos persistentes (campos obligatorios salvo null señalado)
| Entidad / PK | Campos y restricciones |
|---|---|
| source_receipt / receipt_id | schema_version, provider, product, run_time, issue_time, selected_lat/lon, request_hash, original_sha256, bytes, first_seen_at, fetched_at, provider_published_at nullable, publication_verified boolean, snapshot_id nullable, status, evidence_uri; sin secretos |
| issue / issue_id | issue_time UTC nominal, recorded_at UTC real, source_receipt_ids, feature_hash, release_sha256, policy_sha256, code_sha, environment_sha256, status=valid/missing/stale/failed, reason nullable, warmup, cohort_id; manifest de las 15 filas |
| predictions / prediction_id | issue_id, model enum hybrid/classical/lightgbm/lightgbm_pca/ablation, horizon int 24/48/72, issue_time, valid_start/end, p float [0,1], alert bool congelado, warmup bool, threshold_policy_id, recorded_at, release_sha256, provenance_receipt, origin=prospective, schema_version; nunca editar p o alert |
| labels / (issue_time,horizon,source,revision) | rain_mm >=0, available_at, source, grid/station_id, interval_start/end, quality_status, source_revision, provenance_receipt, y nullable si faltante, certification=proxy/ground, supersedes nullable; append-only |
| evaluation / (cohort_id,source,as_of,metric_version,horizon,model) | n_eligible,n_evaluated,n_positive,n_episodes,tp,fp,tn,fn,precision,recall_issue,recall_episode,AP,Brier,score, false_groups,false_duration, coverage, CI, status; métricas indefinidas null y razón |
| health / snapshot_id | generated_at, last_success_at, expected_issue, last_label_at, missing_reason, model_hashes, source_status, schedule_lag, data_size, workflow_url, deployment_status |
| public manifest / snapshot_id | schema_version, generated_at, data_commit, latest.json, history_index.json, metrics.json, events.json, health.json, methodology.json, checksums; referencia a shards inmutables |

Exportar ledger.csv exactamente como evaluate.py: model,horizon,issue_time,p,alert,recorded_at,release_sha256,provenance_receipt; incluir warm-up; labels.csv: horizon,issue_time,rain_mm,available_at,source,provenance_receipt. Reglas de acumulación estricta >80/120/160 mm, igualdad no positiva. Etiqueta tardía/revisada añade registro y recalcula snapshot, jamás altera predicción. Cohortes histórica A / prospective proxy / ground separadas. No retener datos no redistribuibles en rama pública; si son indispensables, buscar mecanismo gratuito lícito o bloquear. Hash local no basta para auditoría independiente.

## 6. Inferencia causal y operación
Extraer ZIP a directorio temporal confiable, verificar SHA antes de joblib y 254 hashes. Ejecutar original:
    cd release
    python inference.py --base development_A.csv --ecmwf features_verified.csv --gefs gefs_verified.csv --out demo.csv
    python verify.py
    python test_evaluate.py
A: 20.985 filas, prefijos 120/701/1100 invariantes, replay histórico 4.200 decisiones. Comparar smoke_A.csv, reportar tolerancia de probabilidades <=1e-7 propuesta para reload (alertas exactas); si no se cumple, diagnosticar entorno sin reentrenar. Comparar evaluación histórica 6.300 filas, nueve grupos y métricas exactas a redondeo.
El motor construye features temporales y rank de 112, cooldown dependiente del historial. MVP seguro: reejecutar TODO prefijo prospectivo disponible en orden, emitir solo último issue nuevo, comprobar que todas las predicciones anteriores son invariantes; no usar datos de A como warm-up prospectivo. Medir tiempo con prefijo 712 y proyectar crecimiento; solo implementar checkpoint/ventana deslizante si prueba bit a bit vs prefijo completo sobre gaps, umbrales y reinicios (no asumir que 112 filas bastan para todas las features). Si desborda 30 min, bloquear y optimizar sin cambio de predicción. Warm-up real marcado primeros 112 issues según protocolo (28 días nominales; no declarar confirmación si gaps incumplen calendario); mostrar pronóstico experimental durante warm-up, métricas descriptivas etiquetadas separadamente. No alertar a operadores. No volver a emitir un pasado como live; captura tardía queda no elegible si supera ventana de admisibilidad preespecificada. Si falla un modelo, no emitir par parcial comparable; registrar fallo, conservar último par con banner stale. Reintentos 3 con backoff y límite, no inventar datos. Una transacción lógico-inmutable por emisión, hash, commit y readback.

## 7. Evaluación y UX
Dashboard: pronóstico actual por horizonte con fechas de validez, umbral de precipitación, probabilidad calibrada de evento (no mm predichos), decisión de política (no riesgo civil), corrida/edad/versión y freshness. Mostrar lluvia esperada ECMWF solo si rotulada entrada meteorológica. No confundir rank de política con p. Historical Performance: pestaña A fija e independiente, prospectivo con filtro horizonte/7/30/90/180/365/todo, fuente, muestra, coverage, pendientes, TP/FP/FN/TN y tabla de diferencia; curvas AP/Brier, precision, recall emisión/episodio, score original solo tras replicar fórmula exacta; no reemplazarlo por ranking inventado. Eventos: grupos y duración según evaluator, trazabilidad por emisión, CSV de datos permitidos. Health: última captura, retraso, próximo ciclo estimado, etiquetas pendientes y errores. Metodología bilingüe ES/EN, fuentes/licencias, limitaciones y documentación. Accesibilidad WCAG AA objetivo, móvil 360 px, teclado, colores distinguibles, fecha UTC/local explícita.
Comparar sobre cohorte común y etiquetas misma fuente/revisión/ventana. TP=alert&y, FP=alert&!y, FN=!alert&y, TN=!alert&!y. Precisión TP/(TP+FP), recall TP/(TP+FN), Brier=mean((p-y)^2), AP sklearn average_precision_score (no PR trapezoidal). Macro promedio no ponderado de H con reglas de indefinidos transparentes; micro pooled. Episodios y score exactos del código archivado; si no hay positivos o alertas, mostrar N/D y motivo; nunca cero arbitrario. Mostrar diferencia AP y Brier y número de casos, sin proclamar ganador en muestras pequeñas; para descripción marcar insuficiente si <10 episodios/horizonte o <95% cobertura. No inferir significación por diferencia puntual. Bootstrap temporal pareado por bloques 7/14 días, preservar inicio de episodio, 2.000 réplicas; para confirmación Bonferroni 42 contrastes y todos los gates originales. No ejecutar confirmatory evaluator como certificado para ventana móvil.
Campaña confirmatoria posterior: registro externo previo (NOT_REGISTERED hasta cualificación), congelar release/política/fuentes/espacio/horas, 112 warm-up + 600 emisiones consecutivas de evaluación (150 días) + cola 72 h, sin extensiones dependientes de resultados. Ground QC necesario para GO operacional; precisión >=50%, recall episodio >=65%, false groups <=10/30d, false duration <25%, cobertura común >=95%, >=10 episodios/horizonte; AP/Brier primarios, dominancia estricta siete métricas vs ambos LGBM y classical, CI favorable ambos bloques. Si no se cumple, NO-GO o INSUFFICIENT. No esperar a concluir campaña para GO de plataforma, ni cambiar protocolo.

## 8. Layout, interfaces y CI/CD
    PLAN_URUQAI_LIVE_FORECAST_V1.md
    README.md / README.en.md
    docs/research/v8.8/ (12 originales, manifest.sha256)
    docs/{architecture,source-contracts,scientific-protocol,runbook,acceptance,rights}.md
    backend/{ingestion,features,inference,ledger,evaluation,publishing,health}/
    config/{port,source_contract,release_manifest,cohort}.json
    schemas/{receipt,issue,prediction,label,evaluation,snapshot,health}.schema.json
    tests/{unit,contract,parity,causality,integration,e2e,fixtures}/
    frontend/{src,public,package-lock.json}
    .github/workflows/{ci,forecast,evaluate,deploy,health}.yml
    evidence/gates/ (reports, hashes, URLs)
Rama data: raw/YYYY/MM/ (comprimido, permitido), issues/YYYY/MM/, predictions/YYYY/MM/, labels/YYYY/MM/, metrics/YYYY/MM/, snapshots/<id>/ + latest manifest. El ZIP técnico se extrae en runtime, no duplicar el binario. CLI propuesto: python -m backend qualify|capture|infer|evaluate|publish|health --config config/port.json --data-dir ...; flags --dry-run (no write), --issue-time solo para replay marcado no live, --as-of, --verify-only. Tests con fixtures offline deterministas y E2E real manual/schedule; no fake live. CI lint/typecheck pytest npm test build y Playwright smoke; PR revisión QA; despliegue de artefacto coherente solo si schemas/hashes pasan. Excluir raw/ZIP/credenciales del dist; snapshot estático cache-control mediante filenames con hash y fetch de manifest no-cache; rollback redeploy snapshot válido sin eliminar ledger.

## 9. Equipo de implementación y coordinación
7 roles/agentes, un propietario humano Trochez (decisiones y aceptación); no presupone contrataciones. Máxima concurrencia inicial 3 workstreams, rutas de escritura disjuntas. TL (arquitecto/director, dependencias/gates, decisiones), DE (fuentes/contratos/ETL), ML (paridad y causalidad, modelos), BE (ledger/evaluación/publicación), FE (UI), DO (CI, Pages, seguridad y costos), QA (auditor independiente y pruebas). TL es accountable; cada tarea tiene un solo responsable y revisor QA salvo QA revisado por TL; QA no certifica su propio código. Branch por workstream, PR pequeños, sin sobreescribir originales; HANDOFF.md y evidence/gates/estado.json con ID, owner, status TODO/DOING/PASS/BLOCKED, evidence path, commit/run y blocker. No marcar PASS sin evidencia. Prioridad P0 todos los gates; P1 mejoras fuera del MVP. Estimación orientativa 60–94 h de ingeniería, no plazo garantizado; tiempo natural de 72h+latencia de etiquetas aparte. Ruta crítica: inventario -> paridad + fuentes (paralelo) -> captura/ledger -> publicación + etiquetas -> evaluación -> E2E real -> GO. Si un gate no pasa tras 2 intentos técnicos razonados, documentar causa y decisión mínima, no iniciar búsqueda indefinida de modelo.

## 10. Backlog atómico asignado
Cada fila es una tarea independiente, con dependencia explícita y evidencia de aceptación. Todas TODO salvo verificaciones preliminares de preparación del plan; no confundir con ejecución de plataforma.

| ID | Owner | Dep | Entrega/criterio verificable |
|---|---|---|---|
| A01 | TL | - | Inventario recursivo Drive 12 originales, tamaños, hash, derechos y ubicación |
| A02 | DO | A01 | Migrar documentos byte a byte, verificar SHA en GitHub; preservar ZIPs, no borrar Drive |
| A03 | QA | A02 | Auditar secretos, licencias y 254 hashes; evidencia de CRC, manifiesto y readback |
| A04 | TL | A03 | Congelar identificadores, release/policy/target; ADR coste cero y no-go científico |
| A05 | DO | A04 | Crear layout, .gitignore, ramas y reglas, README ES/EN; sin secretos |
| M01 | ML | A04 | Lock entorno CPU exacto; instalar runner estándar |
| M02 | ML | M01 | Verificar 17 objetos, smoke 20.985 filas vs original; probabilidades tolerancia y alertas exactas |
| M03 | QA | M02 | Verificar replay 4.200 decisiones y auditoría 6.300 filas, 9 grupos |
| M04 | ML | M02 | Extraer schema y fórmula calendario/temporal; fixtures A |
| M05 | ML | M04 | Wrapper 5 familias, 3 horizontes, no fit; test artefacto alterado |
| M06 | QA | M05 | Prefijos 120/701/1100, restart, gap, cooldown, rank sin futuro |
| M07 | ML | M06 | Benchmark CPU 112/712 issues, memoria y tiempo; presupuesto y estrategia de crecimiento |
| D01 | DE | A04 | Contrato espacial/temporal de las fuentes y target original, unidades, licencias |
| D02 | DE | D01 | Adaptador ECMWF single run, raw, metadata y hash |
| D03 | DE | D01 | Adaptador GEFS 31 miembros, grid, edad, snapshot y conversiones |
| D04 | DE | D02,D03,M04 | Builders base/ECMWF/GEFS exactos, parity con A; test leap day y ventanas |
| D05 | QA | D04 | Contract tests columnas/orden/unidades/grid/31/age/rain_sum; fail closed |
| D06 | DE | D05 | Calificar captura real 4 ciclos distintos, receipts/latencia/gratuidad, sin hindsight |
| D07 | DE | D01 | Adaptador ERA5-Land proxy con revisiones/QC; etiqueta real y provenance |
| D08 | DE | D01 | Adaptador IMERG sensibilidad; sin incorporación a features |
| D09 | TL | D01 | Documentar disponibilidad IDEAM/CVC, contrato ground si existe; no bloquea proxy MVP |
| D10 | QA | D07,D08 | Test umbrales estrictos, intervalos, revisión, falta de datos, fuentes separadas |
| B01 | BE | A04 | JSON Schemas, IDs y validación Python/TS |
| B02 | BE | B01 | Ledger append-only sharded, dedup, atomic manifest, recovery |
| B03 | BE | B02,D06,M07 | Orquestador captura -> inferencia prefijo -> commit real, 15 filas / emisión |
| B04 | QA | B03 | Reintento concurrente, fallo de uno, stale y no modificación de pasado |
| B05 | BE | B02,D10 | Ingesta labels append-only, cohortes y matching exacto |
| B06 | BE | B05,M03 | Evaluador descriptivo, métricas/episodios/score replicados, CSV original |
| B07 | QA | B06 | Golden TP/FP/FN/TN/AP/Brier, sin positivos, nulos, macro/micro, cohortes y revisión |
| B08 | BE | B06 | Export confirmatorio y config NOT_REGISTERED; sin certificado falso |
| B09 | BE | B04,B07 | Snapshots versionados, índices y health, tamaño/checksums |
| F01 | FE | B01 | Vite+TS, base path, navegación responsive ES/EN, tipos generados |
| F02 | FE | F01 | Live Forecast 24/48/72 con p/alert/validity/version/stale |
| F03 | FE | F01,B07 | Panel A vs prospectivo, filtros, métrica y muestra/insuficiencia |
| F04 | FE | F01,B09 | Explorer, events, CSV y receipts, sin exponer secretos |
| F05 | FE | F01,B09 | Health, metodología, atribución, advertencias |
| F06 | QA | F02,F03,F04,F05 | Playwright 360/1440px, teclado, no mock live, estados faltantes |
| O01 | DO | A05,M01 | CI lock y acciones pin SHA, escaneo secrets y PR sin permisos write |
| O02 | DO | B04,O01 | Workflow cron+manual, concurrency, UTC, permisos mínimos, retry/timeout |
| O03 | DO | B09,O02 | Workflow evaluate diario, actualización explícita de Pages |
| O04 | DO | F06,O03 | Pages HTTPS, dist-only, rollback, snapshot anterior |
| O05 | DO | O04 | Presupuesto cero, proyección 12 meses, size guard, runbook inactividad |
| Q01 | QA | O04,D06 | E2E real cron: al menos 2 emisiones automáticas consecutivas válidas, URL pública |
| Q02 | QA | Q01 | Gate captura: 15 filas/emisión, 6 visibles, hash/receipts, no futuro |
| Q03 | QA | Q02,D10,B07 | Verificar al menos 1 emisión real a 3 horizontes con etiquetas admisibles y métricas emparejadas |
| Q04 | QA | Q02 | Simular fuente caída, replay idempotente, restore snapshot, sin pagar |
| Q05 | TL | Q03,Q04,O05 | Revisar evidencia y firmar GO_PUBLIC_RESEARCH_PLATFORM o BLOCKED con causa |
| Q06 | TL | Q05 | Documentar continuidad científica, registro externo aún pendiente si aplica, handoff final |

## 11. Gates de aceptación y pruebas

| Gate | Criterio PASS | Evidencia mínima |
|---|---|---|
| G0 archive | 12/12 originales migrados o excepción de derecho explícita sin afirmar completitud; hashes verificados | manifest, commit, readback |
| G1 parity | SHA release, 254 hashes; 20.985 filas, 4.200 replay, 6.300 auditoría, prefijos, CPU <=30min/job | logs pytest y benchmark, versión |
| G2 source | cuatro ciclos reales, mismas variables, grillas, 31 GEFS, edad, ventanas, tiempos reales y términos gratuitos | receipts + raw hash + reporte |
| G3 capture | dos emisiones cron consecutivas correctas, 15 filas cada una, 6 principales, timestamps anteriores a ventana de resultados, ledger inmutable | runs + commit + receipts |
| G4 web | HTTPS anónimo, navegador móvil/escritorio, no datos falsos, todos paneles, banner experimental, stale | URL + Playwright + screenshot |
| G5 evaluate | al menos una emisión real cerrada a 24/48/72 con datos válidos, matching 5 familias y métricas verificadas, pendiente visible | labels receipts + metrics + tests |
| G6 reliability | retry acotado, gap explícito, ningún duplicado, prefix invariance, rollback/restore, sin secretos | tests fallo/concurrencia/recovery |
| G7 zero-cost | repositorio público/runner estándar, APIs gratuitas cualificadas, no cargos/servicios pagados, proyección y límites documentados | configuración y comprobante de uso, sin publicar facturación privada |

GO_CAPTURE = G0–G4 + G6–G7 (G5 pendiente permitido); GO_PUBLIC_RESEARCH_PLATFORM = todos G0–G7 PASS. No bypass con mocks, datos A o backfill etiquetado live. Si fuente bloqueada, una alternativa únicamente con equivalencia demostrada; de lo contrario estado BLOCKED y sitio muestra ausencia de predicciones. Si captura o label demora por naturaleza del fenómeno no inventar fecha ni declarar PASS. GO científico/operacional distinto, permanece NO-GO hasta certificación completa de protocolo.

## 12. Riesgos, operación y entrega
R1 latencia/discontinuidad GEFS: captura ciclos y ventana; si no satisface, bloquear. R2 ECMWF cambio de producto/resolución: contratos versionados y parity; no sustituir automáticamente. R3 ERA5 vs IMERG: separado, proxy no pluviómetro. R4 CPU: benchmark y exactitud, nunca eliminar kernel/QBM. R5 GitHub cuotas/cron: monitor health, manual dispatch, presupuestos cero, no prometer SLA. R6 fuga/publicación de terceros: revisión permisos, redactar si necesario y documentar excepción, no publicar C/D/secretos. R7 drift: reportar, no reentrenar automáticamente. R8 credenciales de proveedor: rotación y scopes mínimos. R9 pérdida de auditoría: append-only, hashes, backup local opcional, verificación externa. R10 falsa interpretación: etiquetas claras y disclaimer.
Runbook: si stale >12h, mostrar última emisión con fecha, revisar Actions/logs y fuente, manual dispatch solo ciclo admisible; si labels faltan, mantener pending; si hash falla, detener; si costo potencial >0, detener; si cambio de modelo/fuente no equivalente, versionar y nueva cohorte, no sobrescribir. Para cierre entregar README ES/EN, ADR, source qualification, schemas, pruebas, manifest release, URL, commits y runs, reporte GO firmado, manual de mantenimiento, registro de confirmación separado. La decisión de usar Pages/GitHub Actions es de diseño; confirmar condiciones antes de habilitar y no utilizar créditos UNIR.

## 13. Referencias técnicas verificadas en preparación
- Cierre académico/técnico y scripts originales del proyecto (documentos V8.8, ZIP técnico y adquisición); constituyen autoridad de modelos y fórmulas.
- GitHub Actions billing: https://docs.github.com/en/actions/concepts/billing-and-usage
- Límites Actions: https://docs.github.com/en/actions/reference/limits
- Pages: https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits
- Open-Meteo Single Runs: https://open-meteo.com/en/docs/single-runs-api ; https://open-meteo.com/en/pricing
- GEFS: https://dynamical.org/catalog/noaa-gefs-forecast-35-day/ ; https://dynamical.org/api/
- ERA5-Land: https://cds.climate.copernicus.eu/ ; IMERG: https://gpm.nasa.gov/data/imerg
La documentación pública confirma opciones, no prueba que los adaptadores actuales satisfagan el contrato en vivo. Esa evidencia es G2.
