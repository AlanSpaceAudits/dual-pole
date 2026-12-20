import json, glob, numpy as np
C = {}; L = []
for f in sorted(glob.glob("meas_*.json")):
    n = f[5:-5]; s = json.load(open(f))["stars"]; C[n] = s; L += [(q[0], n, q[9], k) for k in ("Alnilam", "Rigel") for q in s[k]]
for k in ("Alnilam", "Rigel"):
    t = sorted(q[0] for q in L if q[3] == k); t = [x for x in t if 11.2 <= x <= 36.3]; g = np.diff(t); i = int(np.argmax(g)); print(k, "from", round(t[0], 2), "to", round(t[-1], 2), "h, detections", len(t), "longest gap", round(g[i]*60, 1), "min at", round(t[i], 2))
km = [q[2] for q in L]; print("median km", np.median(km), "90%", np.percentile(km, 90), "cameras", len(C))
for h in range(11, 37): print(h, sorted({q[1] for q in L if h <= q[0] < h+1 and q[3] == "Alnilam"}))
