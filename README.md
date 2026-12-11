# UruQAI — Buenaventura Live Forecast

**English** | [Español](README.es.md)

[Open the live research dashboard](https://trochez.github.io/UruQAI_Buenaventura_Live_Forecast/) · [GitHub Actions](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions) · [Technical acceptance evidence](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/pull/23#issuecomment-7571289491)

An experimental research observatory for extreme precipitation at the port of Buenaventura, Colombia (3.9015815° N, 77.03824° W). Developed in the UNIR/UruQAI research context. It compares an original classical LightGBM model with the **Adaptive Temporal Quantum-Classical Ensemble (ATQCE)** at 24, 48 and 72 hours. Quantum components are simulated on CPU: no quantum hardware or quantum advantage is claimed.

> Research use only. Not an official warning service, flood forecast, or operational safety certification. A probability is not a predicted rainfall amount. The dashboard is public and operational as an experimental system; scientific status remains **NO_GO / NOT_REGISTERED**.

## Contents

- [Current status and evidence](#current-status-and-evidence)
- [How to use the online platform](#how-to-use-the-online-platform)
- [Data, models and architecture](#data-models-and-architecture)
- [Automation and model evolution](#automation-and-model-evolution)
- [Metrics and interpretation](#metrics-and-interpretation)
- [Reproduce on another computer](#reproduce-on-another-computer)
- [Run and verify the dashboard locally](#run-and-verify-the-dashboard-locally)
- [Deploy and operate your own copy](#deploy-and-operate-your-own-copy)
- [Repository map, troubleshooting and research evidence](#repository-map-troubleshooting-and-research-evidence)

## Current status and evidence

Verified baseline: 9 December 2026 (Colombia), PR #23 merged at `4425a290d9cd40ebb887f88e3c59475d2074817c`. This is a dated acceptance result, not a live status counter. See Actions and the dashboard for newer runs.

| Functional requirement | Technical result | Evidence / limit |
|---|---|---|
| Automatic new weather data | PASS | Real rolling acquisition, immutable records, public snapshot readback. |
| Both models evolve safely | PASS (mechanism) | Actual weight updates in all horizons; unsafe candidate rejected. No demonstrated improved candidate yet. |
| Cumulative performance | PASS (archive test) | 610 real archived issues, 1,830 verified ERA5-Land proxy labels, 3,660 paired primary predictions; batches 305 then 610, metrics independently cross-checked. First live labels still pending at acceptance. |
| Metric definitions and names | PASS | Browser tests covering bilingual tables, glossary and history. |

**Technical 4/4; strict live acceptance 2/4 at the dated audit.** The accelerated test used already-exposed archived weather strictly in isolation; no archive row was inserted as a live prediction, no timestamp was fabricated, and no candidate was promoted. The original V8.8-F models remain active. The broader plan's GO_PUBLIC_RESEARCH_PLATFORM and scientific registration/admission gates are not declared complete merely by technical 4/4.

Evidence: [functional run 48443732300](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48443732300), [live audit 48445381136](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48445381136), [post-merge CI 48445381134](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48445381134), [browser tests 48445381189](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48445381189), [deployment 48445381135](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48445381135). The functional artifact 16353562329 is scheduled to expire on 2027-01-09 UTC; retain an authorized local copy if necessary. The permanent PR comment records the summary.

## How to use the online platform

Open the [dashboard](https://trochez.github.io/UruQAI_Buenaventura_Live_Forecast/). No login, local server or API credential is needed. The EN/ES button switches the interface language.

| Tab | What to read |
|---|---|
| Forecast | Latest actual recorded future nominal issue, 24/48/72 h event probabilities and alert flags of both original model families. Source-model accumulated rainfall (ECMWF, GEFS mean) is shown separately in mm. IMERG context covers the latest available 96 hours, not a training feature. A red alert frame indicates at least one model has fired; it does not imply an official warning. |
| Historical replay | 1,399 real development-A issues, 20,985 predictions across five model families, 4,197 ERA5-Land target labels. In-sample V8.8-F replay, not independent evidence. Select an issue to inspect its forecasts and outcomes. |
| Performance | Historical V8.3/V8.5 comparison (distinct from V8.8-F), rolling paired metrics, pooled descriptive A + closed live ERA5 outcomes, and metrics by model version. Read sample counts, warm-up and coverage before comparisons. |
| History | Recorded attempts, canonical first issue, model version, times, outcome and provenance links. Choose ERA5-Land or IMERG Early. Missing labels remain N/D, not zero. |
| Health | Snapshot and source/qualification status; use rolling latest issue and Actions to assess freshness. Qualified-cohort health is distinct from experimental rolling capture. |
| Methodology | Thresholds, sources, licenses, scientific limitations, full model/metric terminology. |

Forecast issue time is the beginning of the future prediction window; recorded_at is when the prediction was persisted. Valid end is issue time + horizon. Every published rolling issue is stored before its own window starts. Historical input context recovered later is not evidence of contemporaneous availability at those old nominal dates. Four nominal issues per UTC day do not imply four GEFS provider initializations.

## Data, models and architecture

| Horizon | Event definition (strict exceedance) |
|---|---|
| 24 h | Observed accumulated precipitation > 80 mm |
| 48 h | > 120 mm |
| 72 h | > 160 mm |

ECMWF IFS single runs through [Open-Meteo](https://open-meteo.com/en/docs/single-runs-api) supply deterministic weather features. [NOAA GEFS via dynamical.org](https://dynamical.org/catalog/noaa-gefs-forecast-35-day/) supplies 31 ensemble members, nominal daily 00 UTC run selected by the archived input contract. The models use the original verified feature transformations, including lagged/context features. Recent missing input slots can be filled from available source archives; accumulated previous input receipts are reused. IMERG Early's 96-hour observation panel is contextual only. It is not injected as an extra model feature.

Primary target: ERA5-Land hourly deaccumulated precipitation at 3.9, -77.0 (m converted to mm). Secondary proxy: IMERG Early half-hourly precipitation at approximately 3.95, -77.05 (rate integrated over each half hour, quality index required). Neither is a rain gauge. Small negative ERA5 roundoff down to -0.001 mm is clamped with audit; larger negative or incomplete windows are missing, never zero-filled. Publication timestamps are not always provided by sources: actual retrieval times and hashes do not establish exact provider publication times.

LightGBM is the selected V8.3 classical architecture refitted in V8.8-F; ATQCE combines original LightGBM, quantum Boltzmann / quantum episode neural branches and QSVC confirmation where the horizon policy requires them. It is not a quantum computer service. Three internal controls (classical, LightGBM PCA, ablation) accompany the two primary families, yielding 15 rows per issue. Original archive, input schema, policies, transformations and warm-up are hash-verified. 112 prior input issues are required for the full rank-based warm-up; warm-up is retained and identified.

```mermaid
flowchart LR
  A[ECMWF / GEFS] --> B[Acquire and verify receipts]
  B --> C[Original features and V8.8-F inference]
  C --> D[Immutable data branch]
  E[ERA5-Land / IMERG] --> F[Closed outcome writer]
  F --> D
  D --> G[Paired evaluation and accumulated metrics]
  D --> H[Guarded Brier refit and shadow lifecycle]
  H --> C
  G --> I[Checksum-verified static snapshot]
  C --> I
  I --> J[GitHub Pages dashboard]
```

`main` holds code, documentation and original research files. `data` holds append-only rolling records, raw input bytes, qualification receipts, label revisions, evaluation summaries and (when accepted) versioned model artifacts/decisions. A shared writer concurrency group serializes mutations; dashboards are built from a verified data commit and published as static React/TypeScript/Vite/ECharts assets. The site has no paid application server or database. The public snapshot has a 50 MB size guard; data branch content has a 500 MB guard. Monitor GitHub and provider limits; free-tier availability and zero future charges are not guaranteed.

## Automation and model evolution

All schedules below are UTC; Colombia is UTC−5. GitHub cron is best effort and can run late or omit a cycle. No PC must stay on for the original hosted workflows.

| Workflow | UTC schedule | Colombia time / behavior |
|---|---|---|
| Updated accumulated-context forecast | Every hour at :12 | Each hour at :12, checks the next future six-hour issue and skips if already recorded. Normal issue slots UTC 00/06/12/18; nominal first checks 01:12, 07:12, 13:12, 19:12 local for the next slot. At most one new automatic capture per slot; older historical retries remain. |
| Daily descriptive evaluation | 04:05, 10:05, 16:05, 22:05 | 23:05 (previous local day), 05:05, 11:05, 17:05; fetch closed labels and update metrics/lifecycle. |
| Same-model weight refit | 03:10 daily | 22:10 previous local day; skip expensive fit if not enough data. |
| Real source qualification | :37 at UTC 00/01/02, 06/07/08, 12/13/14, 18/19/20 | Qualification stream, not additional rolling forecasts. |
| Deploy validated public dashboard | 04:15 daily, code/data triggers or dispatch | 23:15 previous local day; publish latest validated snapshot. |
| Real 4-of-4 acceptance audit | 05:25 daily | 00:25; read-only audit and report artifact. |
| Independent recovery | External hourly supervision, only when needed | Separate heartbeat branch triggers a trusted main workflow; see [recovery runbook](docs/independent-recovery.md). Independent of GitHub cron, not a guarantee of runner availability. |

A label is eligible only after the full horizon closes plus provider delay (ERA5-Land 5 days; IMERG Early 5 hours, actual availability may be later). ERA5 may be revised after 90 days; preserve revisions and use the applicable as-of version. The earliest recorded forecast per nominal issue is canonical for evaluation; retries remain visible but do not overweight an event. Historical replay plus live outcomes is **descriptive**, not an independent test.

Automatic adaptation (BRIER_CONSTRAINED_V1): retain 80% replay/20% new total training weight; damped calibrated Brier gradients update existing LightGBM leaves; anchored Brier loss updates original QBM/neural weights; QSVC, calibration, preprocessing and alert rules stay fixed. Three fixed strengths are selected only on training, retaining A true alerts, all A metrics, and training Brier/TP/FP safeguards. Branch probability changes are bounded on the evaluated training inputs. Require at least 240 closed training issues, 120 fresh validation issues, 10 validation episodes per horizon, positive/negative sample minima, 72-hour embargo and actual label availability at the boundary. Previously attempted validation intervals are not reused as held-out evidence. Validate exact per-record feature prefixes, all six model/horizon pairs, strict non-degradation and improvement. An accepted candidate must then obtain at least 120 non-warm-up actual paired shadow forecasts per horizon, 10 episodes and class minima, pass the prospective quality gates, and be promoted before it is published. Rollback to frozen is automatic if later paired evidence shows degradation. No accepted candidate means retain the existing champion; a successful rejection is a safety mechanism, not an improvement.

## Metrics and interpretation

AP = Average Precision (area under the stepwise precision-recall curve; higher better); ROC AUC, if reported in original research, is ranking discrimination (not the same as AP). Brier = mean squared probability error, lower better. Precision = TP/(TP+FP); issue recall = TP/(TP+FN); episode recall = proportion of distinct contiguous six-hour positive episodes detected at least once. TP = correct alerts, FP = false alerts, TN = correct non-alerts, FN = missed alerts. False duration = FP/N; false groups per 30 days = contiguous false-alert groups × 120/N. Global score = 0.20 AP + 0.20 precision + 0.15 issue recall + 0.20 episode recall + 0.10(1−Brier) + 0.10(1−false duration) + 0.05 max(0,1−false groups/30d ÷ 10). Higher is better; undefined denominator or component yields N/D. Samples and coverage are essential. Do not compare across different source, version, time window or warm-up inclusion without qualification.

## Reproduce on another computer

### 1. Prerequisites

Recommended verified environment: **Ubuntu 24.04 x86-64**, Python **3.13.5**, Node.js **22.21.1**, Git, npm, CPU-only PyTorch. Intel and AMD Linux runners were qualified. Windows: use WSL2 Ubuntu 24.04 (run the commands below inside its Linux shell; store checkout under the Linux home directory). macOS: use a Linux x86-64 VM for exact reproduction; native Apple Silicon/macOS/Windows wheel compatibility and numerical parity are not certified. Do not silently substitute package versions or a GPU build. Use a Python version manager (e.g. pyenv) or install Python 3.13.5 and Node 22.21.1 by their official distributions. Several GB of disk are advisable for Git originals, Python wheels, data and browser binaries; actual needs grow with history. Internet is needed for initial dependency installation and data retrieval. Read-only replay/local dashboard requires no CDS key.

Verify `python --version` and `node --version` before proceeding. All following shell commands are Bash in Linux/WSL. Run from the stated directory. Do not run the original archive's `build.py` against the frozen release.

### 2. Clone code and actual data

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

The detached data worktree is read-only by convention; do not push changes to it. For later updates, with a clean working tree: `git pull --ff-only` on main, then `git fetch origin refs/heads/data:refs/remotes/origin/data` and `git -C .runtime/data checkout --detach origin/data`. Keep the two SHAs to reproduce a specific state. For the dated acceptance, checkout the verified code SHA above and data commit `bfcd3749626503a8708b151b778ee4d3571fe52a` if reproducing that exact snapshot's inputs. Snapshot timestamps can differ; use `--as-of` for a fixed historical cutoff.

### 3. Foundation checks and archive integrity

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

Archive audit checks 12 original files, CRC, 255 technical archive entries and 254 internal SHA-256 values before loading any model. Do not deserialize untrusted pickle/joblib files. Stop if hashes or schemas fail; never regenerate the originals to make checks pass.

### 4. Reproduce original model predictions and parity

```bash
python -m pip install -c requirements-model-constraints.txt -r requirements-model.txt
python -m pip install -c requirements-model-constraints.txt torch==2.10.0+cpu --index-url https://download.pytorch.org/whl/cpu
python -m pip check
python -m backend.archive --extract .runtime/v88
python -c 'import os,subprocess,sys; from backend.runtime_profile import PORTABLE_ENV; subprocess.run([sys.executable,"-m","backend.parity_checks"],env={**os.environ,**PORTABLE_ENV},check=True)'
python -c 'import os,subprocess,sys; from backend.runtime_profile import PORTABLE_ENV; subprocess.run([sys.executable,"-m","backend.causality_checks"],env={**os.environ,**PORTABLE_ENV},check=True)'
```

Extraction must target a new directory; choose another path if `.runtime/v88` exists. The Linux parity job verifies 112/712/1399 issue prefixes, 20,985 rows for full A and zero alert/warm-up mismatches; numerical tolerance is 1e-7 (observed max 2.22e-16 in accepted CI). To produce a local CSV using the verified release, run the following from repository root:

```bash
python -c 'import os,subprocess,sys; from backend.runtime_profile import PORTABLE_ENV; subprocess.run([sys.executable,"inference.py","--base","development_A.csv","--ecmwf","features_verified.csv","--gefs","gefs_verified.csv","--out","local_demo.csv"],cwd=".runtime/v88/release",env={**os.environ,**PORTABLE_ENV},check=True)'
```

Output: `.runtime/v88/release/local_demo.csv`, historical A only. To reconstruct recorded rolling inputs and compare their original predictions without writing the ledger, use `python -m backend.refit_smoke --data-dir .runtime/data` (also exercises training on A, may take longer). For the accelerated functional test see below. The exact runtime pins are in requirements files and the [CI workflow](.github/workflows/ci.yml).

## Run and verify the dashboard locally

From the repository root (active Python environment), generate the snapshot in an empty directory. Do not overwrite research originals; the following removal is limited to generated, disposable frontend snapshot files:

```bash
rm -rf frontend/public/data
python -m backend.publish --data-dir .runtime/data --data-commit "$(git -C .runtime/data rev-parse HEAD)" --out frontend/public/data
cd frontend
npm ci
npm run build
npm run preview -- --host 127.0.0.1
```

Open **http://127.0.0.1:4173/UruQAI_Buenaventura_Live_Forecast/**. Stop preview with Ctrl+C before browser tests (Playwright starts its own server). In the frontend directory:

```bash
npx playwright install --with-deps chromium
npm test
```

For an editable development server, use `npm run dev -- --host 127.0.0.1` and the same base path on port 5173. Rebuild the generated snapshot after pulling data. From repository root, `python -m backend.public_smoke` checks the original hosted site and all manifest checksums. `python -m backend.acceptance_audit --data-dir .runtime/data --out .runtime/acceptance.json` checks local ledger vs the original public site; without the browser flag the glossary gate is not marked verified. Only add `--glossary-verified` after running and passing the corresponding browser tests. A successful audit process can legitimately report PENDING.

### Accelerated archive acceptance

The verified 9-Dec-2026 run used five real monthly archive artifacts from [run 48380609584](https://github.com/Trochez/UruQAI_Buenaventura_Live_Forecast/actions/runs/48380609584), not the live ledger. They are time-limited; reproducing this exact experiment requires saved copies of all five ZIPs. If available, extract each named artifact into `.runtime/retro-input/retro-2026-07` ... `retro-2026-11` (each contains shard.json and raw/). With the full model environment and extracted release:

```bash
python -c 'import os,subprocess,sys; from backend.runtime_profile import PORTABLE_ENV; subprocess.run([sys.executable,"backend/functional_acceptance.py",".runtime/v88/release",".runtime/retro-input",".runtime/functional-result"],env={**os.environ,**PORTABLE_ENV},check=True)'
```

Output `.runtime/functional-result/functional-report.json`; expected original run: 610 complete issues, 1830 verified labels, 3660 paired predictions, worker REJECTED, no live writes. If original artifacts have expired, exact reproduction of this archive test is unavailable without a retained copy; the built-in A replay and normal local tests remain self-contained. Never replace archived data with synthetic samples or publish the test artifact as a live model.

## Deploy and operate your own copy

**Local replication works from the clone. An independent hosted fork is not a one-click deployment with the current code.** The production workflow guards, provenance URLs, publication base path, source receipt validation, release paths and public smoke/audit URLs deliberately identify the original Trochez repository. Do not spoof GITHUB_* variables to bypass admission. An authorized maintainer operating the original repository needs no extra customization; another owner must adapt the identity/URL allowlists coherently and validate on separate data, before enabling writers.

1. Use a repository you control (fork or copy only after checking research/data redistribution rights). Preserve immutable original archive and read-only history. For an independent deployment, create its own `data` branch from an empty Git tree or use an explicitly authorized verified history copy; do not push to the upstream ledger. Ensure Actions and Pages are enabled, Pages source is **GitHub Actions**.
2. In the independent copy, review every occurrence of the upstream identity with `git grep -n -e 'Trochez/UruQAI_Buenaventura_Live_Forecast' -e 'trochez.github.io' -e 'UruQAI_Buenaventura_Live_Forecast' -- backend frontend .github config`. Adapt workflow repository guards, backend writer/provenance checks, public audit/smoke site URLs, frontend safe link allowlist and Vite/Playwright base path together. Preserve archived provenance as historical upstream provenance; do not rewrite its timestamps or hashes. Re-run all tests and qualification on the new identity. These adaptations are not implemented by the documentation and a separate fork has not been end-to-end qualified.
3. For ERA5 labels, create a free Copernicus Climate Data Store account, accept applicable dataset terms, obtain its API token and configure **Settings → Secrets and variables → Actions → New repository secret → CDS_API_KEY**. Never paste the token into code, logs, README or frontend. No token needed for the dashboard, historical A replay or forecast-source requests. The observation workflow uses a separate Python dependency environment (`requirements-observations.txt`); do not mix its fsspec pin with the model constraints in a single venv. Check free access and limits before activation.
4. Review `config/cohort.json`. Keep `capture_enabled: false` until all independent source/rights/temporal qualification requirements are met; this disables the separate certified cohort, not the experimental rolling workflow. No need to enable certified capture to reproduce the rolling dashboard. Do not alter event thresholds or scientific gates to make a test pass.
5. Use Actions: run **Updated accumulated-context forecast** on main, check capture/append success; **Daily descriptive evaluation** on main, check eligible labels; **Same-model weight refit** checks readiness and safely skips insufficient data; **Deploy validated public dashboard** publishes the latest data commit; **Real 4-of-4 acceptance audit** reports evidence. Workflow dispatch is available for these; avoid duplicates while another writer is running. Verify anonymous HTTPS and snapshot hashes. For a fork, these workflows require the identity adaptations and testing above.
6. Maintain least privileges: contents write only in data writer jobs; pages write/id-token write only for deploy. Use shared writer lock, immutable commits, no force push, no deletion of evidence. For authorized rollback, the deploy workflow accepts a previous data commit only if it is an ancestor of current data; model rollback is a separate guarded lifecycle event. Re-deploy latest after investigating. Monitor schedule delay, quotas, data size, provider errors and label eligibility. Free hosted Actions/Pages and noncommercial sources are the intended infrastructure; no paid resources are configured by these steps. Account/provider quotas and terms can change.

## Repository map, troubleshooting and research evidence

| Path | Purpose |
|---|---|
| `backend/` | Contracts, ingest, inference, evaluation, refit, model lifecycle, publication, acceptance audit |
| `frontend/` | React/Vite/TypeScript dashboard, bilingual UI and tests |
| `config/`, `schemas/` | Port, thresholds, frozen manifest, cohort, schema contracts |
| `.github/workflows/` | Pinned CI, rolling capture, label evaluation, refit, Pages, qualification, audits |
| `tests/` | Unit, integrity, schema, lifecycle, evaluation, causality and admission tests |
| `docs/research/v8.8/` | Immutable original project, technical/academic reports, source archives and manifest |
| `docs/`, `evidence/gates/` | Engineering decisions, protocols and historical evidence |
| `data` branch | Actual immutable source bytes, rolling predictions, receipts, labels and model decisions |

Troubleshooting: if snapshot output is nonempty, remove only the generated local snapshot and rebuild; if preview times out, build before Playwright and stop other preview servers. If NumPy is missing in the lightweight environment, only install model dependencies for model work; empty-data refit does not require NumPy. If a source returns 401/403, verify access/terms; 402/429/503 require stopping or respecting provider retry policy, not paid fallback. If labels remain N/D, check full horizon + provider latency and the actual evaluation log. If the site is stale, check the hourly capture readiness, shared writer and Pages deployment, never backdate a missed issue. If a candidate is rejected, the champion is retained; do not weaken gates or repeatedly tune a used validation block. If package versions cannot install, use the verified Linux runtime rather than changing the frozen model environment.

Research and operational references: [original plan](PLAN_URUQAI_LIVE_FORECAST_V1.md), [current handoff](HANDOFF.md), [technical closeout](docs/research/v8.8/TECHNICAL_CLOSEOUT_EN.md), [academic closeout](docs/research/v8.8/ACADEMIC_CLOSEOUT_EN.md), [original manifest](docs/research/v8.8/manifest.sha256), [scientific protocol](docs/scientific-protocol.md), [source rights](docs/source-rights.md), [model lifecycle](docs/model-lifecycle.md), [Brier adaptation](docs/brier-constrained-refit.md), [fresh validation](docs/refit-fresh-validation.md), [functional acceptance](docs/accelerated-functional-acceptance.md), [live audit](docs/real-acceptance-audit.md). The dated plan/gate evidence and original research documents are historical records, not the current operating manual. They remain preserved in their source language; this bilingual README supersedes outdated operational descriptions.

Software license: [MIT](LICENSE). Third-party data and academic material retain their own terms. Attribute ECMWF/Open-Meteo, NOAA/GEFS/dynamical.org, Copernicus ERA5-Land and NASA GPM IMERG; review redistribution rights before copying research or provider payloads. No scientific or operational risk-reduction claim is established by this software alone.
