# a detection counts only if the camera measures well at that moment: belt and Orion misses within 6 minutes have a median under 40 km, at least half of the tries succeed or the misses stay under 25 km, and its own miss is under 70 km
import json, glob, numpy as np
f=lambda h:f"{15+int(h//24)} {int(h%24):02d}:{int(h*60%60):02d}"
G={}
for p in glob.glob("rawm/dense_*_[012].json"): G.setdefault(p.split("dense_")[1].rsplit("_",1)[0],[]).append(p)
for n,ps in sorted(G.items()):
    A=[json.load(open(p)) for p in ps]; h=np.array([q[0] for d in A for v in d["stars"].values() for q in v]); k=np.array([q[9] for d in A for v in d["stars"].values() for q in v]); t=np.array([x for d in A for v in d["tried"].values() for x in v])
    def ok(x): w=np.abs(h-x)<.1; m=np.median(k[w]) if w.sum()>2 else 999; return m<40 and (w.sum()/max(1,(np.abs(t-x)<.1).sum())>=.5 or m<25)
    cache={}; good=lambda q: q[9]<70 and cache.setdefault(round(q[0],3),ok(q[0])); a=b=0; lost=[]
    for p,d in zip(ps,A):
        for s,v in d["stars"].items(): g=[q for q in v if good(q)]; a+=len(v); b+=len(g); lost+=[q[0] for q in v if not good(q)]; d["stars"][s]=g
        json.dump(d,open(p.replace("rawm/",""),"w"))
    m=json.load(open(f"rawm/meas_{n}.json")); c=sum(map(len,m["stars"].values())); m["stars"]={s:[q for q in v if good(q)] for s,v in m["stars"].items()}; json.dump(m,open(f"meas_{n}.json","w"))
    B=sorted({q[0] for d in A for v in d["stars"].values() for q in v}); print(f"{n:11s} belt {b}/{a} kept; all stars {sum(map(len,m['stars'].values()))}/{c}; belt now {f(B[0])} to {f(B[-1])}; dropped mostly {f(np.percentile(lost,10)) if lost else ''}..{f(np.percentile(lost,90)) if lost else ''}")
