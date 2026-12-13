"""Builds ../VLBI_Delays_and_Horizon_Test.html (one self-contained file) from data/test7_*.json, test8, test9, the csv files and
figs/t7_*.png, t8_*.png (made by 12 to 16). Fails on a privacy, dash or banned-word hit."""
import base64, csv, datetime as dt, html, io, json, math, os, re, sys
import numpy as np
from PIL import Image

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); D = os.path.join(H, "data"); FIGS = os.path.join(H, "figs")
E = html.escape
J = lambda n: json.load(open(os.path.join(D, n)))
FIT, EL, GN, SL, CURV = J("test7_vlbi_fit.json"), J("test7_vlbi_elev.json"), J("test8_gnss_horizon.json"), J("test9_slr_elev.json"), J("vlbi_curves.json")
OBS = list(csv.DictReader(open(os.path.join(D, "vlbi_obs_aum017_rv141.csv"))))
RES = list(csv.DictReader(open(os.path.join(D, "vlbi_fit_residuals.csv"))))
ENDS = list(csv.DictReader(open(os.path.join(D, "gnss_pass_ends.csv"))))
ACC = "12 December 2026"


def b64(path, w=1500):
    im = Image.open(path).convert("RGB")
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=84)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def fig(name, cap):
    return f'<figure><img src="{b64(os.path.join(FIGS, name))}" alt="{E(cap)}"><figcaption>{cap}</figcaption></figure>'


def f(x, n=1):
    return f"{x:,.{n}f}"


def sg(x, n=1):
    return ("+" if x >= 0 else "&minus;") + f"{abs(x):,.{n}f}"


def table(head, rows, cls="sum"):
    return f'<div class=tw><table class={cls}><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + \
        "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table></div>"


def eq(title, what, where, worked, kind="cp"):
    return f'<div class="eq {kind}"><div class=eqt>{title}</div><div class=eqf>{what}</div><div class=eqw><b>Where</b><ul>{where}</ul></div><div class=eqx><b>Worked example</b><br>{worked}</div></div>'


# ---------------------------------------------------------------- re-use of the fit script's model for the worked example
src13 = open(os.path.join(H, "scripts", "13_vlbi_fit.py")).read().split("rows = list(csv.DictReader")[0]
g13 = {"__file__": os.path.join(H, "scripts", "13_vlbi_fit.py")}; exec(compile(src13, "13", "exec"), g13)
src14 = open(os.path.join(H, "scripts", "14_gnss_horizon.py")).read().split("pyproj.network.set_network_enabled")[0]
g14 = {"__file__": os.path.join(H, "scripts", "14_gnss_horizon.py")}; exec(compile(src14, "14", "exec"), g14)

BL = {(e["a"], e["b"]): e for e in FIT["baselines"]}
eKY = BL[("KATH12M", "YARRA12M")]
ST = g13["stations"]("WORK/vlbi12/aum017"); SRC = g13["source_dirs"]("WORK/vlbi12/aum017")
ex = next(r for r in RES if r["sta_a"] == "KATH12M" and r["sta_b"] == "YARRA12M" and r["source"] == "0405-385" and r["used"] == "1")
m_ex = g13["mjd_of"](ex["utc"]); R0, Rd, Eb, Vb, Sb = g13["frames"](m_ex)
bt = np.array(eKY["fit"]["A"]["b_xyz_m"]); K = SRC["0405-385"][0]; kt = R0 @ K
x1t = ST["KATH12M"]["xyz"]
bs = float(bt @ kt); simple_ms = -bs / g13["C"] * 1e3
full_ms = g13["consensus"](K, R0.T @ x1t, R0.T @ bt, Rd.T @ (x1t + bt), Eb, Vb, Sb) * 1e3
obs_ms = float(ex["tau_obs_minus_clock_s"]) * 1e3
clk_KY = eKY["fit"]["A"]["clock_offset_s"]
eHK = BL[("HOBART12", "KATH12M")]

tide_cm = max(abs(float(r["tide_db_s"])) for r in OBS) * 299792458.0 * 100
ppb = max(abs(e["diffA_mm"]) / e["paris_length_m"] * 1e6 for e in FIT["baselines"])
wr = [e["fit"]["A"]["wrms_ps"] for e in FIT["baselines"]]
hb = [float(r["P1_hPa"]) for r in OBS if r["sta1"] == "HOBART12"] + [float(r["P2_hPa"]) for r in OBS if r["sta2"] == "HOBART12"]
P_hb = float(np.median(hb)); lat_hb, lon_hb, h_hb = g13["geodetic"](ST["HOBART12"]["xyz"])
zhd_hb = g13["zhd"](P_hb, lat_hb, h_hb); mh10 = g13["chao_h"](math.radians(10))
MASK = EL["schedule"]
def mrange(s, code):
    m = MASK[s]["masks"][code][1::2]; return f"{min(m):g}° to {max(m):g}°"
LL = {s: sorted(set(v["antenna_lower_limit_deg"] for k, v in EL["lowest"].items() if k.startswith(s))) for s in ("aum017", "rv141")}
flat1 = math.degrees(math.atan(20200 / 20000)); flat2 = math.degrees(math.atan(20200 / 100000))
# elevation check: our elevations against the database values
de = np.array([abs(float(r["el_a"]) - float(r["el_a_db"])) for r in RES] + [abs(float(r["el_b"]) - float(r["el_b_db"])) for r in RES])

