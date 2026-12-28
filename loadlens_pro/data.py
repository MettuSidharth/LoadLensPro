"""Strict hourly aggregation and official reproducible source preparation."""
from pathlib import Path
import argparse, hashlib, json
from urllib.request import urlopen
from zipfile import ZipFile
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 "appliance_be":{"url":"https://archive.ics.uci.edu/static/public/374/appliances+energy+prediction.zip",
  "sha256":"2fccf354445d886e7917620b0195db1f3e3e34d5a067a93b844694a4c561255a",
  "member":"energydata_complete.csv","description":"Belgium appliance energy Wh (2016)","samples_per_hour":6},
 "whole_home_fr":{"url":"https://archive.ics.uci.edu/static/public/235/individual+household+electric+power+consumption.zip",
  "sha256":"9f84b46ade8a2d8e1286ec4b2b6c2987a45a755c59f263be3b3b3d10dfbda3ff",
  "member":"household_power_consumption.txt","description":"France whole-home active energy Wh (2006–2010)","samples_per_hour":60},
}

def strict_hourly(timestamp,values,minutes):
    """Wh values at fixed sample cadence. Complete, valid unique samples only."""
    idx=pd.DatetimeIndex(pd.to_datetime(timestamp,errors="raise"))
    if not len(idx):raise ValueError("No readings")
    if idx.has_duplicates:raise ValueError("Duplicate source timestamps")
    if ((idx.minute%minutes!=0)|(idx.second!=0)|(idx.microsecond!=0)|(idx.nanosecond!=0)).any():
        raise ValueError("Off-grid source timestamps")
    a=pd.to_numeric(pd.Series(values),errors="coerce").to_numpy(dtype=float,copy=True)
    if len(a)!=len(idx):raise ValueError("Timestamp/value size mismatch")
    a[~np.isfinite(a)|(a<0)]=np.nan
    s=pd.Series(a,index=idx).sort_index()
    counts=s.resample("h").count();total=s.resample("h").sum(min_count=60//minutes)
    hourly=total.where(counts==60//minutes).rename("wh")
    return hourly,{"source_rows":len(s),"invalid_readings":int(s.isna().sum()),
                   "source_start":idx.min().isoformat(),"source_end":idx.max().isoformat(),
                   "hour_slots":len(hourly),"valid_hours":int(hourly.notna().sum()),
                   "missing_hours":int(hourly.isna().sum())}

def minute_kw_to_wh(power):
    """Each minute-averaged kW reading represents kW × 1000/60 Wh."""
    return pd.to_numeric(pd.Series(power),errors="coerce")*(1000/60)

def parse_archive(path,dataset):
    config=SOURCES[dataset];actual=hashlib.sha256(Path(path).read_bytes()).hexdigest()
    if actual!=config["sha256"]:raise ValueError("Official source archive digest mismatch")
    with ZipFile(path) as z:
        with z.open(config["member"]) as f:
            if dataset=="appliance_be":
                d=pd.read_csv(f,usecols=["date","Appliances"])
                h,meta=strict_hourly(d.date,d.Appliances,10)
            else:
                d=pd.read_csv(f,sep=";",usecols=["Date","Time","Global_active_power"],na_values=["?"],dtype={"Date":str,"Time":str,"Global_active_power":"float64"})
                ts=pd.to_datetime(d.Date+" "+d.Time,format="%d/%m/%Y %H:%M:%S",errors="raise")
                h,meta=strict_hourly(ts,minute_kw_to_wh(d.Global_active_power),1)
    return h,meta

def download_pinned(dataset,destination):
    cfg=SOURCES[dataset]
    with urlopen(cfg["url"],timeout=180) as r, open(destination,"wb") as w:
        count=0
        while chunk:=r.read(1024*1024):
            count+=len(chunk)
            if count>40*1024*1024:raise ValueError("source download exceeds limit")
            w.write(chunk)

def prepare(dataset,source,out):
    h,meta=parse_archive(source,dataset)
    h.rename_axis("time").to_csv(out,compression={"method":"gzip","mtime":0},float_format="%.8f")
    return {**meta,**SOURCES[dataset],"hourly_sha256":hashlib.sha256(out.read_bytes()).hexdigest()}

def load_hourly(dataset):
    p=ROOT/"data"/f"{dataset}.csv.gz"
    x=pd.read_csv(p,parse_dates=["time"]).set_index("time")["wh"]
    if x.index.has_duplicates or not x.index.is_monotonic_increasing:raise ValueError("invalid time index")
    return x.asfreq("h")

def main():
    p=argparse.ArgumentParser();p.add_argument("--appliance-source",type=Path);p.add_argument("--whole-home-source",type=Path);args=p.parse_args()
    metas={}
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        for dataset,explicit in (("appliance_be",args.appliance_source),("whole_home_fr",args.whole_home_source)):
            src=explicit or Path(tmp)/f"{dataset}.zip"
            if not explicit:download_pinned(dataset,src)
            metas[dataset]=prepare(dataset,src,ROOT/"data"/f"{dataset}.csv.gz")
            print(dataset,metas[dataset],flush=True)
    (ROOT/"data/provenance.json").write_text(json.dumps(metas,indent=2)+"\n")
if __name__=="__main__":main()
