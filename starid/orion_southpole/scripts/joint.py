import cv2, numpy as np, re, json, glob
from scipy.ndimage import maximum_filter
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
exec(open("work/solve.py").read().split("def det(g):")[0].split("F = glob")[0])
src0 = open("work/solve.py").read(); i = src0.index("F = glob"); j = src0.index("sel = "); exec(src0[i:j])
sol = json.load(open("work/sol.json")); sg = sol["sg"]
c = cv2.VideoCapture(F); fps = c.get(cv2.CAP_PROP_FPS)
def grab(t):
    c.set(cv2.CAP_PROP_POS_FRAMES, int(t*fps)-1); a = []
    for _ in range(3):
        ok, f = c.read()
        if ok: a.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32))
    return np.mean(a, 0)
ts = np.arange(14, 160, 3.0); G = [grab(t) for t in ts]; G = [g for g in G]; HP = [g-cv2.GaussianBlur(g, (0, 0), 4) for g in G]
stat = np.median(HP, 0); H, W = G[0].shape; yy, xx = np.mgrid[0:H, 0:W]; disk = (xx-630)**2+(yy-350)**2 < 340**2
DT = []
for h in HP:
    h = cv2.GaussianBlur(h-stat, (0, 0), 1.0); h[~disk] = 0; s = 1.4826*np.median(np.abs(h[disk])); mx = maximum_filter(h, 5); y, x = np.where((h == mx) & (h > 6*s)); v = h[y, x]; o = np.argsort(-v)[:140]; out = []
    for q in o:
        y0, x0 = y[q], x[q]
        if not (3 < x0 < W-4 and 3 < y0 < H-4): continue
        w = h[y0-2:y0+3, x0-2:x0+3].clip(0); ss = w.sum(); gy, gx = np.mgrid[-2:3, -2:3]; out.append((x0+(w*gx).sum()/ss, y0+(w*gy).sum()/ss))
    DT.append(np.array(out))
sel = (V < 3.3) & (DEC < -4); ra, de = RA[sel]*D, DEC[sel]*D
def proj(p, t, ra=ra, de=de):  # p: cx cy f k ex ey th0 rate ; star direction about the pole, then camera tilt ex ey (rad)
    a = p[6]*D+p[7]*D*t+sg*ra; z = np.pi/2+de; v = np.array([np.sin(z)*np.cos(a), np.sin(z)*np.sin(a), np.cos(z)])
    ex, ey = p[4], p[5]; x, y, w = v; x, w = x*np.cos(ex)+w*np.sin(ex), -x*np.sin(ex)+w*np.cos(ex); y, w = y*np.cos(ey)+w*np.sin(ey), -y*np.sin(ey)+w*np.cos(ey)
    zz = np.arccos(np.clip(w, -1, 1)); r = 2*p[2]*np.sin(zz/2)+p[3]*zz**3; n = np.hypot(x, y)+1e-12; return np.c_[p[0]+r*x/n, p[1]+r*y/n], zz
trees = [cKDTree(d) for d in DT]; p = np.array([630, 350, sol["p"][2], sol["p"][3], (sol["p"][0]-630)/235, (sol["p"][1]-350)/235, sol["th"], sol["rate"]], float)
for tol in (10, 7, 5, 3.5, 2.5, 2.0, 2.0):
    M = []
    for k, t in enumerate(ts):
        q, zz = proj(p, t); dd, j = trees[k].query(q, distance_upper_bound=tol); ok = np.isfinite(dd) & (zz < 86*D); M.append((t, np.where(ok)[0], DT[k][j[ok]]))
    def f(p):
        return np.concatenate([(proj(p, t, ra[i], de[i])[0]-d).ravel() for t, i, d in M if len(i)])
    p = least_squares(f, p, x_scale=[1, 1, 1, 1, .01, .01, 1, .01], loss="soft_l1").x; nm = sum(len(i) for _, i, _ in M); rms = np.sqrt(np.mean(f(p)**2)*2)
    print("tol", tol, "pairs", nm, "rms px", rms.round(2), "rate", p[7].round(4))
# chance level: same fit, sky angle wrong by random amounts
rng = np.random.default_rng(1); wrong = []
for _ in range(40):
    q = p.copy(); q[6] += rng.uniform(15, 345); n = 0
    for k, t in enumerate(ts):
        a, zz = proj(q, t); dd, _ = trees[k].query(a, distance_upper_bound=2.0); n += (np.isfinite(dd) & (zz < 86*D)).sum()
    wrong.append(n)
print("params", p.round(4).tolist()); print("chance pairs mean", np.mean(wrong).round(1), "max", max(wrong), "| video span", ts[0], ts[-1], "turn", (p[7]*(ts[-1]-ts[0])).round(1), "deg")
json.dump(dict(p=p.tolist(), sg=sg), open("work/joint.json", "w"))