# ---------------------------------------------------------------- GNSS numbers
GS = GN["stations"]; hz = [r for r in ENDS if r["horizon_end"] == "1"]
near0 = {k: sum(1 for r in hz if r["station"] == k and -0.15 <= float(r["geom_elev_deg"]) <= 0.15) for k in GS}
low_per = {k: min(float(r["geom_elev_deg"]) for r in hz if r["station"] == k) for k in GS}
masked = [k for k in GS if -0.15 <= low_per[k] <= 0.30]
near_st = [k for k in GS if abs(low_per[k]) <= 0.1]
below_lim = sum(1 for r in hz if float(r["geom_elev_deg"]) < GS[r["station"]]["pred_sea_horizon_with_air_deg"])
snr_last = [float(r["snr_dbhz"]) for r in hz if r["snr_dbhz"] not in ("", "None") and -0.15 <= float(r["geom_elev_deg"]) <= 0.15]
lord = GS["LORD"]; maju = GS["MAJU"]; lr = lord["lowest_row"]
eph = g14["read_nav"](sorted(__import__("glob").glob("WORK/gnssdop/*_MN.rnx"))[0])
import csv as _c
ngl = {r["code"]: r for r in _c.DictReader(open("DOSSIER/measurements/gnss/stations.csv"))}
sta = np.array([float(ngl["LORD"][k]) for k in ("X_m", "Y_m", "Z_m")]) if "LORD" in ngl else None
if sta is None:
    sta = g14["read_c1c"]("WORK/gnssdop/LORD00AUS_R_20263050000_01D_30S_MO.rnx")[0]
la, lo, hh = g14["geodetic"](sta); up = np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
psat = g14["sat_at"](eph, lr["sv"], dt.datetime.fromisoformat(lr["utc"]), sta); dvec = psat - sta
dip_lord = math.degrees(math.acos(6371000.0 / (6371000.0 + lord["h_sea_m"])))
bend0 = -GN["summary"]["ray_trace_sea_level_deg"]

# ---------------------------------------------------------------- page parts
css = """body{font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;background:#0d1016;color:#dde3ec;margin:0}
main{max-width:1240px;margin:auto;padding:1em 1.6em 4em}a{color:#7fb6ff}h1{font-size:2.05em;margin:.3em 0 .1em}
h2{border-bottom:1px solid #334;padding-bottom:.25em;margin-top:2.4em;font-size:1.5em}h3{margin-top:1.4em;font-size:1.18em;color:#f0f4fa}
h4{margin-top:1.3em;font-size:1.05em;color:#ffd36b}figure{margin:1em 0}img{max-width:100%;border-radius:6px;display:block}figcaption{font-size:.87em;color:#9aa6b8;margin-top:.3em}
.m{color:#9aa6b8;font-size:.92em}.tw{overflow-x:auto;margin:.6em 0}table.sum{border-collapse:collapse;width:100%}table.sum td,table.sum th{border:1px solid #2a3344;padding:.35em .55em;font-size:.9em;text-align:left;vertical-align:top}
table.sum th{background:#161c27;color:#c9d4e3}.key{background:#1b2230;border-left:4px solid #ffc428;padding:.6em 1.1em;margin:1em 0;font-size:1.04em}
.concl{background:#141a24;border:1px solid #33405a;border-radius:8px;padding:.2em 1.1em .8em;margin:1.2em 0}.toc{background:#141a24;border:1px solid #273042;border-radius:8px;padding:.5em 1.2em}
ul.refs li{margin:.35em 0;font-size:.92em}section{scroll-margin-top:1em}
.ms{color:#5fe08a}.cp{color:#5fb4ff}.cg{color:#ffc428}.legend span{margin-right:1.4em}
.eq{border-radius:8px;padding:.5em 1em;margin:1em 0;background:#121824}.eq.cp{border-left:4px solid #5fb4ff;color:inherit}.eq.ms{border-left:4px solid #5fe08a;color:inherit}.eq.cg{border-left:4px solid #ffc428;color:inherit}
.eqt{font-weight:700;color:#f0f4fa}.eqf{font:1.08em/1.5 "Cambria Math","STIX Two Math",Georgia,serif;margin:.45em 0;padding:.3em .6em;background:#0d121b;border-radius:4px}
.eqw ul{margin:.2em 0 .4em 1.2em;padding:0}.eqx{font-size:.95em;color:#c9d4e3}"""

V_S = ["KATH12M", "YARRA12M", "HOBART12"]; V_N = ["SC-VLBA", "FD-VLBA", "HN-VLBA"]
NAME = {"KATH12M": "Katherine", "YARRA12M": "Yarragadee", "HOBART12": "Hobart", "SC-VLBA": "St Croix", "FD-VLBA": "Fort Davis", "HN-VLBA": "Hancock"}
nobs = {s: sum(1 for r in OBS if r["session"] == s) for s in ("aum017", "rv141")}

lead = f"""<h1>VLBI delays and the horizon: six baselines from the raw quasar timing, and where signals are lost</h1>
<p class=m>Aether Cosmology Research Group. Built {ACC}. Every number comes from a named data set or from a script run on it. Related page: <a href="Australia_Africa_Size_Test.html#t6">Australia and Africa, section 8 (surveys and VLBI)</a>.</p>
<p class=legend><span class=ms>&#9632; green: measured</span><span class=cp>&#9632; blue: computed</span><span class=cg>&#9632; gold: comparison</span></p>
<div class=toc><b>Contents</b>: <a href="#a1">1. Sessions</a> · <a href="#a2">2. One observation</a> · <a href="#a3">3. Delay over the day</a> · <a href="#a4">4. Baselines from the delays</a> · <a href="#a5">5. Triangle sums</a> · <a href="#b1">6. VLBI at the horizon</a> · <a href="#b2">7. GNSS tracked to loss</a> · <a href="#b3">8. Laser ranging</a> · <a href="#summary">Summary</a> · <a href="#sources">Sources</a></div>
<div class=key><b>Two tests.</b> (A) Take the raw delays that radio telescopes recorded on quasars, fit the baseline between each pair of telescopes, and compare the lengths with the published solution; then take the triangle angle sums from our own vectors. (B) Find where signals stop at the horizon: in VLBI, and in GNSS receivers that track satellites down to the loss of signal.</div>"""

