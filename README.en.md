# UruQAI — Buenaventura Live Forecast

Research-only extreme precipitation observatory. Implementation in progress. No live forecast or public deployment certified. Historical V8.5 results are not performance of frozen V8.8-F. Scientific/operational NO-GO remains in effect.

## Reproduce the foundation
Use standard CPU Python 3.13.5. From repository root:

```sh
python -m pip install -r requirements-ci.txt
python -m backend.archive
python -m pytest -q
```

For frozen parity, follow the pinned CI workflow. Never execute build.py on the frozen release. See the [plan](PLAN_URUQAI_LIVE_FORECAST_V1.md), [handoff](HANDOFF.md) and [gate evidence](evidence/gates/estado.json). Do not use historical A as prospective evidence. No paid infrastructure.
