"""Figures for the Stripe 82 drift-scan test. Reads data/derived/*, writes figs/*.png."""
import json, os, sys
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch, Circle
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DER, FIG, RAW = f"{ROOT}/data/derived", f"{ROOT}/figs", f"{ROOT}/data/raw"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure  # noqa: E402
os.makedirs(FIG, exist_ok=True)
R = json.load(open(f"{DER}/results.json"))
S = pd.read_csv(f"{DER}/stars_pos.csv")
P = pd.read_csv(f"{DER}/point_r.csv")
SH = pd.read_csv(f"{DER}/shape_by_frame.csv")
M = pd.read_csv(f"{DER}/matches.csv")
FRG = pd.read_csv(f"{DER}/rg_fits.csv")
RR = pd.read_csv(f"{DER}/run_rates.csv")
RUNS = {r["run"]: r for r in R["runs"]}
PIX, TC, TRG = R["pix"], R["turn_cross"], R["turn_rg"]
BG, FG, GRID = "#0d1016", "#dde3ec", "#2a3344"
RUNC = {94: "#7fb6ff", 125: "#5fe08a", 1755: "#ffd36b", 3360: "#c792ea", 3384: "#ff9e64"}
GAL, DAVE = "#ff5c5c", "#ffb347"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": "#121722", "savefig.facecolor": BG, "text.color": FG, "axes.labelcolor": FG,
                     "xtick.color": FG, "ytick.color": FG, "axes.edgecolor": "#4a5263", "grid.color": GRID, "font.size": 11,
                     "axes.titlesize": 12, "legend.facecolor": "#161c27", "legend.edgecolor": "#33405a"})


def save(fig, name):
    fig.savefig(f"{FIG}/{name}", dpi=110, bbox_inches="tight")
    plt.close(fig)


def dave_L(dec, run):
    """Cross-scan smear (px) in one 54 s crossing on the presenter-sheet model."""
    return np.abs(dec) * RUNS[run]["rel_rate"] * TC * 3600 / PIX


GAL_L = R["gal_cross_px"]

# ------------------------------------------------------------------ 1. drift-scan diagram
fig, ax = plt.subplots(1, 2, figsize=(13, 5.6), gridspec_kw=dict(width_ratios=[1, 1.15]))
a = ax[0]; a.set_xlim(0, 10); a.set_ylim(0, 8); a.axis("off")
a.add_patch(Rectangle((0, 0), 10, 0.8, color="#26303f"))
a.text(5, 0.35, "Apache Point Observatory, 32.8° N (telescope parked, does not track)", ha="center", fontsize=9.5)
a.add_patch(Rectangle((4.3, 0.8), 1.4, 1.2, color="#4a5263")); a.plot([5, 6.6], [2.0, 5.2], color="#9aa6b8", lw=10, solid_capstyle="butt")
a.text(5.2, 1.3, "2.5 m", ha="center", fontsize=9)
for k, yy in enumerate([5.6, 6.2, 6.8]):
    for xx in np.arange(1.0, 9.5, 1.3):
        a.add_patch(Circle((xx + 0.35 * k, yy), 0.06, color="#ffffff"))
a.annotate("", xy=(1.2, 7.45), xytext=(8.8, 7.45), arrowprops=dict(arrowstyle="-|>", color="#ffd36b", lw=2))
a.text(5, 7.65, "the sky turns west at 15.04″ per second (15° per hour, the sidereal rate)", ha="center", color="#ffd36b", fontsize=9.5)
a.text(5, 5.0, "stars on the celestial equator, ±1.26°, drift through the fixed field of view", ha="center", fontsize=9.5, color="#c9d4e3")
a.set_title("A fixed telescope; the sky drifts through it", color=FG)
b = ax[1]; b.set_xlim(-0.5, 7.3); b.set_ylim(-1.4, 6.6); b.axis("off")
bands = list("riuzg"); colors = {"r": "#ff8a80", "i": "#d48cff", "u": "#7fb6ff", "z": "#b0b0b0", "g": "#5fe08a"}
for c in range(6):
    for k, bb in enumerate(bands):
        y0 = 5.2 - k * 1.15
        b.add_patch(Rectangle((c + 0.6, y0), 0.8, 0.8, color=colors[bb], alpha=0.35, ec=colors[bb]))
        b.text(c + 1.0, y0 + 0.4, bb, ha="center", va="center", fontsize=9)
    b.text(c + 1.0, 6.15, f"camcol {c + 1}", ha="center", fontsize=8.5)
