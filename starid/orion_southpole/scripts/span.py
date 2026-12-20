import cv2, numpy as np, json, re, glob
src0 = open("work/orion.py").read(); exec(src0[:src0.index("c = cv2.VideoCapture")])
c = cv2.VideoCapture(F); fps = c.get(cv2.CAP_PROP_FPS); bt = (V < 3) & (DEC < -10); ra, de = RA[bt], DEC[bt]; R = (RA[HIP == 24436][0], DEC[HIP == 24436][0]); rows = []; k = 0
def hit(h, s, t, off=0):
    q = J["p"][6]; p[6] = q+off; x, y = proj(t, ra, de-refr(-de)); p[6] = q
    return np.mean([h[int(round(b))-1:int(round(b))+2, int(round(a))-1:int(round(a))+2].max() > 5*s for a, b in zip(x, y) if 2 < a < 1277 and 2 < b < 717])
while True:
    ok, f = c.read()
    if not ok: break
    if k % 8 == 0:
        t = k/fps; g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32); h = cv2.GaussianBlur(g-cv2.GaussianBlur(g, (0, 0), 4), (0, 0), 0.8); s = 1.4826*np.median(np.abs(h[200:500, 500:760]))+1e-3
        a = hit(h, s, t); b = np.mean([hit(h, s, t, o) for o in (11, -13, 37)]); x, y = proj(t, R[0], R[1]-refr(-R[1])); x, y = float(x), float(y)
        rows.append((t, a, b, h[int(round(y))-1:int(round(y))+2, int(round(x))-1:int(round(x))+2].max() > 4*s, np.degrees(np.arctan2(y-p[1], x-p[0])) % 360))
    k += 1
r = np.array(rows, float); good = (r[:, 1] > 0.5) & (r[:, 1]-r[:, 2] > 0.25); t0, t1 = r[good, 0].min(), r[good, 0].max()
print("real time-lapse", t0.round(1), "to", t1.round(1), "s; sky turn", (p[7]*(t1-t0)).round(1), "deg;", (p[7]*(t1-t0)/15.0411).round(2), "h")
w = r[good]; az = w[:, 4]; print("Rigel detected in", int(w[:, 3].sum()), "of", len(w), "frames")
print("by direction (30 deg sectors): " + " ".join(f"{i*30}:{int(w[(az >= i*30) & (az < i*30+30), 3].sum())}/{int(((az >= i*30) & (az < i*30+30)).sum())}" for i in range(12)))
miss = w[w[:, 3] == 0]; print("longest run without Rigel:", max(np.diff(np.r_[t0, w[w[:, 3] == 1, 0], t1])).round(1), "video s =", (max(np.diff(np.r_[t0, w[w[:, 3] == 1, 0], t1]))*p[7]/15.0411*60).round(0), "min")
