"""Digitise the presenter's latitude rings (every 15 deg) on the latitude-ring scan.
Method: rays from each pole every 0.5 deg give dark-line crossings; each ring is a smooth closed curve r(theta)
(Fourier series) fitted robustly to the crossings inside a band, the band narrowed in steps. Coastline crossings
fall outside the band or are down-weighted (soft-L1 loss)."""
import json, math
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.optimize import least_squares

ASSETS = "../../sources/website/assets/"
SRC = ASSETS + "normal_68f2fdff8e2aa.jpg"
im = np.asarray(Image.open(SRC).convert("L"), float)
H, W = im.shape
dark = gaussian_filter(im, 40) - gaussian_filter(im, 2.0)
LATS = [75, 60, 45, 30, 15, 0]
POLES = {"N": (2258.0, 802.0), "S": (2258.0, 2538.0)}
TH = np.radians(np.arange(-180, 180, 0.5))
TRACK = {("N", 15): (2270, 176), ("N", 0): (2270, 72)}
SEEDS = {("N", 15): [(2270, 176), (1500, 300), (910, 800), (1140, 1380), (2270, 1490), (3340, 1400), (3610, 840), (3050, 300)],
         ("N", 0): [(2270, 70), (1300, 220), (590, 1000), (960, 1600), (2270, 1650), (3580, 1600), (3900, 1120), (3300, 250)]}


def ray(P, th, sgn, rmax=2400):
    r = np.arange(20, rmax, 1.0)
    x, y = P[0] + r * math.sin(th), P[1] + r * math.cos(th) * sgn
    inside = (x >= 2) & (x < W - 2) & (y >= 2) & (y < H - 2)
    v = map_coordinates(dark, [y, x], order=1, mode="nearest"); v[~inside] = np.nan
    return r, v, (r[inside].max() if inside.any() else 0)


def peaks(r, v, thr=6.0):
    vv = np.nan_to_num(v, nan=-1e9)
    m = (vv[2:-2] > thr) & (vv[2:-2] >= vv[1:-3]) & (vv[2:-2] >= vv[3:-1])
    idx = np.where(m)[0] + 2
    return np.array([r[i] for i in idx if vv[i] >= vv[max(0, i - 6):i + 7].max()])


def basis(th, n):
    cols = [np.ones_like(th)]
    for k in range(1, n + 1):
        cols += [np.cos(k * th), np.sin(k * th)]
    return np.stack(cols, 1)


def fit(th, r, n, w0=None):
    A = basis(th, n)
    c0 = np.linalg.lstsq(A, r, rcond=None)[0] if w0 is None else w0
    f = least_squares(lambda c: A @ c - r, c0, loss="soft_l1", f_scale=4.0)
    return f.x


