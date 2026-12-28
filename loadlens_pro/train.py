"""Two-series prequential forecast experiment with frozen protocol."""
from __future__ import annotations
from argparse import ArgumentParser
from pathlib import Path
from collections import Counter
import json, pickle
from time import perf_counter
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from .data import ROOT,load_hourly
from .method import (BASELINES,POINTS,ALL_POINTS,INTERVALS,features,boundaries,hour_medians,
    fallback_values,missing_gate,baseline_predictions,finite_rank,point_metrics,peak_metrics,
    interval_metrics,OnlineRouter,ResidualCorrector,RollingRadius,drift_threshold,DriftMonitor,drift_challenge)

CONFIG=dict(max_iter=100,learning_rate=.06,max_leaf_nodes=15,min_samples_leaf=20,
            l2_regularization=3,random_state=42,early_stopping=False)
MODEL_COL_EXCLUDE=("lag_96","lag_120","lag_144") # required only for seven-day seasonal baseline

def model_for(loss,quantile=None):
    kwargs=dict(CONFIG,loss=loss)
    if quantile is not None:kwargs["quantile"]=quantile
    return HistGradientBoostingRegressor(**kwargs)

def fit_timed(loss,f,y,start,end,quantile=None):
    # All labels before exclusive end; missing targets are not fit.
    a=y.iloc[start:end];valid=a.notna()
    if not valid.any():raise ValueError("No training labels")
    model=model_for(loss,quantile)
    t=perf_counter()
    model.fit(f.iloc[start:end].loc[valid],a.loc[valid])
    return model,perf_counter()-t,int(valid.sum())

def predict_timed(model,f,md,gm,gate=True):
    t=perf_counter();p=np.maximum(0,model.predict(f))
    if gate:p=np.where(missing_gate(f),fallback_values(f.index,md,gm),p)
    return p,perf_counter()-t

def roundnum(x,d=4):
    if x is None:return None
    if isinstance(x,(int,np.integer)):return int(x)
    return round(float(x),d)

def score_points(y,points,scale,peak):
    valid=np.isfinite(y)
    if not valid.any():return {}
    return {name:{**point_metrics(y[valid],p[valid],scale),
                  "peak":peak_metrics(y[valid]>=peak,p[valid]>=peak)} for name,p in points.items()}

def score_intervals(y,intervals,peak):
    valid=np.isfinite(y)
    if not valid.any():return {}
    return {name:{**interval_metrics(y[valid],bands[0][valid],bands[1][valid]),
                  "peak_coverage":float(((y>=bands[0])&(y<=bands[1]))[valid&(y>=peak)].mean()) if (valid&(y>=peak)).any() else None,
                  "upper_peak_alert":peak_metrics(y[valid]>=peak,bands[1][valid]>=peak)}
            for name,bands in intervals.items()}

