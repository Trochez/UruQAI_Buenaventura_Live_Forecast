# UruQAI — Buenaventura Live Forecast

Observatorio experimental de investigación sobre precipitaciones extremas en Buenaventura. Plataforma propuesta: LightGBM seleccionado V8.3 y ATQCE, ambos reajustados y congelados en V8.8-F, con pronósticos prospectivos a 24/48/72 horas. Simulación cuántica en CPU.

**Estado actual: planificación. No se ha desplegado la plataforma. NO-GO científico/operacional V8.8 vigente.**

- [Plan técnico y backlog de implementación](PLAN_URUQAI_LIVE_FORECAST_V1.md).
- [Documentos originales de investigación V8.8](docs/research/v8.8/).
- [Manifiesto SHA-256 de los 12 originales](docs/research/v8.8/manifest.sha256).
- [Cierre técnico](docs/research/v8.8/TECHNICAL_CLOSEOUT_EN.md) y [cierre académico](docs/research/v8.8/ACADEMIC_CLOSEOUT_EN.md).

## Integridad y migración

El manifiesto enumera los 12 archivos esperados de la entrega, no certifica que todos estén presentes. Ejecutar desde docs/research/v8.8: `sha256sum -c manifest.sha256` (Linux). En PowerShell usar Get-FileHash SHA256. G0 solo se cierra con todos los archivos presentes y correctos. Al preparar el plan se verificaron CRC de los tres ZIP, 254 hashes internos del técnico y escaneo heurístico de patrones de credenciales sin coincidencias; ello no reemplaza la revisión de derechos de redistribución.

## Goal / objetivo

GO_PUBLIC_RESEARCH_PLATFORM requires real automated forecasts, persistent timestamped records, paired prospective evaluation and public HTTPS hosting with zero infrastructure charges. This engineering gate does not constitute scientific or operational certification. Historical V8.5 results must not be attributed to the refitted V8.8-F release. Research-only; not an official early warning system.

## Licencias y atribución

La licencia del repositorio no modifica los derechos de documentos académicos, modelos de terceros ni datos de proveedores. Conservar atribuciones y comprobar los términos originales antes de reutilizar o redistribuir cada fuente.
