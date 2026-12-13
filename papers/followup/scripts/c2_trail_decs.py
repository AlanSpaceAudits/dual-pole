"""Claim 2: declinations reached by the measured star trails in the Hawaii footage.
Input: the Star Trails app's own declination layout of each run (*_declination.png, one row per declination, the fitted
pole at the bottom) and dec_top from its results file. Trail segments are found as thin horizontal streaks in the layout:
high-pass image, smoothed along the row and across it, a pixel is on a streak when the along-row signal is above 4 times the
robust noise and 3 times the across-row signal; connected streak pixels at least MINW px long and at most 7 px high form one
segment. The declination of a segment is the layout row of its centre. The visible pole is the north celestial pole for
these northern sites (the app gives the sense for the all-sky runs; for single photos the sense is taken from the site
latitude). Writes data/c2_trail_decs.json and figs/c2_<run>_segments.png (layout with the segments marked, and the count by
declination)."""
import glob, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__)); FU = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from gallery_load import load
Image.MAX_IMAGE_PIXELS = None
G = load(); runs = G["runs"]
RUNS = ["MaunaKea_Hawaii_N19.8_Gemini_2006_fulldome", "MaunaKea_Hawaii_N19.8_Gemini_2010_fisheye", "MaunaKea_Hawaii_N19.8_NOIRLab_2025",
        "MaunaKea_Hawaii_N19.8_NOIRLab_2025_swirl", "MaunaKea_Hawaii_N19.8_Gemini_2004_Leonid", "Mokuleia_Oahu_Hawaii_N21.6_Nishioka_2013",
        "blind14", "blind05", "NOIRLAB-GEMINI-N-WEST_20261127"]
MINW = 24


def segments(path, top):
    a = np.asarray(Image.open(path).convert("L"), float)
    H, W = a.shape
    sky = a > 0
    hp = a - ndi.gaussian_filter(a, 6)
    along = ndi.uniform_filter1d(hp, 11, axis=1)
    across = np.abs(ndi.uniform_filter1d(hp, 11, axis=0))
    v = hp[sky]
    noise = 1.4826 * np.median(np.abs(v - np.median(v))) if v.size else 1.0
    m = (along > 4 * noise / np.sqrt(11)) & (along > 3 * across) & sky
    lab, n = ndi.label(m)
    segs = []
    for i, sl in enumerate(ndi.find_objects(lab)):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if w >= MINW and h <= 7:
            yc = (sl[0].start + sl[0].stop - 1) / 2
            d = top - (yc + 0.5) / H * (top + 90.0)  # layout value: visible pole at -90
            segs.append((float(-d), int(w), sl))  # declination with the visible pole north
    return a, segs, H, W


out = {}
for clip in RUNS:
    r = runs[clip]; js = json.load(open(r["res"])); top = float(js["sky"]["dec_top"])
    path = glob.glob(r["dir"] + "/*_declination.png")[0]
    a, segs, H, W = segments(path, top)
    decs = np.array([s[0] for s in segs])
    bands = {}
    for lo in range(-90, 90, 5):
        k = int(((decs >= lo) & (decs < lo + 5)).sum()); bands[lo] = k
    south = decs[decs < 0]
    # southernmost band with at least 10 segments (a single false streak cannot set the limit)
    sb = min((lo for lo, k in bands.items() if k >= 10), default=None)
    out[clip] = dict(dec_top=top, south_flag=js["sky"].get("south"), n_segments=len(segs), n_south=int(len(south)),
                     frac_south=float(len(south) / max(len(segs), 1)), min_dec=float(decs.min()) if len(decs) else None,
                     p1_dec=float(np.percentile(decs, 1)) if len(decs) else None, southernmost_band_10=sb,
                     bands={str(k): v for k, v in bands.items() if v}, layout_bottom_dec=90.0, layout_top_dec=-top)
    # figure: layout with segments, and counts by declination
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(13, 4.2), gridspec_kw=dict(width_ratios=[3.2, 1]), dpi=150)
    ext = [-180, 180, 90, -top]
    ax.imshow(np.clip(a / max(np.percentile(a[a > 0], 99.5), 1), 0, 1) ** 0.8, cmap="gray", extent=ext, aspect="auto")
    ax.set_ylim(-top, 90)
    for d, w, sl in segs:
        x0 = sl[1].start / W * 360 - 180; x1 = sl[1].stop / W * 360 - 180
        ax.plot([x0, x1], [d, d], color="#ff4d4d" if d < 0 else "#3aa0ff", lw=0.6)
    ax.axhline(0, color="#f0b400", lw=1.2)
    ax.set_xlabel("hour angle in the layout (deg)"); ax.set_ylabel("declination (deg)")
    ax.set_title("Declination layout (Star Trails app) with the trail segments found", fontsize=9)
    ys = np.arange(-90, 90, 5)
    bx.barh(ys + 2.5, [bands[int(y)] for y in ys], height=4.6, color=["#ff4d4d" if y < 0 else "#3aa0ff" for y in ys])
    bx.axhline(0, color="#f0b400", lw=1.2); bx.set_ylim(-top, 90); bx.set_xlabel("trail segments per 5° band")
    bx.set_title("Count by declination", fontsize=9)
    for x in (ax, bx):
        x.set_yticks(range(-80, 91, 20))
    fig.tight_layout(); fig.savefig(os.path.join(FU, "figs", f"c2_{clip.replace('.', 'p')}_segments.png"), facecolor="white"); plt.close(fig)
    o = out[clip]
    print(f"{clip:45s} top {top:5.1f} segs {o['n_segments']:5d} south {o['n_south']:5d} ({o['frac_south']:.2f}) min {o['min_dec']:.1f} p1 {o['p1_dec']:.1f} band10 {sb}")
json.dump(out, open(os.path.join(FU, "data", "c2_trail_decs.json"), "w"), indent=1)