# 1 sessions
s1 = f"""<section id="a1"><h2>1. Sessions found</h2>
<p>The IVS master schedule for 2020 lists two 24-hour sessions that start at the same minute, 7 July 2020 17:30 UTC. AUM017 observed with the AuScope antennas Hobart, Katherine, Yarragadee and Warkworth. RV141 observed with the ten VLBA antennas, St Croix, Fort Davis and Hancock among them, and four other telescopes. In the Paris Observatory solution opa2026c this is the only session window in which both triangles were observed (session epoch 2020.51808). No session on 8 or 9 July 2020 had two or more of the six antennas, so there is no second day in the same window.</p>
{table(["Session", "Start (UTC)", "Length", "Stations", "Correlator", "Observations kept here (triangle baselines)"],
       [["AUM017", "2020-07-07 17:30", "24 h", "Hb Ke Ww Yg", "UTAS", f"{nobs['aum017']:,}"],
        ["RV141", "2020-07-07 17:30", "24 h", "Br Fd Hn Kp La Mk Nl Ov Pt Sc + Hh Ny On Wz", "VLBA", f"{nobs['rv141']:,}"]])}
<p>Raw files: the vgosDB database of each session (netCDF, one file per quantity), the schedule (.skd), the station logs and the analysis reports, all from the Paris Observatory IVS data centre. The BKG data centre did not answer on {ACC}; NASA CDDIS needs a login and was not used.</p></section>"""

# 2 one observation
ex_rows = [r for r in OBS if r["session"] == "aum017"][3:6] + [r for r in OBS if r["session"] == "rv141"][:3]
s2 = f"""<section id="a2"><h2>2. What one observation is</h2>
<p>Two antennas record the noise of the same quasar. The correlator slides one recording against the other until they match. The shift is the delay τ: how much later the same wavefront reached the second antenna than the first. X band gives the main delay; S band beside it gives the ionosphere part, which the database stores as a separate correction. Group delays repeat every few tens of nanoseconds (the ambiguity spacing); the analyst's software has added the right whole number of spacings ("ambiguity-resolved").</p>
{table(["UTC", "Source", "Station 1", "Station 2", "<span class=ms>τ X band (s)</span>", "<span class=ms>σ (ps)</span>", "<span class=ms>τ ambiguity-resolved (s)</span>", "<span class=ms>Ionosphere (ps)</span>", "<span class=cp>Elevation 1, 2 (°)</span>"],
       [[r["utc"].replace("T", " "), r["source"], r["sta1"], r["sta2"], f"{float(r['tau_x_s']):.12f}", f"{float(r['sigma_s']) * 1e12:.1f}", f"{float(r['tau_full_s']):.12f}", f"{float(r['iono_s']) * 1e12:.1f}", f"{float(r['el1_db']):.1f}, {float(r['el2_db']):.1f}"] for r in ex_rows])}
<p>The elevations in the database are computed by the database software from the station and source positions; no antenna encoder reading is stored. The Katherine delays in AUM017 carry a clock offset of about one second: the fitted clock term on Katherine to Yarragadee is {clk_KY:.6f} s. A constant clock offset does not change the geometry; the fit takes it out.</p>
<p>Per observation the extraction (script 12) writes: time, scan, source, both stations, X-band delay, its sigma, the ambiguity-resolved delay, the ambiguity count and spacing, fringe quality code, ionosphere delay, the analyst's flag, both database elevations and azimuths, the station pressure and temperature, and the database's computed tide terms. Observations with fringe quality below 5 are not used.</p></section>"""

# 3 delay over the day
reps = []
for s, c in CURV.items():
    for r in c["sidereal_repeats"]:
        reps.append([s.upper(), f"{c['a']} to {c['b']}", r["source"], r["t1"].replace("T", " "), r["t2"].replace("T", " "), f"{r['dt_s'] / 3600:.4f}",
                     f"<span class=ms>{(r['tau2_ms'] - r['tau1_ms']) * 1e3:.3f}</span>", f"<span class=cp>{(r['model2_ms'] - r['model1_ms']) * 1e3:.3f}</span>",
                     f"<span class=cg>{((r['tau2_ms'] - r['tau1_ms']) - (r['model2_ms'] - r['model1_ms'])) * 1e9:.0f} ps</span>"])
s3 = f"""<section id="a3"><h2>3. The delay over the day</h2>
<p>As the sky turns relative to the ground, each quasar's direction changes against the baseline, and the delay follows a smooth curve. A source rises, gets observed in scans of one to three minutes, and the scans stop when it sinks to the schedule's cutoff at one of the two antennas. 1057-797 lies 80° south of the celestial equator and never sets for Katherine or Yarragadee; it is observed through the whole day.</p>
{fig("t7_delay_aum017.png", "Katherine to Yarragadee, AUM017. Green dots: observed delay minus the fitted clock (measured delay; the clock is a fitted term). Lines: delay computed from the fitted baseline (blue family, one colour per source); solid where the source is above 0° at both antennas, dotted where it is below at one of them. Lower panel: the lower of the two elevations (computed) with the schedule cutoff.")}
{fig("t7_delay_rv141.png", "Hancock to St Croix, RV141, same layout. The schedule cutoff here is 5°, with horizon masks at each VLBA site.")}
<p>Only one day is available in this window. Inside the 24-hour sessions {len(reps)} sources were observed again within 10 minutes of one sidereal day (23 h 56 m 4 s) after their first scan. The observed change in delay between the two scans matches the change computed from the fitted baseline to within a fraction of a nanosecond:</p>
{table(["Session", "Baseline", "Source", "First scan (UTC)", "Second scan (UTC)", "Gap (h)", "<span class=ms>Observed change (μs)</span>", "<span class=cp>Computed change (μs)</span>", "<span class=cg>Difference</span>"], reps)}
</section>"""

# 4 baselines
rows4 = []
for e in FIT["baselines"]:
    A, B = e["fit"]["A"], e["fit"]["B"]
    rows4.append([e["session"].upper(), f"{NAME[e['a']]} to {NAME[e['b']]}", f"{A['n_used']} of {A['n_obs']}",
                  f"<span class=cp>{f(A['length_m'], 4)} ± {A['sigma_length_m'] * 1000:.0f} mm</span>", f"<span class=cp>{f(B['length_m'], 4)}</span>",
                  f"<span class=ms>{f(e['paris_length_m'], 4)} ± {e['paris_sigma_m'] * 1000:.0f} mm</span>",
                  f"<span class=cg>{sg(e['diffA_mm'])}</span>", f"<span class=cg>{sg(e['diffB_mm'])}</span>", f"{A['wrms_ps']:.0f} / {B['wrms_ps']:.0f}"])
