# Interview walkthrough — LoadLens Pro

## Pitch (45 seconds)
This AI-assisted project tests one-hour-ahead energy forecasting on two real but distinct UCI series. I preserve missing clock positions and fit separate models, selecting the loss using earlier validation. The four-window final evaluation compares six simple baselines against fixed boosting, weekly refits and two lightweight adaptive rules. Weekly refitting helped the shorter appliance series but hurt on the longer whole-home series, showing why adaptive complexity is not automatically better. Interval quality is measured against width, misses and actual high-load peaks; fault and drift simulations make the limitations visible. Before presenting, I should personally reproduce the code and understand the data and all negative results.

## What to learn
1. Derive the timestamp unit conversion: 1 kW average over 60 minutes = 1000 Wh; each one-minute sample is kW×1000/60 Wh. Appliance ten-minute readings already Wh; sum six.
2. Draw five hourly slots, delete a slot, and explain why positional shifts must keep the missing hour. At h, y(h) is unknown; shift(1) before any rolling statistic.
3. Explain time splits: fit candidates first 50%, choose loss next 15%, refit on first 65%, calibrate next 10%, test final 25%. Weekly refit sees labels only before origin; prequential algorithm predicts then receives truth. Earlier actuals crossing fold boundaries are lawful past inputs.
4. MAE minimizes median error in an ideal conditional distribution, squared-error targets mean and penalizes large error. HistGradientBoostingRegressor learns nonlinear tree ensembles with histogram discretization. Validation selected absolute-error HGB in both series.
5. Point-alert threshold = 90th percentile of model training+validation actuals, not percentile of test. Practice computing TP/FP/FN/TN and precision, recall, F1. Point model may have smaller average error but underpredict extremes.
6. Explain our six baselines and why stronger baseline choice matters. Previous-day and previous-week are seasonality; seven-day hour median local robustness; persistence last valid past 24 hours; fixed hour median uses only fit data.
7. Weekly adaptation uses trailing 90 days with observed targets, not fit on current target. FR weekly costs 17.5 s total and loses MAE to fixed; do not claim 51 retrain cycles improved results.
8. Router tracks each strategy's last 168 observed absolute losses. Before each forecast, switch only if another prior mean loss is <95% of current. Then observe label and update. It is not an oracle picking this hour's winner. Explain why low past loss does not guarantee future low loss.
9. Interval radius from sorted prior calibration residual scores at ceil((n+1)×.9) clipped to n. Quantile base gives a heteroscedastic interval; expansion score max(lower−actual, actual−upper, 0). Rolling scores can adapt width but classic conformal exchangeability fails for dependent time-series observations. Empirical coverage ≠ guaranteed risk.
10. Winkler score = width + 20×distance outside interval for nominal 90%. Actual peaks have far worse coverage. Upper-bound alert catches more peaks but low precision means alert fatigue.
11. Drift detector ratio uses 24 recent observed abs normalized errors vs previous 168 and a calibration threshold. Bootstrapped known shift is addition to the error stream, not a real field label. Explain control alarms and misses; not ADWIN.
12. Fault replay corrupts historical inputs but retains original clean target labels, model weights frozen. Why noise can slightly improve a particular replay by chance. Missing label hours are not imputed.

## Interview prompts
- Why is the whole-home series not a second independent appliance dataset? Different target and geography. No normalized pool, transfer training, or generalization claim.
- Why did BE v1 lose MAE but Pro win? Pro changed loss, fold and evaluation. Separate experiment, no causal attribution without ablation on fresh data.
- What did you personally verify? Reproduce results and pass leakage tests before answering. Walk through the same/current-target future perturbation test in tests/test_prequential.py.
- What is the difference between latency and training cost? Measured wall times vary, fixed model size via serialization is memory proxy, not RAM peak or production service latency.
- Why no LSTM? Data/fold evidence first, tree baseline and interpretable fault analysis. A larger model requires fair new chronological test and measured costs.
- Improve it responsibly: freeze a new future or independent household test, investigate seasonal adaptive window sizes, explicit cost-sensitive peak classification, known observation latency, better calibration under dependence, and model/data drift monitoring. Avoid repeatedly tuning historical test labels.

## First student-owned extension
Implement an independent "24h versus 24h median of the last 3 matching weekdays" baseline, with a unit test that mutating the target hour does not alter it. Specify candidate selection before evaluation; acquire a new untouched period if claiming improvement. Then explain its time/space complexity and why it may outperform complex models in some regimes.
