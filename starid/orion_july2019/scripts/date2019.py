exec(open("common.py").read())
import cv2, numpy as np
from scipy.ndimage import maximum_filter
from astropy.coordinates import get_body, TETE; from astropy.time import Time; import astropy.units as u
ST=.12; gr,gd=np.meshgrid(np.arange(0,360,ST),np.arange(-30,-3,ST)); c=cv2.VideoCapture(F); fps=c.get(cv2.CAP_PROP_FPS); acc=np.zeros(gr.shape); cnt=acc.copy()
for t in np.linspace(T0+1,T1-1,70):
    c.set(cv2.CAP_PROP_POS_FRAMES,int(t*fps)); ok,f=c.read()
    if not ok: continue
    g=cv2.cvtColor(f,cv2.COLOR_BGR2GRAY).astype(np.float32); h=g-cv2.GaussianBlur(g,(0,0),4)
    X,Y=proj(t,gr,gd-refr(-gd)); v=cv2.remap(h,X.astype(np.float32),Y.astype(np.float32),cv2.INTER_LINEAR,borderValue=np.nan); ok=np.isfinite(v); acc[ok]+=v[ok]; cnt[ok]+=1
m=cv2.GaussianBlur((acc/np.maximum(cnt,1)).astype(np.float32),(0,0),1.5); mx=maximum_filter(m,15); y,x=np.where((m==mx)&(m>np.percentile(m,99.9))); o=np.argsort(-m[y,x])[:60]; un=[]
for a,b in zip(y[o],x[o]):
    r,d=gr[0,b],gd[a,0]; near=np.min(np.hypot(((RA-r+180)%360-180)*np.cos(np.radians(d)),DEC-d)[V<4.6])
    if near>.6: un.append((float(r),float(d),float(m[a,b])))
print("bright spots that are not stars:",[tuple(np.round(q,2)) for q in un[:8]])
tt=Time("2019-04-01T12:00:00")+np.arange(0,160,.5)*u.day; pos={b:get_body(b,tt).transform_to(TETE(obstime=tt)) for b in ("mars","jupiter","saturn","venus")}
best=[]
for i in range(len(tt)):
    e=[]
    for b,s in pos.items():
        r,d=s.ra.deg[i],s.dec.deg[i]
        if d>-4 or d<-30: continue
        e.append(min(np.hypot(((r-a+180)%360-180)*np.cos(np.radians(d)),d-z) for a,z,_ in un[:10]) if un else 9)
    best.append(np.sqrt(np.mean(np.square(e))) if e else 9)
k=int(np.argmin(best)); lo=[j for j in range(len(tt)) if best[j]<best[k]+.05]
print("date:",tt[k].iso[:10],"miss",round(best[k],2),"range",tt[lo[0]].iso[:10],tt[lo[-1]].iso[:10],{b:(round(float(s.ra.deg[k]),2),round(float(s.dec.deg[k]),2)) for b,s in pos.items()})
