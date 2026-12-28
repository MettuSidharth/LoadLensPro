# LoadLens Pro — complete evaluation report

Two separate public historical series; do not pool errors across targets. See PROTOCOL.md and DATA_CARD.md. No production deployment or cross-household inference.

## Historical context

Original LoadLens v1 used the Belgium series and a distinct chronological split/model: selected boosting lost MAE on that holdout (189.56 Wh vs persistence 187.65 Wh). Pro uses a different preregistered protocol; earlier Belgium observations and outcomes were already examined. France is a separate historical series newly introduced to this project. Neither is a new live prospective validation.

## Belgium appliance load (retroactive follow-up)

Source rows 19,735; 3,289/3,290 valid hours. Selected loss: **absolute_error**. Fixed peak p90 = 1,220.00 Wh. MASE denominator from train+validation seasonal-day absolute differences = 332.10 Wh.

| Fold | Clock start | Clock end | Slots | Known labels |
|---|---|---|---:|---:|
| Train | 2016-01-18T17:00:00 | 2016-03-20T05:00:00 | 1477 | 1477 |
| Validation | 2016-03-20T06:00:00 | 2016-04-09T18:00:00 | 493 | 493 |
| Calibration | 2016-04-09T19:00:00 | 2016-04-23T11:00:00 | 329 | 329 |
| Test | 2016-04-23T12:00:00 | 2016-05-27T18:00:00 | 823 | 822 |

### Validation loss selection

| Strategy | MAE Wh | RMSE Wh |
|---|---:|---:|
| Persistence | 214.87 | 411.35 |
| Day seasonal | 328.66 | 599.70 |
| Week seasonal | 356.04 | 637.11 |
| Hour median | 241.84 | 477.63 |
| Rolling median | 286.91 | 517.86 |
| Seven-day hour median | 248.30 | 489.20 |
| HGB absolute_error | 179.84 | 367.15 |
| HGB squared_error | 203.08 | 357.09 |

### Every held-out point strategy

| Strategy | N | MAE Wh | RMSE Wh | WAPE | MASE | Signed bias Wh | Peak precision | Peak recall | Peak F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Persistence | 822 | 198.80 | 372.47 | 35.14% | 0.60 | 1.03 | 43.28% | 43.94% | 0.44 |
| Day seasonal | 822 | 259.89 | 475.32 | 45.95% | 0.78 | 1.76 | 22.73% | 22.73% | 0.23 |
| Week seasonal | 822 | 243.61 | 463.02 | 43.07% | 0.73 | -15.88 | 20.34% | 18.18% | 0.19 |
| Hour median | 822 | 215.30 | 396.39 | 38.06% | 0.65 | -93.32 | 0.00% | 0.00% | 0.00 |
| Rolling median | 822 | 240.61 | 434.32 | 42.54% | 0.72 | -137.63 | 0.00% | 0.00% | 0.00 |
| Seven-day hour median | 822 | 201.50 | 391.51 | 35.62% | 0.61 | -90.64 | 36.84% | 10.61% | 0.16 |
| Fixed ML | 822 | 164.19 | 316.12 | 29.03% | 0.49 | -51.45 | 63.64% | 21.21% | 0.32 |
| Weekly ML | 822 | 155.60 | 308.51 | 27.51% | 0.47 | -58.28 | 64.71% | 16.67% | 0.27 |
| Residual-adjusted ML | 822 | 164.26 | 317.03 | 29.04% | 0.49 | -55.94 | 63.64% | 21.21% | 0.32 |
| Loss-aware router | 822 | 157.37 | 310.34 | 27.82% | 0.47 | -55.90 | 63.16% | 18.18% | 0.28 |

### Four rolling final-period blocks (MAE in Wh)

