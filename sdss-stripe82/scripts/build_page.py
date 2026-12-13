"""Build the standalone page SDSS_Stripe82_Parallel_Trails_Test.html (figures embedded)."""
import base64, html, json, os, re
import numpy as np
import pandas as pd
from astropy.io import fits

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DER, FIG, RAW = f"{ROOT}/data/derived", f"{ROOT}/figs", f"{ROOT}/data/raw"
OUT = f"{ROOT}/SDSS_Stripe82_Parallel_Trails_Test.html"
R = json.load(open(f"{DER}/results.json"))
RUNS = {r["run"]: r for r in R["runs"]}
SH = pd.read_csv(f"{DER}/shape_by_frame.csv")
P = pd.read_csv(f"{DER}/point_r.csv")
FRG = pd.read_csv(f"{DER}/rg_fits.csv")
RR = pd.read_csv(f"{DER}/run_rates.csv")
FM = pd.read_csv(f"{DER}/frames_meta.csv")
E = html.escape
ACC = "11 December 2026"
PIX, TC, TRG, W = R["pix"], R["turn_cross"], R["turn_rg"], R["sid_rate_arcsec"]


def img(name, cap, alt=None):
    b = base64.b64encode(open(f"{FIG}/{name}", "rb").read()).decode()
    return f'<figure><img alt="{E(alt or cap)}" src="data:image/png;base64,{b}"><figcaption>{cap}</figcaption></figure>'


def vid(name, poster, label, color):
    """Muted looping video, embedded (base64) with its poster frame."""
    v = base64.b64encode(open(f"{ROOT}/video/{name}", "rb").read()).decode()
    pimg = base64.b64encode(open(f"{ROOT}/video/{poster}", "rb").read()).decode()
    return (f'<figure style="margin:0"><figcaption style="font-size:1em;color:{color};font-weight:700;margin:0 0 .3em">{label}</figcaption>'
            f'<video controls loop muted playsinline autoplay preload="auto" poster="data:image/jpeg;base64,{pimg}" style="width:100%;border-radius:6px;background:#000">'
            f'<source type="video/mp4" src="data:video/mp4;base64,{v}"></video></figure>')


def photo(name, cap, credit, style=""):
    b = base64.b64encode(open(f"{FIG}/site/{name}", "rb").read()).decode()
    return f'<figure style="{style}"><img alt="{E(cap)}" src="data:image/jpeg;base64,{b}"><figcaption>{cap} <span class=m>{credit}</span></figcaption></figure>'


def site_block():
    CC = '<a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>'
    return (f'<h3 id="site">The telescope and camera</h3>'
            f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:1em;align-items:start">'
            f'{photo("sdss_telescope.jpg", "The Sloan Foundation 2.5 m telescope at Apache Point Observatory, New Mexico (32.8° N, 105.8° W, 2788 m). The open frame around the tube is the wind baffle. For Stripe 82 the telescope stays parked at declination 0°.", "Photo: Sloan Digital Sky Survey, " + CC + ".")}'
            f'{photo("sdss_telescope_observing_gaulme.jpg", "The same telescope at night. The building that covers it in the day rolls away, so the telescope works in the open air.", "Photo: SDSS/Patrick Gaulme, " + CC + ".")}'
            f'{photo("apo_site_rc.jpg", "Apache Point Observatory: the SDSS telescope building (right, with its roll-off enclosure) and the ARCSAT dome (left).", "Photo: -r.c. (Wikimedia Commons), public domain.")}'
            f'{photo("sdss_filter_curves.jpg", "Response of the five SDSS filters u, g, r, i, z. The camera has one row of CCDs for each filter.", "Figure: Sloan Digital Sky Survey, " + CC + ".")}</div>'
            f'{photo("sdss_camera_faceplate_annotated.jpg", "The SDSS imaging camera: 30 CCDs (2048 × 2048 px each) in 6 columns and 5 filter rows. This analysis used all six columns (camcols 1 to 6, −1.27° to +1.27°) and all five filter rows (r in every field; r, i, u, z, g in runs 3360 and 3384). Box and text added by us.", "Photo: Sloan Digital Sky Survey, " + CC + "; annotated.", "max-width:820px")}'
            f'<p class=m>Sources and licences: Wikimedia Commons file pages (accessed {ACC}) and the SDSS Image Use Policy, which provides SDSS images under CC BY with the credit "Sloan Digital Sky Survey" (https://www.sdss4.org/collaboration/image-use-policy/). SDSS web site: https://www.sdss.org.</p>')


def video_block():
    if not os.path.exists(f"{ROOT}/video/video_meta.json"):
        return ""
    meta = json.load(open(f"{ROOT}/video/video_meta.json"))
    full = lambda k, n: f'<a href="video/{n}">{n}</a> ({meta[k]["duration"]:.0f} s, {meta[k]["size"] / 1e6:.0f} MB, 1080p)'
    return (f'<section id="video"><h2>Watch: our own time-lapse from the raw data</h2>'
            f'<p>The raw TDI strip is a time record: each row is 26.3 ms of time. Played as a time-lapse (20 times faster), it shows what the fixed telescope recorded as the sky drifted through it: six CCD columns from −1.06° to +1.27°, run 3384, filter r, 16 fields (9.5 minutes). Each star draws its own trail. The right-hand video moves the same real stars by the two divergence models.</p>'
            f'<div style="display:grid;grid-template-columns:1fr 1fr;gap:1em">'
            f'{vid("SDSS_Stripe82_Timelapse_Real_loop.mp4", "SDSS_Stripe82_Timelapse_Real_poster.jpg", "Real data", "#5fe08a")}'
            f'{vid("SDSS_Stripe82_Timelapse_DualPole_loop.mp4", "SDSS_Stripe82_Timelapse_DualPole_poster.jpg", "If the dual pole were true (simulation from the real stars)", "#ff8a80")}</div>'
            f'<p class=m>Full videos with narration cards (download): {full("real", "SDSS_Stripe82_Drift_Scan_Raw_Data.mp4")}; {full("dual", "SDSS_Stripe82_If_Dual_Pole_Were_True.mp4")}. '
            f'The real video also shows the same stars in five filters and the split-screen models; the simulation uses the presenter-sheet divergence (κ = {k84:.5f} per degree turned, ground point {-r84["sub_lon"]:.1f}° W) and the drifting-sky rule (0.25° per degree turned), each applied to the real star positions and brightnesses.</p></section>')


def yt(vid, t, label=None):
    h, m, s = t // 3600, (t % 3600) // 60, t % 60
    lab = label or (f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}")
    return f'<a class=ts href="https://www.youtube.com/watch?v={vid}&amp;t={t}s">{lab}</a>'


def ts(s):
    p = [int(x) for x in s.split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]


NP = "nvuEbv_QKaU"


def q(txt, *links):
    return f'<blockquote>"{E(txt)}" <span class=qs>({" ; ".join(links)})</span></blockquote>'


def f(x, n=2):
    return f"{x:.{n}f}"


def badge(v):
    return {"TRUE": '<span class="badge bt">H₀ falsified</span>', "FALSE": '<span class="badge bf">Failed to falsify H₀</span>', "OPEN": '<span class="badge bo">OPEN</span>'}[v]

