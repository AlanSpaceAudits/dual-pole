# heights with the lens axis taken as straight up: the tilt found from the stars is removed, so no position on a globe sets the vertical
from cam import *
import math
H0=os.getcwd(); sys.path.insert(0,"presenter_proj_folder"); os.chdir(sys.path[0]); from presenter_proj import proj; os.chdir(H0)
ID=dict(Rigel=24436,Saiph=27366,Alnitak=26727,Alnilam=26311,Mintaka=25930,Bellatrix=25336,Betelgeuse=27989,Sirius=32349)
gc=lambda a,b,c,d: math.degrees(math.acos(max(-1,min(1,math.sin(a*D)*math.sin(c*D)+math.cos(a*D)*math.cos(c*D)*math.cos((b-d)*D)))))*111.195
def bare(p,x,y):
    z=np.linspace(0,2,6000); r=p[2]*(z+p[3]*z**3+p[8]*z**5); n=int(r.argmax())+1; h=90-np.degrees(np.interp(np.hypot((x-p[0])/p[7],y-p[1]),r[:n],z[:n])); return h-.97/np.tan(np.radians(np.maximum(h,1)+7.31/(np.maximum(h,1)+4.4)))/60
out={"relay":[],"resolute":[]}; tilt={}
for n in C:
    if not os.path.exists(f"meas_{n}.json"): continue
    J=json.load(open(f"fit_{n}.json")); p,s=np.array(J["p"]),J["s"]; tilt[n]=round(float(np.degrees(np.hypot(p[4],p[5]))),1)
    for k,v in json.load(open(f"meas_{n}.json"))["stars"].items():
        if not v: continue
        q=np.array(v); x,y=P(p,q[:,4],q[:,5],s); h=bare(p,x,y); de=DE[HIP==ID[k]][0]
        for hh,lo in zip(h,q[:,8]): out["relay"].append([n.replace("16",""),k,float(hh),gc(*C[n][:2],de,lo)/1000,math.dist(proj(*C[n][:2]),proj(de,lo))/1000])
S_=json.load(open("data/track.json"))["stars"]; Q=np.array([q for v in S_.values() for q in v["pts"]]); e=Q[:,2]; ea=e+1.02/np.tan(np.radians(e+10.3/(e+5.11)))/60; best=None
for s in (1,-1):
    for th0 in range(0,360,45):
        r=least_squares(lambda p:np.concatenate(P(p,Q[:,1],ea,s))-np.r_[Q[:,7],Q[:,8]],[256,256,150,0,0,0,th0,1,0],x_scale=[1,1,1,.01,.01,.01,1,.01,.001],loss="soft_l1")
        if best is None or r.cost<best[0]: best=(r.cost,r.x,s)
p=best[1]; tilt["resolute"]=round(float(np.degrees(np.hypot(p[4],p[5]))),1); print("resolute fit rms px",np.sqrt(2*np.mean(best[2]*0+(np.concatenate(P(p,Q[:,1],ea,best[2]))-np.r_[Q[:,7],Q[:,8]])**2)).round(2))
BJ=[]
for k,v in S_.items():
    q=np.array(v["pts"]); h=bare(p,q[:,7],q[:,8])
    BJ+=[[k,round(float(lo),3),float(hh)] for hh,lo in zip(h,q[:,5])]
    for hh,lo in zip(h,q[:,5]): out["resolute"].append(["resolute",k,float(hh),gc(74.7333,-94.9,v["dec"],lo)/1000,math.dist(proj(74.7333,-94.9),proj(v["dec"],lo))/1000])
print("tilt",tilt); T={}
for w,O in out.items():
    h=np.array([o[2] for o in O]); g=np.array([o[3] for o in O])*1000; d=np.array([o[4] for o in O])*1000; er=np.abs(h-(90-g/111.195)); T[w]=dict(n=len(O),med=float(np.median(er)),worst=float(er.max()),rows={}); print(w,len(O),"height off median",np.median(er).round(2),"worst",er.max().round(2))
    for b in (20,30,40,50,60): k=np.abs(h-b)<.5; T[w]["rows"][b]=[len({o[0 if w=="relay" else 1] for o,z in zip(O,k) if z}),int(k.sum())]+[int(round(x)) for x in (g[k].min(),g[k].max(),d[k].min(),d[k].max())]; print(b,T[w]["rows"][b])
json.dump(dict(out=out,T=T,tilt=tilt),open("level.json","w"))

json.dump(BJ,open("data/bare.json","w"))
