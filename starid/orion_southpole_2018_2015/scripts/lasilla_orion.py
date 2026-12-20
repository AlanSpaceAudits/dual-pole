from ls import *
day, h0, h1, off = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]); RA, DE = cat(int(day[:4])+(int(day[5:7])-1)/12); J = json.load(open(f"{day}.json")); p, s = np.array(J["p"]), J["s"]
N = {"Rigel": 24436, "Saiph": 27366, "Alnitak": 26727, "Alnilam": 26311, "Mintaka": 25930, "Bellatrix": 25336, "Betelgeuse": 27989, "Sirius": 32349}; fs = sorted(f for f in glob.glob(B+f"raw/{day}_*.jpg") if h0 <= tof(f).hour+tof(f).minute/60 <= h1); out = {n: [] for n in N}; acc = 0; k = 0
w = np.arange(-14, 14.01, .1); gx, gy = np.meshgrid(w, w)
for f in fs:
    g = cv2.imread(f, 0)
    if g is None: continue
    t = tof(f)+dt.timedelta(seconds=off); _, h = det(g); H = g.astype(np.float32)-cv2.GaussianBlur(g.astype(np.float32), (0, 0), 4); sd = 1.48*np.median(np.abs(h[h != 0]))
    for n, hp in N.items():
        i = np.where(HIP == hp)[0]; a, e = azel(t, RA[i], DE[i]); x, y = [float(q[0]) for q in P(p, a, e, s)]
        if e[0] < 2 or not (4 < x < 635 and 4 < y < 475): continue
        c = H[int(round(y))-2:int(round(y))+3, int(round(x))-2:int(round(x))+3]; out[n].append((float(e[0]), bool(c.max() > 6*sd), t.strftime("%H:%M")))
    r, d = 84.05+gx/np.cos(1.2*D), -1.2+gy; a, e = azel(t, r, d); x, y = P(p, a, e, s); m = cv2.remap(H, x.astype(np.float32), y.astype(np.float32), cv2.INTER_CUBIC); m[e < 1] = 0; acc = acc+m; k += 1
print(day, "frames", k, fs[0][-25:-15], fs[-1][-25:-15])
for n, v in out.items(): d = [q for q in v if q[1]]; print(f"  {n:10s} seen {len(d)}/{len(v)}", (f"alt {min(q[0] for q in d):.1f} to {max(q[0] for q in d):.1f}, {d[0][2]} to {d[-1][2]} UT" if d else ""))
m = cv2.GaussianBlur(acc/k, (0, 0), 1.2)[::-1, ::-1]; cv2.imwrite(f"data/o_{day}.png", cv2.resize((np.clip(m/ (np.percentile(m, 99.7)), 0, 1)**.6*255).astype(np.uint8), (640, 640), interpolation=cv2.INTER_CUBIC))