# ---------------------------------------------------------------- classical Popperian framing (same text as the review paper)
# H1: the claim is true. H0: the claim is false. Each test lists the results that would falsify H0.
HYP_ALL = {
 "claim1": {
  "h1": "Satellites run on a circuit that comes through every 90 minutes, 60 or 32 of them at one exact latitude, 62 miles (100 km) above the surface; each pass moves the next one 60° over, and at the outer points nothing holds them.",
  "h0": "Satellites do not run on a 90-minute circuit at one exact latitude 62 miles (100 km) above the surface.",
  "conds": [
   "Measured GPS pseudoranges and laser ranges near 100 km for satellites high in the sky, and no measured range far above it.",
   "The closest approaches of each satellite (Doppler zero crossings) at one latitude only, with no satellite passing closest to stations north and south of it on one pass.",
   "One repeat time of about 90 minutes for every satellite, and one beacon passed every 90 minutes.",
   "Successive passes shifted by 15° or 60°.",
   "No measured passes over beacons at high northern and southern latitudes."
  ]
 },
 "claim2": {
  "h1": "After the March crossing the Sun's declination changes by one degree a day, then by two, three, four and five degrees a day, and the Sun crosses the equator on March 21 and September 21 every year.",
  "h0": "The Sun's declination does not change by one degree a day rising to five degrees a day, and the crossing is not fixed on March 21 and September 21 every year.",
  "conds": [
   "A measured daily change of the Sun's declination near 1° a day after the crossing, growing to 2° to 5° a day toward the solstices.",
   "A move to the south after the March crossing at the northern stations.",
   "Crossing dates on March 21 and September 21 in every year, measured or computed."
  ]
 },
 "claim3": {
  "h1": "A compass works only when level; on a ball the needle would point at your feet, so a compass could not work; and a compass points only north, not south.",
  "h0": "On a ball a level compass would not point at your feet and would still work, and a compass does not point only north.",
  "conds": [
   "A measured level field H of zero, or near zero, at observatories away from the poles, so that a level needle has nothing to turn it.",
   "A field that does not dip into the ground in the north and out of it in the south in the way one field around one body gives (no match between measured dip and the IGRF-14 model).",
   "A horizontal field that points north at one end of the needle only, with no opposite direction along the same line."
  ]
 },
 "claim4": {
  "h1": "The ground distance between 1° N and 1° S near the 180° line is very large, as the presenter's map shows.",
  "h0": "The ground distance between 1° N and 1° S near the 180° line is not very large.",
  "conds": [
   "Measured distances across the equator in the named zone near the sheet values: about 39,853 km for Tarawa to Nauru and 37,000 km to 40,000 km for the other zone pairs.",
   "GNSS baselines (survey, single differences, Doppler zero crossings) between KIRI and NAUR near the sheet distance.",
   "Flight times, cable lengths, signal travel times, pressure-wave and seismic arrival times that need the sheet distances, not the globe distances.",
   "Measured satellite ranges that fit the links drawn on the presenter's map."
  ]
 },
 "claim5": {
  "h1": "Northern and southern star trails converge and diverge because the stars turn as two separate rotations (two discs), and the cited paper supports this.",
  "h0": "Northern and southern star trails do not converge and diverge as two separate rotations, and the cited paper does not support this.",
  "conds": [
   "Footage in which no single rotation lays the trails flat: a rotation miss for the fixed sky as large as, or larger than, the miss for a drifting sky.",
   "Axes fitted from each hemisphere alone that are not one line, or turn rates that differ between the two hemispheres.",
   "Southern footage that turns about a pole not at the site's latitude.",
   "A cited paper that derives a change in the separation of the stars, not the projection of one rotation onto a flat focal plane."
  ]
 },
 "sdss": {
  "h1": "No rectilinear image shows stars north and south of the celestial equator moving parallel; stars 15 miles north and south of the equator drift wider apart going west; they are parallel only between 90° E and 90° W.",
  "h0": "A rectilinear image shows stars north and south of the celestial equator moving parallel at one rate, and those stars do not drift apart going west.",
  "conds": [
   "Star images in the raw drift-scan frames elongated across the scan: streaks of 9 to 46 px (presenter sheet) or 512 px (drifting sky).",
   "A measured cross-scan drift κ different from zero, near 507 × 10⁻⁵ per degree turned (presenter sheet).",
   "Different crossing rates for stars north and south of the equator.",
   "A declination of each star that changes over a night."
  ]
 }
}
OUTCOME = "Failed to falsify H₀ · H₁ cannot be true."


def hyp_block(key):
    h = HYP[key]
    items = "".join(f"<li>{x}</li>" for x in h["conds"])
    return (f'<div class=hyp><h3>Hypotheses</h3><p><b>H₁:</b> {h["h1"]}</p><p><b>H₀:</b> {h["h0"]}</p></div>'
            f'<div class=fals><h3>Conditions for falsifiability of H₀</h3><p>H₀ is falsified if the measurements show:</p><ol>{items}</ol></div>')


def outcome_line(key):
    n = len(HYP[key]["conds"])
    return (f'<p class=outc><b>Conditions for falsifiability checked:</b> 1 to {n}. None is met.</p>'
            f'<p class=outc><b>{OUTCOME}</b></p>')


HYP_CSS = (".hyp{border:1px solid #6b7280;border-radius:8px;padding:.3em 1.1em .5em;margin:1em 0}"
           ".fals{border:1px solid #c2410c;border-radius:8px;padding:.3em 1.1em .5em;margin:1em 0}"
           ".hyp h3,.fals h3{margin:.4em 0}.fals h3{color:#f08a4b}.outc{margin:.3em 0}")

HYP = {"sdss": HYP_ALL["sdss"]}



# ------------------------------------------------------------------ numbers used in the text
r84, r60, r94 = RUNS[3384], RUNS[3360], RUNS[94]
gal1, galrg = R["gal_cross_px"], R["gal_rg_px"]
k84 = r84["rel_rate"]
dave1_84 = 1.25 * k84 * TC * 3600 / PIX
dave1_94 = 1.25 * r94["rel_rate"] * TC * 3600 / PIX
daverg_c6 = 1.15 * k84 * TRG * 3600 / PIX
tr = R["trend_fx_absdec"]
fx0, fx12 = tr[0][0], tr[0][0] + 1.2 * tr[0][1]
Lx_lim = np.sqrt(12) * np.sqrt((fx12 / 2.3548) ** 2 - (fx0 / 2.3548) ** 2)
sig = R["sig_px_median"]
e_ex_d = 1 - sig / np.sqrt(sig ** 2 + dave1_84 ** 2 / 12)
e_ex_g = 1 - sig / np.sqrt(sig ** 2 + gal1 ** 2 / 12)
bc = pd.DataFrame(R["by_camcol"])
rg = pd.DataFrame(R["rg_by_camcol"])
ns = R["dt_north_minus_south"]
ns_max = max(abs(x["d"]) for x in ns)
nu_sl = RR.nu_slope_arcsec_h.abs().max()
nu_rms = RR.nu_rms_arcsec.max()
rate_ns = RR.pivot(index="run", columns="camcol", values="rate_arcsec_s")
rate_ns_max = float((rate_ns[6] - rate_ns[1]).abs().max())
kap, kap_e = R["kappa_meas"], R["kappa_meas_err"]
subl = [RUNS[r]["sub_lon"] for r in RUNS]
n_stars = R["n_point_r"]
n_fields = len(FM.groupby(["run", "field"]))
kmin, kmax = min(r['rel_rate'] for r in RUNS.values()), max(r['rel_rate'] for r in RUNS.values())
Ld_min, Ld_max = 1.25 * kmin * TC * 3600 / PIX, 1.25 * kmax * TC * 3600 / PIX
chip_pred = 0.2256 * k84 * TRG * 3600 / PIX
chip_meas = R["rg_slope_wmean"] * 2048
c6dec, c1dec = R["rg_by_camcol"][5]["dec"], R["rg_by_camcol"][0]["dec"]

# worked example: one real star through asTrans
st = P[(P.run == 3384) & (P.field == 369) & (P.camcol == 6) & (P.snr > 250) & (P.peak_raw < 30000) & (P.x > 330) & (P.x < 1718) & (P.y > 60) & (P.y < 1300)]
st = st.iloc[(st.e - st.e.median()).abs().argsort()].iloc[0]
h = fits.open(f"{RAW}/astrom/asTrans-003384.fit")
node, incl = h[0].header["NODE"], h[0].header["INCL"]
t6 = h[26].data
t6 = t6[t6["field"] == 369][0]
row, col = st.y, st.x
rowm = row + t6["dRow0"] + t6["dRow1"] * col + t6["dRow2"] * col ** 2 + t6["dRow3"] * col ** 3
colm = col + t6["dCol0"] + t6["dCol1"] * col + t6["dCol2"] * col ** 2 + t6["dCol3"] * col ** 3
mu = t6["a"] + t6["b"] * rowm + t6["c"] * colm
nu = t6["d"] + t6["e"] * rowm + t6["f"] * colm
fr6 = FM[(FM.run == 3384) & (FM.field == 369) & (FM.camcol == 6) & (FM.band == "r")].iloc[0]
lst = (fr6.ha + fr6.ra_bore) % 360
gmst = (fr6.ra_bore - fr6.sub_lon) % 360