b.text(1.0, -0.55, "south edge\n−1.26°", ha="center", fontsize=8.5); b.text(6.0, -0.55, "north edge\n+1.26°", ha="center", fontsize=8.5)
b.annotate("", xy=(0.25, 0.3), xytext=(0.25, 6.0), arrowprops=dict(arrowstyle="-|>", color="#ffd36b", lw=2))
b.text(0.05, 3.1, "star motion\n(and TDI\ncharge shift)", rotation=90, ha="center", va="center", fontsize=8.5, color="#ffd36b")
b.annotate("", xy=(6.95, 0.6), xytext=(6.95, 5.95), arrowprops=dict(arrowstyle="-|>", color="#9aa6b8", lw=1.2))
b.text(7.15, 3.2, "≈ 54 s per CCD, ≈ 287 s r → g", rotation=90, va="center", fontsize=8.5, color="#9aa6b8")
b.set_title("Camera: 30 CCDs, 2048 × 2048 px, 0.396″ per px", color=FG)
fig.text(0.5, -0.04, "Time-delay-and-integrate (TDI): the charge in each CCD column moves one row every 26.322 ms, the same rate as the star images. "
         "A star stays round only if it moves straight down its column at that one rate. Any sideways drift, or a different rate, draws it into a streak.",
         ha="center", fontsize=9.5, wrap=True, color="#c9d4e3")
save(fig, "f01_drift_scan.png")

# ------------------------------------------------------------------ 2. coverage map
fr = pd.read_csv(f"{DER}/frames_meta.csv")
fig, a = plt.subplots(figsize=(13, 4.2))
seen = set()
for _, g in S.groupby(["run", "field", "camcol"]):
    run = int(g.run.iloc[0])
    ra = ((g.ra.values + 180) % 360) - 180
    lab = None if run in seen else f"run {run} ({RUNS[run]['utc'][:10]}, {RUNS[run]['strip']} strip, {RUNS[run]['bands']})"
    seen.add(run)
    a.add_patch(Rectangle((ra.min(), g.dec.min()), ra.max() - ra.min(), g.dec.max() - g.dec.min(), color=RUNC[run], alpha=0.55, label=lab))
a.set_xlim(-55, 60); a.set_ylim(-1.5, 1.5); a.axhline(0, color="#ffd36b", lw=0.8, ls="--")
tk = np.arange(-60, 61, 15); a.set_xticks(tk); a.set_xticklabels([f"{((t / 15) % 24):.0f}h" for t in tk])
a.set_xlabel("Right ascension (sky position, not a ground longitude)"); a.set_ylabel("Declination (°)")
a.invert_xaxis(); a.legend(loc="upper center", ncol=3, fontsize=8.5, bbox_to_anchor=(0.5, -0.18)); a.grid(alpha=0.4)
a.set_title("Frames measured: six camera columns from −1.27° to +1.27°, at 20.6h, 21h, 0h, 2.6h and 3.7h of right ascension")
save(fig, "f02_coverage.png")


# ------------------------------------------------------------------ helpers for images
IMC = {}


def image(run, fld, cc, band="r"):
    k = (run, fld, cc, band)
    if k not in IMC:
        _, d = measure.read_idr(f"{RAW}/idR/idR-{run:06d}-{band}{cc}-{fld:04d}.fit.Z")
        img, _, _ = measure.calibrate(d)
        IMC[k] = img
    return IMC[k]


