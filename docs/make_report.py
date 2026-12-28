"""Generate a full reproducible Markdown report from saved measurements."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
names={"appliance_be":"Belgium appliance load (retroactive follow-up)","whole_home_fr":"France whole-home active load"}
def f(n):return "—" if n is None else f"{n:,.2f}"
def p(n):return "—" if n is None else f"{100*n:.2f}%"
lines=["# LoadLens Pro — complete evaluation report","","Two separate public historical series; do not pool errors across targets. See PROTOCOL.md and DATA_CARD.md. No production deployment or cross-household inference.","",
"## Historical context","","Original LoadLens v1 used the Belgium series and a distinct chronological split/model: selected boosting lost MAE on that holdout (189.56 Wh vs persistence 187.65 Wh). Pro uses a different preregistered protocol; earlier Belgium observations and outcomes were already examined. France is a separate historical series newly introduced to this project. Neither is a new live prospective validation.",""]
for key,title in names.items():
    d=json.loads((ROOT/"data"/f"{key}_results.json").read_text());cost=json.loads((ROOT/"data"/f"{key}_runtime.json").read_text())
    prov=json.loads((ROOT/"data/provenance.json").read_text())[key]
    lines += [f"## {title}","",f"Source rows {prov['source_rows']:,}; {prov['valid_hours']:,}/{prov['hour_slots']:,} valid hours. Selected loss: **{d['selected_loss']}**. Fixed peak p90 = {f(d['peak_threshold_wh'])} Wh. MASE denominator from train+validation seasonal-day absolute differences = {f(d['scale_mase'])} Wh.","",
              "| Fold | Clock start | Clock end | Slots | Known labels |","|---|---|---|---:|---:|"]
    for k,v in d["folds"].items():lines.append(f"| {k} | {v['start']} | {v['end']} | {v['slots']} | {v['labels']} |")
    lines+=["","### Validation loss selection","","| Strategy | MAE Wh | RMSE Wh |","|---|---:|---:|"]
    for k,v in d["validation"].items():lines.append(f"| {k} | {f(v['mae_wh'])} | {f(v['rmse_wh'])} |")
    lines+=["","### Every held-out point strategy","","| Strategy | N | MAE Wh | RMSE Wh | WAPE | MASE | Signed bias Wh | Peak precision | Peak recall | Peak F1 |","|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for k,v in d["point"].items():
        q=v["peak"];lines.append(f"| {k} | {v['n']} | {f(v['mae_wh'])} | {f(v['rmse_wh'])} | {p(v['wape'])} | {f(v['mase'])} | {f(v['bias_wh'])} | {p(q['precision'])} | {p(q['recall'])} | {f(q['f1'])} |")
    lines+=["","### Four rolling final-period blocks (MAE in Wh)","","| Period start | Valid labels | Persistence | Fixed ML | Weekly ML | Router |","|---|---:|---:|---:|---:|---:|"]
    for r in d["periods"]:
        s=r["point"];lines.append("| "+r["start"]+" | "+str(s["Fixed ML"]["n"])+" | "+" | ".join(f(s[k]["mae_wh"]) for k in ("Persistence","Fixed ML","Weekly ML","Loss-aware router"))+" |")
    lines+=["","### Uncertainty coverage and width","","Nominal 90%; empirical dependent time-series coverage only. Interval Winkler score penalizes both width and misses. All uncertainty methods are tied to frozen point/quantile models, not necessarily the selected adaptive point. Full period slice outputs for every strategy are in JSON.","",
              "| Band | Coverage | Peak coverage | Mean width Wh | Winkler Wh | Upper-bound alert precision | Upper-bound alert recall |","|---|---:|---:|---:|---:|---:|---:|"]
    for k,v in d["interval"].items():
        q=v["upper_peak_alert"];lines.append(f"| {k} | {p(v['coverage'])} | {p(v['peak_coverage'])} | {f(v['mean_width_wh'])} | {f(v['winkler_wh'])} | {p(q['precision'])} | {p(q['recall'])} |")
    lines+=["","### Sliced failure analysis","","| Slice | Valid N | Fixed MAE | Weekly MAE | Router MAE | Rolling quantile coverage |","|---|---:|---:|---:|---:|---:|"]
    for k,v in d["slices"].items():lines.append(f"| {k} | {v['point']['Fixed ML']['n']} | {f(v['point']['Fixed ML']['mae_wh'])} | {f(v['point']['Weekly ML']['mae_wh'])} | {f(v['point']['Loss-aware router']['mae_wh'])} | {p(v['interval']['Rolling quantile']['coverage'])} |")
    lines+=["","### Controlled corruption, shift and calibration","","| Input scenario | Fixed MAE Wh | Persistence MAE Wh | Fallback clock slots |","|---|---:|---:|---:|",
            f"| Clean | {f(d['point']['Fixed ML']['mae_wh'])} | {f(d['point']['Persistence']['mae_wh'])} | {d['fallback_slots']} |"]
    for k in ("Missing input blocks","Positive noise"):
        v=d["faults"][k];lines.append(f"| {k} | {f(v['fixed']['mae_wh'])} | {f(v['persistence']['mae_wh'])} | {v['fallback_slots']} |")
    q=d["drift"]["control_challenge"]
    lines += ["",f"Observed historical alarms: {len(d['drift']['real_alerts'])}, not labeled ground-truth errors. Fixed threshold {f(q['threshold'])} calibrated from prior ratio scores. Paired bootstrap challenge: {q['detected_within_168']}/{q['trials']} shifts detected within 168 observations, median delay {f(q['median_detection_delay'])}, {q['control_alert_count']} control alarms ({f(q['control_alerts_per_1000'])}/1000 eligible obs.), {q['pre_shift_alert_count']} pre-shift alarms. No operational prevalence estimate.",
      f"Calibrated radius fixed absolute {f(d['calibration']['fixed_abs_radius_wh'])} Wh; quantile expansion {f(d['calibration']['fixed_quantile_radius_wh'])} Wh. Crossing count before rearrangement: {d['calibration']['quantile_crossings_cal_and_test']} (calibration + test clock slots).",
      "",f"Loss router switches: {d['router']['switches']}; utilization (clock slots): {d['router']['utilization']}. Weekly refits: {cost['weekly_refit_count']}, fixed training labels {cost['fixed_training_labels']}; fitted model approx {cost['fixed_model_bytes']:,} bytes in memory when pickled; two quantile models {cost['two_quantile_model_bytes']:,} bytes.",
      f"Measured one-thread runtime on the build environment: fixed model {f(cost['fit_seconds']['fixed_model_s'])} s; weekly refits total {f(cost['fit_seconds']['weekly_refit_total_s'])} s; full experiment {f(cost['total_wall_seconds'])} s. Runtime is machine-dependent, not a universal latency claim.",""]
lines+=["## Interpretation and negative results","",
"- Both selected absolute-error loss on validation, aligned with MAE. Weekly learning improves BE aggregate but loses to fixed across every FR block. No universal adaptation win; cost and lost long-season history are hypotheses, not verified causal explanations.",
"- The FR fixed model lowers MAE relative to persistence, but peak recall falls sharply. The upper-bound alert recovers recall by generating many false positives. Decide based on error costs only after practical stakeholder requirements are known.",
"- BE rolling quantile interval narrows compared with fixed quantile while reducing coverage modestly; FR rolling quantile yields slightly higher coverage and slightly larger width. Conditional peak coverage remains much worse than nominal. The widening/narrowing rule cannot guarantee future coverage.",
"- In BE, positive meter noise slightly improves fixed MAE on these exact injected draws; that is not evidence noise helps. The other missing/noise tests generally worsen fixed forecasts and are limited stipulated scenarios.",
"- Real-series drift alarm counts have no known label; synthetic controlled shifts do not establish that the detector finds field concept drift. Block bootstrap controls have artificial transitions; treat their alarm rate as benchmark-specific.",
"- Keep all test outcomes and avoid selecting a revised winner on this test. A genuinely prospective or new multi-site dataset is required for claims beyond these historic experiments.",
"",
"## Reproducibility","","Results JSON includes every clock-hour actual (null if missing), strategy outputs, interval bands, drift alerts and routing choices; four bands and all point strategies use the same valid test labels. Runtime JSON is separate. Training uses pinned package versions; full tests and end-to-end time leakage perturbation available in tests/. AI-assisted educational prototype; no user/customer data, no GitHub publication.",""]
(ROOT/"RESULTS.md").write_text("\n".join(lines),encoding="utf-8")