# ------------------------------------------------------------------ tables
runs_tbl = "".join(
    f"<tr><td>{r}</td><td>{RUNS[r]['utc'][:10]}</td><td>{RUNS[r]['utc'][11:16]} to {RUNS[r]['utc_end'][11:16]}</td><td>{RUNS[r]['strip']}</td>"
    f"<td>{', '.join(str(x) for x in RUNS[r]['fields'])}</td>"
    f"<td>{', '.join(f'{round(FM[(FM.run == r) & (FM.field == fl)].ra_bore.iloc[0] / 15, 1) % 24:.1f}h' for fl in RUNS[r]['fields'])}</td>"
    f"<td>{RUNS[r]['bands']}</td><td>{RUNS[r]['alt']:.1f}°</td><td>{RUNS[r]['ha']:+.1f}°</td><td>{-RUNS[r]['sub_lon']:.1f}° W</td></tr>"
    for r in sorted(RUNS))
cam_tbl = "".join(
    f"<tr><td>{int(x.camcol)}</td><td>{x.dec_lo:+.2f} to {x.dec_hi:+.2f}</td><td>{int(x.n)}</td><td>{x.e:.3f} ± {x.e_err:.3f}</td><td>{x.ex:+.3f} ± {x.ex_err:.3f}</td>"
    f"<td>{x.fa:.2f}</td><td>{x.fx:.2f}</td>"
    f"<td>{1 - sig / np.sqrt(sig ** 2 + (max(abs(x.dec_lo), abs(x.dec_hi)) * k84 * TC * 3600 / PIX) ** 2 / 12):.2f}</td><td>{e_ex_g:.2f}</td></tr>"
    for x in bc.itertuples())
rg_tbl = "".join(
    f"<tr><td>{int(x.camcol)}</td><td>{x.dec:+.2f}</td><td>{int(x.n)}</td><td>{x.A_mean:+.2f} ± {x.A_sd:.2f}</td><td>{x.dt_mean:.3f} ± {x.dt_sd:.3f}</td>"
    f"<td>{np.sign(x.dec) * abs(x.dec) * k84 * TRG * 3600 / PIX:+.0f}</td><td>{np.sign(x.dec) * galrg:+.0f}</td></tr>"
    for x in rg.itertuples())
rate_tbl = "".join(
    f"<tr><td>{int(r)}</td><td>{RUNS[int(r)]['utc'][:10]}</td><td>{g.hours.iloc[0]:.1f} h ({g.hours.iloc[0] * 15.041:.0f}°)</td>"
    f"<td>{g[g.camcol == 1].rate_arcsec_s.iloc[0]:.5f}</td><td>{g[g.camcol == 6].rate_arcsec_s.iloc[0]:.5f}</td>"
    f"<td>{g[g.camcol == 1].nu_slope_arcsec_h.iloc[0]:+.2f} / {g[g.camcol == 6].nu_slope_arcsec_h.iloc[0]:+.2f}</td>"
    f"<td>{g.nu_rms_arcsec.max():.2f}</td><td>±{RUNS[int(r)]['rel_rate'] * 1.15 * 15.041 * 3600:.0f}</td><td>±{R['gal_nu_slope_arcsec_h']:.0f}</td></tr>"
    for r, g in RR.groupby("run"))
pred_tbl = "".join(
    f"<tr><td>{r}</td><td>{-RUNS[r]['sub_lon']:.1f}° W</td><td>{RUNS[r]['rel_rate']:.4f}</td><td>{1.25 * RUNS[r]['rel_rate'] * TC * 3600 / PIX:.1f} px ({1.25 * RUNS[r]['rel_rate'] * TC * 3600:.1f}″)</td>"
    f"<td>{1.25 * RUNS[r]['rel_rate'] * TRG * 3600 / PIX:.0f} px</td><td>{gal1:.0f} px</td><td>{galrg:.0f} px</td></tr>"
    for r in sorted(RUNS))

CSS = """body{font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;background:#0d1016;color:#dde3ec;margin:0}
main{max-width:1240px;margin:auto;padding:1em 1.6em 4em}a{color:#7fb6ff}h1{font-size:2.0em;margin:.3em 0 .1em;line-height:1.25}
h2{border-bottom:1px solid #334;padding-bottom:.25em;margin-top:2.6em;font-size:1.55em}h3{margin-top:1.6em;font-size:1.2em;color:#f0f4fa}
h4{margin-top:1.5em;font-size:1.08em;color:#ffd36b}figure{margin:1em 0}img{max-width:100%;border-radius:6px;display:block}
figcaption{font-size:.87em;color:#9aa6b8;margin-top:.3em}.m{color:#9aa6b8;font-size:.92em}.qs{font-size:.88em;color:#9aa6b8}
.tw{overflow-x:auto;margin:.6em 0}table.sum{border-collapse:collapse;width:100%}table.sum td,table.sum th{border:1px solid #2a3344;padding:.35em .55em;font-size:.9em;text-align:left;vertical-align:top}
table.sum th{background:#161c27;color:#c9d4e3}blockquote{background:#1b2230;margin:.7em 0;padding:.55em 1em;border-left:3px solid #6a7890}
.key{background:#1b2230;border-left:4px solid #ffc428;padding:.6em 1.1em;margin:1em 0}.concl{background:#141a24;border:1px solid #33405a;border-radius:8px;padding:.4em 1.1em .8em;margin:1.6em 0}
.badge{display:inline-block;font-size:.72em;font-weight:800;letter-spacing:.06em;padding:.12em .6em;border-radius:4px;vertical-align:middle;margin-left:.3em}
.bt{background:#1f6f3d;color:#eafff0}.bf{background:#9b2626;color:#fff0f0}.bo{background:#4a5263;color:#eef1f6}
.eq{background:#121722;border:1px solid #2a3344;border-radius:6px;padding:.55em 1em;margin:.7em 0;font-family:"DejaVu Serif",Georgia,serif;font-size:1.05em;overflow-x:auto}
.eq .n{float:right;color:#9aa6b8;font-family:system-ui,sans-serif;font-size:.85em}.wk{background:#16201a;border-left:4px solid #5fe08a;padding:.5em 1em;margin:.7em 0;font-size:.95em}
.var{font-size:.92em;color:#c9d4e3}.toc{background:#141a24;border:1px solid #2a3344;border-radius:8px;padding:.5em 1.2em;margin:1em 0}
.dr{color:#ff8a80}.dv{color:#ffb347}code{background:#1b2230;padding:0 .3em;border-radius:3px}"""