out = {}
for lobe in "NS":
    P = POLES[lobe]; sgn = 1 if lobe == "N" else -1
    rays = [ray(P, t, sgn) for t in TH]
    pk = [peaks(r, v) for r, v, _ in rays]
    rin = np.array([m for *_, m in rays])
    # start: up/down radii from the first and middle rays, sides assumed 1.9 times (ellipse)
    up = {"N": [126, 251, 407, 512, 628, 725], "S": [166, 311, 492, 644, 814, 976]}[lobe]
    dn = {"N": [120, 253, 402, 550, 693, 847], "S": [165, 294, 463, 612, 754, 889]}[lobe]
    rings, prev = [], None
    for k, lat in enumerate(LATS):
        b = (up[k] + dn[k]) / 2
        asp = {"N": [1.95, 1.86, 1.9, 1.92, 2.05, 2.1], "S": [1.9] * 6}[lobe][k]  # side/centre-line ratio, read off the scan
        guess = 1 / np.sqrt((np.cos(TH) / b) ** 2 + (np.sin(TH) / (asp * b)) ** 2)  # TH=0 toward the equator
        guess = guess + (dn[k] - up[k]) / 2 * np.cos(TH)
        steps = ((0.18, 3), (0.08, 5), (0.035, 8), (0.02, 10))
        if (lobe, lat) in TRACK:
            # follow the drawn ring from its top crossing of the centre line, both ways round
            import ridge
            x0, y0 = TRACK[(lobe, lat)]
            if lat == 0:
                a1 = ridge.follow(dark, (x0, y0), (1, 0), stop=lambda p, n: p[1] > 1636)
                a2 = ridge.follow(dark, (x0, y0), (-1, 0), stop=lambda p, n: p[1] > 1636)
            else:
                # east branch: round to the bottom of the centre line; west branch: stops above the American coast,
                # where the drawn coast runs into the ring (the gap is bridged by the smooth fit)
                a1 = ridge.follow(dark, (x0, y0), (1, 0), stop=lambda p, n: p[1] > 1400 and p[0] < x0 + 250)
                a2 = ridge.follow(dark, (x0, y0), (-1, 0), stop=lambda p, n: p[1] > 1340)
                # the lower west quarter is crossed by the drawn coast; fill it with the east branch's lower part mirrored
                ylo = np.maximum.accumulate(a1[:, 1]); cut = np.where((ylo > 1450) & (a1[:, 1] < ylo - 40))[0]
                if len(cut): a1 = a1[:cut[0]]  # the follower leaves the ring where a coast meets it near the centre line
                a1 = np.concatenate([a1, [(x0, 1495.0)] * 20])  # the measured centre-line crossing (map_dateline.json)
                low = a1[a1[:, 1] > 1340]
                a2 = np.concatenate([a2, np.stack([2 * x0 - low[:, 0], low[:, 1]], 1)])
            pts = np.concatenate([a1, a2])
            if lat == 0:  # the bottom of the 0 deg ring is the drawn equator line between the two ends
                xb = np.linspace(a2[-1][0], a1[-1][0], 300); pts = np.concatenate([pts, np.stack([xb, np.full_like(xb, 1649.0)], 1)])
            a = np.arctan2(pts[:, 0] - P[0], (pts[:, 1] - P[1]) * sgn); rr = np.hypot(pts[:, 0] - P[0], pts[:, 1] - P[1])
            o = np.argsort(a); a, rr = a[o], rr[o]
            n = 14 if lat == 0 else 5; coef = np.linalg.lstsq(basis(a, n), rr, rcond=None)[0]; cur = basis(TH, n) @ coef
            ts, rs = a, rr
            A = basis(ts, n); res = rs - A @ coef; off = cur > rin - 3
            rings.append(dict(lat=lat, r_px=cur.tolist(), n_points=int(len(ts)), rms_px=float(np.sqrt(np.median(res ** 2))),
                              off_photo_share=float(off.mean()), fourier_order=n, method="line follower"))
            prev = cur
            print(lobe, lat, "followed points", len(ts), "median-rms px %.2f" % np.sqrt(np.median(res ** 2)))
            continue
        if (lobe, lat) in SEEDS:
            # hand-read control points on the scan (full-resolution pixels) for the two outer north rings,
            # where coastlines lie close to the rings; the fit below then follows the drawn line
            pts = np.array(SEEDS[(lobe, lat)], float)
            a = np.arctan2(pts[:, 0] - P[0], (pts[:, 1] - P[1]) * sgn); rr = np.hypot(pts[:, 0] - P[0], pts[:, 1] - P[1])
            o = np.argsort(a); a, rr = a[o], rr[o]
            guess = np.interp(TH, np.concatenate([a - 2 * np.pi, a, a + 2 * np.pi]), np.concatenate([rr] * 3))
            steps = ((0.05, 6), (0.03, 8), (0.02, 10))
        cur = guess
        for band, n in steps:
            ts, rs = [], []
            for i, t in enumerate(TH):
                tol = max(10.0, band * cur[i])
                c = pk[i][np.abs(pk[i] - cur[i]) <= tol] if len(pk[i]) else []
                if prev is not None:
                    c = [x for x in c if x > prev[i] + 20]
                if len(c):
                    x = min(c, key=lambda x: abs(x - cur[i])); ts.append(t); rs.append(x)
            ts, rs = np.array(ts), np.array(rs)
            coef = fit(ts, rs, n)
            cur = basis(TH, n) @ coef
        A = basis(ts, n); res = rs - A @ coef
        off = cur > rin - 3
        rings.append(dict(lat=lat, r_px=cur.tolist(), n_points=int(len(ts)), rms_px=float(np.sqrt(np.median(res ** 2))),
                          off_photo_share=float(off.mean()), fourier_order=n))
        prev = cur
        print(lobe, lat, "points", len(ts), "median-rms px %.2f" % np.sqrt(np.median(res ** 2)), "off-photo share %.2f" % off.mean())
    out[lobe] = dict(pole=P, theta_deg=np.degrees(TH).tolist(), rings=rings)
json.dump(dict(source=SRC, method=__doc__, lobes=out), open("../data/presenter_rings.json", "w"))

rgb = Image.open(SRC).convert("RGB"); d = ImageDraw.Draw(rgb)
for lobe, col in (("N", (220, 30, 30)), ("S", (30, 60, 220))):
    P = POLES[lobe]; sgn = 1 if lobe == "N" else -1
    for rg in out[lobe]["rings"]:
        pts = [(P[0] + r * math.sin(t), P[1] + r * math.cos(t) * sgn) for t, r in zip(TH, rg["r_px"])]
        d.line(pts + [pts[0]], fill=col, width=6)
rgb.thumbnail((1600, 1600)); rgb.save("WORK/dsim/rings_check.jpg", quality=85)
