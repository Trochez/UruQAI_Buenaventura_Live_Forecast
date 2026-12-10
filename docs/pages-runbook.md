# GitHub Pages operations / Operación GitHub Pages

[English full guide](../README.md#deploy-and-operate-your-own-copy) · [Guía completa en español](../README.es.md#desplegar-y-operar-una-copia-propia)

Original Pages site is deployed, with actual captures and append-only data-triggered publication. Settings → Pages → GitHub Actions; deploy builds verified latest data snapshot, publishes only frontend/dist. Manual rollback accepts an ancestor data commit. Daily scheduled deployment UTC 04:15 and code/data triggers. Separate writer permissions and Pages permissions. Independent forks require identity/base-path/provenance adaptations, not just turning Pages on. No paid infrastructure configured; monitor quotas. Read-only check: `python -m backend.public_smoke` from root with CI dependencies.

El sitio Pages original está desplegado, con capturas reales y publicación por nuevos datos inmutables. Settings → Pages → GitHub Actions; deploy genera snapshot verificado y publica solo frontend/dist. Rollback manual acepta commit de datos ancestro. Despliegue diario UTC 04:15 y disparadores de código/datos. Permisos escritores y Pages separados. Fork independiente requiere adaptar identidad/ruta/procedencia, no solo activar Pages. Sin infraestructura paga configurada; vigilar cuotas. Verificación lectura: `python -m backend.public_smoke` desde raíz con dependencias CI.
