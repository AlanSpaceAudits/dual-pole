# angles between the three belt stars in every frame where they are found, from each camera's own lens model (fitted without Orion)
from cam import *
import glob
N={"Alnitak":26727,"Alnilam":26311,"Mintaka":25930}; K=list(N); PAIRS=[(0,1),(1,2),(0,2)]; F=json.load(open("films.json"))
def vec(a,e): a,e=np.radians(a),np.radians(e); return np.array([np.cos(e)*np.sin(a),np.cos(e)*np.cos(a),np.sin(e)])
def sep(u,v): return float(np.degrees(np.arccos(np.clip(np.dot(u,v),-1,1))))
OUT={}; SUM={}
for n in ["mortlake","mortlake16","mtburnett","ankara","lipje","serramanna","sth","teide","chl","hobbs","landers","hko","mlo"]:
    c=Cam(n); J=json.load(open(f"fit_{n}.json")); p,s=np.array(J["p"]),J["s"]; fw,fh=F[n]["w"],F[n]["h"]; fr={}
    for f in glob.glob(f"dense_{n}_[012].json"):
        d=json.load(open(f))["stars"]
        for k,v in d.items():
            for q in v: fr.setdefault(round(q[0],5),{})[K.index(k)]=(q[4],q[5])
    rows=[]
    for t in sorted(fr):
        st=fr[t]
        if len(st)<2: continue
        ra=np.array([RA[HIP==N[k]][0] for k in K]); de=np.array([DE[HIP==N[k]][0] for k in K]); ca,ce=azel(t,ra,de,c.la,c.lo); cat=[vec(ca[i],ce[i]) for i in range(3)]
        mv={i:vec(*st[i]) for i in st}; px={i:[float(z) for z in P(p,np.array(st[i][0]),np.array(st[i][1]),s)] for i in st}
        row=[round(t,4)]
        for i in range(3): row+= [round(px[i][0]/c.sc/fw,5),round(px[i][1]/c.sc/fh,5)] if i in px else [None,None]
        for a,b in PAIRS:
            if a in mv and b in mv: row+=[round(sep(mv[a],mv[b]),4),round(sep(cat[a],cat[b]),4),round(float(np.hypot(px[a][0]-px[b][0],px[a][1]-px[b][1])/c.sc),1)]
            else: row+=[None,None,None]
        row.append(round(float(np.mean([ce[i] for i in st])),2)); rows.append(row)
    OUT[n]=rows; R=np.array([[np.nan if v is None else v for v in r] for r in rows],float); S={}
    for j,(a,b) in enumerate(PAIRS):
        m,cv,pxl=R[:,7+3*j],R[:,8+3*j],R[:,9+3*j]; k=np.isfinite(m)
        if k.sum()<5: continue
        d=m[k]-cv[k]; S[f"{K[a]}-{K[b]}"]=dict(n=int(k.sum()),meas_min=float(m[k].min()),meas_max=float(m[k].max()),meas_med=float(np.median(m[k])),cat_min=float(cv[k].min()),cat_max=float(cv[k].max()),diff_med=float(np.median(d)),diff_sd=float(np.std(d)),diff_p95=float(np.percentile(np.abs(d),95)),px_min=float(pxl[k].min()),px_max=float(pxl[k].max()),px_ratio=float(pxl[k].max()/pxl[k].min()),alt_min=float(R[k,-1].min()),alt_max=float(R[k,-1].max()))
    SUM[n]=S; a=S.get("Alnitak-Mintaka") or S.get("Alnitak-Alnilam"); print(f"{n:11s} frames {len(rows)}", {k:f"n{v['n']} meas {v['meas_min']:.2f}-{v['meas_max']:.2f} (med {v['meas_med']:.3f}) cat {v['cat_min']:.3f}-{v['cat_max']:.3f} diff {v['diff_med']:+.3f}±{v['diff_sd']:.3f} px {v['px_min']:.1f}-{v['px_max']:.1f} x{v['px_ratio']:.2f} alt {v['alt_min']:.0f}-{v['alt_max']:.0f}" for k,v in S.items()})
json.dump(dict(rows=OUT,summary=SUM,pairs=["Alnitak-Alnilam","Alnilam-Mintaka","Alnitak-Mintaka"],cols="t, x,y Alnitak, x,y Alnilam, x,y Mintaka (fractions of the original film), then per pair: measured deg, catalogue apparent deg, pixels in the original film; mean height"),open("belt_sep.json","w"),separators=(",",":"))
