exec(open("work/common.py").read())
from scipy.ndimage import median_filter, maximum_filter
ST_ = 0.08; g1 = np.arange(66, 108, ST_); d1 = np.arange(-25, 2.0, ST_); R1, E1 = np.meshgrid(g1, d1); A1 = E1-refr(-E1)
hr = p[7]/15.0411; c = cv2.VideoCapture(F); k0, k1 = round((T0+1/hr)*FPS), round((T0+3/hr)*FPS); c.set(cv2.CAP_PROP_POS_FRAMES, k0); acc = np.zeros(R1.shape, np.float32); n = 0
for k in range(k0, k1):
    ok, f = c.read(); g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32); h = g-cv2.GaussianBlur(g, (0, 0), 4); X, Y = proj(k/FPS, R1, A1); acc += cv2.remap(h, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_CUBIC); n += 1
m = acc/n; m = cv2.GaussianBlur(m, (0, 0), 1.5); B = m-np.median(m, 1, keepdims=True); B = B-median_filter(B, size=(1, 45)); s = 1.4826*np.median(np.abs(B-np.median(B, 1, keepdims=True)), 1, keepdims=True); s = cv2.GaussianBlur(s.repeat(3, 1), (0, 0), 15)[:, :1]; Z = B/np.maximum(s, 0.06)
pk = []; mx = maximum_filter(B, 9)
for y, x in zip(*np.where((B == mx) & (Z > 6))):
    if 4 < y < B.shape[0]-5 and 4 < x < B.shape[1]-5: w = B[y-3:y+4, x-3:x+4].clip(0); gy, gx = np.mgrid[-3:4, -3:4]; pk.append((g1[x]+(w*gx).sum()/w.sum()*ST_, d1[y]+(w*gy).sum()/w.sum()*ST_, B[y, x], Z[y, x]))
pk = np.array(pk); EDGE = lambda de: np.interp(de, [-25, -16.7, -9.7, -8.2, -1.9, -1.2], [0, 0.05, 0.16, 0.18, 0.31, 0.31])
inb = (RA > 66.5) & (RA < 107.5) & (DEC > -24.5) & (DEC < 1) ; ext = np.where(-DEC < 12, 0.0, 0); cat = [(RA[i], DEC[i], V[i], HIP[i]) for i in np.where(inb & (V < 4.6))[0]]; cat.sort(key=lambda q: q[2])
def match(dra=0.0, tol=0.45):
    used = set(); out = []
    for r, d, v, h in cat:
        q = np.hypot((pk[:, 0]-(r+dra))*np.cos(d*D), pk[:, 1]-(d+EDGE(d))); i = int(np.argmin(q))
        if q[i] < tol and i not in used: used.add(i); out.append((h, r, d, v, i, q[i]))
    return out
M = match(); null = [len(match(x)) for x in np.r_[np.arange(-30, -2, 1.3), np.arange(2, 30, 1.3)]]; print(n, "frames;", len(pk), "spots found;", len(cat), "catalogue stars to V 4.6; matched", len(M), "| sky slid sideways: mean", round(np.mean(null), 1), "max", max(null)); print("brightest 25 matched:", sum(h in {q[0] for q in M} for _, _, _, h in cat[:25]))
for h, r, d, v, i, q in M: print(h, f"RA {r:.2f} dec {d:.2f} V {v:.2f} | measured {pk[i,0]:.2f} {pk[i,1]-EDGE(d):.2f} | off {q:.2f} deg | strength {pk[i,2]:.1f} ({pk[i,3]:.0f} sigma)")
print("missing:", [(h, round(r, 1), round(d, 1), v) for r, d, v, h in cat if h not in {q[0] for q in M}]); np.savez("work/geo.npz", B=B, g1=g1, d1=d1, pk=pk, M=np.array([(a[0], a[1], a[2], a[3], pk[a[4], 0], pk[a[4], 1]-EDGE(a[2]), pk[a[4], 3]) for a in M]), cat=np.array(cat))
