import cv2, numpy as np, json, re, glob
from scipy.ndimage import map_coordinates
src0 = open("work/solve.py").read(); i = src0.index("F = glob"); j = src0.index("sel = "); exec(src0[i:j])
J = json.load(open("work/joint.json")); p = J["p"]; sg = J["sg"]
def proj(t, ra, de):
    a = p[6]*D+p[7]*D*t+sg*ra*D; z = np.pi/2+de*D; x, y, w = np.sin(z)*np.cos(a), np.sin(z)*np.sin(a), np.cos(z)
    ex, ey = p[4], p[5]; x, w = x*np.cos(ex)+w*np.sin(ex), -x*np.sin(ex)+w*np.cos(ex); y, w = y*np.cos(ey)+w*np.sin(ey), -y*np.sin(ey)+w*np.cos(ey)
    zz = np.arccos(np.clip(w, -1, 1)); r = 2*p[2]*np.sin(zz/2)+p[3]*zz**3; n = np.hypot(x, y)+1e-12; return p[0]+r*x/n, p[1]+r*y/n
def refr(h): h = np.maximum(h, -1.0); return 0.9*1.02/np.tan(np.radians(h+10.3/(h+5.11)))/60   # deg; 0.68 bar, -60 C
c = cv2.VideoCapture(F); fps = c.get(cv2.CAP_PROP_FPS); raG = np.arange(70, 95, 0.1); deG = np.arange(-16, 2.01, 0.1); RR, DD = np.meshgrid(raG, deG)
app = DD - refr(-DD)                       # at the Pole altitude = -dec; refraction lifts the star toward the zenith
names = {"Rigel": 24436, "Saiph": 27366, "Alnitak": 26727, "Alnilam": 26311, "Mintaka": 25930, "Sirius": 32349, "Canopus": 30438, "Spica": 65474}
P = {k: (RA[HIP == h][0], DEC[HIP == h][0]) for k, h in names.items()}
acc = np.zeros(RR.shape); cnt = np.zeros(RR.shape); seen = {k: [0, 0] for k in P}; first = last = None; k = 0; step = 10; S2 = []
bt = (V < 3) & (DEC < -15)
while True:
    ok, f = c.read()
    if not ok: break
    if k % step == 0 and 0 < k/fps < 178:
        t = k/fps; g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32); h = g-cv2.GaussianBlur(g, (0, 0), 4); h = cv2.GaussianBlur(h, (0, 0), 0.8); s = 1.4826*np.median(np.abs(h[200:500, 500:760]))+1e-3
        x, y = proj(t, RA[bt], DEC[bt]-refr(-DEC[bt])); hits = sum(h[max(0, int(b)-1):int(b)+2, max(0, int(a)-1):int(a)+2].max() > 6*s for a, b in zip(x, y) if 2 < a < 1277 and 2 < b < 717); S2.append((t, hits/ bt.sum()))
        if hits > 0.4*bt.sum():
            first = t if first is None else first; last = t
            X, Y = proj(t, RR, app); v = map_coordinates(h, [Y, X], order=1, cval=np.nan); good = np.isfinite(v) & (v > -25) & (v < 60); acc[good] += v[good]; cnt[good] += 1
            for n, (ra, de) in P.items():
                a, b = proj(t, ra, de-refr(-de)); a, b = int(round(float(a))), int(round(float(b)))
                if 2 < a < 1277 and 2 < b < 717: seen[n][1] += 1; seen[n][0] += h[b-1:b+2, a-1:a+2].max() > 4*s
    k += 1
print("time-lapse with the fitted sky: video", round(first, 1), "to", round(last, 1), "s; turn", round(p[7]*(last-first), 1), "deg =", round(p[7]*(last-first)/15.0411, 2), "h")
A = np.where(cnt > 20, acc/np.maximum(cnt, 1), 0)
def snr(ra, de, r=0.45):
    q = np.hypot((RR-ra)*np.cos(de*D), DD-de); ring = (q > 1.0) & (q < 2.5) & (cnt > 20); m = (q < r); return (A[m].max()-np.median(A[ring]))/(1.4826*np.median(np.abs(A[ring]-np.median(A[ring])))+1e-6), int(cnt[m].max())
for n, (ra, de) in P.items():
    sn = snr(ra, de) if 70 < ra < 95 else (None, None); print(f"{n:8s} dec {de:7.2f} altitude {-de+refr(-de):5.2f} (with refraction)  seen in {seen[n][0]}/{seen[n][1]} frames  stack SNR {sn}")
I = np.clip((A-np.percentile(A, 5))/(np.percentile(A, 99.7)-np.percentile(A, 5))*255, 0, 255).astype(np.uint8)[::-1, ::-1]
cv2.imwrite("work/orion_stack.png", cv2.resize(I, None, fx=5, fy=5, interpolation=cv2.INTER_CUBIC)); np.savez("work/orion.npz", A=A, cnt=cnt, ra=raG, de=deG)
