"""Past-only features, chronological folds, online loss routing, calibration and drift."""
from collections import deque
from math import ceil
import numpy as np
import pandas as pd

BASELINES=("Persistence","Day seasonal","Week seasonal","Hour median","Rolling median","Seven-day hour median")
POINTS=BASELINES+("Fixed ML","Weekly ML","Residual-adjusted ML")
ALL_POINTS=POINTS+("Loss-aware router",)
INTERVALS=("Fixed absolute","Rolling absolute","Fixed quantile","Rolling quantile")
LAGS=(1,2,3,6,12,24,25,48,72,96,120,144,168)

def features(s):
    if s.index.has_duplicates or not s.index.is_monotonic_increasing:raise ValueError("Expected unique chronological hours")
    s=s.asfreq("h").where(lambda x:np.isfinite(x)&(x>=0))
    f=pd.DataFrame(index=s.index)
    for k in LAGS:f[f"lag_{k}"]=s.shift(k)
    p=s.shift(1)
    for k in (3,6,24,168):
        r=p.rolling(k,min_periods=1)
        f[f"mean_{k}"]=r.mean();f[f"std_{k}"]=r.std(ddof=0);f[f"median_{k}"]=r.median()
        f[f"min_{k}"]=r.min();f[f"max_{k}"]=r.max();f[f"countfrac_{k}"]=p.rolling(k,min_periods=1).count().fillna(0)/k
    h,wd=f.index.hour,f.index.dayofweek
    f["hour_sin"],f["hour_cos"]=np.sin(2*np.pi*h/24),np.cos(2*np.pi*h/24)
    f["weekday_sin"],f["weekday_cos"]=np.sin(2*np.pi*wd/7),np.cos(2*np.pi*wd/7)
    f["weekend"]=(wd>=5).astype(float)
    return f

