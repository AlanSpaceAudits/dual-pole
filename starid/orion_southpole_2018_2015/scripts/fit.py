exec(open("data/base.py").read())
c = cv2.VideoCapture(F); fps = c.get(cv2.CAP_PROP_FPS); ts = np.linspace(K["t0"]+1, K["t1"]-1, 48); HP = []
for t in ts:
    c.set(cv2.CAP_PROP_POS_FRAMES, int(t*fps)-1); a = [cv2.cvtColor(c.read()[1], cv2.COLOR_BGR2GRAY).astype(np.float32) for _ in range(3)]; g = np.mean(a, 0); HP.append(cv2.GaussianBlur(g-cv2.GaussianBlur(g, (0, 0), 4*SC0), (0, 0), 0.9*SC0))
st = np.median(HP, 0); yy, xx = np.mgrid[0:st.shape[0], 0:st.shape[1]]; disk = (xx-K["cx"])**2+(yy-K["cy"])**2 < K["R"]**2; DT = []
for h in HP:
    h = (h-st)*disk; s = 1.4826*np.median(np.abs(h[disk])); mx = maximum_filter(h, 7); y, x = np.where((h == mx) & (h > 6*s)); o = np.argsort(-h[y, x])[:140]; q = []
    for y0, x0 in zip(y[o], x[o]):
        w = h[y0-2:y0+3, x0-2:x0+3].clip(0); gy, gx = np.mgrid[-2:3, -2:3]; q.append((x0+(w*gx).sum()/w.sum(), y0+(w*gy).sum()/w.sum()))
    DT.append(np.array(q))
TR = [cKDTree(q) for q in DT]; sel = (V < 3.0) & (DEC < -12); ra, de = RA[sel], DEC[sel]; best = (0,); js = [8, 24, 40]; tm = ts[24]
for f0 in K["f0"]*np.array([.97, 1, 1.03]):
    for dx in (-8, 0, 8):
        for dy in (-8, 0, 8):
            for rt in K["rate"]*np.array([.995, 1, 1.005]):
                for g in np.arange(0, 360, 1.5):
                    p = [K["cx"]+dx*SC0, K["cy"]+dy*SC0, f0, 0, 0, 0, g-rt*tm, rt]; n = np.isfinite(TR[24].query(np.c_[P(p, tm, ra, de)[:2]], distance_upper_bound=6*SC0)[0]).sum()
                    if n > best[0]-4: n2 = sum(np.isfinite(TR[j].query(np.c_[P(p, ts[j], ra, de)[:2]], distance_upper_bound=6*SC0)[0]).sum() for j in js); best = max(best, (n2, p), key=lambda q: q[0]) if best[0] else (n2, p)
                    if len(best) > 1 and best[0] > 200: break
p = np.array(best[1], float); print("start", best[0], p.round(2)); sel = (V < 3.3) & (DEC < -5); ra, de = RA[sel], DEC[sel]
for tol in np.array([8, 6, 4.5, 3, 2.2, 2, 2])*SC0:
    M = []
    for j, t in enumerate(ts): X, Y, z = P(p, t, ra, de); dd, i = TR[j].query(np.c_[X, Y], distance_upper_bound=tol); ok = np.isfinite(dd) & (z < 87*D); M.append((t, np.where(ok)[0], DT[j][i[ok]]))
    fn = lambda p: np.concatenate([(np.c_[P(p, t, ra[i], de[i])[:2]]-d).ravel() for t, i, d in M if len(i)]); p = least_squares(fn, p, x_scale=[1, 1, 1, 1, .01, .01, 1, .01], loss="soft_l1").x; n = sum(len(i) for _, i, _ in M); print("tol", tol, "pairs", n, "rms", np.sqrt(np.mean(fn(p)**2)*2).round(2), "rate", p[7].round(4))
rng = np.random.default_rng(1); w = []
for _ in range(30):
    q = p.copy(); q[6] += rng.uniform(12, 348); w.append(sum(np.isfinite(TR[j].query(np.c_[P(q, t, ra, de)[:2]], distance_upper_bound=2*SC0)[0]).sum() for j, t in enumerate(ts)))
print("chance mean", np.mean(w).round(), "max", max(w), "| params", p.round(4).tolist()); json.dump(dict(p=p.tolist(), pairs=n, rms=float(np.sqrt(np.mean(fn(p)**2)*2)), chance=int(max(w)), frames=len(ts)), open(f"data/{W}.json", "w"))
