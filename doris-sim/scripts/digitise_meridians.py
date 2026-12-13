"""Meridian crossings of each digitised latitude ring, read on the meridian scan (same tripod: the equator line and
the centre line agree within 2 px between the two photos, so the ring curves are used with that offset)."""
import json, math
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

ASSETS = "../../sources/website/assets/"
SRC = ASSETS + "normal_68f2fe07a5751.jpg"
im = np.asarray(Image.open(SRC).convert("L"), float); H, W = im.shape
dark = gaussian_filter(im, 30) - gaussian_filter(im, 1.5)
DX, DY = -2.0, 1.0
R = json.load(open("../data/presenter_rings.json"))
out = {}
for lobe in "NS":
    L = R["lobes"][lobe]; P = L["pole"]; sgn = 1 if lobe == "N" else -1
    th0 = np.radians(L["theta_deg"])
    out[lobe] = []
    for rg in L["rings"]:
        th = np.radians(np.arange(-180, 180, 0.05))
        r = np.interp(th, np.concatenate([th0 - 2 * np.pi, th0, th0 + 2 * np.pi]), np.concatenate([rg["r_px"]] * 3))
        x = P[0] + r * np.sin(th) + DX; y = P[1] + r * np.cos(th) * sgn + DY
        ins = (x > 3) & (x < W - 3) & (y > 3) & (y < H - 3)
        # sample a 9 px band across the ring and keep the darkest value (tolerates a few px of ring error)
        nx, ny = np.gradient(y), -np.gradient(x); nn = np.hypot(nx, ny) + 1e-9; nx, ny = nx / nn, ny / nn
        v = np.max([map_coordinates(dark, [y + o * ny, x + o * nx], order=1, mode="nearest") for o in range(-4, 5)], 0)
        v[~ins] = np.nan
        # arc length step
        ds = np.hypot(np.gradient(x), np.gradient(y))
        win = np.maximum(3, (12 / np.maximum(ds, 1e-3)).astype(int))
        pk = []
        for i in range(len(v)):
            if not np.isfinite(v[i]) or v[i] < 10: continue
            w = win[i]; seg = v[max(0, i - w):i + w + 1]
            if v[i] >= np.nanmax(seg): pk.append(float(np.degrees(th[i])))
        out[lobe].append(dict(lat=rg["lat"], peaks_deg=pk, off_photo_deg=float(np.degrees(np.sum(~ins) * 0.05 * math.pi / 180) * 0 + (~ins).mean() * 360)))
        print(lobe, rg["lat"], len(pk), np.round(sorted(pk), 1).tolist()[:60])
json.dump(out, open("WORK/dsim/meridian_peaks.json", "w"))