def predicted(img, L):
    """Every source drawn out across the scan by a uniform motion of L pixels during the crossing."""
    noise = 1.4826 * np.median(np.abs(img - np.median(img)))
    sm = ndi.gaussian_filter(img, 1.0)
    mask = ndi.binary_dilation(sm > 2.5 * noise / 1.8, iterations=4)
    sig = np.where(mask, img, 0.0)
    base = np.where(mask, np.random.default_rng(1).normal(0, noise, img.shape), img)
    n = max(int(round(L)), 1)
    return base + ndi.uniform_filter1d(sig, n, axis=1, mode="constant")


def stretch(x, noise, top):
    return np.arcsinh(np.clip(x, -2 * noise, None) / (2 * noise)) / np.arcsinh(top / (2 * noise))


def pick_star(run, fld, cc):
    g = P[(P.run == run) & (P.field == fld) & (P.camcol == cc) & (P.snr > 250) & (P.peak_raw < 30000) & (P.x > 330) & (P.x < 1718) & (P.y > 60) & (P.y < 1300)]
    g = g.iloc[(g.e - g.e.median()).abs().argsort()]
    return g.iloc[0]


# ------------------------------------------------------------------ 3. real stamps, every camcol, three right ascensions and other nights
cols = [(3384, 35), (3384, 369), (3384, 736), (3360, 27), (1755, 76), (94, 168), (125, 442)]
fig, ax = plt.subplots(6, len(cols), figsize=(1.75 * len(cols), 11.2))
for j, (run, fld) in enumerate(cols):
    for i, cc in enumerate(range(6, 0, -1)):
        a = ax[i, j]
        img = image(run, fld, cc)
        g = P[(P.run == run) & (P.field == fld) & (P.camcol == cc) & (P.snr > 250) & (P.peak_raw < 30000) & (P.x > 330) & (P.x < 1718) & (P.y > 60) & (P.y < 1300)]
        for _, st in g.iloc[(g.e - g.e.median()).abs().argsort()].iterrows():
            x, y = int(round(st.x)), int(round(st.y))
            cut = img[y - 20:y + 21, x - 20:x + 21]
            if cut[18:23, 18:23].max() >= cut.max():  # no brighter neighbour in the stamp
                break
        pk = max(cut[18:23, 18:23].max(), 1e-3)
        a.imshow(np.arcsinh(np.clip(cut, -pk, pk) / (0.02 * pk)), cmap="gray", origin="lower")
        a.set_xticks([]); a.set_yticks([])
        a.text(1, 37, f"{st.dec:+.2f}°", color="#ffd36b", fontsize=8)
        a.text(1, 1.5, f"e={st.e:.2f}", color="#9fe0b0", fontsize=7.5)
        if j == 0:
            a.set_ylabel(f"camcol {cc}", fontsize=9)
        if i == 0:
            a.set_title(f"run {run}\nRA {round(fr[(fr.run == run) & (fr.field == fld)].ra_bore.iloc[0] / 15, 1) % 24:.1f}h\n{RUNS[run]['utc'][:10]}", fontsize=8.5)
fig.suptitle("Raw idR stars, r filter, 41 × 41 px (16″ × 16″). North edge at top, south edge at bottom. Scan direction is up the page.", fontsize=10.5, y=0.995)
fig.tight_layout()
save(fig, "f03_real_stamps.png")

# ------------------------------------------------------------------ 4. strips: real vs Dave vs drifting sky, three camcols
run, fld = 3384, 369
fig, ax = plt.subplots(9, 1, figsize=(13, 8.6))
for k, cc in enumerate([6, 4, 1]):
    img = image(run, fld, cc)
    st = pick_star(run, fld, cc)
    y = int(round(st.y)); y0 = int(np.clip(y - 60, 0, 1361 - 120))
    noise = 1.4826 * np.median(np.abs(img - np.median(img)))
    dec = float(P[(P.run == run) & (P.field == fld) & (P.camcol == cc)].dec.median())
    Ld = float(dave_L(dec, run))
    panels = [(img, f"camcol {cc}, Dec {dec:+.2f}°: real raw frame (run {run}, field {fld}, RA 0.0h)", FG),
              (predicted(img, Ld), f"same frame if the presenter-sheet divergence were real: every star drawn out {Ld:.0f} px across the scan", DAVE),
              (predicted(img, GAL_L), f"same frame on the drifting-sky rule (0.25° per degree turned): every star drawn out {GAL_L:.0f} px", GAL)]
    for m, (im, lab, c) in enumerate(panels):
        a = ax[3 * k + m]
        a.imshow(stretch(im[y0:y0 + 120], noise, 400), cmap="gray", origin="lower", vmin=0, vmax=1, aspect="equal")
        a.set_xticks([]); a.set_yticks([])
        a.text(8, 100, lab, color=c, fontsize=9, bbox=dict(facecolor="#000000aa", edgecolor="none", pad=1.5))
