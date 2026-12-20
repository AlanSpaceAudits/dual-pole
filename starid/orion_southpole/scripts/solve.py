import cv2, numpy as np, re, json, glob, sys
from scipy.ndimage import maximum_filter
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
F = glob.glob("footage/347774393_*.mp4")[0]
src = open("../../../sky-ground-scaling/data/sky.js").read()
S = np.array([s[:6] for s in json.loads(re.search(r"window\.STARS=(\[.*?\]);", src, re.S)[1])], float)
# precess J2000 -> 2019.5 (Meeus 21.2, 21.4)
T = 0.195; D = np.pi / 180; ze = (2306.2181*T+.30188*T*T)/3600*D; z_ = (2306.2181*T+1.09468*T*T)/3600*D; th = (2004.3109*T-.42665*T*T)/3600*D
a0, d0 = S[:, 1]*D, S[:, 2]*D; A = np.cos(d0)*np.sin(a0+ze); B = np.cos(th)*np.cos(d0)*np.cos(a0+ze)-np.sin(th)*np.sin(d0); C = np.sin(th)*np.cos(d0)*np.cos(a0+ze)+np.cos(th)*np.sin(d0)
RA = (np.arctan2(A, B)+z_)/D % 360; DEC = np.arcsin(C)/D; V = S[:, 5]; HIP = S[:, 0].astype(int)
sel = (V < 3.0) & (DEC < -5)
def det(g):
    h = g-cv2.GaussianBlur(g, (0, 0), 5); h = cv2.GaussianBlur(h, (0, 0), 0.9); H, W = g.shape
    yy, xx = np.mgrid[0:H, 0:W]; h[(xx-630)**2+(yy-350)**2 > 338**2] = 0
    mx = maximum_filter(h, 7); y, x = np.where((h == mx) & (h > 5)); v = h[y, x]; o = np.argsort(-v)[:70]; out = []
    for i in o:
        y0, x0 = y[i], x[i]; w = h[y0-2:y0+3, x0-2:x0+3].clip(0); s = w.sum(); gy, gx = np.mgrid[-2:3, -2:3]; out.append((x0+(w*gx).sum()/s, y0+(w*gy).sum()/s, v[i]))
    return np.array(out)
def proj(p, ra, dec, th0, sg):   # cx cy f k tilt-free about the pole (camera looks straight up at the Pole)
    z = (90+dec)*D; r = 2*p[2]*np.sin(z/2)+p[3]*z**3; a = (th0+sg*ra)*D; return np.c_[p[0]+r*np.cos(a), p[1]+r*np.sin(a)]
c = cv2.VideoCapture(F); fps = c.get(cv2.CAP_PROP_FPS); frames = {}
for t in np.arange(12, 158, 4.0):
    c.set(cv2.CAP_PROP_POS_FRAMES, int(t*fps)); ok, f = c.read()
    if ok: frames[t] = det(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32))
ts = sorted(frames); ref = min(ts, key=lambda t: abs(t-92)); d = frames[ref]; tree = cKDTree(d[:, :2]); best = (0,)
for sg in (1, -1):
    for f0 in np.arange(236, 252, 2.0):
        for cx in (620, 626, 632, 638):
            for cy in (344, 350, 356):
                for th0 in np.arange(0, 360, 1.0):
                    q = proj((cx, cy, f0, 0), RA[sel], DEC[sel], th0, sg); dd, _ = tree.query(q, distance_upper_bound=6); n = np.isfinite(dd).sum()
                    if n > best[0]: best = (n, sg, (cx, cy, f0, 0.0), th0)
print("ref", ref, "best", best, "dets", len(d), "stars", sel.sum())
n, sg, p, th0 = best; p = np.array(p, float)
for tol in (8, 5, 3, 3):
    q = proj(p, RA[sel], DEC[sel], th0, sg); dd, j = tree.query(q, distance_upper_bound=tol); ok = np.isfinite(dd)
    fit = least_squares(lambda v: (proj(v[:4], RA[sel][ok], DEC[sel][ok], v[4], sg)-d[j[ok], :2]).ravel(), [*p, th0], loss="soft_l1"); p, th0 = fit.x[:4], fit.x[4]
print("camera cx cy f k", p.round(2), "theta", round(th0, 2), "matched", ok.sum(), "rms px", round(float(np.sqrt(np.mean(dd[ok]**2))), 2))
res = []; prev = th0
for seq in (sorted([t for t in ts if t >= ref]), sorted([t for t in ts if t < ref], reverse=True)):
    cur = th0
    for t in seq:
        dt = frames[t]
        if len(dt) < 8: continue
        tr = cKDTree(dt[:, :2]); b = (0, 0)
        for g in np.arange(cur-30, cur+30, 0.5):
            x, _ = tr.query(proj(p, RA[sel], DEC[sel], g, sg), distance_upper_bound=4); m = np.isfinite(x).sum()
            if m > b[0]: b = (m, g)
        x, j = tr.query(proj(p, RA[sel], DEC[sel], b[1], sg), distance_upper_bound=4); ok = np.isfinite(x)
        if ok.sum() < 8: continue
        g = least_squares(lambda v: (proj(p, RA[sel][ok], DEC[sel][ok], v[0], sg)-dt[j[ok], :2]).ravel(), [b[1]], loss="soft_l1").x[0]; cur = g; res.append((t, g, int(ok.sum())))
res.sort(); np.save("work/theta.npy", np.array(res))
t, g, m = np.array(res).T; s = np.polyfit(t, g, 1); print("rate", s[0].round(4), "deg per video s; resid rms", np.std(g-np.polyval(s, t)).round(3), "deg; span", (g[-1]-g[0]).round(1), "deg from", t[0], "to", t[-1], "s; matches median", np.median(m))
json.dump(dict(p=p.tolist(), sg=int(sg), rate=s[0], th=s[1]), open("work/sol.json", "w"))
