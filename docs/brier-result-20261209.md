# Brier-constrained development result
[Actual job](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48437920006) completed successfully. No selected candidate in either fold; no held-out validation was performed. All six pairs in both folds improved Brier on A and training at the smallest strength; four of six passed the complete training-only constraints. All original A true alerts were preserved at smallest strength. The following failure causes are calculated from actual report metrics, not rounded scores.

| Fold start | Train | Development validation available | Training gate | Failed restrictions |
|---|---:|---:|---:|---|
| 2026-08-01 | 92 | 124 | 4/6 | lightgbm 48h: AP, score; lightgbm 72h: AP, score |
| 2026-09-01 | 216 | 119 | 4/6 | lightgbm 48h: AP, score; lightgbm 72h: AP, score |

All three tested strengths remained within the probability-change bound. This is exploratory development evidence only, no candidate deployed. Foundation runs 48437947882 and 48437919877 failed at test collection because NumPy was imported in the lightweight environment. Move imports inside model-only functions and use scalar finite-difference tests and a real empty-data guard test. No change to the numerical algorithm, acceptance or holdout. No new independent data available yet. Keep the original champion.
