from cam import *
import math, os
# 1. return time at Mortlake, straight from the pictures: same pixel on night 1 and night 2
from glob import glob
def belt(n):
    J=json.load(open(f"fit_mortlake.json")); p,s=np.array(J["p"]),J["s"]; o=[]
    for f in glob(f"dense_{n}_[012].json"): o+=[(q[0],*[float(v) for v in P(p,np.array(q[4]),np.array(q[5]),s)]) for q in json.load(open(f))["stars"]["Alnilam"]]
    return np.array(sorted(o))
A,B=belt("mortlake"),belt("mortlake16"); R=[]
for t,x,y in B:
    d=np.hypot(A[:,1]-x,A[:,2]-y); i=int(d.argmin())
    if 2<i<len(A)-3:
        k=slice(i-3,i+4); v=np.polyfit(A[k,0],A[k,1],1),np.polyfit(A[k,0],A[k,2],1); vx,vy=v[0][0],v[1][0]; t1=((x-v[0][1])*vx+(y-v[1][1])*vy)/(vx*vx+vy*vy); R.append(t-t1)
R=np.array(R); m=np.median(R); print(f"return to the same pixel: {len(R)} pairs, median {int(m)} h {(m%1)*60:.2f} min, spread {np.std(R)*3600:.0f} s, error of mean {np.std(R)*3600/len(R)**.5:.1f} s")
# 2. circumference from flights: broadcast speed x time over the angle between the airports
d=json.load(open("../../../flights/flights_adsb_data.json")); ap=d["flights"]; print({k:ap[0]["airport_origin"][k] for k in list(ap[0]["airport_origin"])[:8]}); C_=[]; C2=[]
for f in ap:
    a,b=f["airport_origin"],f["airport_destination"]; la1,lo1,la2,lo2=[math.radians(float(a.get(k1) if k1 in a else a.get(k2))) if z else math.radians(float(b.get(k1) if k1 in b else b.get(k2))) for z,k1,k2 in ((1,"lat","latitude"),(1,"lon","longitude"),(0,"lat","latitude"),(0,"lon","longitude"))]
    w=math.degrees(math.acos(math.sin(la1)*math.sin(la2)+math.cos(la1)*math.cos(la2)*math.cos(lo1-lo2))); C_.append(f["gs_mean_kmh"]*f["airborne_min"]/60*360/w); C2.append(f["gs_cruise_median_kmh"]*f["airborne_min"]/60*360/w)
for n,c in (("mean speed",C_),("cruise speed",C2)): print(n,len(c),"flights: circumference median",round(np.median(c)),"middle half",np.percentile(c,[25,75]).round())
# 3. how level the cameras are: tilt found by the star fit, and heights if the lens axis is simply taken as straight up
E=[]; H=[]
for n in C:
    if n=="mortlake16" or not os.path.exists(f"meas_{n}.json"): continue
    J=json.load(open(f"fit_{n}.json")); p,s=np.array(J["p"]),J["s"]; q0=p.copy(); tl=np.degrees(np.hypot(p[4],p[5])); q0[4]=q0[5]=0; e=[]
    S_=json.load(open(f"meas_{n}.json"))["stars"]
    for k in S_:
        for q in S_[k]:
            x,y=P(p,np.array(q[4]),np.array(q[5]),s); r=math.hypot((x-p[0])/p[7],y-p[1]); z=np.linspace(0,2,4000); rr=p[2]*(z+p[3]*z**3+p[8]*z**5); h=90-np.degrees(np.interp(r,rr[:int(rr.argmax())+1],z[:int(rr.argmax())+1])); e.append(h-q[5])
            if abs(h-30)<.5: H.append(math.degrees(math.acos(min(1,math.sin(math.radians(C[n][0]))*math.sin(math.radians(DE[HIP==dict(Rigel=24436,Saiph=27366,Alnitak=26727,Alnilam=26311,Mintaka=25930,Bellatrix=25336,Betelgeuse=27989,Sirius=32349)[k]][0]))+math.cos(math.radians(C[n][0]))*math.cos(math.radians(DE[HIP==dict(Rigel=24436,Saiph=27366,Alnitak=26727,Alnilam=26311,Mintaka=25930,Bellatrix=25336,Betelgeuse=27989,Sirius=32349)[k]][0]))*math.cos(math.radians(C[n][1]-q[8])))))*111.195)
    E+=e; print(f"{n:11s} tilt {tl:.1f} deg; heights without it off by median {np.median(np.abs(e)):.1f}, worst {np.max(np.abs(e)):.1f} deg")
print("all: median",np.median(np.abs(E)).round(2),"| at 30 deg by the bare lens axis, globe distance",round(min(H)),"to",round(max(H)),len(H))
