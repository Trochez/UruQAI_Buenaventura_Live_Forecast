# Academic research closeout
## Extreme precipitation forecasting at the Port of Buenaventura
**Master's Thesis — UNIR | Summary of V8.5–V8.8 results**

### 1. Objective and scope
The study investigated the feasibility of incorporating quantum machine learning components into an extreme precipitation forecasting system for 24-, 48- and 72-hour horizons. QBM, QCNN, QSVC, QBoost and several quantum–classical ensembles were evaluated against LightGBM and classical controls. The final selection reflects a balance between probabilistic discrimination, precision and alert frequency, rather than maximizing the historical score alone.

Dataset A contains 1,399 forecast issues between June 2024 and June 2025. The final historical comparison uses 700 common issues per horizon (2,100 issue–horizon combinations), with ECMWF and GEFS forecasts, calendar variables, forecast memory and labels derived from ERA5-Land. Events are defined by accumulations strictly greater than 80, 120 and 160 mm, respectively. Evaluation uses temporal partitions with horizon-specific purging, and internal calibration and selection; the multiple research rounds mean that A remains exploratory. C/D were not used for optimization during the closeout stages.

### 2. Selected candidate
Adaptive Temporal Quantum-Classical Ensemble (ATQCE). V8.5 is the historical configuration evaluated; V8.8-F is its retrained and locally frozen reconstruction, with 17 calibrated objects. The last-fold policy fixed for inference combines QBM and LightGBM (50/50 at 24 h, 75/25 at 48 h), with QSVC confirmation; at 72 h it uses temporal QBM with an absolute threshold. Simulation is performed on a CPU using two-qubit Gibbs systems and a seven-qubit quantum kernel. No actual quantum hardware was used.

### 3. Historical comparative results (A, ERA5-Land)
| Metric | Selected LightGBM V8.3 | Classical control V8.5 | ATQCE V8.5 |
|---|---:|---:|---:|
| Macro precision | 36.11% | 38.57% | 54.69% |
| Micro precision | 50.00% | 41.38% | 55.56% |
| Macro recall | 6.83% | 5.34% | 12.22% |
| Macro episode recall | 17.22% | 23.89% | 36.43% |
| Macro AP | 0.1679 | 0.2132 | 0.2639 |
| Macro Brier | 0.0817 | 0.0804 | 0.0770 |
| False positives (FP) | 15 | 17 | 20 |
| True positives (TP) | 15 | 12 | 25 |
| Historical score / 100 | 38.87 | 41.41 | 49.10 |

Source: new audit of predictions archived in V8.8; 6,300 rows, nine model–horizon groups, agreement of metrics within numerical tolerance. Macro = unweighted mean across horizons; micro = pooled TP/(TP+FP). Counts refer to issue–horizon combinations, not independent physical incidents. The score is the study's historical composite, not a universal performance metric.

| ATQCE V8.5 by horizon | 24 h | 48 h | 72 h |
|---|---:|---:|---:|
| Precision | 44.44% | 63.64% | 56.00% |
| Recall | 8.89% | 9.59% | 18.18% |
| Episode recall | 14.29% | 25.00% | 70.00% |
| TP / FP | 4 / 5 | 7 / 4 | 14 / 11 |
| Detected / total episodes | 2 / 14 | 3 / 12 | 7 / 10 |
| AP | 0.1184 | 0.4061 | 0.2672 |
| Brier | 0.0594 | 0.0803 | 0.0914 |

The candidate meets the historical limits for precision, episode recall and false-alert burden at 72 h in A, but not at 24 or 48 h. Compared with selected LightGBM V8.3, it achieves AP +57.2%, Brier −5.75%, TP +66.67% and five additional FP. There is no strict dominance across the seven metrics or superiority over all LightGBM references. Macro improvement does not imply improvement at every horizon.

### 4. Statistical evidence and quantum contribution
The V8.7 exploratory analysis used paired temporal bootstrap with 1,000 replicates and seven- and fourteen-day blocks. For the Brier reduction relative to the direct classical ensemble, the adjusted 95% CIs were [0.00025; 0.00694] and [0.00026; 0.00671], respectively. For AP improvement relative to selected LightGBM, the adjusted CI with seven-day blocks was [−0.05337; 0.21708]; it includes zero. These intervals, conditional on A, do not constitute independent confirmation or demonstrate generalizable quantum advantage.

