exec(open("work/common.py").read().replace("orion.py\")", "orion.py\")"))
J = json.load(open("work/joint_lo.json")); p[:] = J["p"]
ST.update({"Sword": (84.05, -5.65), "Cursa": (77.20, -5.06), "Arneb": (83.40, -17.81), "Nihal": (82.27, -20.74), "Mirzam": (95.89, -17.97)}); ST = {k: ST[k] for k in ("Alnitak", "Alnilam", "Rigel", "Sword", "Cursa")}
c = cv2.VideoCapture(F); N0, N1 = round(T0*FPS), round(T1*FPS); BL = 144; w = np.arange(-1.6, 1.61, 0.08); out = {n: [] for n in ST}; acc = {}; k = N0; c.set(cv2.CAP_PROP_POS_FRAMES, N0); G = {n: np.meshgrid(r+w/np.cos(d*D), d+w) for n, (r, d) in ST.items()}; A0 = {n: g[1]-refr(-g[1]) for n, g in G.items()}; q = 0
while k < N1:
    ok, f = c.read()
    if not ok: break
    if (k-N0) % 3 == 0:
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32); h = g-cv2.GaussianBlur(g, (0, 0), 4)
        for n in ST:
            X, Y = proj(k/FPS, G[n][0], A0[n]); acc[n] = acc.get(n, 0)+cv2.remap(h, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_LINEAR)
        q += 1
    if (k-N0) % BL == BL-1:
        t = (k-BL/2)/FPS
        for n, (r, d) in ST.items():
            m = cv2.GaussianBlur(acc[n]/q, (0, 0), 1.5); m = m-np.median(m, 1, keepdims=True); s = 1.4826*np.median(np.abs(m))+0.05; mm = m.copy(); mm[np.hypot(np.meshgrid(w, w)[0], np.meshgrid(w, w)[1]-0.25) > 0.55] = -9; y, x = np.unravel_index(mm.argmax(), m.shape)
            if m[y, x] > 8*s and 3 < y < len(w)-4 and 3 < x < len(w)-4:
                b = m[y-3:y+4, x-3:x+4].clip(0); e = d+w[y]+(b.sum(1)*np.arange(-3, 4)).sum()/b.sum()*0.08; X, Y = proj(t, r, d-refr(-d)); out[n].append((t, e, float(np.degrees(np.arctan2(Y-p[1], X-p[0])) % 360), m[y, x]/s))
        acc = {}; q = 0
    k += 1
res = {}
for n, v in out.items():
    v = np.array(v); e = v[:, 1]; me = np.median(e); g = np.abs(e-me) < 0.5; e = e[g]; az = v[g, 2]; sect = len(set((az//30).astype(int))); res[n] = dict(dec_cat=ST[n][1], lat=float(np.median(e)), sd=float(e.std()), lo=float(np.percentile(e, 2.5)), hi=float(np.percentile(e, 97.5)), n=int(g.sum()), dropped=int((~g).sum()), sectors=sect, pts=np.c_[v[g, 0], e, az].tolist())
    print(f"{n:8s} catalogue {ST[n][1]:7.2f} | measured {np.median(e):7.2f} | scatter {e.std():.2f} | range {np.percentile(e,2.5):.2f} to {np.percentile(e,97.5):.2f} | {g.sum()} of 70 times, {sect}/12 directions, outliers {(~g).sum()}")
json.dump(res, open("work/gpbelt.json", "w"))
