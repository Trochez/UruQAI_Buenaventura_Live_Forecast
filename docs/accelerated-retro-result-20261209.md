# Accelerated retrospective experiment — observed result 2026-12-09

[Immutable CI evidence](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48380609584), original execution code 0d6c299bd390a72d6a674e1eafbcaad53a409ebb. Full report in accelerated-retro-result-20261209.json. Five acquisition jobs and original training completed. 610/612 issues complete (99.67%), 1,830 ERA5-Land proxy outcome labels, 395 new training + 1,399 original A, 184 held-out validation, 31 complete issues excluded by embargo. Train ends 2026-10-08 00Z; validation begins 2026-10-16 00Z. Validation has only 8/7/8 positive issues and 3/1/1 episodes. No prospective certification, no C/D opened, no promotion. Historical independence beyond A not established.

## Validation metrics: frozen → refit

| Model | h | Precision | Issue recall | Episode recall | AP | Brier | TP | FP | Score |
|---|---:|---|---|---|---|---|---|---|---|
| lightgbm | 24 | 0.1786 → 0.0612 | 0.6250 → 0.7500 | 1 → 1 | 0.1117 → 0.1214 | 0.0410 → 0.0618 | 5 → 6 | 23 → 92 | 0.5526 → 0.4928 |
| hybrid | 24 | 0 → 0 | 0 → 0 | 0 → 0 | 0.1487 → 0.1333 | 0.0405 → 0.0548 | 0 → 0 | 1 → 1 | 0.2719 → 0.2674 |
| lightgbm | 48 | 0.1515 → 0.0493 | 0.7143 → 1 | 1 → 1 | 0.2177 → 0.2086 | 0.0368 → 0.0956 | 5 → 7 | 28 → 135 | 0.5697 → 0.5187 |
| hybrid | 48 | N/D → N/D | 0 → 0 | 0 → 0 | 0.1967 → 0.1158 | 0.0350 → 0.0737 | 0 → 0 | 0 → 0 | N/D → N/D |
| lightgbm | 72 | 0.1538 → 0.0678 | 0.7500 → 1 | 1 → 1 | 0.1985 → 0.3017 | 0.0443 → 0.0726 | 6 → 8 | 33 → 110 | 0.5617 → 0.5569 |
| hybrid | 72 | 0.1045 → 0.1013 | 0.8750 → 1 | 1 → 1 | 0.1975 → 0.2069 | 0.0465 → 0.0528 | 7 → 8 | 60 → 71 | 0.5544 → 0.5678 |

**RETROSPECTIVE_GATE_NOT_MET.** All six pairs failed acceptance. LightGBM recall improved at cost of excessive false alarms and degraded score. ATQCE 72h score improved but precision/Brier/FP degraded; 48h precision and score undefined because no alerts. Preserve frozen champion. No candidate weights published or applied. Training execution is validated with new real archived inputs and retrospective proxy labels; operational live adaptation and future generalization remain unverified. The observed tiny negative ERA5 values were all inside the predetermined -0.001 mm tolerance; no negative rejected in recovered blocks. Retain raw SHA references; CI artifacts expire, report retained here.

## Next action
Do not tune hyperparameters on this holdout or loosen acceptance. Any retention-aware refit (e.g. replay weighting or constrained probability update) must use development-only chronological folds and be assessed on a new untouched block whose overlap with past experiments/reserves is audited, or on future prospective records. Keep live label acquisition and scheduled refit active. A job PASS is not a model acceptance PASS.
