# LoadLens Pro
**A deeper, two-series applied ML reliability study.**

The original LoadLens v1 compared persistence with a small forecasting model on Belgium appliance readings. Its validation-selected model lost holdout MAE to persistence (189.56 versus 187.65 Wh), even though RMSE improved. This follow-up preserves that adverse result; it changes model loss, folds and experiment scope, adds an independent whole-home dataset, and therefore is **not** a direct re-test of the old score.

![Prequential workflow](docs/workflow.svg)

## Abstract
Energy predictions must survive seasonality, stale models, missing meters and unpredictable peaks. LoadLens Pro independently learns two real UCI time series totaling 2,094,994 source observations, aggregates only valid completed hours and evaluates next-hour forecasts over four contiguous final-period windows. Six baselines compete with validation-selected boosting, weekly trailing refits, online residual correction and a loss-aware router. Fixed and rolling residual/quantile intervals measure reliability, width and conditional coverage; controlled change simulations quantify detection delay and no-added-shift alarm rates. Sensor fault injections preserve original holdout labels. This is a reproducible, historical, AI-assisted applied ML experiment with explicit negative outcomes, not a deployed energy management product.

![Actual benchmark evidence](docs/benchmark.png)

## Getting started
Python 3.11+ (tested Python 3.12 on Linux). No API key or paid service. Bundled attributed hourly derivatives and computed outputs permit offline execution after dependency installation.

**Windows PowerShell**
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m loadlens_pro.serve --port 8789
```

**Linux / macOS**
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m loadlens_pro.serve --port 8789
```

Open **http://127.0.0.1:8789**. Switch datasets, strategies, uncertainty intervals and date windows; hover or use keyboard arrows on the chart to inspect a forecast. All metrics come from actual computed result JSON. The display is a historical replay; selectors recalculate window statistics, not retrain a model.

### Reproduce forecasts, checks, and report
Use your virtual environment Python for:
```bash
python -m loadlens_pro.train
python -m unittest discover -s tests -v
python docs/make_report.py
```
Optional: `node tests/ui_logic.cjs` (Node.js; actual result payload + minimal DOM mock, not a visual browser); `python docs/plot_results.py` (requires matplotlib; static chart). Re-download exact official archives and rebuild reduced hourly files with `python -m loadlens_pro.data` (network required; SHA-pinned). Original compressed archives are not bundled. For tighter CPU use, set OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1, MKL_NUM_THREADS=1 before training; recorded runtime used those settings.

Actual API endpoint and asset serving tested; JS interaction contracts tested with both actual datasets; 40 automated Python tests passed, including an end-to-end future-target perturbation proving same/prior-boundary predictions, bands, router choices, calibration and past refits unaffected. A live cloud browser preview was attempted but its browser network could not reach the isolated loopback server; visual browser/mobile rendering is **not verified** in this cloud environment. Static benchmark figure visually inspected. Optional Playwright script is provided for an actual browser when locally installed.

## Results in brief
| Dataset (test labels) | Persistence MAE Wh | Fixed ML MAE Wh | Weekly ML MAE Wh | Router MAE Wh |
|---|---:|---:|---:|---:|
| Belgium appliance (822) | 198.80 | 164.19 | **155.60** | 157.37 |
| France whole-home (8,337) | 415.30 | **330.44** | 344.44 | 331.11 |

Do **not** compare raw Wh error directly across these differing targets. Both select absolute-error boosting on validation. Weekly updating helped the retrospective Belgium evaluation, but lost to the fixed model on the French series despite 51 refits; the router also narrowly lost to fixed in France. The fixed French MAE is about 20.4% lower than persistence in this one historical test, not an industrial guarantee.

- Rolling quantile intervals achieved 91.00% coverage (mean width 695.95 Wh) for BE and 91.32% (1597.77 Wh wide) for FR; coverage on actual peaks fell to 48.48% and 70.52%.
- Precise point alerts miss many peaks: fixed ML recall only 21.21% BE and 21.44% FR; persistence 43.94% and 41.54%. Upper-interval alert catches 80.30% / 92.13% of peaks, but its precision is only 21.81% / 19.42%; many false positives.
- Drift challenge found injected residual shifts within 168 observations on 33/40 paired trials for both series; bootstrapped no-added-shift alarm rates 4.28 and 0.64 per 1,000 eligible observations. No true field labels.
- Real gaps retained; France 311 missing target hours in test are unscored, not silently imputed. Full forecasts still produced on all 8,648 clock slots. Fixed history fallback 207 slots.
- The original v1 adverse result still applies to its original experiment (different folds, model settings and target sample); Pro figures should not replace it or be conflated.

**Read the complete [results](RESULTS.md), [protocol](PROTOCOL.md), [data card](DATA_CARD.md) and [interview notes](docs/INTERVIEW_NOTES.md).**

The December 26 input-integrity follow-up adds explicit fail-fast checks for invalid hourly inputs and unusable data folds, with seven additional regression tests (47 current Python tests passed). See [input validation and failure cases](docs/INPUT_VALIDATION.md). The historical benchmark outputs are unchanged.

## Design choices
At target hour h (boundary), observations through h−1 are known. Future rows cannot change past/same-hour point predictions, bands or routing. Data is never shuffled; the initial 50% trains candidates, next 15% selects loss, first 65% refits fixed models, next 10% calibrates, final 25% is prequential holdout. Weekly model refits on trailing 90 days of previously observed labels only. Router tracks losses from previously realized targets. Missing labels do not update residual, detector or model histories. Calibration scores are updated only after observation; time-series dependence means empirical coverage is not guaranteed. All losses, slices, calibration/refit windows and adverse outcomes are saved.

## Code layout
- `loadlens_pro/data.py`: authoritative source validation, strict aggregation, kW→Wh conversion.
- `loadlens_pro/method.py`: past-only feature construction, baselines, rolling calibration, router, drift detector and injected challenge.
- `loadlens_pro/train.py`: loss selection, fixed and rolling ML, temporal evaluation, fault replay and cost.
- `loadlens_pro/serve.py`, `web/`: local read-only evidence dashboard.
- `data/`: attributed hourly derivatives; deterministic results JSON and separate machine-specific runtime JSON.
- `tests/`: integrity, leakage, prequential, HTTP and UI contract tests.
- `docs/`: workflow, report generator, benchmark figure, interview study guide.

## Ownership and safety
AI-assisted educational project; do not claim independently authored development until you review, reproduce and extend the code. This is not a current instrumented utility/energy service, a smart-home control or a monetary savings prediction. No private household readings/customer data. Data derivatives are CC BY 4.0 with citations; no blanket software license selected.