fig.suptitle("A 2048 × 120 px strip (13.5′ across the scan × 48″ along it) of three CCDs: what is on the chip, and what each model draws from it", fontsize=10.5, y=0.995)
fig.tight_layout(h_pad=0.35)
save(fig, "f04_strips_real_vs_predicted.png")

# ------------------------------------------------------------------ 5. single-star zoom: real | Dave | drifting sky
fig, ax = plt.subplots(3, 3, figsize=(12.5, 6.6), gridspec_kw=dict(width_ratios=[1, 1, 4.2]))
for i, cc in enumerate([6, 4, 1]):
    img = image(run, fld, cc)
    st = pick_star(run, fld, cc)
    x, y = int(round(st.x)), int(round(st.y))
    noise = 1.4826 * np.median(np.abs(img - np.median(img)))
    Ld = float(dave_L(st.dec, run))
    pd_ = predicted(img, Ld); pg = predicted(img, GAL_L)
    top = img[y - 20:y + 21, x - 20:x + 21].max()
    for j, (im, w, lab, c) in enumerate([(img, 20, "real", FG), (pd_, 20, f"presenter sheet: {Ld:.0f} px", DAVE), (pg, 300, f"drifting sky: {GAL_L:.0f} px", GAL)]):
        a = ax[i, j]
        x0 = max(x - w, 0)
        a.imshow(stretch(im[y - 20:y + 21, x0:x + w + 1], noise, top), cmap="gray", origin="lower", vmin=0, vmax=1)
        a.set_xticks([]); a.set_yticks([])
        a.set_title(f"camcol {cc}, Dec {st.dec:+.2f}°: {lab}" if j == 0 else lab, fontsize=9.5, color=c)
fig.suptitle("One star, same stretch: the real image and the two predictions (TDI frame, scan direction up)", fontsize=10.5)
fig.tight_layout()
save(fig, "f05_star_real_vs_predicted.png")

# ------------------------------------------------------------------ 6. elongation vs declination with predicted curves
fig, ax = plt.subplots(1, 2, figsize=(13, 5.0))
a = ax[0]
for run, g in SH.groupby("run"):
    a.errorbar(g.dec, g.e, yerr=g.e_err, fmt="o", ms=4.5, color=RUNC[run], label=f"measured, run {run}", alpha=0.9)
dd = np.linspace(-1.27, 1.27, 201)
sig = R["sig_px_median"]
PE = pd.read_csv(f"{DER}/pred_elong.csv")
for run in (94, 3384):
    g = PE[PE.run == run].groupby("camcol")[["dec", "e_dave"]].mean().sort_values("dec")
    a.plot(g.dec, g.e_dave, "-" if run == 94 else "--", color=DAVE, lw=2, marker="D", ms=4,
           label=f"presenter sheet, same stars, ground point {RUNS[run]['sub_lon']:.0f}° (run {run})")
gg = PE.groupby("camcol")[["dec", "e_gal"]].mean().sort_values("dec")
a.plot(gg.dec, gg.e_gal, color=GAL, lw=2, label="drifting sky, same stars (0.25° per degree turned)")
Lg = GAL_L
a.set_xlabel("Declination (°)"); a.set_ylabel("Elongation 1 − b/a (median per CCD)"); a.set_ylim(0, 1.02); a.grid(alpha=0.4)
a.legend(fontsize=7.6, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2); a.set_title("Elongation across the stripe, r filter")
a = ax[1]
for run, g in SH.groupby("run"):
    a.plot(g.dec, g.fx, "o", color=RUNC[run], ms=4.5, label=f"across scan, run {run}")
    a.plot(g.dec, g.fa, "^", color=RUNC[run], ms=4.5, mfc="none")