def boundaries(n):
    if n<1500:raise ValueError("at least 1500 hourly slots")
    a,b,c=int(n*.50),int(n*.65),int(n*.75)
    return a,b,c,[c+(n-c)*i//4 for i in range(5)]

def hour_medians(s):
    y=s.dropna()
    if not len(y):raise ValueError("No training targets")
    return y.groupby(y.index.hour).median(),float(y.median())

def fallback_values(index,medians,global_median):
    return np.array([medians.get(h,global_median) for h in index.hour],dtype=float)

def missing_gate(f):
    return f["countfrac_24"].to_numpy()==0

def baseline_predictions(s,f,medians,global_median):
    default=fallback_values(f.index,medians,global_median)
    # f covers full timeline; previous value within last 24 positions only.
    latest=s.shift(1).ffill(limit=23).reindex(f.index).to_numpy()
    lag_day=f["lag_24"].to_numpy()
    lag_week=f["lag_168"].to_numpy()
    rolling=f["median_24"].to_numpy()
    seven=f[[f"lag_{k}" for k in range(24,169,24)]].median(axis=1).to_numpy()
    values=(latest,lag_day,lag_week,default,rolling,seven)
    return {name:np.where(np.isfinite(v),v,default) for name,v in zip(BASELINES,values)}

def finite_rank(x,level=.90):
    v=np.asarray(list(x),float)
    if not len(v) or not np.isfinite(v).all() or not 0<level<1:raise ValueError("Invalid calibration scores")
    k=min(len(v),ceil((len(v)+1)*level))-1
    return float(np.partition(v,k)[k])

def point_metrics(y,p,scale):
    a,b=np.asarray(y,float),np.asarray(p,float)
    if not len(a) or len(a)!=len(b) or not np.isfinite(a).all() or not np.isfinite(b).all():raise ValueError("invalid scores")
    err=b-a;mae=float(np.abs(err).mean());den=np.abs(a).sum()
    return {"n":len(a),"mae_wh":round(mae,4),"rmse_wh":round(float(np.sqrt(np.mean(err**2))),4),
            "wape":float(np.abs(err).sum()/den) if den>0 else None,"mase":mae/scale if scale>0 else None,
            "bias_wh":round(float(err.mean()),4)}

def peak_metrics(y,p):
    a,b=np.asarray(y,bool),np.asarray(p,bool)
    tp=int((a&b).sum());fp=int((~a&b).sum());fn=int((a&~b).sum());tn=int((~a&~b).sum())
    pre=tp/(tp+fp) if tp+fp else 0.;rec=tp/(tp+fn) if tp+fn else 0.
    return {"tp":tp,"fp":fp,"fn":fn,"tn":tn,"precision":pre,"recall":rec,"f1":2*pre*rec/(pre+rec) if pre+rec else 0.}

def interval_metrics(y,lo,hi):
    a,l,h=map(lambda x:np.asarray(x,float),(y,lo,hi))
    inside=(a>=l)&(a<=h);width=h-l
    return {"n":len(a),"coverage":float(inside.mean()),"mean_width_wh":float(width.mean()),
            "winkler_wh":float(np.mean(width+20*np.maximum(l-a,0)+20*np.maximum(a-h,0)))}

class OnlineRouter:
    """Choose using only previously observed losses; update after current label."""
    def __init__(self,names=POINTS,window=168,improvement=.05,initial="Fixed ML"):
        self.hist={n:deque(maxlen=window) for n in names};self.current=initial;self.improvement=improvement
    def choose(self):
        if not all(self.hist.values()):return self.current
        scores={n:sum(v)/len(v) for n,v in self.hist.items()}
        best=min(scores,key=lambda n:(scores[n],n))
        if scores[best]<(1-self.improvement)*scores[self.current]:self.current=best
        return self.current
    def observe(self,y,preds):
        if not np.isfinite(y):return
        for n,h in self.hist.items():h.append(abs(float(y)-float(preds[n])))

class ResidualCorrector:
    def __init__(self,n=168):self.hist=deque(maxlen=n)
    def adjust(self,p):return max(0,float(p)+(float(np.median(self.hist)) if self.hist else 0.))
    def observe(self,y,p):
        if np.isfinite(y):self.hist.append(float(y-p))

class RollingRadius:
    def __init__(self,scores,n=336):
        self.hist=deque((float(v) for v in scores),maxlen=n)
    def radius(self):return finite_rank(self.hist)
    def observe(self,score):
        if np.isfinite(score):self.hist.append(float(score))

def ratio_scores(residuals):
    e=pd.Series(np.asarray(residuals,float))
    latest=e.rolling(24,min_periods=24).mean()
    prior=e.shift(24).rolling(168,min_periods=168).mean()
    return ((latest+.01)/(prior+.01)).to_numpy()

def drift_threshold(cal_errors):
    s=ratio_scores(cal_errors);valid=s[np.isfinite(s)]
    return max(1.5,float(np.quantile(valid,.99))) if len(valid) else 1.5

class DriftMonitor:
    """Observed-error alarm, simple fixed window comparison (not ADWIN)."""
    def __init__(self,threshold,seed=()):
        self.threshold=float(threshold);self.hist=deque((float(v) for v in seed),maxlen=192);self.refractory=0
    def observe(self,e):
        if not np.isfinite(e):return None,False
        self.hist.append(float(e));self.refractory=max(0,self.refractory-1)
        if len(self.hist)<192:return None,False
        x=list(self.hist)
        score=(sum(x[-24:])/24+.01)/(sum(x[:168])/168+.01)
        alert=score>=self.threshold and self.refractory==0
        if alert:self.refractory=24
        return score,alert

def drift_challenge(cal_errors,threshold):
    """Twin bootstrapped residual streams with known added shift, same blocks."""
    e=np.asarray(cal_errors,float)
    if len(e)<24:raise ValueError("Calibration too small")
    rng=np.random.default_rng(62517);control_count=0;pre_count=0;delays=[];rows=[]
    shift_value=1.5*float(e.mean())
    for i in range(40):
        x=np.concatenate([e[j:j+24] for j in rng.integers(0,len(e)-23,size=42)])
        control=DriftMonitor(threshold)
        shifted=DriftMonitor(threshold);c=[];s=[]
        for k,v in enumerate(x):
            if control.observe(v)[1]:c.append(k)
            if shifted.observe(v+(shift_value if k>=504 else 0))[1]:s.append(k)
        pre=[k for k in s if k<504];hit=[k-504 for k in s if 504<=k<672]
        control_count+=len(c);pre_count+=len(pre)
        if hit:delays.append(hit[0])
        rows.append({"trial":i,"control_alerts":c,"shifted_alerts":s,"delay_within_168":hit[0] if hit else None})
    # First eligible alarm at observation index 191. Exclude detector warmup from opportunity denominator.
    return {"trials":40,"injection_index":504,"shift_added":shift_value,"threshold":threshold,
            "control_alert_count":control_count,"control_alerts_per_1000":1000*control_count/(40*(1008-191)),
            "pre_shift_alert_count":pre_count,"detected_within_168":len(delays),
            "mean_detection_delay":float(np.mean(delays)) if delays else None,
            "median_detection_delay":float(np.median(delays)) if delays else None,"trial_results":rows}
