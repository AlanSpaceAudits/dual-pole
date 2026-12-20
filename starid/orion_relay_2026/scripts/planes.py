import json, math, numpy as np
F=json.load(open("../../../flights/flights_adsb_data.json"))["flights"]; R=[]
for f in F:
    a,b=f["airport_origin"],f["airport_destination"]; p=[math.radians(x) for x in (a["lat"],a["lon"],b["lat"],b["lon"])]; w=math.degrees(math.acos(math.sin(p[0])*math.sin(p[2])+math.cos(p[0])*math.cos(p[2])*math.cos(p[1]-p[3]))); v=f["gs_cruise_median_kmh"]; h=f["airborne_min"]/60; R.append((w,v*h*360/w,f["route"],f["callsign"],v,h,abs(a["lon"]-b["lon"])%360,f["date_utc"]))
for r in R:
    if r[2]=="BNE-DFW": print([round(x,2) if isinstance(x,float) else x for x in r])
w=np.array([r[0] for r in R]); c=np.array([r[1] for r in R])
for a,b in ((0,60),(60,80),(80,105),(105,140)): k=(w>=a)&(w<b); print(f"{a}-{b} deg: {k.sum()} flights, C {np.median(c[k]) if k.any() else 0:.0f}")
pair={}
for r in R: pair.setdefault("-".join(sorted(r[2].split("-"))),{}).setdefault(r[2],[]).append(r[1])
m=[np.mean([np.median(x) for x in v.values()]) for v in pair.values() if len(v)==2]; print("routes flown both ways",len(m),"mean of the two directions, median C",round(np.median(m)),np.percentile(m,[25,75]).round())