def run_series(dataset,s):
    t_total=perf_counter()
    # Explicit contract: chronological, unique, on-hour observations. Missing
    # measurements are represented by NaN; nonfinite infinities or negative
    # energy labels are invalid rather than being silently scored or trained.
    if not isinstance(s,pd.Series) or not isinstance(s.index,pd.DatetimeIndex) or not len(s):
        raise ValueError("Expected a nonempty hourly time series")
    idx=s.index
    if idx.hasnans or idx.has_duplicates or not idx.is_monotonic_increasing:
        raise ValueError("Expected valid, unique chronological timestamps")
    if ((idx.minute!=0)|(idx.second!=0)|(idx.microsecond!=0)|(idx.nanosecond!=0)).any():
        raise ValueError("Timestamps must be aligned to the hour")
    s=s.astype(float).asfreq("h")
    y=s.to_numpy()
    if np.isinf(y).any() or (y<0).any():
        raise ValueError("Energy labels must be finite and nonnegative or NaN")
    n=len(s);a,b,c,periods=boundaries(n)
    # Avoid cryptic KeyError / invalid scoring after expensive fits when an
    # entire fold is missing. These checks preserve partial-gap behavior.
    for label,start,end,minimum in (("training",168,a,1),("validation",a,b,1),
                                   ("calibration",b,c,50),("holdout",c,n,1)):
        actual=int(s.iloc[start:end].notna().sum())
        if actual<minimum:
            raise ValueError(f"Too few observed {label} targets: {actual}; need at least {minimum}")
    f_all=features(s);cols=[n for n in f_all if n not in MODEL_COL_EXCLUDE];f=f_all[cols]
    train=s.iloc[168:a];med1,g1=hour_medians(train)
    yall=s.to_numpy();yv=yall[a:b];scale0=float((s.iloc[168:a]-s.shift(24).iloc[168:a]).abs().mean())
    peak0=float(train.quantile(.90))
    valbase=baseline_predictions(s,f_all,med1,g1)
    val={k:v[a:b] for k,v in valbase.items()}
    fit_cost={};pred_cost={}
    for loss in ("absolute_error","squared_error"):
        m,sec,count=fit_timed(loss,f,s,168,a)
        pp,psec=predict_timed(m,f.iloc[a:b],med1,g1)
        val[f"HGB {loss}"]=pp;fit_cost[f"candidate_{loss}_s"]=sec;pred_cost[f"validation_{loss}_s"]=psec
    validation=score_points(yv,val,scale0,peak0)
    selected=min(("absolute_error","squared_error"),key=lambda loss:(validation[f"HGB {loss}"]["mae_wh"],loss))
    m,sec,count=fit_timed(selected,f,s,168,b);fit_cost["fixed_model_s"]=sec
    train_final=s.iloc[168:b];med,gm=hour_medians(train_final)
    peak=float(train_final.quantile(.90))
    scale=float((s.iloc[168:b]-s.shift(24).iloc[168:b]).abs().mean())
    if not np.isfinite(scale):scale=0.
    norm=max(1.,float(train_final.median()))
    qlo,sec,_=fit_timed("quantile",f,s,168,b,.05);fit_cost["quantile_05_s"]=sec
    qhi,sec,_=fit_timed("quantile",f,s,168,b,.95);fit_cost["quantile_95_s"]=sec
    base=baseline_predictions(s,f_all,med,gm)
    fixed,sec=predict_timed(m,f.iloc[b:],med,gm);pred_cost["fixed_cal_test_s"]=sec
    q1,sec=predict_timed(qlo,f.iloc[b:],med,gm);pred_cost["quantile_05_cal_test_s"]=sec
    q2,sec=predict_timed(qhi,f.iloc[b:],med,gm);pred_cost["quantile_95_cal_test_s"]=sec
    crossings=int((q1>q2).sum());ql=np.minimum(q1,q2);qh=np.maximum(q1,q2)
    cal_len=c-b;yc=yall[b:c];cal_valid=np.isfinite(yc)
    if cal_valid.sum()<50:raise ValueError("Too few calibration labels")
    cal_abs=np.abs(yc[cal_valid]-fixed[:cal_len][cal_valid])
    cal_q=np.maximum.reduce([ql[:cal_len][cal_valid]-yc[cal_valid],yc[cal_valid]-qh[:cal_len][cal_valid],np.zeros(cal_valid.sum())])
    qfixed=finite_rank(cal_q);afixed=finite_rank(cal_abs)
    ra=RollingRadius(cal_abs);rq=RollingRadius(cal_q)
    drift_cal=cal_abs/norm;threshold=drift_threshold(drift_cal)
    monitor=DriftMonitor(threshold,drift_cal)
    corrector=ResidualCorrector();router=OnlineRouter()
    # Prequential calibration: all forecasts underlying router history existed before label.
    for i in range(b,c):
        j=i-b;fp=float(fixed[j])
        adj=fp if missing_gate(f.iloc[i:i+1])[0] else corrector.adjust(fp)
        pp={k:float(v[i]) for k,v in base.items()};pp.update({"Fixed ML":fp,"Weekly ML":fp,"Residual-adjusted ML":adj})
        router.choose();router.observe(yall[i],pp);corrector.observe(yall[i],fp)
    # Weekly fixed-window refits; no use of current/future labels.
    weekly=np.empty(n-c);cur=m;refits=[];refit_seconds=0.;weekly_pred_seconds=0.
    for start in range(c,n,168):
        stop=min(start+168,n)
        if start>c:
            before=max(168,start-2160);available=int(s.iloc[before:start].notna().sum())
            if available>=168:
                cur,dur,k=fit_timed(selected,f,s,before,start);refit_seconds+=dur
                refits.append({"origin":s.index[start].isoformat(),"training_start":s.index[before].isoformat(),
                               "last_training_slot":s.index[start-1].isoformat(),"labels":k,"status":"refit"})
            else:
                refits.append({"origin":s.index[start].isoformat(),"labels":available,"status":"skipped"})
        p,sec=predict_timed(cur,f.iloc[start:stop],med,gm);weekly[start-c:stop-c]=p;weekly_pred_seconds+=sec
    fit_cost["weekly_refit_total_s"]=refit_seconds;pred_cost["weekly_test_s"]=weekly_pred_seconds
    ytest=yall[c:];N=len(ytest);points={k:np.zeros(N) for k in ALL_POINTS}
    intervals={k:(np.zeros(N),np.zeros(N)) for k in INTERVALS}
    choices=[];drift_scores=[];drift_flags=[];replay_cost_start=perf_counter();prev=None;switches=0
    gate=missing_gate(f)
    for i in range(c,n):
        j=i-c;k=i-b;fp=float(fixed[k]);wp=float(weekly[j]);adj=fp if gate[i] else corrector.adjust(fp)
        pp={name:float(v[i]) for name,v in base.items()};pp.update({"Fixed ML":fp,"Weekly ML":wp,"Residual-adjusted ML":adj})
        chosen=router.choose();pp["Loss-aware router"]=pp[chosen];choices.append(chosen)
        if prev is not None and chosen!=prev:switches+=1
        prev=chosen
        rad_a,rad_q=ra.radius(),rq.radius()
        bounds={
            "Fixed absolute":(max(0,fp-afixed),fp+afixed),
            "Rolling absolute":(max(0,fp-rad_a),fp+rad_a),
            "Fixed quantile":(max(0,ql[k]-qfixed),qh[k]+qfixed),
            "Rolling quantile":(max(0,ql[k]-rad_q),qh[k]+rad_q)}
        for name,v in pp.items():points[name][j]=v
        for name,(lo,hi) in bounds.items():intervals[name][0][j]=lo;intervals[name][1][j]=hi
        # Reveal target only AFTER every strategy prediction; missing observations don't update.
        actual=yall[i]
        if np.isfinite(actual):
            err=abs(actual-fp);score=max(0,ql[k]-actual,actual-qh[k]);ra.observe(err);rq.observe(score)
            corrector.observe(actual,fp);router.observe(actual,pp)
            ds,df=monitor.observe(err/norm)
        else:ds,df=None,False
        drift_scores.append(ds);drift_flags.append(df)
    pred_cost["online_replay_s"]=perf_counter()-replay_cost_start
    scores=score_points(ytest,points,scale,peak);int_scores=score_intervals(ytest,intervals,peak)
    # Full-period and four untouched rolling origin reports.
    folds=[]
    for p,q in zip(periods,periods[1:]):
        sl=slice(p-c,q-c)
        folds.append({"start":s.index[p].isoformat(),"end":s.index[q-1].isoformat(),"slots":q-p,
                      "point":score_points(ytest[sl],{k:v[sl] for k,v in points.items()},scale,peak),
                      "interval":score_intervals(ytest[sl],{k:(v[0][sl],v[1][sl]) for k,v in intervals.items()},peak)})
    idx=s.index[c:];valid=np.isfinite(ytest)
    slices={}
    for name,mask in {"Daytime 06–17":(idx.hour>=6)&(idx.hour<18),"Night 18–05":(idx.hour<6)|(idx.hour>=18),
                      "Weekday":idx.dayofweek<5,"Weekend":idx.dayofweek>=5,"Actual peak":ytest>=peak,
                      "Below peak":ytest<peak,"Missing recent history":f.iloc[c:]["countfrac_24"].to_numpy()<1,
                      "Complete recent history":f.iloc[c:]["countfrac_24"].to_numpy()==1}.items():
        mask=np.asarray(mask,bool)&valid
        if mask.any():
            slices[name]={"point":score_points(ytest[mask],{k:v[mask] for k,v in points.items()},scale,peak),
                         "interval":score_intervals(ytest[mask],{k:(v[0][mask],v[1][mask]) for k,v in intervals.items()},peak)}
    # Frozen input perturbations: never change original targets.
    missing=s.copy();drop_blocks=[]
    for fraction,length in ((.25,12),(.60,36)):
        st=c+int(fraction*(n-c));en=min(n,st+length);missing.iloc[st:en]=np.nan;drop_blocks.append([s.index[st].isoformat(),en-st])
    noise=s.copy();rng=np.random.default_rng(62518);pos=rng.choice(np.arange(c,n),size=max(1,int(.02*(n-c))),replace=False)
    factors=np.clip(np.exp(rng.normal(0,.5,size=len(pos))),.25,4)
    noise.iloc[pos]=noise.iloc[pos].to_numpy()*factors
    faults={}
    for name,series in (("Missing input blocks",missing),("Positive noise",noise)):
        fs=features(series);mf=fs[cols];p,_=predict_timed(m,mf.iloc[c:],med,gm)
        p0=baseline_predictions(series,fs,med,gm)["Persistence"][c:]
        faults[name]={"fixed":point_metrics(ytest[valid],p[valid],scale),"persistence":point_metrics(ytest[valid],p0[valid],scale),
                      "fallback_slots":int(missing_gate(mf.iloc[c:]).sum())}
    faults["injections"]={"missing_blocks":drop_blocks,"noise_positions":len(pos),"noise_valid_positions":int(s.iloc[pos].notna().sum()),"noise_seed":62518}
    challenge=drift_challenge(drift_cal,threshold)
    rows=[]
    for j,t in enumerate(idx):
        rows.append({"time":t.isoformat(),"actual":roundnum(ytest[j],3) if valid[j] else None,
                     "points":{k:roundnum(v[j],3) for k,v in points.items()},
                     "intervals":{k:[roundnum(v[0][j],3),roundnum(v[1][j],3)] for k,v in intervals.items()},
                     "choice":choices[j],"drift_score":roundnum(drift_scores[j],4),"drift_alert":bool(drift_flags[j]),
                     "fallback":bool(gate[c+j])})
    drift_alerts=[row["time"] for row in rows if row["drift_alert"]]
    def fold_meta(start,end):return {"start":s.index[start].isoformat(),"end":s.index[end-1].isoformat(),
                                        "slots":end-start,"labels":int(s.iloc[start:end].notna().sum())}
    result={"dataset":dataset,"folds":{"Train":fold_meta(168,a),"Validation":fold_meta(a,b),
                    "Calibration":fold_meta(b,c),"Test":fold_meta(c,n)},
             "selected_loss":selected,"model_features":cols,"validation":validation,
             "point":scores,"interval":int_scores,"periods":folds,"slices":slices,
             "scale_mase":scale,"peak_threshold_wh":peak,"drift":{"threshold":threshold,"real_alerts":drift_alerts,
                    "real_alerts_per_1000":1000*len(drift_alerts)/valid.sum(),"control_challenge":challenge},
             "router":{"switches":switches,"utilization":dict(Counter(choices))},
             "refits":refits,"fallback_slots":int(gate[c:].sum()),"calibration":{
                 "observed_labels":int(cal_valid.sum()),"fixed_abs_radius_wh":afixed,"fixed_quantile_radius_wh":qfixed,
                 "quantile_crossings_cal_and_test":crossings},
             "faults":faults,"rows":rows}
    runtime={"fit_seconds":fit_cost,"predict_seconds":pred_cost,
             "fixed_model_bytes":len(pickle.dumps(m,protocol=5)),
             "two_quantile_model_bytes":len(pickle.dumps(qlo,protocol=5))+len(pickle.dumps(qhi,protocol=5)),
             "weekly_refit_count":sum(r["status"]=="refit" for r in refits),
             "fixed_training_labels":count,"total_wall_seconds":perf_counter()-t_total}
    return result,runtime

def write_json(path,obj):
    # NumPy scalars appear in counts, but NaN/inf remain forbidden.
    path.write_text(json.dumps(obj,indent=None,ensure_ascii=False,allow_nan=False,
                               default=lambda x:x.item() if isinstance(x,np.generic) else str(x))+"\n",encoding="utf-8")

def main():
    p=ArgumentParser();p.add_argument("--dataset",choices=("appliance_be","whole_home_fr","both"),default="both")
    p.add_argument("--output",type=Path,default=ROOT/"data");args=p.parse_args()
    args.output.mkdir(parents=True,exist_ok=True)
    for dataset in ("appliance_be","whole_home_fr") if args.dataset=="both" else (args.dataset,):
        r,cost=run_series(dataset,load_hourly(dataset))
        write_json(args.output/f"{dataset}_results.json",r)
        write_json(args.output/f"{dataset}_runtime.json",cost)
        print(dataset,"selected",r["selected_loss"],"n",r["folds"]["Test"]["labels"],
              "MAE",[(k,v["mae_wh"]) for k,v in r["point"].items()],"runtime",cost["total_wall_seconds"],flush=True)
if __name__=="__main__":main()