In V8.8-F, ablation that removes QBM transverse terms and replaces the QSVC quantum kernel changed 42 decisions (13, 2 and 27 by horizon). This demonstrates sensitivity to intervention in the quantum components, not an isolated advantage. The retrained classical control and ablation tests serve different purposes. Reconstruction of the final QBM fold shows a maximum probability difference of 0.00464 relative to the historical archive; therefore, V8.8-F is identified as a new version. Reloading its binaries reproduces exactly 20,985 test predictions on A; these are not an out-of-sample benchmark.

### 5. Limitations and external validity
IMERG Early was included as an antecedent predictor in V8.7 with six- and twelve-hour delays; the improvement was not consistent relative to the classical control, and IMERG was excluded from the final candidate. In a label-sensitivity analysis, ERA5-Land identified 45/73/77 extreme issues at 24/48/72 h; IMERG identified 3/9/9, with 0/3/2 overlaps. None of the 45 V8.5 alerts matched the 21 IMERG extreme labels. These sources are meteorological estimates with different spatial representativeness; neither replaces a certified ground observation.

Retrospective model selection, the small number of episodes, insufficient ground observations and the lack of certification of contemporaneous forecast publication limit extrapolation. The composite score can favor policies with too many alerts. Probabilistic, operational and uncertainty metrics should therefore be presented separately. Neither quantum computational advantage nor suitability for unsupervised operation was demonstrated.

### 6. Academic conclusion
The study demonstrates the technical feasibility of integrating simulated quantum components into extreme precipitation forecasting systems. Among the configurations evaluated, ATQCE V8.5 was selected as the main candidate for its balance between discrimination, precision and alert burden. It outperformed selected LightGBM on six of seven aggregate metrics in the development set with ERA5-Land labels and showed favorable exploratory Brier Score evidence against an equivalent classical control. However, joint dominance and generalizable statistical superiority were not demonstrated. The discrepancy between meteorological references prevents extrapolating the results to observed precipitation at the port. The retrained V8.8-F pipeline is a reproducible engineering result whose independent predictive performance remains unverified.

The recommendation is to conclude the exploratory phase and present the hypothesis of quantum–classical improvement as partially supported, not universally confirmed. The scientific contribution includes favorable results as well as limitations and negative results. Academic closeout is not equivalent to an operational GO.

### 7. Future confirmatory work
Keep release V8.8-F unchanged. Before evaluating, certify ECMWF/GEFS forecast capture and provenance, define the spatial contract, secure quality ground observations and externally register the version, period and predictions with actual timestamps and hashes. The protocol provides for 112 warm-up issues (28 days), 600 evaluation issues (150 days) and a 72 h tail. The period has not been registered or started. Do not reopen C/D or adjust weights or policies during the test. Evaluate against strong LightGBM, a second PCA LightGBM and the direct classical control; apply paired comparison and multiplicity correction. Criteria: common coverage ≥95%, ≥10 episodes per horizon, precision ≥50%, episode recall ≥65%, ≤10 false groups per 30 days, false duration <25%, and joint statistical dominance across the seven metrics. If data are insufficient or the gates are not met, retain the NO-GO outcome; do not modify the protocol retrospectively.

### 8. Deliverable traceability
Primary source: `Buenaventura_V88_Cierre_Tecnico_NO_GO.zip`, SHA-256 `fb07e99826d66830d28be12b70910c44329b86426f43bb6fd8722fd09c5a0b91`. New audit: valid CRC, 254 correct internal hashes, 6,300 predictions audited, nine metric groups and matching times and labels between comparators.

Evidence inside the ZIP: `v85/rank_predictions.csv`, `v85/rank_metrics.csv`, `v85/rank_macro.csv`, `v84/archived_{24,48,72}.csv`, `v87/v87_work/paired_intervals.csv`, `v87/v87_work/label_sensitivity.csv`, `v87/v87_work/all_metrics.csv`, `release/CIERRE_TFM.md`, `release/ablation_smoke.csv`, `release/replay_audit.csv`, `release/historical_policy_replay.csv`, `release/verify.log` and `release/registration_TEMPLATE.json`. The additional audit can be reproduced with `python auditar_cierre.py <V8.8 ZIP> <output directory>` in an environment with numpy, pandas and scikit-learn. This text is a proposed section for inclusion in the master's thesis; it does not modify the full manuscript or its bibliographic references.
