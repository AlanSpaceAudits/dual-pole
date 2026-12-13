"""Test 1, part 2: Africa and Australia as the presenter drew them on his map scan (read only:
sources/website/assets/normal_68f2fe07a5751.jpg, 4608 x 3456 px). Dark ink = (blur 25 px - blur 1.2 px) > 14, grown by 4 px
to close pen gaps. The drawn meridians and the drawn equator cut each continent into cells; each cell inside the coastline
is filled from a seed point (seeds listed below, each checked on the overlay figure), the cells are joined (closing,
radius 14 px) and holes filled. Three areas: inner edge of the coast line, line centre (+9 px), outer edge (+18 px).
Scale: the map's own 0 deg side scale (km_per_px in presenter_grid.json). Writes ../data/test1_drawn.json, ../figs/t1_drawn.png."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, label, binary_dilation, binary_closing, binary_fill_holes
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from common import *
SCAN = os.path.join(DOS, "sources", "website", "assets", "normal_68f2fe07a5751.jpg")
im = np.asarray(Image.open(SCAN).convert("L"), float)
dark = (gaussian_filter(im, 25) - gaussian_filter(im, 1.2)) > 14
CASES = {"aus": dict(box=(2950, 1850, 3600, 2500), seeds=[(3130, 2060), (3250, 2100), (3380, 2050), (3430, 2050), (3250, 2330), (3150, 2100)]),
         "afr": dict(box=(1700, 1250, 2600, 2050), seeds=[(1760, 1450), (1900, 1450), (2030, 1450), (2170, 1450), (2320, 1520), (2420, 1560), (2350, 1600),
                                                           (2040, 1700), (2170, 1750), (2300, 1700), (2150, 1900), (1900, 1550)])}
disk = lambda r: (lambda yy, xx: xx ** 2 + yy ** 2 <= r * r)(*np.mgrid[-r:r + 1, -r:r + 1])
KP = GRID["km_per_px"]; out = {}; masks = {}
for k, c in CASES.items():
    x0, y0, x1, y1 = c["box"]; sub = binary_dilation(dark[y0:y1, x0:x1], iterations=4); lab, _ = label(~sub); m = np.zeros_like(sub)
    for sx, sy in c["seeds"]:
        l = lab[sy - y0, sx - x0]; reg = lab == l
        assert l and not (reg[0].any() or reg[-1].any() or reg[:, 0].any() or reg[:, -1].any()), (k, sx, sy)
        m |= reg
    full = binary_fill_holes(binary_closing(np.pad(m, 30), structure=disk(14)))[30:-30, 30:-30]
    cen = binary_dilation(full, structure=disk(9)); outer = binary_dilation(cen, structure=disk(9))
    out[k] = dict(px_inner=int(full.sum()), px_centre=int(cen.sum()), px_outer=int(outer.sum()), box=c["box"], seeds=c["seeds"])
    for t in ("inner", "centre", "outer"):
        out[k]["km2_" + t] = out[k]["px_" + t] * KP ** 2
    masks[k] = (cen, sub)
    cols = np.where(cen.any(0))[0]; rows_ = np.where(cen.any(1))[0]
    out[k]["width_km"] = float((cols[-1] - cols[0] + 1) * KP); out[k]["height_km"] = float((rows_[-1] - rows_[0] + 1) * KP)
out["ratio"] = {t: out["afr"]["px_" + t] / out["aus"]["px_" + t] for t in ("inner", "centre", "outer")}
out["km_per_px"] = KP; out["scan"] = "presenter's map scan (website asset normal_68f2fe07a5751.jpg)"
dump(out, "test1_drawn.json"); print(json.dumps({k: v for k, v in out.items() if k in ("ratio",)}), out["afr"]["km2_centre"], out["aus"]["km2_centre"])

C = style()
fig, axs = plt.subplots(1, 2, figsize=(14, 6.4))
for ax, k, lab_ in zip(axs, ("afr", "aus"), ("Africa as drawn", "Australia as drawn")):
    x0, y0, x1, y1 = CASES[k]["box"]; cen, sub = masks[k]
    rgb = np.stack([im[y0:y1, x0:x1] / 255] * 3, -1) * 0.85
    rgb[cen] = rgb[cen] * 0.35 + np.array([1.0, 0.77, 0.16]) * 0.65
    ax.imshow(rgb, extent=[0, (x1 - x0) * KP / 1000, (y1 - y0) * KP / 1000, 0])
    ax.set_title(f"{lab_}: {out[k]['km2_centre']/1e6:.1f} M km² on his sheet"); ax.set_xlabel("thousand km (map scale)"); ax.grid(False)
fig.suptitle(f"The presenter's drawing: Africa ÷ Australia = {out['ratio']['centre']:.2f} (line centre; {out['ratio']['outer']:.2f} to {out['ratio']['inner']:.2f} from the outer to the inner edge of the pen line)")
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t1_drawn.png"), dpi=105); plt.close(fig)