for run in (94, 3384):
    L = dave_L(dd, run)
    fx0 = float(SH[SH.run == run].fx.min())
    a.plot(dd, 2.3548 * np.sqrt((fx0 / 2.3548) ** 2 + (L * PIX) ** 2 / 12), color=DAVE, lw=2, ls="-" if run == 94 else "--")
a.axhline(2.3548 * np.sqrt((1.2 / 2.3548) ** 2 + (Lg * PIX) ** 2 / 12), color=GAL, lw=2)
a.set_yscale("log"); a.set_ylim(0.7, 250)
a.set_xlabel("Declination (°)"); a.set_ylabel("FWHM (arcsec, log scale)"); a.grid(alpha=0.4, which="both")
a.text(0, 95, f"drifting sky: {2.3548 * np.sqrt((1.2 / 2.3548) ** 2 + (Lg * PIX) ** 2 / 12):.0f}″ across the scan", color=GAL, ha="center", fontsize=9)
a.text(-1.25, 9, "presenter sheet (orange)", color=DAVE, fontsize=9)
a.set_title("FWHM across the scan (dots) and along it (open triangles)")
fig.tight_layout()
save(fig, "f06_elongation_vs_dec.png")

# ------------------------------------------------------------------ 7. cross-scan offset between filters vs time
fig, ax = plt.subplots(1, 2, figsize=(13, 5.0))
tb = {"r": 0.0, **R["dt_bands"]}
a = ax[0]
for cc, mk in [(6, "o"), (1, "s")]:
    for run in (3384, 3360):
        g = M[(M.run == run) & (M.camcol == cc)]
        med = [0.0] + [float(g[g.band == b].dx.median()) for b in "iuzg"]
        a.plot([tb[b] for b in "riuzg"], med, mk + "-", color=RUNC[run], ms=6, label=f"measured, camcol {cc}, run {run}")
tt = np.linspace(0, R["dt_rg"], 50)
for cc, dec in [(6, 1.15), (1, -0.95)]:
    a.plot(tt, np.sign(dec) * abs(dec) * RUNS[3384]["rel_rate"] * tt * 15.041 / PIX, color=DAVE, lw=2, ls="-" if cc == 6 else "--",
           label=f"presenter sheet, camcol {cc} (Dec {dec:+.2f}°)")
a.set_xlabel("Seconds after the r filter (r, i, u, z, g)"); a.set_ylabel("Cross-scan offset from the r position (px)")
a.grid(alpha=0.4); a.legend(fontsize=7.8); a.set_title("Same stars in five filters, 287 s apart: cross-scan offset")
a = ax[1]
for cc, mk in [(6, "o"), (1, "s")]:
    g = M[(M.run == 3384) & (M.camcol == cc)]
    med = [0.0] + [float(g[g.band == b].dx.median()) for b in "iuzg"]
    a.plot([tb[b] for b in "riuzg"], med, mk + "-", color=RUNC[3384], ms=6)
for cc, dec in [(6, 1.15), (1, -0.95)]:
    a.plot(tt, np.sign(dec) * RUNS[3384]["rel_rate"] * abs(dec) * tt * 15.041 / PIX, color=DAVE, lw=2, ls="-" if cc == 6 else "--")
    a.plot(tt, np.sign(dec) * 0.25 * tt * 15.041 / PIX, color=GAL, lw=2, ls="-" if cc == 6 else "--")
a.axhspan(-1024, 1024, color="#33405a", alpha=0.35)
a.text(150, 600, "one CCD width (±1024 px)", fontsize=8.5, ha="center")
a.text(250, 2300, "drifting sky, north", color=GAL, fontsize=9, ha="right"); a.text(250, -2300, "drifting sky, south", color=GAL, fontsize=9, ha="right", va="top")
a.set_ylim(-3000, 3000); a.set_xlabel("Seconds after the r filter"); a.set_ylabel("Cross-scan offset (px)")
a.grid(alpha=0.4); a.set_title("Same, full scale: the drifting sky leaves the CCD")
fig.tight_layout()
save(fig, "f07_crossscan_drift.png")

