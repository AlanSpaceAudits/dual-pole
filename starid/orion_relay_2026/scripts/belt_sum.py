import json, numpy as np
D=json.load(open("belt_sep.json")); R=D["rows"]; P=D["pairs"]; NM=dict(mortlake="Mortlake, Australia (two nights)",mtburnett="Mount Burnett, Australia",ankara="Beypazarı, Türkiye",lipje="Malo Lipje, Slovenia",serramanna="Serramanna, Italy",sth="Sutherland, South Africa",teide="Tenerife, Spain",chl="El Sauce, Chile",hobbs="Wisconsin, United States",landers="California, United States",hko="Haleakala, Hawaii",mlo="Mauna Loa, Hawaii")
T={}; AL={j:[] for j in range(3)}; HR={j:[] for j in range(3)}
for n in NM:
    rows=R[n]+(R["mortlake16"] if n=="mortlake" else []); A=np.array([[np.nan if v is None else v for v in r] for r in rows],float); T[n]={}
    for j in range(3):
        m,c,px=A[:,7+3*j],A[:,8+3*j],A[:,9+3*j]; k=np.isfinite(m); h=np.floor(A[:,0]*2)/2; hm=[]
        for b in np.unique(h[k]):
            q=k&(h==b)
            if q.sum()>=8: hm.append((np.median(m[q]),np.median(c[q])))
        hm=np.array(hm); AL[j]+=list(m[k]-c[k]); HR[j]+=list(hm[:,0]-hm[:,1])
        T[n][P[j]]=dict(n=int(k.sum()),med=round(float(np.median(m[k])),3),cat=round(float(np.median(c[k])),3),hmin=round(float(hm[:,0].min()),3),hmax=round(float(hm[:,0].max()),3),nh=len(hm),pxmin=round(float(px[k].min()),1),pxmax=round(float(px[k].max()),1))
for j in range(3):
    a,h=np.array(AL[j]),np.array(HR[j]); print(P[j],"frames",len(a),"median diff %+.3f, 95%% of frames within %.3f; half-hour medians: %d, all within %.3f, 95%% within %.3f"%(np.median(a),np.percentile(abs(a),95),len(h),abs(h).max(),np.percentile(abs(h),95)))
for n in NM: print(f"{n:11s}"," | ".join(f"{k[:4]}-{k.split('-')[1][:4]} {v['med']:.3f} (cat {v['cat']:.3f}) halfhr {v['hmin']:.3f}-{v['hmax']:.3f} px {v['pxmin']}-{v['pxmax']}" for k,v in T[n].items()))
json.dump(dict(cams=T,names=NM,pairs=P,catalogue={P[0]:1.356,P[1]:1.386,P[2]:2.735}),open("belt_sum.json","w"))