| Period start | Valid labels | Persistence | Fixed ML | Weekly ML | Router |
|---|---:|---:|---:|---:|---:|
| 2016-04-23T12:00:00 | 205 | 231.90 | 178.85 | 178.01 | 178.85 |
| 2016-05-02T01:00:00 | 206 | 168.79 | 129.17 | 119.94 | 126.17 |
| 2016-05-10T15:00:00 | 206 | 175.92 | 142.94 | 131.66 | 131.66 |
| 2016-05-19T05:00:00 | 205 | 218.83 | 206.07 | 193.09 | 193.09 |

### Uncertainty coverage and width

Nominal 90%; empirical dependent time-series coverage only. Interval Winkler score penalizes both width and misses. All uncertainty methods are tied to frozen point/quantile models, not necessarily the selected adaptive point. Full period slice outputs for every strategy are in JSON.

| Band | Coverage | Peak coverage | Mean width Wh | Winkler Wh | Upper-bound alert precision | Upper-bound alert recall |
|---|---:|---:|---:|---:|---:|---:|
| Fixed absolute | 92.21% | 22.73% | 993.42 | 1,566.62 | 29.30% | 69.70% |
| Rolling absolute | 90.88% | 19.70% | 886.51 | 1,607.72 | 31.40% | 57.58% |
| Fixed quantile | 92.70% | 50.00% | 723.32 | 1,096.95 | 22.04% | 81.82% |
| Rolling quantile | 91.00% | 48.48% | 695.95 | 1,091.79 | 21.81% | 80.30% |

### Sliced failure analysis

| Slice | Valid N | Fixed MAE | Weekly MAE | Router MAE | Rolling quantile coverage |
|---|---:|---:|---:|---:|---:|
| Daytime 06–17 | 414 | 236.41 | 232.48 | 232.97 | 89.37% |
| Night 18–05 | 408 | 90.90 | 77.60 | 80.66 | 92.65% |
| Weekday | 594 | 152.22 | 143.38 | 145.45 | 90.74% |
| Weekend | 228 | 195.37 | 187.44 | 188.44 | 91.67% |
| Actual peak | 66 | 836.38 | 823.61 | 824.72 | 48.48% |
| Below peak | 756 | 105.50 | 97.28 | 99.11 | 94.71% |
| Complete recent history | 822 | 164.19 | 155.60 | 157.37 | 91.00% |

### Controlled corruption, shift and calibration

| Input scenario | Fixed MAE Wh | Persistence MAE Wh | Fallback clock slots |
|---|---:|---:|---:|
| Clean | 164.19 | 198.80 | 0 |
| Missing input blocks | 166.65 | 201.65 | 13 |
| Positive noise | 163.45 | 201.22 | 0 |

Observed historical alarms: 5, not labeled ground-truth errors. Fixed threshold 2.28 calibrated from prior ratio scores. Paired bootstrap challenge: 33/40 shifts detected within 168 observations, median delay 21.00, 140 control alarms (4.28/1000 eligible obs.), 65 pre-shift alarms. No operational prevalence estimate.
Calibrated radius fixed absolute 558.16 Wh; quantile expansion 30.04 Wh. Crossing count before rearrangement: 0 (calibration + test clock slots).

Loss router switches: 1; utilization (clock slots): {'Fixed ML': 334, 'Weekly ML': 489}. Weekly refits: 4, fixed training labels 1970; fitted model approx 222,740 bytes in memory when pickled; two quantile models 445,478 bytes.
Measured one-thread runtime on the build environment: fixed model 0.31 s; weekly refits total 1.06 s; full experiment 3.16 s. Runtime is machine-dependent, not a universal latency claim.

## France whole-home active load

Source rows 2,075,259; 34,085/34,589 valid hours. Selected loss: **absolute_error**. Fixed peak p90 = 2,424.21 Wh. MASE denominator from train+validation seasonal-day absolute differences = 678.43 Wh.

| Fold | Clock start | Clock end | Slots | Known labels |
|---|---|---|---:|---:|
| Train | 2006-12-23T17:00:00 | 2008-12-06T06:00:00 | 17126 | 17024 |
| Validation | 2008-12-06T07:00:00 | 2009-07-10T10:00:00 | 5188 | 5119 |
| Calibration | 2009-07-10T11:00:00 | 2009-12-01T13:00:00 | 3459 | 3439 |
| Test | 2009-12-01T14:00:00 | 2010-11-26T21:00:00 | 8648 | 8337 |