dA = [abs(e["diffA_mm"]) for e in FIT["baselines"]]; dB = [abs(e["diffB_mm"]) for e in FIT["baselines"]]
w_geo = eq("Delay of one wavefront between two antennas (main term)",
           "τ<sub>geo</sub> ≈ &minus;(<b>b</b> · <b>ŝ</b>) / c",
           "<li><b>b</b>: baseline vector from antenna 1 to antenna 2 in the ground-fixed frame (m), the unknown</li><li><b>ŝ</b>: unit vector toward the quasar, turned from the star frame into the ground-fixed frame for the moment of the scan (ICRF3 position; IAU 2006/2000A transformation; IERS Earth orientation values for the date)</li><li>c = 299,792,458 m/s</li><li>The fit uses the full IERS Conventions (2010) form, eq. 11.9, which adds the motion of the ground station during the light travel, the annual aberration and the gravitational delay of the Sun and the Earth; these are terms of up to a few metres in path.</li>",
           f"Katherine to Yarragadee, source 0405-385, {ex['utc'].replace('T', ' ')} UTC. Fitted <b>b</b> = ({bt[0]:,.3f}, {bt[1]:,.3f}, {bt[2]:,.3f}) m; <b>ŝ</b> in the ground frame = ({kt[0]:.6f}, {kt[1]:.6f}, {kt[2]:.6f}).<br>"
           f"<b>b</b> · <b>ŝ</b> = {bs:,.3f} m, so &minus;(<b>b</b> · <b>ŝ</b>)/c = <span class=cp>{simple_ms:.6f} ms</span>. Full eq. 11.9: <span class=cp>{full_ms:.6f} ms</span>. Observed delay minus fitted clock: <span class=ms>{obs_ms:.6f} ms</span>. "
           f"Observed minus full model (before troposphere and axis terms): <span class=cg>{(obs_ms - full_ms) * 1e6:.0f} ps</span>.")
w_full = eq("The model fitted to each baseline",
            "τ<sub>obs</sub> &minus; τ<sub>iono</sub> = τ<sub>geo</sub>(<b>b</b>) + [A<sub>2</sub> &minus; A<sub>1</sub>] + [T<sub>2</sub> &minus; T<sub>1</sub>] + c<sub>0</sub> + c<sub>1</sub>t + c<sub>2</sub>t² (+ steps)",
            "<li>τ<sub>obs</sub>: ambiguity-resolved X-band group delay; τ<sub>iono</sub>: ionosphere delay from the S/X pair (both measured, from the database)</li>"
            "<li>A<sub>i</sub> = &minus;AO<sub>i</sub> cos E<sub>i</sub> / c: axis offset of an az-el antenna (AO = 2.13 m for VLBA, 0 for the AuScope 12 m antennas; E = elevation)</li>"
            "<li>T<sub>i</sub> = ZHD<sub>i</sub> m<sub>h</sub>(E<sub>i</sub>) + ZWD<sub>i</sub>(t) m<sub>w</sub>(E<sub>i</sub>), all divided by c: troposphere. ZHD = 0.0022768 P / (1 &minus; 0.00266 cos 2φ &minus; 0.28×10<sup>&minus;6</sup> h) m with the measured station pressure P in hPa (Saastamoinen form, Davis et al. 1985); m<sub>h</sub> = 1/(sin E + 0.00143/(tan E + 0.0445)), m<sub>w</sub> = 1/(sin E + 0.00035/(tan E + 0.017)) (Chao 1974); ZWD fitted as a line between nodes every 6 h</li>"
            "<li>c<sub>0</sub>, c<sub>1</sub>, c<sub>2</sub>: clock offset, rate and drift of the pair, fitted; a step at each clock break listed in the database (three at Hancock in RV141)</li>"
            "<li>Weights 1/√(σ² + (30 ps)²); observations beyond 4 times the rms are cut. Each baseline is fitted alone: 3 baseline components, 3 clock terms, 10 troposphere nodes</li>",
            f"Hobart, median measured pressure {P_hb:.1f} hPa, latitude {abs(math.degrees(lat_hb)):.2f}° S, height {h_hb:.0f} m: ZHD = 0.0022768 × {P_hb:.1f} / (1 &minus; 0.00266 cos {abs(2 * math.degrees(lat_hb)):.2f}° &minus; 0.28×10<sup>&minus;6</sup> × {h_hb:.0f}) = {zhd_hb:.3f} m. "
            f"At E = 10°, m<sub>h</sub> = {mh10:.3f}, so the dry path is {zhd_hb * mh10:.2f} m, or {zhd_hb * mh10 / 299792458 * 1e9:.1f} ns.")
