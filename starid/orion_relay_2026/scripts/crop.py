# Orion seen by one camera, laid on right ascension and declination, every 2 minutes
from cam import *
n = sys.argv[1]; J = json.load(open(f"fit_{n}.json")); p, s = np.array(J["p"]), J["s"]; c = Cam(n); W, H = 310, 214; ra = 84.05-(np.linspace(-.5, .5, W)*30); de = -1.0-(np.linspace(-.5, .5, H)*20.7); R_, D_ = np.meshgrid(ra, de); T_ = np.array([f[0] for f in c.fs]); out, tm, last = [], [], {}
for t in np.arange(max(11.2, c.h0), min(36.2, c.h1), 1/20):
    j = int(np.argmin(abs(T_-t)))
    if abs(T_[j]-t) > .12: continue
    if azel(T_[j], np.array([84.05]), np.array([-1.2]), c.la, c.lo)[1][0] < 2: continue
    ac = []
    for q in (j-1, j, j+1):
        if not (0 <= q < len(c.fs)) or abs(T_[q]-t) > .15: continue
        if q not in last:
            g = c.img(q, True)
            if g is None: continue
            a, e = azel(T_[q], R_.ravel(), D_.ravel(), c.la, c.lo); x, y = P(p, a, e, s); x[e < .5] = -9; last[q] = cv2.remap(g, x.reshape(H, W).astype(np.float32), y.reshape(H, W).astype(np.float32), cv2.INTER_CUBIC).astype(np.float32); [last.pop(k) for k in list(last) if k < j-3]
        ac.append(last[q])
    if not ac: continue
    m = np.mean(ac, 0); bg = cv2.GaussianBlur(m, (0, 0), 9); h = (m-bg); pk = np.percentile(h.max(2), 99.75); o = np.clip(h/max(pk, 6), 0, 1)**.65*235+np.clip(bg, 0, 90)*.35; out.append(np.clip(o, 0, 255).astype(np.uint8)); tm.append(t)
np.savez_compressed(f"crop_{n}.npz", im=np.array(out), t=np.array(tm)); print(n, len(tm), "crops", round(tm[0], 1), round(tm[-1], 1))
