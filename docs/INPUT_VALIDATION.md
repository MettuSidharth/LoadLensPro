# Input integrity follow-up — 26 December 2026

The bundled real UCI hourly derivatives and previously reported benchmark outputs remain unchanged. This follow-up hardens the local `run_series` function, not the historical browser replay or forecasting model.

## What failed in new tests

Two controlled synthetic 1,600-hour series (not evidence of field performance) reproduced these errors in the earlier implementation:

| Scenario | Earlier behavior | Revised behavior |
|---|---|---|
| Entire validation fold has no observed labels | `KeyError: 'HGB absolute_error'` after fitting candidates | Reject before model fitting with a validation label-count error |
| Entire holdout has no observed labels | `ValueError: invalid scores` after expensive fitting and replay | Reject before model fitting with a holdout label-count error |

The old loader's preserved real meter gaps are valid; these failures concerned wholly unscorable evaluation periods, rather than ordinary partial gaps. Refusing to report a metric when no labels exist is intentional.

## Revised contract

- Inputs to `run_series` must be a nonempty pandas Series with a valid, unique and chronological DatetimeIndex aligned exactly to the hour.
- Missing hours are retained on a continuous hourly timeline; missing observations remain NaN. Energy labels must be finite and nonnegative or NaN.
- The existing chronological split boundaries are unchanged. At least one observed training target after the 168-hour lag warmup, one validation target, 50 calibration targets (the pre-existing calibration threshold), and one holdout target are required. This is a minimum for computation, not evidence of statistically reliable model selection.
- Rejection happens before feature generation or model fitting. Partial gaps and observed zeros stay valid.

## Verification

Seven additional deterministic tests in `tests/test_input_contract.py` cover missing training, validation, calibration and holdout; nonfinite and negative labels; off-hour timestamps; and invalid chronological index. All assert that model fitting never begins for rejected input.

The existing baseline 40 tests and the seven new tests passed in the isolated review checkout (47 total). Tests continue to cover future-target leakage, missing labels, lag boundaries, routing, intervals, stress faults and the local HTTP evidence dashboard. Use `python -B -m unittest discover -s tests -v` after installing the pinned dependencies.

No model changes, new measured performance claim, arbitrary CSV-upload feature or live-meter deployment is introduced. The web explorer still reads only stored evaluation results and recalculates visible statistics from the selected time window.