s4 = f"""<section id="a4"><h2>4. Baselines from the raw delays</h2>
{w_geo}{w_full}
{table(["Session", "Baseline", "Observations used", "<span class=cp>Our length A (m)</span>", "<span class=cp>Our length B (m)</span>", "<span class=ms>Paris opa2026c, same session (m)</span>", "<span class=cg>A &minus; Paris (mm)</span>", "<span class=cg>B &minus; Paris (mm)</span>", "Residual rms A / B (ps)"], rows4)}
<p>Model A is the model above. Model B adds the database's computed solid Earth tide, ocean loading and pole tide delays (IERS 2003 tide model, as stored in the vgosDB). Our six lengths agree with the Paris solution to between {min(dA):.0f} and {max(dA):.0f} mm (A) and {min(dB):.0f} and {max(dB):.0f} mm (B), over baselines of {min(e['paris_length_m'] for e in FIT['baselines']) / 1000:,.0f} to {max(e['paris_length_m'] for e in FIT['baselines']) / 1000:,.0f} km: at most {ppb * 1000:.0f} parts per billion (A).</p>
{fig("t7_lengths.png", "Our length minus the Paris length for the same session, with the combined 1σ bars (comparison).")}
{fig("t7_resid.png", "Residuals of model A over the day (comparison of observed and computed delay). 100 ps of delay is 3 cm of path.")}
<p><b>What the simple model leaves out.</b> Model A has no solid Earth tide (the database's computed tide term on these baselines reaches {tide_cm:.0f} cm of path), no ocean loading, no pole tide, no troposphere gradients, no thermal growth of the antennas, no cable calibration and no source structure. Each baseline is fitted on its own with its own clock and troposphere, so the three fitted vectors of a triangle do not close exactly: their sum is {FIT['triangles']['aum017']['A']['closure_norm_mm']:.0f} mm (south) and {FIT['triangles']['rv141']['A']['closure_norm_mm']:.0f} mm (north) instead of 0. The full analysis fits all stations at once with these terms; that is why the residuals here ({min(wr):.0f} to {max(wr):.0f} ps) are larger than in a full solution. Even so, the lengths come out within centimetres.</p>
<p>Source positions: {FIT['sessions']['aum017']['icrf3_matched']} of {FIT['sessions']['aum017']['sources']} sources in AUM017 and {FIT['sessions']['rv141']['icrf3_matched']} of {FIT['sessions']['rv141']['sources']} in RV141 are in ICRF3 S/X; the other {FIT['sessions']['rv141']['sources'] - FIT['sessions']['rv141']['icrf3_matched']} RV141 sources are not in that catalogue and use the database's a priori position.</p></section>"""

# 5 triangles
TR = FIT["triangles"]
def trow(s, k, lab):
    t = TR[s][k]
    return [lab, ", ".join(f"{a:.5f}°" for a in t["angles"]), f"{t['sum']:.5f}°", f"{t['sum_geocentric_up']:.5f}°"]
s5 = f"""<section id="a5"><h2>5. Triangle angle sums from our fitted vectors</h2>
{eq("Angle at a vertex", "α = arccos( h<sub>1</sub> · h<sub>2</sub> / (|h<sub>1</sub>| |h<sub>2</sub>|) ),  h<sub>j</sub> = <b>b</b><sub>j</sub> &minus; (<b>b</b><sub>j</sub> · <b>u</b>) <b>u</b>",
     "<li><b>b</b><sub>1</sub>, <b>b</b><sub>2</sub>: the fitted vectors from the vertex to the two other antennas</li><li><b>u</b>: the local vertical at the vertex (the ellipsoid normal; the second sum column uses the geocentric direction instead)</li><li>h<sub>j</sub>: each vector laid into the local horizontal plane, as a theodolite at the vertex would see the direction</li>",
     f"South, model A: angles {', '.join(f'{a:.4f}°' for a in TR['aum017']['A']['angles'])} at Katherine, Yarragadee, Hobart; sum <span class=cp>{TR['aum017']['A']['sum']:.4f}°</span>, so the excess over 180° is {TR['aum017']['A']['sum'] - 180:.4f}°.")}
{table(["Triangle / vectors", "Angles", "<span class=cp>Sum (ellipsoid normal)</span>", "<span class=cp>Sum (geocentric direction)</span>"],
       [trow("aum017", "A", "South (Katherine, Yarragadee, Hobart): our fit A"), trow("aum017", "B", "South: our fit B"), trow("aum017", "paris", "South: Paris station positions, same session"),
        trow("rv141", "A", "North (St Croix, Fort Davis, Hancock): our fit A"), trow("rv141", "B", "North: our fit B"), trow("rv141", "paris", "North: Paris station positions, same session")])}
<div class=concl><p>The angle sums from our own vectors are <span class=cg>{TR['aum017']['A']['sum']:.4f}°</span> (south) and <span class=cg>{TR['rv141']['A']['sum']:.4f}°</span> (north) with the ellipsoid normal, and {TR['aum017']['A']['sum_geocentric_up']:.4f}° and {TR['rv141']['A']['sum_geocentric_up']:.4f}° with the geocentric direction. They match the Paris positions for the same session to {max(abs(TR[s]['A']['sum'] - TR[s]['paris']['sum']) for s in TR) * 3600:.4f}″, because centimetre changes over 2,000 to 4,000 km move an angle by a few millionths of a degree. A flat sheet gives 180° for every triangle.</p></div></section>"""

# 6 VLBI horizon
rows6 = []
for s, V in (("aum017", V_S), ("rv141", V_N)):
    for n in V:
        l = EL["lowest"][f"{s}:{n}"]
        rows6.append([s.upper(), f"{NAME[n]} ({n})", f"{l['n_obs']:,}", f"<span class=cp>{l['lowest_el_deg']:.2f}°</span>", l["source"], l["utc"].replace("T", " "),
                      f"{l['schedule_cutoff_deg']:.0f}°", f"{l['antenna_lower_limit_deg']:.1f}°", ("%.1f°" % l["mask_at_az_deg"]) if l["mask_at_az_deg"] is not None else "none",
                      f"{l['n_below_cutoff']}"])
s6 = f"""<section id="b1"><h2>6. VLBI at the horizon: scans stop at the schedule, not at signal loss</h2>
<div class=key>In geodetic VLBI the scheduler only puts a source on an antenna when it stands above a set elevation cutoff and above that site's horizon mask. When a source stops being observed, that is a schedule decision. VLBI delays therefore do not show where a signal is lost at the horizon.</div>
<p>The schedule files state the limits: AUM017 uses a cutoff of 10° for every antenna, plus a horizon mask at Hobart ({mrange('aum017', 'Hb')}) and Warkworth; RV141 uses 5°, plus a mask for each VLBA site (St Croix {mrange('rv141', 'Sc')}, Fort Davis {mrange('rv141', 'Fd')}, Hancock {mrange('rv141', 'Hn')}). The antennas themselves can point down to {LL['aum017'][0]:g}° (AuScope 12 m) and {LL['rv141'][0]:g}° (VLBA).</p>
{table(["Session", "Station", "Observations", "<span class=cp>Lowest elevation observed (database)</span>", "Source", "UTC", "Schedule cutoff", "Antenna lower limit", "Mask at that azimuth", "Below cutoff"], rows6)}
<p>No observation at any of the six antennas lies below the schedule cutoff. Hobart's lowest is 21°: every AUM017 scan was scheduled for all antennas together (minimum subnet of 4), so a source had to stand above 10° at Katherine, Yarragadee and Warkworth at the same moment, and that never happened while it was low at Hobart. Our own elevations (from the ICRF3 direction and the station position) agree with the database values to within {de.max():.3f}° for every observation used.</p>
{fig("t8_vlbi_elev.png", "Elevations of the scans used here (database values, computed), with the schedule cutoff (gold). The data stop at the cutoff.")}</section>"""

