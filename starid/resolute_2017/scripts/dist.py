import json, math, numpy as np, sys, os
H = os.getcwd(); sys.path.insert(0, "presenter_proj_folder"); os.chdir(sys.path[0]); from presenter_proj import proj; os.chdir(H)
J = json.load(open("track.json"))["stars"]; P0 = proj(74.7333, -94.9); NP = proj(90, 0); R = np.pi/180; rows = []
for n, s in J.items():
    for p in s["pts"]:
        la, lo = s["dec"], p[5]; g = math.degrees(math.acos(math.sin(74.7333*R)*math.sin(la*R)+math.cos(74.7333*R)*math.cos(la*R)*math.cos((lo+94.9)*R)))*111.195; rows.append((n, p[2], g, math.dist(P0, proj(la, lo)), p[1]))
h = np.array([r[1] for r in rows]); g = np.array([r[2] for r in rows]); d = np.array([r[3] for r in rows]); nm = np.array([r[0] for r in rows])
print("points", len(h), "globe: 90-h line residual median", round(float(np.median(abs(g-(90-h)*111.195)))), "max", round(float(max(abs(g-(90-h)*111.195)))))
for b in range(10, 80, 10): q = abs(h-b) < .5; print(f"height {b}: n {q.sum()} stars {len(set(nm[q]))} globe {g[q].min():.0f} to {g[q].max():.0f} | sheet {d[q].min():.0f} to {d[q].max():.0f}")
for n in ("Capella", "Vega", "Deneb", "Dubhe", "Alkaid", "Polaris"): la = J[n]["dec"]; q = [math.dist(NP, proj(la, l)) for l in range(-180, 180)]; print(n, "from North Pole: globe", round((90-la)*111.195), "sheet", round(min(q)), "to", round(max(q)), "measured lat spread km", round(J[n]["sd"]*111))
np.savez("dist.npz", h=h, g=g, d=d, nm=nm)
