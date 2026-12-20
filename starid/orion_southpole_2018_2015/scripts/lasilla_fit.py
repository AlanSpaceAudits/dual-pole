from ls import *
day = sys.argv[1]; h0, h1 = map(float, sys.argv[2:4]); off = float(sys.argv[4]); RA, DE = cat(int(day[:4])+(int(day[5:7])-1)/12); fs = sorted(f for f in glob.glob(B+f"raw/{day}_*.jpg") if h0 <= tof(f).hour+tof(f).minute/60 < h1); fs = fs[::max(1, len(fs)//24)]
X = []
for f in fs:
    g = cv2.imread(f, 0)
    if g is None: continue
    q, _ = det(g); X.append((tof(f)+dt.timedelta(seconds=off), cKDTree(q), q))
print(day, "frames", len(X), "spots", [len(x[2]) for x in X][::4]); t, tr, _ = X[len(X)//2]; best = (0,); b = V < 2.6
for s in (1, -1):
    for f0 in np.arange(170, 200, 4):
        for cx in (310, 318, 326):
            for cy in (225, 235, 245):
                a, e = azel(t, RA[b], DE[b]); k = e > 25
                for th in np.arange(0, 360, 2.):
                    p = [cx, cy, f0, 0, 0, 0, th]; n = np.isfinite(tr.query(np.c_[P(p, a[k], e[k], s)], distance_upper_bound=7)[0]).mean()
                    if n > best[0]: best = (n, p, s)
print("start", best); p, s = np.array(best[1], float), best[2]; b = V < 3.6
for tol in (9, 7, 5, 4, 3, 2.2, 1.8, 1.8):
    M = []
    for t, tr, q in X:
        a, e = azel(t, RA[b], DE[b]); k = np.where(e > 8)[0]; d, i = tr.query(np.c_[P(p, a[k], e[k], s)], distance_upper_bound=tol); ok = np.isfinite(d); M.append((a[k][ok], e[k][ok], q[i[ok]], len(k)))
    fn = lambda p: np.concatenate([(np.c_[P(p, a, e, s)]-q).ravel() for a, e, q, _ in M]); p = least_squares(fn, p, x_scale=[1, 1, 1, 1, .01, .01, 1], loss="soft_l1").x
n = sum(len(m[0]) for m in M); rms = float(np.sqrt(np.mean(fn(p)**2)*2)); w = []
for m in (4, 20, 60, 120, 240, 480): w.append(sum(int(np.isfinite(tr.query(np.c_[P(p, *[v[e_ > 8] for v, e_ in ((A, E), (E, E))], s)], distance_upper_bound=1.8)[0]).sum()) for t, tr, q in X for A, E in [azel(t+dt.timedelta(minutes=m), RA[b], DE[b])]))
print("matches", n, "of", sum(m[3] for m in M), "rms px", round(rms, 2), "clock off 4,20,60..min:", w, "p", p.round(3).tolist(), "s", s); json.dump(dict(p=p.tolist(), s=s, off=off, n=n, of=sum(m[3] for m in M), rms=rms, wrong=w), open(f"{day}.json", "w"))
