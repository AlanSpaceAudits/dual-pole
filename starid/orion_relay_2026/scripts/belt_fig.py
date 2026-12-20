import json, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
D=json.load(open("belt_sep.json"))["rows"]; S=json.load(open("belt_sum.json")); BG="#f7f7f4"
COL=dict(zip(["mortlake","mtburnett","ankara","lipje","serramanna","sth","teide","chl","hobbs","landers","hko","mlo"],["#b45309","#d97706","#b91c1c","#be185d","#7e22ce","#3730a3","#1d4ed8","#0e7490","#047857","#4d7c0f","#a16207","#57534e"]))
plt.rcParams.update({"font.family":"DejaVu Sans","font.size":13}); fig,ax=plt.subplots(1,2,figsize=(16,7.6),dpi=120,facecolor=BG); fig.subplots_adjust(left=.06,right=.985,top=.80,bottom=.2,wspace=.18)
for n,c in COL.items():
    for id_ in ([n,"mortlake16"] if n=="mortlake" else [n]):
        R=np.array([[np.nan if v is None else v for v in r] for r in D[id_]],float); h=np.floor(R[:,0]*2)/2; X=[];A=[];P=[]
        for b in np.unique(h):
            q=(h==b)&np.isfinite(R[:,13])
            if q.sum()>=8: X.append(b+.25); A.append(np.median(R[q,13])); P.append(np.median(R[q,15]))
        ax[0].plot(X,A,"o",ms=5,color=c,label=S["names"][n] if id_==n else None); ax[1].plot(X,P,"o",ms=5,color=c)
ax[0].axhline(2.735,color="#333",lw=2); ax[0].set(ylim=(2.5,3.0),ylabel="Angle, degrees"); ax[1].set(ylim=(0,75),ylabel="Pixels in the camera's own picture")
for a,t,s in ((ax[0],"Angle","Measured with each camera's lens model; black line: catalogue, 2.735°"),(ax[1],"Pixels","The same pair as it falls on each picture")):
    a.set_facecolor(BG); a.grid(color="#ddd",lw=.8); a.set_axisbelow(True); [a.spines[k].set_visible(False) for k in ("top","right")]; a.set_xticks([12,18,24,30,36],["15 Dec 12:00","18:00","16 Dec 00:00","06:00","12:00"]); a.set_xlim(11,36.6); a.text(0,1.07,t,transform=a.transAxes,fontsize=18,weight="bold"); a.text(0,1.02,s,transform=a.transAxes,color="#444")
fig.legend(*ax[0].get_legend_handles_labels(),loc="lower center",ncol=6,frameon=False,markerscale=1.6,fontsize=11,bbox_to_anchor=(.52,.02)); fig.text(.02,.93,"The ends of Orion's belt, Alnitak to Mintaka, through the night on 12 cameras",fontsize=22,weight="bold"); fig.text(.02,.885,"Each dot: the median of one half hour. The lens models are fitted with other stars, not Orion.",fontsize=14,color="#444")
fig.savefig("data/beltfig.png")