# ------------------------------------------------------------------ page
body = f"""
<h1>SDSS Stripe 82: do stars just north and just south of the celestial equator cross a fixed telescope in parallel straight lines at one rate?</h1>
<p class=m>Aether Cosmology Research Group. Built {ACC} from raw drift-scan frames of the Sloan Digital Sky Survey (SDSS DR17). Images: Sloan Digital Sky Survey (SDSS DR17).</p>

<div class=key><p><b>Result.</b> {n_stars:,} isolated stars in {R['n_frames']} raw frames ({n_fields} sky fields, 5 nights from 1998 to 2002, right ascension 20.6h to 3.7h, declination −1.27° to +1.27°) are round, with a median elongation of {R['median_e']:.3f}.
The same stars, seen again in four more filters up to {R['dt_rg']:.0f} s later, sit at the same column to within a few pixels, at the north edge and at the south edge.
North and south stars take the same time to cross the camera (difference at most {ns_max:.3f} s in {R['dt_rg']:.0f} s), and over whole nights of 5 to 8 hours the declination at a fixed pixel stays within ±2″.
The presenter-sheet divergence predicts streaks of {Ld_min:.0f} to {Ld_max:.0f} px and filter-to-filter shifts of about {daverg_c6:.0f} px; the drifting-sky rule predicts {gal1:.0f} px streaks and {galrg:.0f} px shifts. Neither is in the data.</p></div>

{video_block()}
<nav class=toc><b>Contents</b> <span class=m>(<a href="#video">watch the time-lapse</a>)</span><ol>
<li><a href="#claims">The claims</a></li><li><a href="#drift">What drift scanning is</a></li><li><a href="#data">The data</a></li>
<li><a href="#method">Method, step by step</a></li><li><a href="#math">The math and the transforms</a></li><li><a href="#results">Results</a></li>
<li><a href="#ifright">If the claimed divergence were present</a></li><li><a href="#concl">Outcome</a></li><li><a href="#limits">Limits</a></li><li><a href="#sources">Sources</a></li></ol></nav>

<section id="claims"><h2>1. The claims</h2>
<h3>Dave, New Perspective stream, 12 December 2026</h3>
<p class=m>Video: "Roohif Claims A Rectilinear Lense Shows Converging &amp; Diverging N/S Stars..." (YouTube {NP}). The quotes come from a Whisper machine transcript. Its timestamps are machine timestamps, and it does not name the speakers. The speaker names here come from context: at {yt(NP, ts('0:44:25'))} a speaker says "That's what Dave's been saying."</p>
{q("Do you agree with the same thing parallel and truly didn't converge or diverge, you should be able to show many examples of star trails of the north and south looking like they don't converge and diverge. You have none.", yt(NP, ts('0:01:45')) + " to " + yt(NP, ts('0:01:57')))}
{q("So then where's your rectilinear lens at the equator showing them all parallel then?", yt(NP, ts('0:44:19')), "repeated at " + yt(NP, ts('0:44:52')) + ", " + yt(NP, ts('0:45:03')) + ", " + yt(NP, ts('0:45:15')))}
{q("And right at the celestial equator, there's a divergence and convergence that's consistent at certain longitude separations, like between the 90 east and 90 west, is where they would be somewhat parallel. But outside of that, we don't have anything showing them, say, parallel.", yt(NP, ts('0:47:22')) + " to " + yt(NP, ts('0:47:38')))}
<p>The question put to Dave about two observers under the ground points of two stars, 15 miles north and 15 miles south of the equator, as both go west:</p>
{q("So the 30 mile distance between them, as they just keep traveling west, is that 30 miles going to go 30 miles?", yt(NP, ts('0:47:52')) + " to " + yt(NP, ts('0:47:56')))}
{q("It would get wider and wider apart, yeah.", yt(NP, ts('0:47:57')))}
{q("So you do think that would happen though, 31 miles, 32?", yt(NP, ts('0:48:01')))}
{q("I do, yes, I do.", yt(NP, ts('0:48:04')))}
<h3>The dual-pole model (E1) and the stream speakers in the dossier</h3>
{q("when they move to the West they diverge away from each other and then if you go to the other side ... they converge right here", yt('ouXf0ftgeRE', 204, 'S2 3:24') + " to " + yt('ouXf0ftgeRE', 222, 'S2 3:42'))}
{q("No, they don't. Show me that. Show me the the north and the south of stars staying parallel around a 360 degree ball. They converge and diverge no matter what you do with star trails.", yt('SOtjq61iKbo', 10335, 'S19 2:52:15'))}
{q("They literally go the opposite direction and they're separate completely and they do converge and diverge unless you can show me any different.", yt('SOtjq61iKbo', 10773, 'S19 2:59:33'))}
<p class=m>Dossier register S2.3, S19.1, S19.2. The S19 captions do not name the speakers; the dossier gives these lines to the stream's speakers who argue for the model. The model summary lists "Two star discs that converge and diverge across the celestial equator" (row 7). The claim-tests page tests the same claim with footage (<a href="../claim-tests/Dual_Pole_Claim_Tests.html#claim5">claim 5</a>).</p>
<h3>What is tested here</h3>
<ol><li>An image from a flat-field telescope camera (a rectilinear, gnomonic projection) that shows north and south equator stars moving in parallel straight lines at one rate.</li>
<li>Whether stars north and south of the equator move apart as they go west, at the rate the presenter's sheet gives for ground points 15 miles north and 15 miles south.</li>
<li>Whether the parallel motion holds outside 90° E to 90° W.</li></ol>
{hyp_block("sdss")}
</section>

<section id="drift"><h2>2. What drift scanning is</h2>
{img("f01_drift_scan.png", "Figure 1. The SDSS 2.5 m telescope stays parked on the celestial equator. The sky turns west through the field. The camera has 30 CCDs in 6 columns (camcols, 13.5′ wide each) and 5 rows (filters r, i, u, z, g in the order a star crosses them).")}
<p>For Stripe 82 the SDSS telescope at Apache Point Observatory (32.8° N, 105.8° W) points at declination 0° and does not move. The sky turns through the field at the sidereal rate, 15.04″ per second (15° per hour; the sidereal day is about 4 minutes shorter than the Sun's period). Each star image crosses each CCD from top to bottom in about 54 s.</p>
<p>The CCDs work in time-delay-and-integrate mode (TDI). The charge in each CCD column moves down one row every 26.322 ms, at the same rate as the star images move down the column. The charge of each star builds up while it follows the star, and it is read out at the bottom edge. The camera reads out a continuous image strip, 2048 columns wide, for the whole night. The survey cuts the strip into frames of 1361 rows (one "field").</p>
<p>This is why drift-scan images are a direct test of the claim. <b>A star stays round only if its image moves straight down its column at the clock rate.</b> If a star drifted sideways (across the scan) while it crossed the CCD, its charge would land in more and more columns, and it would read out as a streak across the scan. If north and south stars moved at different rates, at least one of them would not follow the clock and it would read out as a streak along the scan. The camera has one clock for all 30 CCDs.</p>
{site_block()}
</section>

<section id="data"><h2>3. The data</h2>
<div class=tw><table class=sum><tr><th>Run</th><th>Date (UTC)</th><th>Time (UTC)</th><th>Strip</th><th>Fields</th><th>Right ascension</th><th>Filters</th><th>Telescope altitude</th><th>Hour angle</th><th>Ground point of the stars</th></tr>{runs_tbl}</table></div>
<p class=m>Each field is measured in all six camcols. "Ground point" is the longitude of the point on the ground that has the stars in the field at its zenith at the time they cross the camera. It is the same for every star in a run, because the telescope does not move.</p>
{img("f02_coverage.png", "Figure 2. Sky positions of the frames. Each bar is one CCD frame (0.15° along the scan, 0.23° across). The N and S strips fill each other's gaps; together they cover −1.27° to +1.27°.")}
<h3>Right ascension is a sky position, not a ground longitude</h3>
<p>The frames cover right ascension 20.6h to 3.7h. Right ascension is a position on the sky, fixed to the stars. It does not say where on the ground the star is overhead. The ground point of a star is its right ascension minus the Greenwich sidereal time, and it moves west at 15° per hour. In a drift scan every star crosses the camera at the same hour angle, so every star in a run is measured at one ground-point longitude. In these runs that longitude is between {min(-x for x in subl):.1f}° W and {max(-x for x in subl):.1f}° W. All of them are <b>outside</b> the band 90° E to 90° W.</p>
<h3>What processing the frames have</h3>
<p><b>We used the raw <code>idR</code> files</b>, the least-processed images on the SDSS Science Archive Server. The data model says: "idR files are the raw data output by the SDSS imaging camera" (2128 × 1361 unsigned 16-bit integers, ADU), with the overscan and bias regions listed in the header. They have no bias subtraction, no flat field, no sky subtraction, no astrometric resampling and no destreaking. The header gives the time of the first row (TAI), the row clock (<code>C_OBS</code> = 26322 µs per row), the boresight position, altitude and azimuth.</p>
<p>Our own processing, the only processing applied: (1) subtract the median of the prescan and overscan columns of each amplifier half; (2) divide each column by its median, which removes the one-dimensional TDI flat field (in TDI each column is one response); (3) subtract a 64 × 64 px block-median background. There is no resampling, no interpolation and no change of the pixel grid.</p>
<p>For comparison, the calibrated <code>frame-*.fits</code> files are flat-fielded, sky-subtracted, calibrated to nanomaggies and lossy-compressed (10 significant binary digits); the data model states their WCS headers "have been altered from the fpC versions to correct for any offsets from the astrom solutions". They are not resampled, but we did not use them. The <code>asTrans</code> files (astrometric solution per field, Pier et al. 2003) are used only to give each star its right ascension and declination, and for the whole-night declination check in section 6.4.</p>
<p>Downloads: 162 raw frames and 5 <code>asTrans</code> files, 365 MB. The list of URLs and the access date are kept with the raw data.</p>
{img("f03_real_stamps.png", "Figure 3. One measured star in every camcol (rows, north edge at top) for seven fields (columns): three right ascensions in run 3384, and four more nights. Raw idR pixels after bias, flat and background only.")}
</section>

<section id="method"><h2>4. Method, step by step</h2>
<ol>
<li><b>Calibrate</b> each raw frame: bias, column flat, background (section 3).</li>
<li><b>Detect</b> sources: smooth with a Gaussian (σ = 1.5 px), keep local peaks above 10 times the noise of the smoothed image.</li>
<li><b>Keep only clean stars:</b> at least 25 px from the frame edge, no raw pixel above 50,000 ADU within 25 px (the converter saturates near 61,000), no other peak within 20 px, signal-to-noise above 40, and size within −20 % to +25 % of the most common size of bright sources in the same frame (point-like).</li>
<li><b>Measure the shape</b> of each star with adaptive Gaussian-weighted second moments (equations 7 to 9): centroid, covariance, elongation, position angle, FWHM along and across the scan.</li>
<li><b>Give each star a sky position</b> with the SDSS <code>asTrans</code> solution (equations 10 to 12), and a time: the TAI of the frame's first row plus the row number times the row clock (equation 13).</li>
<li><b>Match the same star in five filters</b> (runs 3360 and 3384, four fields, all six camcols): for each CCD pair, histogram every pair of positions over the whole frame (±2048 px across, ±1361 px along), take the peak, and match stars within 2.5 px of it. This search would find a common shift of any size that stays on the CCD.</li>
<li><b>Measure the cross-scan drift</b> between the first and last filter (r → g, {R['dt_rg']:.0f} s): Δx = x<sub>g</sub> − x<sub>r</sub> per star, fitted per CCD as A + B·(x − 1024)/1024, then A against declination across the six camcols.</li>
<li><b>Measure the along-scan crossing time</b> r → g per star, and compare north and south stars.</li>
<li><b>Check whole nights</b> with <code>asTrans</code>: right ascension rate and declination at a fixed pixel of camcol 1 (south edge) and camcol 6 (north edge), field by field, for 5 to 8 hours.</li>
<li><b>Predict</b> the same quantities for the two divergence models from the same stars (section 7), and compare.</li>
</ol>
</section>

<section id="math"><h2>5. The math and the transforms</h2>
<h4>5.1 The sky's turn and the scan rate</h4>
<div class=eq>ω = 360.98565° / 86400 s = 15.04107″ s⁻¹ <span class=n>(1)</span></div>
<div class=eq>v(δ) = ω cos δ <span class=n>(2)</span></div>
<p class=var>ω: angle the sky turns per second of time (sidereal rate). δ: declination. v: angular speed of a star image along the scan. Equation 2 is the speed of a point on a sphere turning about one axis.</p>
<div class=wk>Worked: v(0°) = 15.0411″/s; v(±1.25°) = 15.0411 × 0.999762 = 15.0375″/s. North and south stars at the same |δ| have the same speed.</div>
<h4>5.2 The TDI clock and the crossing time</h4>
<div class=eq>v<sub>clock</sub> = p / t<sub>row</sub> <span class=n>(3)</span></div>
<div class=eq>T = N<sub>rows</sub> · t<sub>row</sub>,  Δλ<sub>T</sub> = ω T <span class=n>(4)</span></div>
<p class=var>p: pixel scale, 0.396″ per px. t<sub>row</sub>: row clock from the header, 26.322 ms. N<sub>rows</sub>: rows per CCD, 2048. T: time to cross one CCD. Δλ<sub>T</sub>: angle the sky turns in that time.</p>
<div class=wk>Worked: v<sub>clock</sub> = 0.396 / 0.026322 = 15.04″/s, the sidereal rate. T = 2048 × 0.026322 s = {TC / (W / 3600) :.2f} s. Δλ<sub>T</sub> = {TC / (W / 3600):.2f} s × 15.0411″/s = {TC * 3600:.1f}″ = {TC:.4f}°.</div>
<h4>5.3 Along-scan smear from a rate difference</h4>
<div class=eq>L<sub>along</sub> = |v(δ) − v(0)| · T / p = ω (1 − cos δ) T / p <span class=n>(5)</span></div>
<div class=wk>Worked: at δ = ±1.25°, L<sub>along</sub> = 15.0411 × 0.000238 × 53.91 / 0.396 = 0.49 px (0.19″), the same north and south. One rotation gives no visible along-scan smear across the stripe.</div>
<h4>5.4 A divergence becomes a cross-scan smear</h4>
<div class=eq>L<sub>across</sub> = |dδ/dλ| · Δλ<sub>T</sub> · 3600 / p   (px) <span class=n>(6)</span></div>
<p class=var>dδ/dλ: change of a star's declination per degree the sky turns (the divergence rate). Δλ<sub>T</sub> in degrees. 3600/p converts degrees to pixels.</p>
<p><b>Drifting-sky rule</b> (the Star Trails before-and-after gallery): every star moves 0.25° away from the celestial equator for every degree turned, so dδ/dλ = ±0.25.</p>
<div class=wk>Worked: L<sub>across</sub> = 0.25 × {TC:.4f}° × 3600 / 0.396 = <span class=dr>{gal1:.0f} px</span> ({gal1 * PIX:.0f}″) in one crossing. Over r → g ({R['dt_rg']:.2f} s, Δλ = {TRG:.4f}°): 0.25 × {TRG:.4f} × 3600 / 0.396 = <span class=dr>{galrg:.0f} px</span>, more than the CCD width (2048 px).</div>
<p><b>Presenter's sheet</b> (Dave's statement that the gap between the ground points of a star 15 mi north and a star 15 mi south grows as they go west). On the sheet, g(λ) is the distance between the points (+0.217°, λ) and (−0.217°, λ) (15 statute miles = 0.217° of latitude). We take, as Dave's argument implies, that the angle between two stars tracks the gap between their ground points:</p>
<div class=eq>δ(λ) = δ₀ · g(λ) / g(λ₀)   ⇒   dδ/dλ = δ · κ(λ),   κ(λ) = d ln g / dλ <span class=n>(6a)</span></div>
<p class=var>λ: longitude of the ground point (east positive; going west, λ falls). κ: fractional growth of the gap per degree turned west, from the sheet by central difference over ±0.5°. Each star moves away from the equator in proportion to its own declination.</p>
<div class=wk>Worked (run 3384, ground point {-r84['sub_lon']:.1f}° W): g = {R['gap_at']['-130'] / 1.609344:,.0f} mi on the sheet at 130° W, κ = {k84:.5f} per degree. For δ = +1.25°: dδ/dλ = 1.25 × {k84:.5f} = {1.25 * k84:.5f}; L<sub>across</sub> = {1.25 * k84:.5f} × {TC:.4f} × 3600 / 0.396 = <span class=dv>{dave1_84:.1f} px</span> ({dave1_84 * PIX:.1f}″). Run 94 (ground point {-r94['sub_lon']:.1f}° W, κ = {r94['rel_rate']:.4f}): <span class=dv>{dave1_94:.1f} px</span>. For the same star from r to g in run 3384: 1.25 × {k84:.5f} × {TRG:.4f} × 3600 / 0.396 = <span class=dv>{1.25 * k84 * TRG * 3600 / PIX:.0f} px</span>.</div>
{img("f10_presenter_sheet.png", "Figure 10. Left: gap on the presenter's sheet between ground points 15 mi north and 15 mi south of the equator (globe: 30 mi everywhere). Right: κ, the growth of that gap per degree turned; coloured lines mark the ground point of each run. Near 0° the sheet's equator tear makes κ jump; the runs are far from it.")}
<h4>5.5 Ground point and hour angle</h4>
<div class=eq>H = LST − α,   λ<sub>g</sub> = α − GMST <span class=n>(6b)</span></div>
<p class=var>α: right ascension of the boresight. LST, GMST: local and Greenwich mean sidereal time at the frame's first row (from TAI). H: hour angle (+ west). λ<sub>g</sub>: longitude of the ground point.</p>
<div class=wk>Worked (run 3384, field 369, camcol 6, r): first row at {fr6.utc[:19]} UTC, α = {fr6.ra_bore:.4f}°, GMST = {gmst:.3f}°, LST = {lst:.3f}°. H = {fr6.ha:+.2f}°, λ<sub>g</sub> = {fr6.sub_lon:.2f}° ({-fr6.sub_lon:.2f}° W). The header altitude is {fr6.alt:.2f}°; δ = 0 seen from 32.78° N at this hour angle is at {np.degrees(np.arcsin(np.cos(np.radians(32.7803)) * np.cos(np.radians(fr6.ha)))):.2f}° (before refraction and the boresight offset).</div>
<h4>5.6 Second moments, elongation and position angle</h4>
<div class=eq>M<sub>ij</sub> = Σ w(x) I(x) (x<sub>i</sub> − x̄<sub>i</sub>)(x<sub>j</sub> − x̄<sub>j</sub>) / Σ w(x) I(x),   w = exp(−½ (x − x̄)ᵀ C⁻¹ (x − x̄)),   C ← 2M <span class=n>(7)</span></div>
<div class=eq>a², b² = eigenvalues of C;   e = 1 − b/a;   θ = ½ atan2(2C<sub>xy</sub>, C<sub>yy</sub> − C<sub>xx</sub>) <span class=n>(8)</span></div>
<div class=eq>FWHM<sub>across</sub> = 2.3548 √C<sub>xx</sub> · p,   FWHM<sub>along</sub> = 2.3548 √C<sub>yy</sub> · p,   e<sub>×</sub> = (C<sub>xx</sub> − C<sub>yy</sub>)/(C<sub>xx</sub> + C<sub>yy</sub>) <span class=n>(9)</span></div>
<p class=var>I: background-subtracted pixel value. x: column (across the scan); y: row (along the scan). w: Gaussian weight, matched to the star by iteration (for a Gaussian star C converges to its covariance). e: elongation, 0 for round. θ: position angle of the long axis from the scan direction (0° along, ±90° across). e<sub>×</sub>: positive if the star is longer across the scan, negative if longer along it.</p>
<div class=wk>Worked (the star of section 5.5, row {row:.2f}, column {col:.2f}): C<sub>xx</sub> = {st.cxx:.3f}, C<sub>yy</sub> = {st.cyy:.3f}, C<sub>xy</sub> = {st.cxy:+.3f} px². e = {st.e:.3f}, θ = {st.pa:+.1f}°, FWHM across = {st.fwhm_across:.2f}″, along = {st.fwhm_along:.2f}″.</div>
<h4>5.7 A smear added to a real star</h4>
<div class=eq>C<sub>xx</sub>′ = C<sub>xx</sub> + L²/12 <span class=n>(9a)</span></div>
<p class=var>A uniform motion of length L adds L²/12 to the variance along the motion. The predictions in section 7 add this to each real star's own moments and recompute e.</p>
<div class=wk>Worked: with the median star (√C<sub>xx</sub> = {sig:.3f} px), L = {dave1_84:.1f} px gives e = 1 − {sig:.3f}/√({sig:.3f}² + {dave1_84:.1f}²/12) = <span class=dv>{e_ex_d:.2f}</span>; L = {gal1:.0f} px gives e = <span class=dr>{e_ex_g:.3f}</span>.</div>
<h4>5.8 Pixels to sky (asTrans)</h4>
<div class=eq>row<sub>m</sub> = row + dRow₀ + dRow₁·col + dRow₂·col² + dRow₃·col³;   col<sub>m</sub> = col + dCol₀ + dCol₁·col + dCol₂·col² + dCol₃·col³ <span class=n>(10)</span></div>
<div class=eq>μ = a + b·row<sub>m</sub> + c·col<sub>m</sub>;   ν = d + e·row<sub>m</sub> + f·col<sub>m</sub> <span class=n>(11)</span></div>
<div class=eq>x = cos(μ−Ω) cos ν, y′ = sin(μ−Ω) cos ν, z′ = sin ν;  y = y′ cos i − z′ sin i, z = y′ sin i + z′ cos i;  α = atan2(y, x) + Ω, δ = asin z <span class=n>(12)</span></div>
<p class=var>μ, ν: great-circle longitude and latitude of the scan. a to f, dRow, dCol: per-field coefficients in asTrans (colour terms left out; they are below 0.1″). Ω: node (right ascension of the ascending node), i: inclination of the scan circle. For Stripe 82, i ≈ 0, so ν ≈ δ.</p>
<div class=wk>Worked (same star): a = {t6['a']:.5f}, b = {t6['b']:.4e}, c = {t6['c']:.4e}, d = {t6['d']:.5f}, e = {t6['e']:.4e}, f = {t6['f']:.4e}; row<sub>m</sub> = {rowm:.2f}, col<sub>m</sub> = {colm:.2f}. μ = {mu:.5f}°, ν = {nu:.5f}°. With Ω = {node:.4f}°, i = {incl:.6f}°: α = {st.ra:.5f}°, δ = {st.dec:+.5f}°.</div>
<h4>5.9 Time of a star and the filter-to-filter offsets</h4>
<div class=eq>t = TAI<sub>frame</sub> + row · t<sub>row</sub>;   Δt<sub>r→g</sub> = t<sub>g</sub> − t<sub>r</sub>;   Δx<sub>r→g</sub> = col<sub>g</sub> − col<sub>r</sub> <span class=n>(13)</span></div>
<div class=eq>Δx<sub>pred</sub> = (dδ/dλ) · ω Δt<sub>r→g</sub> · 3600 / p <span class=n>(14)</span></div>
<div class=wk>Worked: median Δt<sub>r→g</sub> = {R['dt_rg']:.2f} s, so the sky turns {TRG:.4f}°. Camcol 6 of run 3384 (δ ≈ +1.15°): presenter sheet Δx = 1.15 × {k84:.5f} × {TRG:.4f} × 3600/0.396 = <span class=dv>+{daverg_c6:.0f} px</span>; drifting sky <span class=dr>+{galrg:.0f} px</span>. Measured: {rg[rg.camcol == 6].A_mean.iloc[0]:+.2f} ± {rg[rg.camcol == 6].A_sd.iloc[0]:.2f} px.</div>
<h4>5.10 Measured divergence per degree turned</h4>
<div class=eq>κ<sub>meas</sub> = (dA/dδ) · p / 3600 / Δλ<sub>r→g</sub> <span class=n>(15)</span></div>
<p class=var>A: per-CCD cross-scan offset r → g at the CCD centre (px). dA/dδ: slope of A against declination across the six camcols (px per degree). A real divergence δ·κ would give dA/dδ = κ Δλ<sub>r→g</sub> · 3600/p.</p>
<div class=wk>Worked: dA/dδ = {R['A_vs_dec'][1]:+.2f} ± {R['A_vs_dec'][3]:.2f} px per degree; κ<sub>meas</sub> = ({kap * 1e5:+.1f} ± {kap_e * 1e5:.1f}) × 10⁻⁵ per degree turned. Presenter sheet for these runs: κ = {k84 * 1e5:.0f} × 10⁻⁵ (run 3384) and {r60['rel_rate'] * 1e5:.0f} × 10⁻⁵ (run 3360).</div>
</section>

<section id="results"><h2>6. Results</h2>
<h3>6.1 Shapes across the stripe (single crossing, 54 s)</h3>
<div class=tw><table class=sum><tr><th>Camcol</th><th>Dec range (°)</th><th>Stars</th><th>Elongation e (median ± boot.)</th><th>e<sub>×</sub> (+ = longer across)</th><th>FWHM along (″)</th><th>FWHM across (″)</th><th class=dv>e, presenter sheet (edge, run 3384)</th><th class=dr>e, drifting sky</th></tr>{cam_tbl}</table></div>
<p>All runs, r filter, {n_stars:,} point-like stars. Per star, the elongation rises with |δ| by {R['trend_e_absdec'][0][1]:.3f} ± {R['trend_e_absdec'][1][1]:.3f} per degree (from {R['trend_e_absdec'][0][0]:.3f} at the equator). The cross-scan part e<sub>×</sub> changes by {R['trend_ecross_absdec'][0][1]:+.3f} ± {R['trend_ecross_absdec'][1][1]:.3f} per degree: the stars near the edges are a little <b>longer along the scan</b>, not across it. The rise is larger at the north edge (camcol 6, e = {bc.e.iloc[5]:.3f}) than at the south edge (camcol 1, e = {bc.e.iloc[0]:.3f}), and it changes from night to night with the seeing (figure 6). It is a property of the camera field, not of the sky's motion: a divergence draws stars across the scan, the same north and south, every night.</p>
<p>FWHM across the scan grows by {tr[0][1]:.3f} ± {tr[1][1]:.3f}″ per degree of |δ| (FWHM along: {R['trend_fa_absdec'][0][1]:.3f} ± {R['trend_fa_absdec'][1][1]:.3f}″ per degree). If all of the cross-scan growth were a smear, it would be at most √12 × √(σ<sub>1.2°</sub>² − σ<sub>0</sub>²) = <b>{Lx_lim:.2f}″ ({Lx_lim / PIX:.1f} px)</b> at |δ| = 1.2°. The presenter sheet predicts {Ld_min * PIX * 1.2 / 1.25:.1f}″ to {Ld_max * PIX * 1.2 / 1.25:.1f}″; the drifting sky {gal1 * PIX:.0f}″.</p>
{img("f06_elongation_vs_dec.png", "Figure 6. Left: median elongation per CCD (dots, one colour per night) and the predictions from the same stars (orange: presenter sheet at the ground point of runs 94 and 3384; red: drifting sky). Right: FWHM across the scan (dots) and along it (triangles) against the predicted cross-scan FWHM.")}
<h3>6.2 The same stars in five filters (287 s)</h3>
<div class=tw><table class=sum><tr><th>Camcol</th><th>Mean Dec (°)</th><th>Matched stars r → g</th><th>Cross-scan offset A (px, mean ± s.d. over 4 fields, 2 nights)</th><th>r → g time (s)</th><th class=dv>Presenter sheet Δx (px, run 3384)</th><th class=dr>Drifting sky Δx (px)</th></tr>{rg_tbl}</table></div>
<p>{R['n_match_all']:,} matches over all filter pairs, {R['n_match_rg']:,} for r → g. The full-frame offset search found one peak for every CCD pair, at a cross-scan offset of −2.2 to +2.1 px and an along-scan offset of 2 to 13 px (the fixed placement of the CCDs). The scatter of single stars about the fit is {R['dx_rms_star']:.2f} px. Across the six camcols the offset changes by {R['A_vs_dec'][1]:+.2f} ± {R['A_vs_dec'][3]:.2f} px per degree of declination, so κ<sub>meas</sub> = ({kap * 1e5:+.1f} ± {kap_e * 1e5:.1f}) × 10⁻⁵ per degree turned (equation 15), against {k84 * 1e5:.0f} × 10⁻⁵ on the presenter sheet.</p>
<p>Inside each CCD the g positions are {R['rg_slope_wmean'] * 1e4:.1f} × 10⁻⁴ wider than the r positions (about {R['rg_slope_wmean'] * 2048:.1f} px across the chip), with the same sign in all six camcols and on both nights. This does not continue from one camcol to the next (the camcol-to-camcol slope above is zero within its error), so it is a scale difference between the g and r CCDs and optics, not a motion of the sky. Inside one chip the presenter sheet predicts a change of {chip_pred:.1f} px from edge to edge; the measured change is {chip_meas:.1f} px.</p>
{img("f07_crossscan_drift.png", "Figure 7. Median cross-scan offset of the same stars in i, u, z and g from their r position, for the north edge (camcol 6) and the south edge (camcol 1), runs 3384 and 3360. Orange: presenter sheet. Red: drifting sky (right, full scale; the shaded band is one CCD).")}
<h3>6.3 One rate north and south</h3>
<p>The r → g crossing time is {R['dt_rg']:.2f} s. Camcol 6 minus camcol 1 (north edge minus south edge), per field: {", ".join(f"{x['d']:+.3f} s" for x in ns)}. The largest difference is {ns_max:.3f} s, {ns_max / R['dt_rg'] * 1e4:.1f} × 10⁻⁴ of the crossing time: north and south stars move at one rate to within 0.011 %. The time is a little longer at both edges than at the centre; a fit gives a quadratic term of {R['dt_quad']['q']:.0f} ± {R['dt_quad']['q_err']:.0f} s per rad²/2 (one rotation alone, equation 2, gives {R['dt_quad']['q_expected']:.0f} s) and a north-south linear term of {R['dt_quad']['lin']:+.3f} ± {R['dt_quad']['lin_err']:.3f} s per radian, which is zero.</p>
{img("f08_along_scan_time.png", "Figure 8. Median r → g crossing time per camcol against declination, four fields on two nights.")}
<h3>6.4 Whole nights: the declination at a fixed pixel</h3>
<div class=tw><table class=sum><tr><th>Run</th><th>Date</th><th>Length (sky turn)</th><th>RA rate camcol 1 (″/s)</th><th>RA rate camcol 6 (″/s)</th><th>Dec slope camcol 1 / 6 (″/h)</th><th>Dec scatter (″ rms)</th><th class=dv>Presenter sheet (″/h, ±1.15°)</th><th class=dr>Drifting sky (″/h)</th></tr>{rate_tbl}</table></div>
<p>The <code>asTrans</code> solution of every field ties the pixel grid to catalogue stars. Over 5 to 8 hours (75° to 117° of the sky's turn) the declination seen at the centre of camcol 1 and camcol 6 changes by at most {nu_sl:.2f}″ per hour, with a scatter of at most {nu_rms:.2f}″, and the north and south edges move together (figure 9). The right ascension rate is the same at the north and south edges to {rate_ns_max:.5f}″/s ({rate_ns_max / 15.04 * 1e6:.1f} × 10⁻⁶) and equals the sidereal rate (15.0411″/s) to within 0.03 %.</p>
{img("f09_whole_run_dec.png", "Figure 9. Declination at the centre of camcol 1 (dashed) and camcol 6 (solid), field by field, for the whole of each run. The scale is ±3″.")}
</section>

<section id="ifright"><h2>7. If the claimed divergence were present</h2>
<p>Both models are applied to the same real stars, with the scan parameters above. The drifting-sky rule is the contrast model of the Star Trails before-and-after gallery: each star moves 0.25° away from the celestial equator per degree turned. The presenter-sheet model uses Dave's statement that the ground points 15 miles north and 15 miles south move apart going west, with κ read from the sheet at each run's ground point, and the angle between stars taken to track the gap between their ground points (equation 6a).</p>
<div class=tw><table class=sum><tr><th>Run</th><th>Ground point</th><th>κ on the sheet (per °)</th><th class=dv>Presenter sheet, 54 s smear at ±1.25°</th><th class=dv>Presenter sheet, r → g shift at ±1.25°</th><th class=dr>Drifting sky, 54 s smear</th><th class=dr>Drifting sky, r → g shift</th></tr>{pred_tbl}</table></div>
<div class=tw><table class=sum><tr><th>Quantity</th><th>Measured</th><th class=dv>Presenter sheet</th><th class=dr>Drifting sky</th></tr>
<tr><td>Elongation at |δ| &gt; 0.9°</td><td>{R['meas_e_edge']:.3f} (centre {R['meas_e_center']:.3f})</td><td>{R['pred_e_dave_edge']:.2f}</td><td>{R['pred_e_gal']:.3f}</td></tr>
<tr><td>Cross-scan smear at |δ| = 1.2° (upper limit)</td><td>≤ {Lx_lim / PIX:.1f} px</td><td>{1.2 / 1.25 * Ld_min:.0f} to {1.2 / 1.25 * Ld_max:.0f} px</td><td>{gal1:.0f} px</td></tr>
<tr><td>Cross-scan shift r → g, camcol 6 minus camcol 1</td><td>{rg.A_mean.iloc[5] - rg.A_mean.iloc[0]:+.1f} px</td><td>{(c6dec - c1dec) * k84 * TRG * 3600 / PIX:+.0f} px</td><td>{2 * galrg:+.0f} px</td></tr>
<tr><td>Divergence per degree turned, κ</td><td>({kap * 1e5:+.1f} ± {kap_e * 1e5:.1f}) × 10⁻⁵</td><td>{k84 * 1e5:.0f} × 10⁻⁵</td><td>0.25 / |δ| (step at 0°)</td></tr>
<tr><td>Declination drift at a fixed pixel</td><td>≤ {nu_sl:.2f}″/h</td><td>{min(r['dave_nu_slope_arcsec_h_115'] for r in RUNS.values()):.0f} to {max(r['dave_nu_slope_arcsec_h_115'] for r in RUNS.values()):.0f}″/h</td><td>{R['gal_nu_slope_arcsec_h']:.0f}″/h</td></tr>
</table></div>
{img("f05_star_real_vs_predicted.png", "Figure 5. One star per row (north edge, near the equator, south edge; run 3384, field 369, RA 0.0h). Left: the real raw image. Middle: the same star with the presenter-sheet smear. Right: the same star on the drifting-sky rule, a 512 px streak (shown 600 px wide). Same display stretch in each row.")}
{img("f04_strips_real_vs_predicted.png", "Figure 4. Full-width strips of three CCDs. For each: the real raw frame, the same frame with every source drawn out by the presenter-sheet smear, and the same frame on the drifting-sky rule. The real frames have round stars; the drifting sky would turn every star into a line one quarter of the chip long.")}
</section>

<section id="concl"><h2>8. Outcome</h2><div class=concl>
<p><b>Sub-claims, each with its own H₁ and H₀.</b></p><div class=tw><table class=sum><tr><th>Sub-claim: H₁ and H₀</th><th>Outcome</th><th>Reason</th></tr>
<tr><td><b>H₁:</b> No rectilinear image shows north and south equator stars parallel ("You have none" (<a class=ts href="https://www.youtube.com/watch?v=nvuEbv_QKaU&amp;t=105s">NP 1:45</a>); "where's your rectilinear lens at the equator showing them all parallel then?" (<a class=ts href="https://www.youtube.com/watch?v=nvuEbv_QKaU&amp;t=2659s">NP 44:19</a>)).<br><b>H₀:</b> A rectilinear image shows north and south equator stars parallel.</td><td>{badge('FALSE')}</td><td>Every SDSS Stripe 82 frame is such an image: a flat-field telescope camera (gnomonic, TAN projection) parked on the equator. In {R['n_frames']} raw frames, stars from −1.27° to +1.27° cross in parallel straight lines at one rate: round (median e = {R['median_e']:.3f}), no cross-scan drift over 287 s (κ = ({kap * 1e5:+.1f} ± {kap_e * 1e5:.1f}) × 10⁻⁵ per degree), equal north and south crossing times to 0.011 %.</td></tr>
<tr><td><b>H₁:</b> Stars ±15 mi of the equator drift apart going west ("wider and wider apart" (<a class=ts href="https://www.youtube.com/watch?v=nvuEbv_QKaU&amp;t=2877s">NP 47:57</a>); "31 miles, 32" (<a class=ts href="https://www.youtube.com/watch?v=nvuEbv_QKaU&amp;t=2881s">NP 48:01</a>)).<br><b>H₀:</b> Stars 15 miles north and south of the equator do not drift apart going west.</td><td>{badge('FALSE')}</td><td>The presenter sheet gives κ = {kmin:.4f} to {kmax:.4f} per degree at these ground points: {Ld_min:.0f} to {Ld_max:.0f} px streaks at ±1.25° and a {daverg_c6:.0f} px shift between r and g. Measured: no cross-scan smear above {Lx_lim / PIX:.1f} px, filter shifts of a few pixels that do not follow declination, and declination constant to ±2″ over whole nights.</td></tr>
<tr><td><b>H₁:</b> Parallel only between 90° E and 90° W ("outside of that, we don't have anything showing them, say, parallel" (<a class=ts href="https://www.youtube.com/watch?v=nvuEbv_QKaU&amp;t=2842s">NP 47:22</a>)).<br><b>H₀:</b> Stars are also parallel outside 90° E to 90° W.</td><td>{badge('FALSE')}</td><td>The ground point of every measured star lies at {min(-x for x in subl):.1f}° W to {max(-x for x in subl):.1f}° W, outside 90° E to 90° W. The stars there are parallel at one rate. Right ascension 20.6h to 3.7h is a sky position; it does not move the ground point.</td></tr>
</table></div>
<p><b>Stars just north and just south of the celestial equator move across a fixed telescope in parallel straight lines at one rate, the sky's turn of 15.04″ per second. Neither divergence model matches the raw frames.</b></p>{outcome_line("sdss")}</div></section>

<section id="limits"><h2>9. Limits</h2>
<ul>
<li>No measured star has its ground point between 90° E and 90° W. From Apache Point (105.8° W) that needs a scan more than 16° east of the meridian; these runs are at hour angle 0° to +33°.</li>
<li>Five-filter data were measured only for runs 3360 and 3384 (four fields). Runs 94, 125 and 1755 were measured in r only.</li>
<li>The growth of the PSF toward camcol 5 and 6 is not modelled. Our flat field is the column median of each frame's own sky.</li>
<li>The quadratic rise of the r → g time toward the edges ({R['dt_quad']['q']:.0f} ± {R['dt_quad']['q_err']:.0f} s per rad²/2, against {R['dt_quad']['q_expected']:.0f} s for one rotation alone) includes the camera's optical distortion, which we did not model.</li>
<li>κ comes from our digitised grid of the presenter's sheet (bilinear between 1° nodes). The step from a gap between ground points to an angle between stars is the assumption stated in section 5.4.</li>
<li>Sky positions use the SDSS <code>asTrans</code> solutions; shapes, offsets and times are our own measurements on the raw pixels.</li>
</ul></section>

<section id="sources"><h2>10. Sources</h2><ul class=m>
<li>Abdurro'uf, et al. (2022). The seventeenth data release of the Sloan Digital Sky Surveys: Complete release of MaNGA, MaStar, and APOGEE-2 data. <i>The Astrophysical Journal Supplement Series, 259</i>, 35. https://doi.org/10.3847/1538-4365/ac4414</li>
<li>Sloan Digital Sky Survey. (2021). <i>SDSS DR17 Science Archive Server</i> [Data set]: photo/data (idR raw frames) and photo/redux/301 (asTrans). https://data.sdss.org/sas/dr17/ (accessed {ACC})</li>
<li>Sloan Digital Sky Survey. (n.d.). <i>Data model: idR</i>. https://data.sdss.org/datamodel/files/PHOTO_DATA/RUN/fields/CAMCOL/idR.html (accessed {ACC})</li>
<li>Sloan Digital Sky Survey. (n.d.). <i>Data model: asTrans</i>. https://data.sdss.org/datamodel/files/PHOTO_REDUX/RERUN/RUN/astrom/asTrans.html (accessed {ACC})</li>
<li>Sloan Digital Sky Survey. (n.d.). <i>Data model: frame</i>. https://data.sdss.org/datamodel/files/BOSS_PHOTOOBJ/frames/RERUN/RUN/CAMCOL/frame.html (accessed {ACC})</li>
<li>Gunn, J. E., Carr, M., Rockosi, C., Sekiguchi, M., et al. (1998). The Sloan Digital Sky Survey photometric camera. <i>The Astronomical Journal, 116</i>, 3040–3081. arXiv:astro-ph/9809085</li>
<li>Gunn, J. E., Siegmund, W. A., Mannery, E. J., Owen, R. E., et al. (2006). The 2.5 m telescope of the Sloan Digital Sky Survey. <i>The Astronomical Journal, 131</i>, 2332–2359. arXiv:astro-ph/0602326</li>
<li>York, D. G., Adelman, J., Anderson, J. E., Jr., Anderson, S. F., et al. (2000). The Sloan Digital Sky Survey: Technical summary. <i>The Astronomical Journal, 120</i>, 1579–1587. arXiv:astro-ph/0006396</li>
<li>Annis, J., Soares-Santos, M., Strauss, M. A., Becker, A. C., et al. (2014). The Sloan Digital Sky Survey coadd: 275 deg² of deep Sloan Digital Sky Survey imaging on Stripe 82. <i>The Astrophysical Journal, 794</i>, 120. arXiv:1111.6619</li>
<li>Pier, J. R., Munn, J. A., Hindsley, R. B., Hennessy, G. S., et al. (2003). Astrometric calibration of the Sloan Digital Sky Survey. <i>The Astronomical Journal, 125</i>, 1559–1579. arXiv:astro-ph/0211375</li>
<li>Hickson, P., &amp; Richardson, E. H. (1998). A curvature-compensated corrector for drift-scan observations. <i>Publications of the Astronomical Society of the Pacific</i> (in press). arXiv:astro-ph/9806303</li>
<li>New Perspective. (2026, December 12). <i>Roohif claims a rectilinear lense shows converging &amp; diverging N/S stars...</i> [Video]. YouTube. https://www.youtube.com/watch?v={NP}</li>
<li><i>Open discussion on cosmography</i> [Video]. (2026, November 21). YouTube. https://www.youtube.com/watch?v=SOtjq61iKbo</li>
<li><i>Stars on a flat earth (explanation)</i> [Video]. (2019, July 18). YouTube. https://www.youtube.com/watch?v=ouXf0ftgeRE</li>
</ul>
<p class=m>Funding for SDSS has been provided by the Alfred P. Sloan Foundation, the participating institutions, the National Science Foundation and the U.S. Department of Energy Office of Science. SDSS web site: https://www.sdss.org.</p></section>
"""

page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SDSS Stripe 82: drift-scan test of parallel star trails at the celestial equator</title><style>{CSS}{HYP_CSS}</style></head><body><main>{body}</main></body></html>"""
open(OUT, "w").write(page)
print(OUT, len(page) // 1024, "KB")