# 7 GNSS
rows7 = []
for k, v in sorted(GS.items(), key=lambda kv: kv[1]["lowest_deg"]):
    rows7.append([k, E(v["receiver"]), f"{v['h_sea_m']:.0f}", f"{v['n_horizon_ends']}", f"{near0[k]}", f"{v['n_below_0']}",
                  f"<span class=cp>{v['lowest_deg']:.2f}°</span>", f"<span class=cp>{v['pred_sea_horizon_with_air_deg']:.2f}°</span>", f"<span class=cp>{v['pred_sea_horizon_no_air_deg']:.2f}°</span>", "0°"])
w_el = eq("Geometric elevation of a satellite",
          "e = arcsin( (<b>r</b><sub>sat</sub> &minus; <b>r</b><sub>sta</sub>) · <b>u</b> / |<b>r</b><sub>sat</sub> &minus; <b>r</b><sub>sta</sub>| )",
          "<li><b>r</b><sub>sat</sub>: satellite position at the moment of transmission, from the GPS broadcast orbit (IS-GPS-200), in the ground-fixed frame at the moment of reception</li><li><b>r</b><sub>sta</sub>: antenna position (NGL IGS20 daily solution, else the RINEX header)</li><li><b>u</b>: ellipsoid normal at the antenna</li><li>The time is measured (the receiver's first or last epoch with a valid L1 C/A pseudorange); the elevation is computed</li>",
          f"Lord Howe Island, {lr['sv']}, first epoch {lr['utc'].replace('T', ' ')} UTC (signal strength {float(lr['snr_dbhz']):.1f} dB-Hz). <b>r</b><sub>sat</sub> &minus; <b>r</b><sub>sta</sub> = ({dvec[0] / 1000:,.1f}, {dvec[1] / 1000:,.1f}, {dvec[2] / 1000:,.1f}) km, length {np.linalg.norm(dvec) / 1000:,.1f} km; its part along <b>u</b> is {dvec @ up / 1000:,.1f} km. e = arcsin({dvec @ up / np.linalg.norm(dvec):.5f}) = <span class=cp>{math.degrees(math.asin(dvec @ up / np.linalg.norm(dvec))):.3f}°</span>.", "cp")
w_dip = eq("How far below 0° a signal can come from (sphere)",
           "δ = arccos( R / (R + h) );   e<sub>min</sub> = &minus;δ (no air);   e<sub>min</sub> from a ray trace with air",
           "<li>R = 6,371 km; h: antenna height above sea (ellipsoidal height minus the EGM96 geoid height)</li><li>Ray trace: a ray that just grazes the sea surface, bent by an air layer with refractivity N(h) = 315 exp(&minus;h / 7.35 km) (ITU-R P.453 reference atmosphere), with n r cos e constant along the ray (Bouguer's rule for layers in spheres), run out to the GPS orbit radius of 26,560 km</li><li>Check: ITU-R P.834 eq. (1) gives the total bending for an antenna at sea level and 0° apparent elevation as 1/1.314 = " + f"{GN['summary']['itu834_h0_th0_deg']:.3f}°; Bennett (1982) gives {GN['summary']['bennett_h0_deg']:.3f}° for light at standard pressure and temperature</li>",
           f"Lord Howe, h = {lord['h_sea_m']:.1f} m: δ = arccos(6,371,000 / {6371000 + lord['h_sea_m']:,.1f}) = {dip_lord:.3f}°, so without air e<sub>min</sub> = <span class=cp>{lord['pred_sea_horizon_no_air_deg']:.3f}°</span>; with air the ray trace gives <span class=cp>{lord['pred_sea_horizon_with_air_deg']:.3f}°</span>. At sea level the ray trace gives {GN['summary']['ray_trace_sea_level_deg']:.3f}° (bending {bend0:.3f}°).")
w_flat = eq("What a flat plane gives",
            "e = arctan( H / d ) > 0",
            "<li>H: height of the satellite above the plane; d: horizontal distance from the antenna</li><li>For any satellite above the plane, H > 0, so e > 0 at every distance. A GPS satellite 20,200 km up at 20,000 km distance stands at arctan(20,200 / 20,000) = " + f"{flat1:.1f}°; at 100,000 km it is still at {flat2:.1f}°." + " On a flat plane no signal ever arrives from below 0°, and the elevation never reaches 0° at a finite distance.</li>",
            "Plane prediction for every pass end in the table: e > 0°.", "cp")
