exec(open("data/base.py").read())
src = open("data/fit.py").read(); J = json.load(open(f"data/{W}.json")); p = np.array(J["p"])
# lens fitted again without RA 66 to 108 (Orion and neighbours)
i = src.index("c = cv2"); j = src.index("TR = ["); exec(src[i:j]); TR = [cKDTree(q) for q in DT]; sel = (V < 3.3) & (DEC < -5) & ~((RA > 66) & (RA < 108)); ra, de = RA[sel], DEC[sel]
for tol in (2.5*SC0, 2*SC0, 2*SC0):
    M = []
    for j, t in enumerate(ts): X, Y, z = P(p, t, ra, de); dd, i = TR[j].query(np.c_[X, Y], distance_upper_bound=tol); ok = np.isfinite(dd) & (z < 87*D); M.append((t, np.where(ok)[0], DT[j][i[ok]]))
    fn = lambda q: np.concatenate([(np.c_[P(q, t, ra[i], de[i])[:2]]-d).ravel() for t, i, d in M if len(i)]); p = least_squares(fn, p, x_scale=[1, 1, 1, 1, .01, .01, 1, .01], loss="soft_l1").x
nlo = sum(len(i) for _, i, _ in M); pf = np.array(J["p"]); print(W, "calibration without Orion:", nlo, "matches")
ST = {n: (float(RA[HIP == h][0]), float(DEC[HIP == h][0])) for n, h in {"Rigel": 24436, "Saiph": 27366, "Alnitak": 26727, "Alnilam": 26311, "Sirius": 32349, "Canopus": 30438, "Arneb": 25985, "Nihal": 25606}.items()}
w = np.arange(-1.6, 1.61, 0.08); G = {n: np.meshgrid(r+w/np.cos(d*D), d+w) for n, (r, d) in ST.items()}; gO = np.meshgrid(np.arange(70, 95, .1), np.arange(-13, 2.01, .1)); out = {n: [] for n in ST}; acc = {}; q = 0; live = []; lt = []; good = []
br = (V < 3) & (DEC < -12); c = cv2.VideoCapture(F); n0, n1 = int((K["t0"]-3)*fps), int((K["t1"]+4)*fps); n0 = max(0, n0); c.set(cv2.CAP_PROP_POS_FRAMES, n0); hrs = pf[7]/15.0411; BL = int(round(25/60*1/hrs*fps)); BL -= BL % 2
for k in range(n0, n1):
    ok, f = c.read()
    if not ok: break
    if k % 2: continue
    t = k/fps; g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32); h = g-cv2.GaussianBlur(g, (0, 0), 4*SC0)
    if k % 8 == 0:
        hh = cv2.GaussianBlur(h, (0, 0), .9*SC0); s = 1.48*np.median(np.abs(hh[disk]))+1e-3; v = []
        for off in (0, 11, -13, 37): X, Y, _ = P(np.r_[pf[:6], pf[6]+off, pf[7]], t, RA[br], DEC[br]); v.append(np.mean([hh[int(b)-1:int(b)+3, int(a)-1:int(a)+3].max() > 5*s for a, b in zip(X, Y)]))
        good.append((t, v[0], np.mean(v[1:])))
    if not K["t0"] <= t <= K["t1"]: continue
    X, Y, _ = P(pf, t, *gO); v = cv2.remap(cv2.GaussianBlur(h, (0, 0), .6*SC0), X.astype(np.float32), Y.astype(np.float32), cv2.INTER_LINEAR); v[(v < -25) | (v > 70)] = 0; live.append(v.astype(np.float16)); lt.append(t)
    for n in ST: X, Y, _ = P(p, t, *G[n]); acc[n] = acc.get(n, 0)+cv2.remap(h, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_LINEAR)
    q += 1
    if q >= BL//2:
        tc = t-BL/2/fps
        for n, (r, d) in ST.items():
            m = cv2.GaussianBlur(acc[n]/q, (0, 0), 1.5); m = m-np.median(m, 1, keepdims=True); s = 1.4826*np.median(np.abs(m))+.05; mm = m.copy(); mm[np.hypot(np.meshgrid(w, w)[0], np.meshgrid(w, w)[1]-(.2 if d > -10 else 0)) > (.55 if n[:2] == "Al" else 1.0)] = -9; y, x = np.unravel_index(mm.argmax(), m.shape)
            if m[y, x] > 8*s and 3 < y < len(w)-4 and 3 < x < len(w)-4: b = m[y-3:y+4, x-3:x+4].clip(0); e = d+w[y]+(b.sum(1)*np.arange(-3, 4)).sum()/b.sum()*.08; X, Y, _ = P(p, tc, r, d); out[n].append((tc, float(e), float(np.degrees(np.arctan2(Y-p[1], X-p[0])) % 360)))
        acc = {}; q = 0
good = np.array(good); ok = (good[:, 1] > .45) & (good[:, 1]-good[:, 2] > .2); a, b = good[ok, 0].min(), good[ok, 0].max(); print(f"{W} span {a:.1f} to {b:.1f} s: {pf[7]*(b-a):.0f} deg, {(b-a)*hrs:.1f} h"); np.savez(f"data/{W}_live.npz", L=np.array(live), t=np.array(lt)); res = {"span": [a, b], "n_lo": nlo, "stars": {}}; slices = len(out["Canopus"])
for n, v in out.items():
    if not v: print(W, n, "none"); continue
    v = np.array(v); m = np.median(v[:, 1]); v = v[np.abs(v[:, 1]-m) < .5]; res["stars"][n] = dict(cat=ST[n][1], lat=float(np.median(v[:, 1])), sd=float(v[:, 1].std()), n=len(v), sect=len(set((v[:, 2]//30).astype(int))), pts=v.tolist()); r = res["stars"][n]; print(f"{W} {n:8s} catalogue {r['cat']:7.2f} measured {r['lat']:7.2f} scatter {r['sd']:.2f}  {r['n']} of {slices}, {r['sect']}/12 directions")
json.dump(res, open(f"data/{W}_meas.json", "w"))
L = np.array(live, np.float32); hr = (np.array(lt)-lt[0])*hrs; ctl = [x for x in np.arange(72.5, 93, .6) if min(abs(x-z) for z in (81.36, 83.25, 84.3, 85.44, 84.93)) > .9]; rows = []
def val(m, r, e): y, x = int(round((e+13)/.1)), int(round((r-70)/.1)); return m[y:y+5, x-2:x+3].max()
for h0 in np.arange(0, hr[-1]-1.5, 1.0):
    m = cv2.GaussianBlur(L[(hr >= h0) & (hr < h0+2)].mean(0), (0, 0), 1.2); m = m-median_filter(m, size=(1, 35)); z = [val(m, RA[HIP == h][0], DEC[HIP == h][0]) for h in (26727, 26311, 25930)]; cc = np.array([[val(m, x, e) for x in ctl] for e in (-1.93, -1.19, -.29)]); rows.append((h0, *z, *cc.max(1)))
rows.sort(key=lambda r: -r[2]/r[5])
for r in rows[:4]: print(f"{W} hours {r[0]:.0f}-{r[0]+2:.0f}: Alnitak {r[1]:.2f} (empty max {r[4]:.2f}) Alnilam {r[2]:.2f} ({r[5]:.2f}) Mintaka {r[3]:.2f} ({r[6]:.2f})")
