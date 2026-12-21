from ls import *
from scipy.optimize import least_squares
import subprocess
LATs, LONs = -29.2567, -70.7377; OFF = -84; base = dt.datetime(2019, 7, 3)
BH = [26727, 26311, 25930]; out = dict(seen=[], pts=[], pic=[], tiles=[], frames=[])
def gp_of(a, e):   # ground point of a star seen at azimuth a, elevation e from La Silla
    z = (90 - e) * D; la, lo, A = LATs * D, LONs * D, a * D
    gla = np.arcsin(np.sin(la) * np.cos(z) + np.cos(la) * np.sin(z) * np.cos(A)); glo = lo + np.arctan2(np.sin(A) * np.sin(z) * np.cos(la), np.cos(z) - np.sin(la) * np.sin(gla)); return gla / D, ((glo / D + 180) % 360) - 180
def refr_inv(e):   # observed elevation -> true elevation (same refraction as ls.azel)
    return e - .77 * 1.02 / np.tan(np.radians(np.maximum(e, -1) + 10.3 / (np.maximum(e, -1) + 5.11))) / 60
for day in ("2019-07-03", "2019-07-04", "2019-07-05"):
    J = json.load(open(f"{day}.json")); p, s = np.array(J["p"]), J["s"]; RA, DE = cat(2019.5)
    fs = sorted(f for f in glob.glob(B + f"raw/{day}_*.jpg") if 8.0 <= tof(f).hour + tof(f).minute / 60 <= 11.0)
    for f in fs:
        g = cv2.imread(f, 0)
        if g is None: continue
        t = tof(f) + dt.timedelta(seconds=OFF); h = (t - base).total_seconds() / 3600; out["frames"].append((f, h))
        H = g.astype(np.float32) - cv2.GaussianBlur(g.astype(np.float32), (0, 0), 4); _, hh = det(g); sd = 1.48 * np.median(np.abs(hh[hh != 0]))
        got = 0
        for k, hp in enumerate(BH):
            i = np.where(HIP == hp)[0]; a, e = azel(t, RA[i], DE[i]); x, y = [float(q[0]) for q in P(p, a, e, s)]
            if e[0] < 3 or not (6 < x < 633 and 6 < y < 473): continue
            xi, yi = int(round(x)), int(round(y)); w = H[yi - 2:yi + 3, xi - 2:xi + 3]
            if w.max() < 6 * sd: continue
            w = np.clip(w - np.median(H[yi - 6:yi + 7, xi - 6:xi + 7]), 0, None); gy, gx = np.mgrid[-2:3, -2:3]; cx, cy = xi + (gx * w).sum() / w.sum(), yi + (gy * w).sum() / w.sum()
            fn = lambda v: np.array(P(p, np.array([v[0]]), np.array([v[1]]), s)).ravel() - [cx, cy]
            r = least_squares(fn, [float(a[0]), float(e[0])]); am, em = r.x; et = refr_inv(em); la, lo = gp_of(am, et)
            out["pts"].append([round(h, 4), 0, k, round(float(la), 3), round(float(lo), 3), 0]); got += 1
        if got: out["seen"].append(round(h, 4))
        # belt patch for the tile: RA 84.05 +-15, Dec -1 +-10.35, 310 x 214, RA increasing to the left
        if got and (not out["pic"] or h - out["pic"][-1] > 0.08):
            u, v = np.meshgrid(np.linspace(0, 1, 310), np.linspace(0, 1, 214)); ra = 84.05 + (0.5 - u) * 30; de = -1 + (0.5 - v) * 20.7; a2, e2 = azel(t, ra, de); X, Y = P(p, a2, e2, s)
            c = cv2.imread(f); tile = cv2.remap(c, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_CUBIC); tile[e2 < 0] = 0; out["pic"].append(round(h, 4)); out["tiles"].append(cv2.resize(tile, (194, 134), interpolation=cv2.INTER_AREA))
    print(day, len(fs), "frames")
n = len(out["tiles"]); rows = (n + 5) // 6; S = np.zeros((rows * 134, 6 * 194, 3), np.uint8)
for i, tl in enumerate(out["tiles"]): S[(i // 6) * 134:(i // 6 + 1) * 134, (i % 6) * 194:(i % 6 + 1) * 194] = tl
cv2.imwrite("lasilla2019_sprite.jpg", S, [cv2.IMWRITE_JPEG_QUALITY, 88])
# the source film: the three mornings, 8 frames a second, clock = UT hours from 3 July 00:00
fr = out["frames"]; clock = [[round(i / 8, 3), round(h, 4)] for i, (f, h) in enumerate(fr)]
with open("list.txt", "w") as L:
    for f, h in fr: L.write(f"file '{os.path.realpath(f)}'\nduration 0.125\n")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", "list.txt", "-vf", "fps=8,format=yuv420p", "-c:v", "libx264", "-crf", "20", "Relay_Film_lasilla2019.mp4"], check=True)
json.dump(dict(seen=out["seen"], pts=out["pts"], pic=out["pic"], clock=clock, dur=len(fr) / 8), open("lasilla2019.json", "w"))
print("seen", len(out["seen"]), "pts", len(out["pts"]), "tiles", n, "film s", len(fr) / 8)