s7 = f"""<section id="b2"><h2>7. GNSS receivers tracked to the loss of signal</h2>
<p>A GNSS receiver tracks every satellite it can receive, all day, with no scheduler. The data: {GN['summary']['n_stations']} Pacific GNSS stations, 1 November 2026, 30 s epochs, GPS L1 C/A. For each satellite pass the first and last epoch with a valid pseudorange are measured; the satellite's geometric elevation at those epochs is computed from the broadcast orbit. Only pass ends where the elevation falls toward the end (rising or setting at the horizon) count; ends cut by the day boundary or by a gap are left out.</p>
{w_el}{w_dip}{w_flat}
{table(["Station", "Receiver", "Antenna above sea (m)", "Horizon pass ends", "Ends within ±0.15° of 0°", "Ends below 0°", "<span class=cp>Lowest geometric elevation tracked</span>", "<span class=cp>Sphere, with air</span>", "<span class=cp>Sphere, no air</span>", "Flat plane"], rows7)}
{fig("t8_gnss_horizon.png", "Left: geometric elevation (computed) at all horizon pass ends; the times are measured. Right: lowest tracked elevation per station against antenna height, with the sphere limits (computed) and the flat-plane value (0°).")}
<div class=concl><h4>What the receivers show</h4><ul>
<li>At {len(near_st)} of {GN['summary']['n_stations']} stations the lowest pass end lies within 0.1° of 0° geometric elevation, and the pass ends pile up in the first tenth of a degree above 0° (left panel). The signal is still strong there (median {np.median(snr_last):.1f} dB-Hz at the ends within 0.15° of 0°). The receiver or its logging is set to 0° elevation, computed from the same broadcast orbit. Here too the moment of loss is a setting, not the end of the signal.</li>
<li>Two receivers record below 0°: Lord Howe Island picked up satellites at <span class=cg>{lord['lowest_deg']:.2f}°</span> (limit with air {lord['pred_sea_horizon_with_air_deg']:.2f}°, without air {lord['pred_sea_horizon_no_air_deg']:.2f}°), and Majuro at <span class=cg>{maju['lowest_deg']:.2f}°</span> (limit with air {maju['pred_sea_horizon_with_air_deg']:.2f}°, without air {maju['pred_sea_horizon_no_air_deg']:.2f}°), at azimuths {float(lr['az_deg']):.0f}° and {float(maju['lowest_row']['az_deg']):.0f}°, over open sea. These are below the plain geometric horizon of the sphere and inside the limit that radio refraction adds.</li>
<li>Of {GN['summary']['n_horizon_ends']:,} horizon pass ends, {GN['summary']['n_below_0']} are below 0°, {GN['summary']['n_below_m05']} below &minus;0.5°, and {below_lim} below the sphere-with-air limit of their station.</li>
<li>A flat plane gives no signal from below 0° at all. The signals at &minus;0.94° and &minus;0.69° arrive from directions the plane does not have.</li>
<li>Local ground and buildings can cut a pass earlier than the sea horizon (lowest at Norfolk Island {GS['NORF']['lowest_deg']:.2f}°, at Guam {GS['GUAM']['lowest_deg']:.2f}°), and Mauna Kea (3,730 m) could receive down to {GS['MKEA']['pred_sea_horizon_with_air_deg']:.1f}° over a sea horizon, but its receiver stops at 0°.</li></ul></div></section>"""

# 8 SLR
rows8 = [[k, f"{v['n_angle_records']:,}", f"<span class=ms>{v['lowest_elev_deg']:.2f}°</span>", v["satellite"], ", ".join(f"{ {'1': 'computed', '2': 'commanded', '3': 'measured', '0': 'unknown'}[o]} ({n})" for o, n in v["angle_origin"].items()),
          f"{v['P_hPa']:.1f} hPa, {v['T_K']:.1f} K", f"<span class=cp>{v['bennett_at_lowest_deg']:.3f}°</span>"] for k, v in SL["stations"].items()]
s8 = f"""<section id="b3"><h2>8. Laser ranging</h2>
<p>The December 2026 ILRS normal-point files carry pointing angles from {SL['summary']['n_stations']} stations. The CRD format marks each angle as computed, commanded or measured (from the telescope encoders).</p>
{table(["Station", "Angle records", "Lowest elevation", "Satellite", "Angle origin (records)", "Station pressure, temperature (measured)", "Optical bending at that elevation (Bennett)"], rows8)}
<p>The lowest laser elevation in these files is {SL['summary']['lowest_overall_deg']:.1f}° (commanded angles); with encoder angles the lowest is {min(v['lowest_elev_deg'] for v in SL['stations'].values() if '3' in v['angle_origin']):.1f}°. Laser stations work above an operating limit for safety and air mass, far above the horizon, so laser ranging does not test where a signal is lost at the horizon.</p></section>"""

summary = f"""<section id="summary"><h2>Summary</h2>
{table(["Test", "Result"],
       [["Sessions", "AUM017 (Hobart, Katherine, Yarragadee, Warkworth) and RV141 (VLBA with St Croix, Fort Davis, Hancock), both 2020-07-07 17:30 UTC, 24 h"],
        ["Baselines from the raw delays", f"Six lengths within {min(dA):.0f} to {max(dA):.0f} mm of the Paris solution with the simple model; {min(dB):.0f} to {max(dB):.0f} mm with the tide terms added"],
        ["Triangle sums from our vectors", f"South {TR['aum017']['A']['sum']:.4f}°, north {TR['rv141']['A']['sum']:.4f}° (ellipsoid normal); {TR['aum017']['A']['sum_geocentric_up']:.4f}° and {TR['rv141']['A']['sum_geocentric_up']:.4f}° (geocentric direction)"],
        ["VLBI at the horizon", "Scans stop at the schedule cutoff (10° AUM017, 5° RV141) and the site masks; no observation below the cutoff"],
        ["GNSS at the horizon", f"{len(near_st)} of 21 receivers stop at their 0° setting with full signal; Lord Howe and Majuro record signals from {lord['lowest_deg']:.2f}° and {maju['lowest_deg']:.2f}°, inside the sphere-with-air limits ({lord['pred_sea_horizon_with_air_deg']:.2f}°, {maju['pred_sea_horizon_with_air_deg']:.2f}°); none below its limit; a flat plane gives none below 0°"],
        ["Laser ranging", f"Lowest {SL['summary']['lowest_overall_deg']:.1f}°; operating limits, no horizon test"]])}</section>"""

