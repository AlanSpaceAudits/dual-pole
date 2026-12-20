exec(open("data/base.py").read()); J = json.load(open(f"data/{W}.json")); p = np.array(J["p"])
from astropy.coordinates import get_body, EarthLocation, SkyCoord, TETE; from astropy.time import Time; import astropy.units as u
ST = .12; gr, gd = np.meshgrid(np.arange(0, 360, ST), np.arange(-30, -5, ST)); c = cv2.VideoCapture(F); fps = c.get(cv2.CAP_PROP_FPS); acc = np.zeros(gr.shape); cnt = acc.copy()
for t in np.linspace(K["t0"]+1, K["t1"]-1, 60):
    c.set(cv2.CAP_PROP_POS_FRAMES, int(t*fps)); g = cv2.cvtColor(c.read()[1], cv2.COLOR_BGR2GRAY).astype(np.float32); h = g-cv2.GaussianBlur(g, (0, 0), 4*SC0); X, Y, _ = P(p, t, gr, gd); v = cv2.remap(h, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_LINEAR); ok = np.abs(v) < 250; acc[ok] += v[ok]; cnt[ok] += 1
m = cv2.GaussianBlur((acc/np.maximum(cnt, 1)).astype(np.float32), (0, 0), 1.5); mx = maximum_filter(m, 15); y, x = np.where((m == mx) & (m > 25)); o = np.argsort(-m[y, x])[:40]; un = []
for a, b in zip(y[o], x[o]):
    if not (4 < a < m.shape[0]-5 and 4 < b < m.shape[1]-5): continue
    w = m[a-3:a+4, b-3:b+4].clip(0); gy, gx = np.mgrid[-3:4, -3:4]; r, d = gr[0, b]+(w*gx).sum()/w.sum()*ST, gd[a, 0]+(w*gy).sum()/w.sum()*ST; q = np.hypot((RA-r+180) % 360-180, DEC-d); near = np.min(q[V < 4.2])
    if near > .6: un.append((float(r), float(d), float(m[a, b])))
print(W, "bright spots that are not stars:", [tuple(np.round(q, 2)) for q in un[:6]])
yr = int(K["yr"]); T0_ = Time(f"{yr}-04-25T12:00:00"); days = np.arange(0, 100, .5); tt = T0_+days*u.day; loc = EarthLocation(lat=-89.99*u.deg, lon=0*u.deg, height=2835*u.m); pos = {}
for b in ("mars", "jupiter", "saturn"): s = get_body(b, tt).transform_to(TETE(obstime=tt)); pos[b] = (s.ra.deg, s.dec.deg)
best = []
for i in range(len(days)):
    e = []
    for b in pos:
        r, d = pos[b][0][i], pos[b][1][i]
        if d > -6: continue
        e.append(min(np.hypot(((r-a+180) % 360-180)*np.cos(d*D), d-z) for a, z, _ in un[:8]) if un else 9)
    best.append(np.sqrt(np.mean(np.square(e))) if e else 9)
k = int(np.argmin(best)); lo = [j for j in range(len(days)) if best[j] < best[k]+.05]; mo = get_body("moon", tt[k]).transform_to(TETE(obstime=tt[k])); su = get_body("sun", tt[k]).transform_to(TETE(obstime=tt[k]))
print(f"{W} date from the planets: {tt[k].iso[:10]} (miss {best[k]:.2f} deg; within 0.05: {tt[lo[0]].iso[:10]} to {tt[lo[-1]].iso[:10]}) moon dec {mo.dec.deg:.0f} sun dec {su.dec.deg:.1f}", {b: (round(float(pos[b][0][k]), 2), round(float(pos[b][1][k]), 2)) for b in pos})
