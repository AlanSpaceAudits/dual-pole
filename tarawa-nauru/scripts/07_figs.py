"""Figures: regional map (globe), the two places on the presenter's sheet, and the traceroute triangle bound."""
import json, math
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from PIL import Image, ImageDraw, ImageFont
g = json.load(open("data/gnss_baseline_stats.json")); cs = json.load(open("data/computed_sats_transits.json"))
K = (g["kiri_last"]["lat"], g["kiri_last"]["lon"]); N = (g["naur_last"]["lat"], g["naur_last"]["lon"])
land = json.load(open("TOOLS/fe_model/assets/ne_110m_land.geojson"))
plt.style.use("dark_background")
# 1. orthographic view centred between the islands
lat0, lon0 = math.radians(0.4), math.radians(170)
def ortho(la, lo):
    la, lo = np.radians(la), np.radians(lo)
    cosc = math.sin(lat0) * np.sin(la) + math.cos(lat0) * np.cos(la) * np.cos(lo - lon0)
    x = np.cos(la) * np.sin(lo - lon0); y = math.cos(lat0) * np.sin(la) - math.sin(lat0) * np.cos(la) * np.cos(lo - lon0)
    return np.where(cosc > 0, x, np.nan), np.where(cosc > 0, y, np.nan)
f, ax = plt.subplots(figsize=(10, 10), dpi=120); ax.set_aspect("equal"); ax.axis("off")
t = np.linspace(0, 2 * np.pi, 400); ax.fill(np.cos(t), np.sin(t), color="#0b2a4a")
for feat in land["features"]:
    geo = feat["geometry"]; polys = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
    for poly in polys:
        a = np.array(poly[0]); x, y = ortho(a[:, 1], a[:, 0]); ax.fill(x, y, color="#3a4a3a", lw=0)
for la in range(-80, 90, 10):
    x, y = ortho(np.full(361, la), np.linspace(-180, 180, 361)); ax.plot(x, y, color="#2b4766", lw=.5)
for lo in range(-180, 180, 10):
    x, y = ortho(np.linspace(-90, 90, 181), np.full(181, lo)); ax.plot(x, y, color="#2b4766", lw=.5)
x, y = ortho(np.zeros(361), np.linspace(-180, 180, 361)); ax.plot(x, y, color="#e04040", lw=1.5)
x, y = ortho(np.linspace(-90, 90, 181), np.full(181, 180.0)); ax.plot(x, y, color="#ffc428", lw=1, ls="--")
gx, gy = ortho(np.linspace(K[0], N[0], 50), np.linspace(K[1], N[1], 50)); ax.plot(gx, gy, color="#40e070", lw=3)
for (la, lo), nm in ((K, "Tarawa (KIRI)"), (N, "Nauru (NAUR)")):
    x, y = ortho(la, lo); ax.plot(x, y, "o", ms=11, color="#ffc428", mec="k"); ax.text(x + .02, y + .02, nm, fontsize=14, weight="bold")
ax.text(0, -1.06, "red: equator; dashed: 180° line; green: 700.06 km measured by the survey stations", ha="center", fontsize=11, color="#c9d1dc")
ax.set_xlim(-1.05, 1.05); ax.set_ylim(-1.1, 1.05)
f.tight_layout(); f.savefig("figs/globe_view.png"); plt.close(f)
# zoom panel: equirectangular regional map
f, ax = plt.subplots(figsize=(11, 6), dpi=120)
for feat in land["features"]:
    geo = feat["geometry"]; polys = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
    for poly in polys:
        a = np.array(poly[0]); ax.fill(a[:, 0], a[:, 1], color="#3a4a3a")
ax.axhline(0, color="#e04040", lw=1.5); ax.axvline(180, color="#ffc428", ls="--", lw=1)
ax.plot([K[1], N[1]], [K[0], N[0]], color="#40e070", lw=3)
for (la, lo), nm in ((K, "Tarawa"), (N, "Nauru"), ((5.32, 162.98), "Kosrae (EMCS)"), ((6.96, 158.21), "Pohnpei (EMCS)")):
    ax.plot(lo, la, "o", color="#ffc428", ms=10, mec="k"); ax.text(lo + .3, la + .3, nm, fontsize=12)
ax.set_xlim(155, 182); ax.set_ylim(-6, 10); ax.set_xlabel("longitude (° E)"); ax.set_ylabel("latitude"); ax.grid(alpha=.2)
ax.set_title("Tarawa and Nauru either side of the equator near the 180° line")
f.tight_layout(); f.savefig("figs/region.png"); plt.close(f)
# 2. presenter's sheet: the two places from the digitised grid
G = json.load(open("../doris_sim/data/presenter_grid.json"))
kpp = G["km_per_px"]; cx, cy = G["centre_px"]
sc = Image.open("../sources/website/assets/normal_68f2fdff8e2aa.jpg").convert("RGB")
d = ImageDraw.Draw(sc); F = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", 70)
pts = {}
for nm, key in (("Tarawa", "kiri_sheet_km"), ("Nauru", "naur_sheet_km")):
    xk, yk = cs["sheet"][key]; px, py = cx + xk / kpp, cy - yk / kpp; pts[nm] = (px, py)
H = sc.height
canvas = Image.new("RGB", (sc.width, H + 400), (230, 230, 230)); canvas.paste(sc, (0, 0)); d = ImageDraw.Draw(canvas)
(ax_, ay_), (bx_, by_) = pts["Tarawa"], pts["Nauru"]
d.line([(ax_, ay_), (bx_, by_)], fill=(220, 30, 30), width=18)
for nm, (px, py) in pts.items():
    d.ellipse((px - 40, py - 40, px + 40, py + 40), fill=(255, 196, 0), outline=(0, 0, 0), width=8)
    d.text((px + 60, py - 40), nm, fill=(200, 20, 20), font=F, stroke_width=4, stroke_fill=(255, 255, 255))
d.text((60, H + 60), f"On this sheet: {cs['sheet']['presenter_grid_straight_km']:,.0f} km apart (straight line, the map's own scale).", fill=(0, 0, 0), font=F)
d.text((60, H + 200), f"Measured by the survey stations: {g['geodesic_mean_m']/1000:,.2f} km.", fill=(20, 120, 40), font=F)
canvas.thumbnail((1800, 1800)); canvas.save("figs/presenter_sheet.jpg", quality=88)
print(pts, canvas.size)