refs = [
    "Bennett, G. G. (1982). The calculation of astronomical refraction in marine navigation. <i>Journal of Navigation, 35</i>(2), 255-259.",
    "Bizouard, C., Lambert, S., Gattano, C., Becker, O., &amp; Richard, J.-Y. (2019). The IERS EOP 14C04 solution for Earth orientation parameters consistent with ITRF 2014. <i>Journal of Geodesy, 93</i>, 621-633.",
    "Blewitt, G., Hammond, W. C., &amp; Kreemer, C. (2018). Harnessing the GPS data explosion for interdisciplinary science. <i>Eos, 99</i>. https://doi.org/10.1029/2018EO104623",
    "Chao, C. C. (1974). The tropospheric calibration model for Mariner Mars 1971. <i>JPL Technical Report 32-1587</i>, 61-76. Jet Propulsion Laboratory.",
    "Charlot, P., Jacobs, C. S., Gordon, D., Lambert, S., de Witt, A., Böhm, J., et al. (2020). The third realization of the International Celestial Reference Frame by very long baseline interferometry. <i>Astronomy &amp; Astrophysics, 644</i>, A159. (ICRF3 S/X file: https://datacenter.iers.org/products/reference-systems/celestial/icrf3/icrf3sx.txt, accessed 12 December 2026)",
    "Davis, J. L., Herring, T. A., Shapiro, I. I., Rogers, A. E. E., &amp; Elgered, G. (1985). Geodesy by radio interferometry: Effects of atmospheric modeling errors on estimates of baseline length. <i>Radio Science, 20</i>(6), 1593-1607.",
    "Geoscience Australia. (2026). <i>GNSS data archive</i>: daily RINEX, 1 November 2026, and broadcast navigation [Data set]. https://data.gnss.ga.gov.au (accessed 11 December 2026)",
    "Global Positioning Systems Directorate. (2022). <i>Navstar GPS space segment / navigation user segment interfaces</i> (IS-GPS-200N).",
    "International Laser Ranging Service. (2026). <i>Normal points (CRD v2), December 2026</i> [Data set]. EUROLAS Data Center (EDC), DGFI-TUM. ftp://edc.dgfi.tum.de/pub/slr/data/npt_crd_v2/ (accessed 11 December 2026)",
    "International Telecommunication Union. (2019). <i>Recommendation ITU-R P.453-14: The radio refractive index: its formula and refractivity data</i>. ITU.",
    "International Telecommunication Union. (2017). <i>Recommendation ITU-R P.834-9: Effects of tropospheric refraction on radiowave propagation</i>. ITU.",
    "International VLBI Service for Geodesy and Astrometry. (2020). <i>Sessions AUM017 and RV141, 7 to 8 July 2020: vgosDB databases, schedules, station logs and analysis reports</i> [Data set]. Paris Observatory IVS data centre. https://ivsopar.obspm.fr/vlbi/ivsdata/ (accessed 12 December 2026)",
    "International VLBI Service for Geodesy and Astrometry. (2022). <i>2020 multi-agency schedule</i> (master20.txt). https://ivsopar.obspm.fr/vlbi/ivscontrol/master20.txt (accessed 12 December 2026)",
    "Lemoine, F. G., Kenyon, S. C., Factor, J. K., Trimmer, R. G., Pavlis, N. K., Chinn, D. S., et al. (1998). <i>The development of the joint NASA GSFC and the National Imagery and Mapping Agency (NIMA) geopotential model EGM96</i> (NASA/TP-1998-206861). NASA Goddard Space Flight Center.",
    "Nothnagel, A., Artz, T., Behrend, D., &amp; Malkin, Z. (2017). International VLBI Service for Geodesy and Astrometry: Delivering high-quality products and embarking on observations of the next generation. <i>Journal of Geodesy, 91</i>, 711-721.",
    "Paris Observatory Geodetic VLBI Center. (2026). <i>IVS baseline and station coordinate time series, solution opa2026c</i> [Data set]. https://ivsopar.obspm.fr/baselines/index.html (accessed 11 December 2026)",
    "Pearlman, M. R., Degnan, J. J., &amp; Bosworth, J. M. (2002). The International Laser Ranging Service. <i>Advances in Space Research, 30</i>(2), 135-143.",
    "Petit, G., &amp; Luzum, B. (Eds.). (2010). <i>IERS Conventions (2010)</i> (IERS Technical Note No. 36). Verlag des Bundesamts für Kartographie und Geodäsie.",
    "Saastamoinen, J. (1972). Atmospheric correction for the troposphere and stratosphere in radio ranging of satellites. In S. W. Henriksen, A. Mancini, &amp; B. H. Chovitz (Eds.), <i>The use of artificial satellites for geodesy</i> (Geophysical Monograph 15, pp. 247-251). American Geophysical Union.",
]
src_html = '<section id="sources"><h2>Sources</h2><ul class=refs>' + "".join(f"<li>{r}</li>" for r in refs) + \
    "</ul><p class=m>Scripts: 12_vlbi_extract.py, 13_vlbi_fit.py, 14_gnss_horizon.py, 15_slr_elev.py, 16_vlbi_horizon_figs.py, 17_build_vlbi_page.py. Software: ERFA (IAU SOFA), astropy (IERS EOP C04 table), numpy, scipy, pyproj (EGM96 geoid).</p></section>"

page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>VLBI delays and the horizon: baselines from raw quasar timing, and where signals are lost</title><style>{css}</style></head><body><main>
{lead}{s1}{s2}{s3}{s4}{s5}{s6}{s7}{s8}{summary}{src_html}
</main></body></html>"""

# ---------------------------------------------------------------- checks
txt = re.sub(r'src="data:[^"]+"', "", page)
bad = []
for pat in (r"/ho" + "me/", r"fi" + "le://", r"\bal" r"an\b", r"spaceaudits", r"@gmail", r"\bclaude\b", r"\d+\.\d+\.\d+\.\d+(?![\d°])", "—", "–"):
    for m_ in re.finditer(pat, txt, re.I):
        bad.append((pat, txt[max(0, m_.start() - 60):m_.end() + 30]))
if re.search(r"load.bearing|honest", txt, re.I):
    bad.append(("banned word", ""))
vis = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", "", txt, flags=re.S)))
for m_ in re.finditer(r"rotat|\bspin|earth turns|earth's turn", vis, re.I):
    bad.append(("motion wording", vis[max(0, m_.start() - 60):m_.end() + 30]))
if bad:
    for b in bad:
        print("CHECK FAIL:", b)
    sys.exit(1)
open(os.path.join(H, "VLBI_Delays_and_Horizon_Test.html"), "w").write(page)
print("written", len(page) // 1024, "kB")
