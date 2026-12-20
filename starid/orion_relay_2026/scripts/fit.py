from cam import *
n = sys.argv[1]; c = Cam(n); X = []; I = np.linspace(0, len(c.fs)-1, 26).astype(int)
for i in I:
    g = c.img(i)
    if g is None: continue
    q, _ = c.det(g)
    if len(q) > 12: X.append((c.fs[i][0], cKDTree(q), q))
if not X: print(n, "no usable frames"); sys.exit()
X.sort(key=lambda x: -len(x[2])); Y = sorted(X[:max(8, len(X)*2//3)], key=lambda x: x[0]); ref = [Y[len(Y)//4], Y[len(Y)//2], Y[3*len(Y)//4]]; b = V < 2.2; best = (0,)
for s in (1, -1):
    for k in (-.02, -.06, 0.):
        for f0 in 520/(np.pi/2+k*(np.pi/2)**3)*np.array([.84, .9, .96, 1.0, 1.05]):
            for dx in (-20, 0, 20):
                for dy in (-20, 0, 20):
                    for th in np.arange(0, 360, 3.):
                        p = [c.cx+dx, c.cy+dy, f0, k, 0, 0, th, 1, 0]; t, tr, _ = ref[1]; a, e = azel(t, RA[b], DE[b], c.la, c.lo); u = e > 22; m = np.isfinite(tr.query(np.c_[P(p, a[u], e[u], s)], distance_upper_bound=18)[0]).mean()
                        if m > max(.45, best[0]*.8):
                            for t, tr, _ in (ref[0], ref[2]): a, e = azel(t, RA[b], DE[b], c.la, c.lo); u = e > 22; m += np.isfinite(tr.query(np.c_[P(p, a[u], e[u], s)], distance_upper_bound=18)[0]).mean()
                            if m/3 > best[0]: best = (m/3, p, s)
if len(sys.argv) > 2:  # start from the lens of an identical camera, search the direction only
    J = json.load(open(f"fit_{sys.argv[2]}.json")); q0 = np.array(J["p"]); best = (0,); s = J["s"]
    for dx in (-24, -12, 0, 12, 24):
        for dy in (-24, -12, 0, 12, 24):
            for th in np.arange(0, 360, 1.5):
                p = q0.copy(); p[0] += dx; p[1] += dy; p[4] = p[5] = 0; p[6] = th; m = 0
                for t, tr, _ in ref: a, e = azel(t, RA[b], DE[b], c.la, c.lo); u = e > 22; m += np.isfinite(tr.query(np.c_[P(p, a[u], e[u], s)], distance_upper_bound=13)[0]).mean()/3
                if m > best[0]: best = (m, p, s)
if len(best) < 3: print(n, "no start"); sys.exit()
p, s = np.array(best[1], float), best[2]; b = (V < 3.3) & ~ORI; off = 0.
for it, tol in enumerate((20, 15, 11, 8, 6, 5, 4, 3.2, 3, 3)):
    M = []
    for t, tr, q in X:
        a, e = azel(t+off, RA[b], DE[b], c.la, c.lo); k = np.where(e > 8)[0]; d, i = tr.query(np.c_[P(p, a[k], e[k], s)], distance_upper_bound=tol); ok = np.isfinite(d); M.append((a[k][ok], e[k][ok], q[i[ok]], len(k)))
    fn = lambda p: np.concatenate([(np.c_[P(p, a, e, s)]-q).ravel() for a, e, q, _ in M]+[[(p[7]-1)*(20 if it < 3 else 2), p[8]*200]]); p = least_squares(fn, p, x_scale=[1, 1, 1, .01, .01, .01, 1, .01, .001], loss="soft_l1").x
cnt = sum(len(m[0]) for m in M); tot = sum(m[3] for m in M); rms = float(np.sqrt(np.mean(fn(p)**2)*2)); W = []
for mn in (4, 10, 30, 90):
    w = 0
    for t, tr, q in X: a, e = azel(t+mn/60, RA[b], DE[b], c.la, c.lo); k = e > 8; w += int(np.isfinite(tr.query(np.c_[P(p, a[k], e[k], s)], distance_upper_bound=3)[0]).sum())
    W.append(w)
print(f"{n:10s} frames {len(c.fs)} {c.fs[0][0]:.1f}-{c.fs[-1][0]:.1f} h start {best[0]:.2f} matches {cnt}/{tot} rms {rms:.2f}px = {rms/p[2]/D:.2f} deg; clock wrong 4,10,30,90 min {W} f {p[2]:.0f} asp {p[7]:.3f} s {s}"); json.dump(dict(p=p.tolist(), s=s, n=cnt, of=tot, rms=rms, deg=rms/p[2]/D, wrong=W), open(f"fit_{n}.json", "w"))
