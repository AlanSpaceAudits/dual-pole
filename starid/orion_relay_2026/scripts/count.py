import json, glob, numpy as np
f=lambda h:f"{15+int(h//24)} Dec {int(h%24):02d}:{int(h*60%60):02d}:{int(h*3600%60):02d}"
D={}
for p in glob.glob("data/dense_*_[012].json"):
    n=p.split("dense_")[1].rsplit("_",1)[0]; d=json.load(open(p))["stars"]; D.setdefault(n,set()).update(q[0] for k in d for q in d[k])
S=np.array(sorted(x for n in D for x in D[n] if 11.2<=x<=36.2)); g=np.diff(S)*3600; print(len(S),"frames with the belt in 25 h; median",round(float(np.median(g)),1),"s between them; longest",round(float(g.max()),1),"s")
for s in (30,60,75,90,120,180): print(f"spaces over {s} s: {(g>s).sum()}")
for i in np.argsort(-g)[:6]: print(round(float(g[i]),1),"s",f(S[i]),"to",f(S[i+1]),[n for n in D if S[i] in D[n]],[n for n in D if S[i+1] in D[n]])
c=np.array([sum(1 for n in D if np.abs(np.array(sorted(D[n]))-h).min()<.03) for h in np.arange(11.2,36.2,1/60)]); print("cameras on the belt, minutes by count:",{int(k):int((c==k).sum()) for k in np.unique(c)})
one=[f(11.2+i/60)[:-3] for i in np.where(c<=1)[0]]; print("one camera only:",one[:1],one[-1:],len(one))
