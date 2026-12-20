import numpy as np, cv2
z = np.load("work/orion.npz"); A, cnt, ra, de = z["A"], z["cnt"], z["ra"], z["de"]; RR, DD = np.meshgrid(ra, de)
def snr(r0, d0, r=0.45):
    q = np.hypot((RR-r0)*np.cos(np.radians(d0)), DD-d0); ring = (q > 1.0) & (q < 2.5) & (cnt > 20); m = q < r; i = np.argmax(np.where(m, A, -9)); return (A.flat[i]-np.median(A[ring]))/(1.4826*np.median(np.abs(A[ring]-np.median(A[ring])))+1e-6), RR.flat[i]-r0, DD.flat[i]-d0
stars = {"Rigel": (78.87, -8.18), "Saiph": (87.16, -9.66), "Alnitak": (85.43, -1.93), "Alnilam": (84.30, -1.19), "Mintaka": (83.25, -0.29)}
known = np.array(list(stars.values()))
for n, (a, d) in stars.items():
    s, da, dd = snr(a, d); null = []
    for a1 in np.arange(72.5, 92.6, 0.5):
        if np.min(np.hypot((known[:, 0]-a1), known[:, 1]-d)) > 1.2: null.append(snr(a1, d)[0])
    null = np.array(null); print(f"{n:8s} SNR {s:5.1f} offset RA {da:+.2f} dec {dd:+.2f} deg | random spots same altitude: n {len(null)} median {np.median(null):.1f} max {null.max():.1f}")
I = np.clip((A-np.percentile(A, 20))/(np.percentile(A, 99.6)-np.percentile(A, 20)), 0, 1)**0.6*255
k = 6; im = cv2.resize(I.astype(np.uint8), None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)   # dec up = toward the horizon, RA increasing to the right
im = cv2.cvtColor(im, cv2.COLOR_GRAY2BGR)
for n, (a, d) in stars.items():
    x, y = int((a-ra[0])/0.1*k), int((d-de[0])/0.1*k); cv2.circle(im, (x, y), 22, (80, 200, 255), 1); cv2.putText(im, n, (x+26, y+5), 0, 0.6, (80, 200, 255), 1, cv2.LINE_AA)
cv2.imwrite("work/orion_lab.png", im)