# ------------------------------------------------------------------ 8. along-scan time r -> g per camcol (one rate)
fig, a = plt.subplots(figsize=(13, 4.4))
for (run, fld), g in FRG.groupby(["run", "field"]):
    a.errorbar(g.dec, g.dt_med, yerr=g.dt_err, fmt="o-", ms=5, color=RUNC[run], label=f"run {run}, field {fld}", alpha=0.85)
a.set_xlabel("Declination (°)"); a.set_ylabel("r → g crossing time (s)"); a.grid(alpha=0.4); a.legend(fontsize=8.5, ncol=2)
m = float(FRG.dt_med.mean())
a.set_ylim(m - 0.4, m + 0.4)
a.set_title(f"Time for each star to go from the r row to the g row: {m:.2f} s at every declination, every night")
save(fig, "f08_along_scan_time.png")

# ------------------------------------------------------------------ 9. whole-run declination of the camera's north and south edges
fig, a = plt.subplots(figsize=(13, 4.6))
from astropy.io import fits
for run in sorted(RR.run.unique()):
    h = fits.open(f"{RAW}/astrom/asTrans-{run:06d}.fit")
    for cc, idx, ls in [(1, 1, "--"), (6, 26, "-")]:
        d = h[idx].data
        t = (d["mjd"] - d["mjd"][0]) * 24
        nu = (d["d"] + d["f"] * 1024.0) * 3600
        a.plot(t, nu - nu.mean(), ls, color=RUNC[run], lw=1.1, label=f"run {run}, camcol {cc}")
a.set_ylim(-3, 3); a.set_xlabel("Hours since the start of the run"); a.set_ylabel("Change in declination at the CCD centre (″)")
a.grid(alpha=0.4); a.legend(fontsize=7.5, ncol=5, loc="lower center")
r94 = RUNS[94]
a.set_title(f"Declination seen at a fixed pixel, all night: flat within ±2″. Presenter sheet: {r94['dave_nu_slope_arcsec_h_115']:.0f}″ per hour at ±1.15°; drifting sky: {R['gal_nu_slope_arcsec_h']:.0f}″ per hour")
save(fig, "f09_whole_run_dec.png")

# ------------------------------------------------------------------ 10. presenter sheet: gap and growth rate
sc = pd.DataFrame(R["sheet_curve"])
fig, ax = plt.subplots(1, 2, figsize=(13, 4.6))
a = ax[0]
a.semilogy(sc.lon, sc.gap_km / 1.609344, color=DAVE)
a.axhline(30, color="#5fe08a", ls="--"); a.text(-175, 36, "globe: 30 miles at every longitude", color="#5fe08a", fontsize=9)
a.set_xlabel("Longitude of the ground points (°, east +)"); a.set_ylabel("Gap on the presenter's sheet (miles)")
a.grid(alpha=0.4, which="both"); a.set_title("Ground points 15 mi north and 15 mi south of the equator")
a = ax[1]
k = sc[(sc.lon.abs() >= 3)]
a.semilogy(k.lon, np.abs(k.rel), color=DAVE)
for run, rm in RUNS.items():
    a.axvline(rm["sub_lon"], color=RUNC[run], lw=1.3)
    a.text(rm["sub_lon"] + 1, {94: 2e-4, 125: 6e-4, 1755: 2e-4, 3360: 6e-4, 3384: 2e-4}[run], str(run), color=RUNC[run], fontsize=8, rotation=90)
for v in (-90, 90):
    a.axvline(v, color="#9aa6b8", ls=":")
a.set_xlabel("Longitude of the ground points (°)"); a.set_ylabel("Growth of the gap per degree turned (fraction)")
a.set_ylim(1e-4, 1); a.grid(alpha=0.4, which="both"); a.set_title("d(ln gap)/dλ; coloured lines: ground point of each run")
fig.tight_layout()
save(fig, "f10_presenter_sheet.png")

print("figures done")