### Validation loss selection

| Strategy | MAE Wh | RMSE Wh |
|---|---:|---:|
| Persistence | 453.37 | 681.80 |
| Day seasonal | 652.89 | 937.77 |
| Week seasonal | 621.75 | 906.14 |
| Hour median | 517.27 | 764.68 |
| Rolling median | 665.87 | 873.73 |
| Seven-day hour median | 500.84 | 747.40 |
| HGB absolute_error | 358.44 | 547.71 |
| HGB squared_error | 374.86 | 541.71 |

### Every held-out point strategy

| Strategy | N | MAE Wh | RMSE Wh | WAPE | MASE | Signed bias Wh | Peak precision | Peak recall | Peak F1 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Persistence | 8337 | 415.30 | 628.06 | 38.21% | 0.61 | 0.11 | 41.61% | 41.54% | 0.42 |
| Day seasonal | 8337 | 569.65 | 837.18 | 52.42% | 0.84 | -1.20 | 26.09% | 25.96% | 0.26 |
| Week seasonal | 8337 | 582.98 | 841.05 | 53.64% | 0.86 | 5.86 | 28.08% | 27.47% | 0.28 |
| Hour median | 8337 | 510.97 | 723.63 | 47.02% | 0.75 | -120.07 | 0.00% | 0.00% | 0.00 |
| Rolling median | 8337 | 600.34 | 803.37 | 55.24% | 0.88 | -110.01 | 0.00% | 0.00% | 0.00 |
| Seven-day hour median | 8337 | 462.78 | 684.24 | 42.58% | 0.68 | -67.17 | 45.56% | 18.93% | 0.27 |
| Fixed ML | 8337 | 330.44 | 505.22 | 30.41% | 0.49 | -64.49 | 66.32% | 21.44% | 0.32 |
| Weekly ML | 8337 | 344.44 | 517.04 | 31.69% | 0.51 | -57.96 | 68.70% | 15.08% | 0.25 |
| Residual-adjusted ML | 8337 | 330.74 | 504.58 | 30.43% | 0.49 | -57.95 | 66.34% | 22.45% | 0.34 |
| Loss-aware router | 8337 | 331.11 | 505.49 | 30.47% | 0.49 | -58.24 | 65.15% | 21.61% | 0.32 |

### Four rolling final-period blocks (MAE in Wh)

| Period start | Valid labels | Persistence | Fixed ML | Weekly ML | Router |
|---|---:|---:|---:|---:|---:|
| 2009-12-01T14:00:00 | 2103 | 488.29 | 382.69 | 395.70 | 382.69 |
| 2010-03-01T16:00:00 | 2125 | 402.29 | 323.33 | 331.19 | 326.70 |
| 2010-05-30T18:00:00 | 2038 | 311.12 | 270.09 | 275.57 | 268.85 |
| 2010-08-28T20:00:00 | 2071 | 457.05 | 344.05 | 373.75 | 344.53 |

### Uncertainty coverage and width

Nominal 90%; empirical dependent time-series coverage only. Interval Winkler score penalizes both width and misses. All uncertainty methods are tied to frozen point/quantile models, not necessarily the selected adaptive point. Full period slice outputs for every strategy are in JSON.

| Band | Coverage | Peak coverage | Mean width Wh | Winkler Wh | Upper-bound alert precision | Upper-bound alert recall |
|---|---:|---:|---:|---:|---:|---:|
| Fixed absolute | 89.18% | 43.72% | 1,433.37 | 2,270.55 | 28.70% | 76.72% |
| Rolling absolute | 90.04% | 51.26% | 1,511.75 | 2,245.23 | 24.96% | 80.90% |
| Fixed quantile | 90.97% | 70.52% | 1,592.62 | 1,953.59 | 19.45% | 91.96% |
| Rolling quantile | 91.32% | 70.52% | 1,597.77 | 1,954.60 | 19.42% | 92.13% |

