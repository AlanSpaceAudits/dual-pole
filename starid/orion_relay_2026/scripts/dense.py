# Orion and Sirius, left out of every lens fit: height, bearing and ground point from each camera
from cam import *
n = sys.argv[1]; J = json.load(open(f"fit_{n}.json")); p, s = np.array(J["p"]), J["s"]; c = Cam(n); N = {"Alnitak": 26727, "Alnilam": 26311, "Mintaka": 25930}; A_, B_ = int(sys.argv[2]), int(sys.argv[3])
az = np.radians(np.arange(0, 360, 1.)); out = {k: [] for k in N}; step = 3 if n == "serramanna" else 1; wrong = [0, 0]
A0, E0 = np.meshgrid(np.arange(0, 360, 4.), np.arange(3, 90, 2.)); TX, TY = P(p, A0.ravel(), E0.ravel(), s); tr = cKDTree(np.c_[TX, TY]); A0, E0 = A0.ravel(), E0.ravel()
def inv(x, y):
    i = tr.query([x, y])[1]; f = lambda q: [P(p, q[0]/np.cos(q[1]*D) if 0 else q[0], q[1], s)[0]-x, P(p, q[0], q[1], s)[1]-y]; r = least_squares(f, [A0[i], E0[i]], x_scale=[1/max(.1, np.cos(E0[i]*D)), 1]); return r.x
def true(e): return e-.97/np.tan(np.radians(e+7.31/(e+4.4)))/60
def gp(h, a, e):
    e = true(e); la = np.arcsin(np.sin(c.la*D)*np.sin(e*D)+np.cos(c.la*D)*np.cos(e*D)*np.cos(a*D)); lo = c.lo*D+np.arctan2(np.sin(a*D)*np.cos(e*D)*np.cos(c.la*D), np.sin(e*D)-np.sin(c.la*D)*np.sin(la)); return la/D, (lo/D+180) % 360-180
for i in range(A_*step, len(c.fs), step*B_):
    g = c.img(i)
    if g is None: continue
    t = c.fs[i][0]; _, h = c.det(g); v = h[h != 0]; sd = 1.48*np.median(np.abs(v))+.3
    for k, hp in N.items():
        j = np.where(HIP == hp)[0]; a, e = [float(q[0]) for q in azel(t, RA[j], DE[j], c.la, c.lo)]
        if e < 4: continue
        x, y = [float(q) for q in P(p, np.array(a), np.array(e), s)]; x0, y0 = int(round(x)), int(round(y)); r = 4
        if not (9 < x0 < h.shape[1]-9 and 9 < y0 < h.shape[0]-9): continue
        b = h[y0-r:y0+r+1, x0-r:x0+r+1]; u = np.unravel_index(b.argmax(), b.shape); out[k].append([t, 0, a, e]+[0]*7)
        if b[u] < 7*sd: continue
        y1, x1 = y0-r+u[0], x0-r+u[1]; w = h[y1-3:y1+4, x1-3:x1+4].clip(0); gy, gx = np.mgrid[-3:4, -3:4]; xm, ym = x1+(gx*w).sum()/w.sum(), y1+(gy*w).sum()/w.sum(); am, em = inv(xm, ym); la, lo = gp(t, am, em); lc = (RA[j][0]-gmst(t)+180) % 360-180; km = np.degrees(np.arccos(np.clip(np.sin(la*D)*np.sin(DE[j][0]*D)+np.cos(la*D)*np.cos(DE[j][0]*D)*np.cos((lo-lc)*D), -1, 1)))*111.195
        out[k][-1] = [t, 1, a, e, float(am % 360), float(em), la, lo, lc, float(km), float(b[u]/sd)]
json.dump(dict(stars={k: [q for q in v if q[1]] for k, v in out.items()}, tried={k: [q[0] for q in v] for k, v in out.items()}), open(f"dense_{n}_{A_}.json", "w")); print(n, A_, len(out["Alnilam"]), sum(q[1] for q in out["Alnilam"])); sys.exit()
print(f"{n:10s} Orion+Sirius seen {len(allk)} times, ground point off median {np.median([q[9] for q in allk]) if allk else -1:.0f} km | " + " ".join(f"{k} {len(r[k])}/{len(out[k])}" for k in ("Rigel", "Alnilam", "Sirius")) + (f" | Rigel {r['Rigel'][0][0]:.1f}-{r['Rigel'][-1][0]:.1f} h lat {np.median([q[6] for q in r['Rigel']]):.2f}" if r["Rigel"] else "") + (f" | Alnilam {r['Alnilam'][0][0]:.1f}-{r['Alnilam'][-1][0]:.1f} h lat {np.median([q[6] for q in r['Alnilam']]):.2f}" if r["Alnilam"] else "")); json.dump(dict(stars=r, tried={k: len(v) for k, v in out.items()}), open(f"meas_{n}.json", "w"))
