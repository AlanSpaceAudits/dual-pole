import cv2, sys, re, subprocess, json, numpy as np, datetime as dt
from concurrent.futures import ThreadPoolExecutor
C = {  # clock box x0 y0 x1 y1 in fractions, tz hours
 "mortlake16": (.79, .07, .95, .145, 11-24), "mortlake": (.79, .07, .95, .145, 11), "mtburnett": (.02, .235, .14, .262, 11), "ankara": (0, .005, .28, .04, 3), "garandie": (0, 0, .17, .045, 1), "serramanna": (.86, .03, 1, .10, 1), "teide": (.36, 0, .62, .045, 0), "hobbs": (0, 0, .16, .022, -6), "landers": (0, 0, .16, .03, -8), "pacifica": (0, 0, .2, .03, -8), "sedona": (0, 0, .42, .075, -7), "lipje": (0, 0, .3, .04, 1)}
n = sys.argv[1]; x0, y0, x1, y1, tz = C[n]; c = cv2.VideoCapture(f"data/{n}_15.mp4"); N = int(c.get(7)); P = []
def ocr(im):
    o = []
    for t in (im, 255-im):
        r = subprocess.run(["env", "OMP_THREAD_LIMIT=1", "tesseract", "-", "-", "--psm", "6", "-c", "tessedit_char_whitelist=0123456789:-/ "], input=cv2.imencode(".png", t)[1].tobytes(), capture_output=True).stdout.decode(); m = re.search(r"(\d\d):(\d\d):(\d\d)", r)
        if m and int(m[1]) < 24 and int(m[2]) < 60 and int(m[3]) < 60: o.append(int(m[1])*3600+int(m[2])*60+int(m[3]))
    return o[0] if o else None
J = []
for k in np.linspace(0, N-1, 36).astype(int):
    c.set(1, int(k)); ok, f = c.read()
    if not ok: continue
    h, w = f.shape[:2]; g = f[int(y0*h):int(y1*h), int(x0*w):int(x1*w)].max(2); s = 70/max(1, g.shape[0]); s = max(.5, min(4, 700/g.shape[1])); g = cv2.resize(g, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC); J.append((int(k), cv2.copyMakeBorder(g, 15, 15, 15, 15, cv2.BORDER_REPLICATE)))
with ThreadPoolExecutor(3) as p: R = [(k, t) for (k, _), t in zip(J, p.map(lambda q: ocr(q[1]), J)) if t is not None]
# unwrap over midnight and keep a monotone chain
out = []; 
for k, t in R:
    if t < 12*3600 and out and (out[-1][1] % 86400) > 12*3600: t += 86400
    elif out and out[-1][1] >= 86400: t += 86400
    out.append((k, t))
best = []
for i in range(len(out)):  # longest increasing chain
    L = [out[i]]
    for q in out[i+1:]:
        if q[1] > L[-1][1]: L.append(q)
    if len(L) > len(best): best = L
f = lambda t: (dt.datetime(2026, 12, 15)+dt.timedelta(seconds=t-tz*3600)).strftime("%d %H:%M:%S")
print(n, "frames", N, "read", len(R), "chain", len(best), "|", f(best[0][1]) if best else "", "to", f(best[-1][1]) if best else "", "UT"); json.dump([(k, t-tz*3600) for k, t in best], open(f"data/clk_{n}.json", "w"))