### Sliced failure analysis

| Slice | Valid N | Fixed MAE | Weekly MAE | Router MAE | Rolling quantile coverage |
|---|---:|---:|---:|---:|---:|
| Daytime 06–17 | 4160 | 356.95 | 372.72 | 356.55 | 91.35% |
| Night 18–05 | 4177 | 304.03 | 316.28 | 305.78 | 91.29% |
| Weekday | 6021 | 309.60 | 323.27 | 310.13 | 91.76% |
| Weekend | 2316 | 384.61 | 399.48 | 385.66 | 90.16% |
| Actual peak | 597 | 990.08 | 1,062.84 | 987.49 | 70.52% |
| Below peak | 7740 | 279.56 | 289.03 | 280.49 | 92.92% |
| Missing recent history | 360 | 342.24 | 371.43 | 349.04 | 90.28% |
| Complete recent history | 7977 | 329.91 | 343.22 | 330.30 | 91.36% |

### Controlled corruption, shift and calibration

| Input scenario | Fixed MAE Wh | Persistence MAE Wh | Fallback clock slots |
|---|---:|---:|---:|
| Clean | 330.44 | 415.30 | 207 |
| Missing input blocks | 332.86 | 416.20 | 220 |
| Positive noise | 332.09 | 417.81 | 207 |

Observed historical alarms: 4, not labeled ground-truth errors. Fixed threshold 2.33 calibrated from prior ratio scores. Paired bootstrap challenge: 33/40 shifts detected within 168 observations, median delay 20.00, 21 control alarms (0.64/1000 eligible obs.), 4 pre-shift alarms. No operational prevalence estimate.
Calibrated radius fixed absolute 798.09 Wh; quantile expansion 0.00 Wh. Crossing count before rearrangement: 0 (calibration + test clock slots).

Loss router switches: 10; utilization (clock slots): {'Fixed ML': 4410, 'Persistence': 111, 'Weekly ML': 1721, 'Rolling median': 20, 'Day seasonal': 147, 'Residual-adjusted ML': 2239}. Weekly refits: 51, fixed training labels 22143; fitted model approx 240,244 bytes in memory when pickled; two quantile models 480,486 bytes.
Measured one-thread runtime on the build environment: fixed model 0.95 s; weekly refits total 17.52 s; full experiment 26.11 s. Runtime is machine-dependent, not a universal latency claim.

## Interpretation and negative results

- Both selected absolute-error loss on validation, aligned with MAE. Weekly learning improves BE aggregate but loses to fixed across every FR block. No universal adaptation win; cost and lost long-season history are hypotheses, not verified causal explanations.
- The FR fixed model lowers MAE relative to persistence, but peak recall falls sharply. The upper-bound alert recovers recall by generating many false positives. Decide based on error costs only after practical stakeholder requirements are known.
- BE rolling quantile interval narrows compared with fixed quantile while reducing coverage modestly; FR rolling quantile yields slightly higher coverage and slightly larger width. Conditional peak coverage remains much worse than nominal. The widening/narrowing rule cannot guarantee future coverage.
- In BE, positive meter noise slightly improves fixed MAE on these exact injected draws; that is not evidence noise helps. The other missing/noise tests generally worsen fixed forecasts and are limited stipulated scenarios.
- Real-series drift alarm counts have no known label; synthetic controlled shifts do not establish that the detector finds field concept drift. Block bootstrap controls have artificial transitions; treat their alarm rate as benchmark-specific.
- Keep all test outcomes and avoid selecting a revised winner on this test. A genuinely prospective or new multi-site dataset is required for claims beyond these historic experiments.

## Reproducibility

Results JSON includes every clock-hour actual (null if missing), strategy outputs, interval bands, drift alerts and routing choices; four bands and all point strategies use the same valid test labels. Runtime JSON is separate. Training uses pinned package versions; full tests and end-to-end time leakage perturbation available in tests/. AI-assisted educational prototype; no user/customer data, no GitHub publication.
