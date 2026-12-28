"""Optional static evidence figure from computed JSON. Requires matplotlib."""
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]
series=[json.loads((ROOT/"data"/f"{k}_results.json").read_text()) for k in ("appliance_be","whole_home_fr")]
paper="#f4f6f1";ink="#10282d";teal="#08675f";muted="#597174";orange="#c35e36";lime="#a5c96b"
plt.rcParams.update({"font.family":"DejaVu Sans","text.color":ink,"xtick.color":ink,"ytick.color":ink})
fig=plt.figure(figsize=(13.5,9.2),facecolor=paper)
fig.text(.055,.955,"LOADLENS PRO / MEASURED HISTORICAL EVIDENCE",color=teal,size=12,weight="bold")
fig.text(.055,.906,"Adaptation is not a universal win.",size=32,weight="bold",color=ink)
fig.text(.055,.869,"9,159 valid held-out targets · two separate energy series · fixed vs rolling strategies",size=12,color=muted)
names=["Persistence","Fixed ML","Weekly ML","Loss-aware router"]
for i,d in enumerate(series):
    left=.12+i*.46;ax=fig.add_axes([left,.50,.34,.26],facecolor=paper)
    values=[d["point"][k]["mae_wh"] for k in names]
    ratios=np.array(values)/values[0]*100
    ypos=np.arange(4)
    ax.barh(ypos,ratios,color=["#a4b1b2",teal,lime,"#d1a56b"],height=.55)
    ax.invert_yaxis();ax.set_yticks(ypos,names);ax.tick_params(axis="y",length=0)
    ax.axvline(100,color=muted,lw=1,ls="--")
    ax.set_xlim(0,120);ax.set_xticks([0,25,50,75,100]);ax.set_xlabel("MAE relative to persistence (100%)",size=10,color=muted)
    for yy,rr,v in zip(ypos,ratios,values):ax.text(rr+2,yy,f"{v:.1f} Wh",va="center",fontsize=10)
    ax.spines[["top","right","left"]].set_visible(False);ax.grid(axis="x",alpha=.19);ax.set_axisbelow(True)
    fig.text(left,.797,["BELGIUM · APPLIANCE LOAD","FRANCE · WHOLE-HOME LOAD"][i],size=12,weight="bold",color=teal)
    fig.text(left,.774,f"{d['folds']['Test']['labels']:,} valid labels · {'retrospective follow-up' if i==0 else 'newly introduced series'}",size=10,color=muted)

fig.text(.055,.415,"Nominal coverage hides actual-peak failures.",size=20,weight="bold")
fig.text(.055,.385,"Rolling quantile intervals: all observed test hours versus hours with actual energy above the training peak threshold.",size=10.5,color=muted)
for i,d in enumerate(series):
    q=d["interval"]["Rolling quantile"];left=.12+i*.46
    ax=fig.add_axes([left,.145,.34,.19],facecolor=paper)
    v=[100*q["coverage"],100*q["peak_coverage"]]
    ax.barh([0,1],v,color=[teal,orange],height=.47);ax.invert_yaxis();ax.set_yticks([0,1],["All hours","Actual peaks"]);ax.tick_params(axis="y",length=0)
    ax.axvline(90,color=muted,ls="--");ax.set_xlim(0,110);ax.set_xticks([0,25,50,75,100]);ax.set_xlabel("Empirical coverage (%)",size=10,color=muted)
    for j,x in enumerate(v):ax.text(x+2,j,f"{x:.1f}%",va="center",size=10)
    ax.spines[["top","right","left"]].set_visible(False);ax.grid(axis="x",alpha=.2);ax.set_axisbelow(True)
    fig.text(left,.353,f"Mean interval width: {q['mean_width_wh']:,.0f} Wh",size=10.5,weight="bold",color=teal)
fig.text(.055,.07,"Original v1 Belgium holdout adverse MAE remains documented; Pro uses changed folds/loss. No pooled training or future guarantee.",size=9,color=muted)
fig.text(.055,.045,"Sources: Candanedo (2017), UCI 10.24432/C5VC8G; Hebrail & Berard (2006), UCI 10.24432/C58K54 · CC BY 4.0.",size=9,color=muted)
fig.savefig(ROOT/"docs/benchmark.png",dpi=145,facecolor=paper)
