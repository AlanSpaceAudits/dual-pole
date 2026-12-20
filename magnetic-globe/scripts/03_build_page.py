"""Builds ../Magnetic_Field_Globe.html (one self-contained file). Reads ../../data/compass.json (measured, claim 3),
../data/model.json (01_model_data.py), ../data/sheet.json (02_sheet_data.py), the Natural Earth land rings used by the
DORIS simulator, scripts/globe.js, and the claim-3 quotes and video references from ../../Dual_Pole_Claim_Tests.html."""
import html, json, math, os, re, sys
import numpy as np
E = html.escape
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CT = os.path.dirname(HERE); DOS = os.path.dirname(CT)
CMP = json.load(open(os.path.join(CT, "data", "compass.json")))
MOD = json.load(open(os.path.join(HERE, "data", "model.json")))
SH = json.load(open(os.path.join(HERE, "data", "sheet.json")))
LJ = open(os.path.join(DOS, "doris_sim", "data", "land.js")).read()
LAND = json.loads(LJ[LJ.index("=") + 1:].strip().rstrip(";"))
CP = open(os.path.join(CT, "Dual_Pole_Claim_Tests.html")).read()
ACC = "11 December 2026"
BUILT, BUILD_ISO = "13 December 2026", "2026-12-13"

# ---------------------------------------------------------------- claim 3 quotes, exactly as the claim-tests page gives them
c3 = CP[CP.index('<section id="claim3">'):]
c3 = c3[:c3.index("</section>")]
QUOTES = re.findall(r"<blockquote>.*?</blockquote>", c3, re.S)[:4]
assert len(QUOTES) == 4 and "S15 1:16:54" in QUOTES[1] and "S14 1:28" in QUOTES[3]
VREF = [m for m in re.findall(r"<li>[^<]*?(?:E One short prezie|E One joins us)[^<]*</li>", CP)]
assert len(VREF) == 2
IMREF = re.search(r"<li>INTERMAGNET\. \(2026\).*?</li>", CP).group(0)


def nice(n):
    return n.title() if n.isupper() else n


obs = []
for r in CMP:
    o = {k: r[k] for k in ("code", "lat", "lon", "type", "date", "n", "X", "Y", "Z", "H", "F", "I", "D")}
    o["nameT"] = nice(r["name"]); o["lonE"] = (r["lon"] + 180) % 360 - 180
    obs.append(o)
BY = {o["code"]: o for o in obs}
CK = {c["code"]: c for c in MOD["check"]}
CJ = {c["code"]: c for c in MOD["conj"]}
SM = MOD["summary"]; PL = MOD["poles"]

# ---------------------------------------------------------------- numbers for the text
north = [o for o in obs if o["I"] > 0]; south = [o for o in obs if o["I"] < 0]
imax = max(obs, key=lambda o: o["I"]); imin = min(obs, key=lambda o: o["I"]); ieq = min(obs, key=lambda o: abs(o["I"]))
hmin = min(obs, key=lambda o: o["H"]); hmax = max(obs, key=lambda o: o["H"])
fmin = min(obs, key=lambda o: o["F"]); fmax = max(obs, key=lambda o: o["F"])
EQ = np.array(MOD["equator_full"])


def eq_lat(lon):
    lon = (lon + 180) % 360 - 180; return float(np.interp(lon, EQ[:, 1], EQ[:, 0]))


side_ok = sum((o["lat"] > eq_lat(o["lon"])) == (o["I"] > 0) for o in obs)
dI = [abs(CK[o["code"]]["dI_igrf"]) for o in obs]
n05 = sum(v < 0.5 for v in dI); n1 = sum(v < 1.0 for v in dI)
worst = sorted(obs, key=lambda o: -abs(CK[o["code"]]["dI_igrf"]))[:2]
dipw = sorted(obs, key=lambda o: -abs(CK[o["code"]]["dI_dip"]))[:3]
ndip5 = sum(abs(CK[o["code"]]["dI_dip"]) < 5 for o in obs)
SST = {s["code"]: s for s in SH["stations"]}
cj_codes = [c for c in BY if CJ[c]["found"]]
g_ang = [abs(CJ[c]["dang_globe"]) for c in cj_codes]; s_ang = [abs(SST[c]["dang_sheet"]) for c in cj_codes]
g25 = sum(a <= 25 for a in g_ang); s90 = sum(a > 90 for a in s_ang); s25 = sum(a <= 25 for a in s_ang)
nolink = [c for c in BY if not CJ[c]["found"]]
nN_in = sum(abs(SST[o["code"]]["ang_radial"]) < 90 for o in north if o["lat"] > 0)
pac_s = [c for c in ("KDU", "API", "PPT", "CTA", "CNB", "EYR", "MCQ") if c in SST and "dang_sheet" in SST[c]]
pac_n = [c for c in ("HON", "KAK", "BRW") if c in SST and "dang_sheet" in SST[c]]
fmtn = lambda v: f"{v:,.0f}"
sg = lambda v, d=1: ("+" if v >= 0 else "−") + f"{abs(v):.{d}f}"
ll = lambda la, lo: f"{abs(la):.2f}° {'N' if la >= 0 else 'S'}, {abs(lo):.2f}° {'E' if lo >= 0 else 'W'}"

# ---------------------------------------------------------------- side panel text
side = f"""
<h2>What a dip needle measures</h2>
<p>A dip needle is a magnetised needle that is free to turn in all directions. It lines up with the whole magnetic field at its place. Its turn from geographic north is the declination, D. Its tilt below level is the inclination or dip, I. A normal compass holds its needle level, so it shows only the level part of the field, H.</p>
<p class=m>Each observatory measures the field every minute as X (north), Y (east) and Z (down), in nanotesla (nT). Then H = √(X² + Y²), I = atan(Z / H), D = atan2(Y, X), and the total field F = √(H² + Z²).</p>

<h2>What the measured needles show</h2>
<p><span class=gr>Each green needle is measured.</span> It is one day of one-minute data at one of {len(obs)} INTERMAGNET observatories. The arrow head is the north end. The needle length is set by the total field F ({fmtn(fmin["F"])} nT at {E(fmin["nameT"])} to {fmtn(fmax["F"])} nT at {E(fmax["nameT"])}).</p>
<ul>
<li><b>In the north the north end points down into the ground.</b> I = {sg(imax["I"])}° at {E(imax["nameT"])} ({ll(imax["lat"], imax["lonE"])}), {sg(BY["BRW"]["I"])}° at Barrow, {sg(BY["LER"]["I"])}° at Lerwick.</li>
<li><b>In the south the north end points up out of the ground.</b> I = {sg(imin["I"])}° at {E(imin["nameT"])} ({ll(imin["lat"], imin["lonE"])}), {sg(BY["SBA"]["I"])}° at Scott Base, {sg(BY["CNB"]["I"])}° at Canberra.</li>
<li><b>At the magnetic equator it is level.</b> I = {sg(ieq["I"], 2)}° at {E(ieq["nameT"])} ({ll(ieq["lat"], ieq["lonE"])}).</li>
<li><b>The level part is never zero.</b> H is {fmtn(hmin["H"])} nT at {E(hmin["nameT"])} and {fmtn(hmax["H"])} nT at {E(hmax["nameT"])}.</li>
</ul>

<h2>The shape the measured field makes</h2>
<p>The field goes down into the ground at {len(north)} observatories and comes up out of the ground at {len(south)}. All {side_ok} of {len(obs)} sit on the side of the magnetic equator that their dip sign gives. The dip grows from 0 at the magnetic equator to near +90° in the far north and near −90° in the far south.</p>
<p>This is the pattern of one dipole-like field around one body. Field lines leave the ground in the southern hemisphere, loop out into space, and come back into the ground in the northern hemisphere. <span class=bl>The blue lines are the IGRF-14 model of this field for 2026.0</span>, traced in 3D from the ground out to a few Earth radii. They are a model, not a measurement. The <a href="#check">check panel</a> sets the model against the measured needles: measured minus model dip is within 0.5° at {n05} of {len(obs)} observatories and within 1° at {n1}.</p>
<p class=m>Dipole only (g₁⁰, g₁¹, h₁¹) gives the plain tilted-dipole shape. Full IGRF-14 adds the higher terms to degree 13. The magnetic equator (dashed blue) is the model line where I = 0.</p>

<h2>Claim 3: the compass</h2>
{QUOTES[0]}
{QUOTES[1]}
{QUOTES[2]}
{QUOTES[3]}
<div class=cmpbox><h3>What the measured needles say</h3>
<ul>
<li><b>"Works only level."</b> (<a class=ts href="https://www.youtube.com/watch?v=-NaQcW4upnA&amp;t=4614s">S15 1:16:54</a>) A level compass reads H. H is {fmtn(hmin["H"])} to {fmtn(hmax["H"])} nT and is not zero at any of the {len(obs)} observatories, so a level compass has a line to follow at every one.</li>
<li><b>"On a ball it would point at your feet."</b> (<a class=ts href="https://www.youtube.com/watch?v=-NaQcW4upnA&amp;t=4662s">S15 1:17:42</a>) The measured free needle at {E(imax["nameT"])} points {imax["I"]:.1f}° below level, almost at the feet. A level compass still works there, on H = {fmtn(imax["H"])} nT. That steep dip near the pole is the shape a field around one body gives.</li>
<li><b>"It only points north."</b> (<a class=ts href="https://www.youtube.com/watch?v=OiFwuwn59oU&amp;t=88s">S14 1:28</a>) The needle has two ends on one line. In the north the north end dips; in the south the north end rises and the south end dips. At Scott Base the level north end points {BY["SBA"]["D"]:.0f}° east of geographic north.</li>
</ul>
<p><b>Outcome (claim-tests page, claim 3): Failed to falsify H₀ · H₁ cannot be true.</b> The measured field dips into the ground in the north, comes out of it in the south, and has a level part at all {len(obs)} observatories.</p></div>

<h2 id="sheethelp">Sheet view</h2>
<p>The <b>Dual-pole sheet</b> button puts the same {len(obs)} measured needles on the presenter's dual-pole sheet, at the places the digitised sheet grid gives. The green arrow is the level part of the field (length set by H), turned by the measured D from the sheet's own local north at that place. The ring shows the dip: a cross means the field goes down into the sheet, a dot means it comes up out of the sheet.</p>
<p><span class=bl>Blue rings (code with ′) are model conjugate points</span>: where the IGRF-14 field line through the observatory comes back to the ground in the other hemisphere. The dotted blue line joins them on the sheet.</p>
<div class=cmpbox><h3>Does one field pattern fit?</h3>
<p>On the globe, the needle end that points along the field line's path is within 25° of the direction to its conjugate point at {g25} of {len(cj_codes)} observatories (mean {np.mean(g_ang):.1f}°). On the sheet, the same needle is within 25° of the straight line to its conjugate point at {s25} of {len(cj_codes)}, and points more than 90° away from it at {s90} (mean {np.mean(s_ang):.1f}°).</p>
<p>The misfit is around the Pacific, where the 180° line runs. On the sheet {", ".join(pac_s)} sit in the lower half, and their needles point outward, toward the bottom edge. Their conjugate points sit in the upper half, {fmtn(min(SST[c]["sheet_km"] for c in pac_s))} to {fmtn(max(SST[c]["sheet_km"] for c in pac_s))} km away across the sheet. {", ".join(pac_n)} sit in the upper half with their conjugate points in the lower half. On the globe each of these field lines crosses the equator in one unbroken arc. {nolink and ("No conjugate point is shown for " + ", ".join(nolink) + ": their model field lines reach past 25 Earth radii.") or ""}</p></div>
"""

# ---------------------------------------------------------------- check panel
def td(v, cls=""):
    return f"<td class='n {cls}'>{v}</td>"


rows = []
for o in obs:
    c = CK[o["code"]]
    rows.append(f"<tr><td><b>{o['code']}</b></td><td>{E(o['nameT'])}</td><td class=n>{sg(o['lat'], 2)}°</td><td>{o['date']}</td><td>{E(o['type'])}</td>"
                + td(f"{sg(o['I'], 2)}°", "gr") + td(f"{sg(c['I_igrf'], 2)}°", "bl") + td(f"{sg(c['dI_igrf'], 2)}°", "go")
                + td(f"{sg(c['lam_m'], 2)}°", "bl") + td(f"{sg(c['I_dip'], 2)}°", "bl") + td(f"{sg(c['dI_dip'], 2)}°", "go")
                + td(f"{sg(o['D'], 2)}°", "gr") + td(f"{sg(c['D_igrf'], 2)}°", "bl") + td(f"{sg(c['dD_igrf'], 2)}°", "go")
                + td(fmtn(o["F"]), "gr") + td(fmtn(c["F_igrf"]), "bl") + td(("+" if c["dF_igrf"] >= 0 else "\u2212") + fmtn(abs(c["dF_igrf"])), "go") + "</tr>")
table = ("<div class=tw><table class=ck><thead><tr><th colspan=5></th><th colspan=3>Dip I, IGRF-14</th><th colspan=3>Dip I, dipole formula</th>"
         "<th colspan=3>Declination D</th><th colspan=3>Total field F (nT)</th></tr>"
         "<tr><th>Code</th><th>Observatory</th><th>Lat.</th><th>Day</th><th>Data type</th>"
         "<th class=gr>Measured</th><th class=bl>IGRF-14</th><th class=go>Meas. − IGRF</th>"
         "<th class=bl>λₘ</th><th class=bl>atan(2 tan λₘ)</th><th class=go>Meas. − dipole</th>"
         "<th class=gr>Measured</th><th class=bl>IGRF-14</th><th class=go>Meas. − IGRF</th>"
         "<th class=gr>Measured</th><th class=bl>IGRF-14</th><th class=go>Meas. − IGRF</th></tr></thead><tbody>"
         + "".join(rows) + "</tbody></table></div>")


def scatter():
    w, h, m = 560, 520, 56
    X = lambda v: m + (v + 90) / 180 * (w - m - 20); Y = lambda v: h - m + 6 - (v + 90) / 180 * (h - m - 26)
    s = [f'<svg viewBox="0 0 {w} {h}" class=sc role=img aria-label="Measured dip against model dip">']
    for t in range(-90, 91, 30):
        s.append(f'<line x1={X(t):.1f} y1={Y(-90):.1f} x2={X(t):.1f} y2={Y(90):.1f} class=gl /><line x1={X(-90):.1f} y1={Y(t):.1f} x2={X(90):.1f} y2={Y(t):.1f} class=gl />')
        s.append(f'<text x={X(t):.1f} y={Y(-90) + 18:.1f} text-anchor=middle>{sg(t, 0) if t else "0"}</text><text x={X(-90) - 8:.1f} y={Y(t) + 4:.1f} text-anchor=end>{sg(t, 0) if t else "0"}</text>')
    s.append(f'<line x1={X(-90)} y1={Y(-90)} x2={X(90)} y2={Y(90)} stroke="#ffc428" stroke-width=1.6 stroke-dasharray="6 4" />')
    for o in obs:
        c = CK[o["code"]]
        x, yd, yi = X(o["I"]), Y(c["I_dip"]), Y(c["I_igrf"])
        s.append(f'<rect x={x - 4.5:.1f} y={yd - 4.5:.1f} width=9 height=9 fill=none stroke="#a9d2ff" stroke-width=1.6><title>{o["code"]}: measured {sg(o["I"], 2)}°, dipole formula {sg(c["I_dip"], 2)}°</title></rect>')
        s.append(f'<circle cx={x:.1f} cy={yi:.1f} r=4.6 fill="#5fb4ff"><title>{o["code"]}: measured {sg(o["I"], 2)}°, IGRF-14 {sg(c["I_igrf"], 2)}°</title></circle>')
    for o in dipw[:2] + worst[:1]:
        c = CK[o["code"]]
        big = abs(c["dI_dip"]) > abs(c["dI_igrf"])
        yv = Y(c["I_dip"] if big else c["I_igrf"])
        s.append(f'<text x={X(o["I"]) + 8:.1f} y={yv + 4:.1f} class=lab>{o["code"]}</text>')
    s.append(f'<text x={(X(-90) + X(90)) / 2:.1f} y={h - 8} text-anchor=middle class=ax fill="#5fe08a">Measured dip I (°)</text>')
    s.append(f'<text transform="translate(14 {(Y(-90) + Y(90)) / 2:.1f}) rotate(-90)" text-anchor=middle class=ax fill="#5fb4ff">Model dip I (°)</text>')
    lg = X(-86)
    s.append(f'<circle cx={lg + 5} cy={Y(84)} r=4.6 fill="#5fb4ff"/><text x={lg + 16} y={Y(84) + 4}>IGRF-14 at the observation date</text>')
    s.append(f'<rect x={lg} y={Y(74) - 4.5} width=9 height=9 fill=none stroke="#a9d2ff" stroke-width=1.6 /><text x={lg + 16} y={Y(74) + 4}>Dipole formula tan I = 2 tan λₘ</text>')
    s.append(f'<line x1={lg - 2} y1={Y(64)} x2={lg + 12} y2={Y(64)} stroke="#ffc428" stroke-width=1.6 stroke-dasharray="6 4"/><text x={lg + 16} y={Y(64) + 4}>Measured = model</text>')
    s.append("</svg>")
    return "".join(s)


S = SM
check = f"""
<section id="check"><h2>Check panel: measured dip against the model</h2>
<p>For each observatory, the <span class=gr>measured</span> dip is set against two <span class=bl>models</span>: IGRF-14 at the observation date, place and height, and the plain dipole formula tan I = 2 tan λₘ, where λₘ is the geomagnetic latitude (geocentric angle from the dipole equator, from g₁⁰, g₁¹, h₁¹ at the same date). <span class=go>Gold</span> is the comparison: measured minus model.</p>
<div class=g2>
<div><div class="cmpbox"><h3>Measured minus IGRF-14, {S['n']} observatories</h3>
<table class=kv>
<tr><td>Dip I: mean |difference|</td><td class=go><b>{S['dI_igrf']['mean_abs']:.2f}°</b></td></tr>
<tr><td>Dip I: RMS / largest</td><td class=go>{S['dI_igrf']['rms']:.2f}° / {S['dI_igrf']['max_abs']:.2f}° ({worst[0]['code']})</td></tr>
<tr><td>Dip I within 0.5° / within 1°</td><td class=go>{n05} / {n1} of {S['n']}</td></tr>
<tr><td>Dip sign the same</td><td class=go>{S['sign_igrf']} of {S['n']}</td></tr>
<tr><td>Correlation of measured and model I</td><td class=go>r = {S['r_igrf']:.5f}</td></tr>
<tr><td>Declination D: mean |difference| / RMS</td><td class=go>{S['dD_igrf']['mean_abs']:.2f}° / {S['dD_igrf']['rms']:.2f}°</td></tr>
<tr><td>Total field F: mean |difference| / RMS</td><td class=go>{S['dF_igrf']['mean_abs']:,.0f} nT / {S['dF_igrf']['rms']:,.0f} nT ({S['dF_igrf_pct']['mean_abs']:.2f}% / {S['dF_igrf_pct']['rms']:.2f}%)</td></tr>
</table></div>
<div class="cmpbox"><h3>Measured minus dipole formula</h3>
<table class=kv>
<tr><td>Dip I: mean |difference| / RMS</td><td class=go><b>{S['dI_dip']['mean_abs']:.2f}°</b> / {S['dI_dip']['rms']:.2f}°</td></tr>
<tr><td>Dip I within 5°</td><td class=go>{ndip5} of {S['n']}</td></tr>
<tr><td>Largest</td><td class=go>{", ".join(f"{o['code']} {sg(CK[o['code']]['dI_dip'])}°" for o in dipw)}</td></tr>
<tr><td>Dip sign the same</td><td class=go>{S['sign_dip']} of {S['n']}</td></tr>
<tr><td>Correlation of measured and model I</td><td class=go>r = {S['r_dip']:.4f}</td></tr>
</table></div>
<p>The two largest IGRF-14 dip differences are at {worst[0]['nameT']} ({sg(CK[worst[0]['code']]['dI_igrf'], 2)}°, F {"+" if CK[worst[0]['code']]['dF_igrf'] >= 0 else "\u2212"}{fmtn(abs(CK[worst[0]['code']]['dF_igrf']))} nT) and {worst[1]['nameT']} ({sg(CK[worst[1]['code']]['dI_igrf'], 2)}°). The dipole formula has its largest differences at {"; ".join(o['nameT'] for o in dipw)}. These are the places where the higher IGRF terms are largest: the dipole alone puts the zero-dip line at the geomagnetic equator, and the measured zero-dip line (Huancayo, {sg(BY['HUA']['I'], 2)}°) sits {abs(BY['HUA']['lat'] - 0):.1f}° south of the geographic equator.</p>
</div>
<div><figure>{scatter()}<figcaption>Measured dip (x) against model dip (y). Blue dots: IGRF-14. Light blue squares: dipole formula. Gold dashed line: model equal to measurement. Hover a point for its numbers.</figcaption></figure></div>
</div>
{table}
<p class=m>Model poles for 2026.0 (IGRF-14): north dip pole {ll(PL['dip_n']['lat'], PL['dip_n']['lon'])}; south dip pole {ll(PL['dip_s']['lat'], PL['dip_s']['lon'])}; north geomagnetic pole (dipole axis) {ll(PL['geo_n']['lat'], PL['geo_n']['lon'])}; south geomagnetic pole {ll(PL['geo_s']['lat'], PL['geo_s']['lon'])}. Dipole strength B₀ = √(g₁⁰² + g₁¹² + h₁¹²) = {MOD['B0']:,.0f} nT (g₁⁰ = {MOD['g10']:,.1f}, g₁¹ = {MOD['g11']:,.1f}, h₁¹ = {MOD['h11']:,.1f} nT).</p>
</section>"""

method = f"""
<section id="method"><h2>Method</h2>
<ul>
<li><b>Measured needles.</b> One day of one-minute X, Y, Z from each observatory (definitive, quasi-definitive or provisional data only). Day means give H, I, D and F as above. Same data and numbers as claim 3 on the claim-tests page.</li>
<li><b>3D needle.</b> The needle points along (X north, Y east, Z down) at the observatory, with the north end at the arrow head. It turns about a pivot set just above the ground so that it can tilt down freely. Its length is set by F.</li>
<li><b>IGRF-14.</b> The official Schmidt semi-normalised coefficients to degree 13. Field from the IGRF potential with reference radius 6,371.2 km. Geodetic places (WGS84) go to geocentric for the sum, and the result goes back to the local geodetic frame. Between 5-year models the coefficients are interpolated in time; after 2025.0 the secular-variation column is added. The check uses each observatory's date and height. The field lines, poles and magnetic equator use 2026.0.</li>
<li><b>Field lines.</b> {len(MOD['lines_full'])} lines from footpoints in the southern magnetic hemisphere (geomagnetic latitude −20° to −60° in 10° steps, every 45° of geomagnetic longitude), followed along the field with a 4th-order Runge-Kutta step until they reach the ground again. All {sum(l['closed'] for l in MOD['lines_full'])} full-model lines and all {sum(l['closed'] for l in MOD['lines_dip'])} dipole lines close on the ground in the north.</li>
<li><b>Poles and equator.</b> Dip poles: the ground places where the model H is zero. Geomagnetic poles: the dipole axis from g₁⁰, g₁¹, h₁¹. Magnetic equator: the ground line where the model Z is zero, every 2° of longitude.</li>
<li><b>Conjugate points.</b> The IGRF-14 (2026.0) field line through each observatory, followed to the ground in the other hemisphere. On the globe, the needle end on that path is set against the starting direction of the great circle to the conjugate point. On the sheet, it is set against the straight sheet line to the conjugate point.</li>
<li><b>Sheet.</b> Places on the presenter's sheet come from the digitised sheet grid (the same lookup used for the DORIS pass simulator). The needle direction on the sheet is the sheet image of a 0.5° ground step along the measured level field.</li>
</ul></section>"""

CSS = """*{box-sizing:border-box}body{font:15px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;background:#0d1016;color:#dde3ec;margin:0}
a{color:#7fb6ff}header{padding:.8em 1.4em .5em}h1{font-size:1.6em;margin:.1em 0}.m{color:#9aa6b8;font-size:.9em}
.app{display:grid;grid-template-columns:400px 1fr;gap:0;height:calc(100vh - 92px);min-height:560px;border-top:1px solid #263042}
aside{overflow-y:auto;padding:.4em 1.2em 2em;background:#10151d;border-right:1px solid #263042}
aside h2{font-size:1.08em;color:#ffd36b;margin:1.2em 0 .35em}aside ul{padding-left:1.1em}aside li{margin:.3em 0}
.stage{position:relative;display:flex;flex-direction:column;min-width:0}
.bar{display:flex;flex-wrap:wrap;gap:.35em .9em;align-items:center;padding:.45em .8em;background:#121823;border-bottom:1px solid #263042;font-size:.86em}
.bar .grp{display:flex;gap:.25em;align-items:center}.bar .lb{color:#9aa6b8;margin-right:.15em}
.bar button{background:#1b2230;color:#c9d4e3;border:1px solid #33405a;border-radius:5px;padding:.25em .65em;cursor:pointer;font:inherit}
.bar button.on{background:#27406a;border-color:#5fb4ff;color:#fff}.bar label{color:#c9d4e3;cursor:pointer}
canvas{flex:1;width:100%;min-height:0;display:block;cursor:grab;touch-action:none}canvas:active{cursor:grabbing}
.legend{position:absolute;left:.8em;bottom:.8em;background:rgba(16,21,29,.9);border:1px solid #33405a;border-radius:7px;padding:.5em .8em;font-size:.82em;max-width:360px;pointer-events:none}
.legend div{margin:.15em 0}.sw{display:inline-block;width:22px;height:0;border-top:3px solid;vertical-align:middle;margin-right:.45em}
#tip{position:absolute;display:none;background:#151b26;border:1px solid #5fe08a;border-radius:7px;padding:.55em .75em;font-size:.82em;max-width:380px;pointer-events:none;box-shadow:0 4px 18px rgba(0,0,0,.5)}
#tip table{border-collapse:collapse;margin:.25em 0}#tip td{padding:0 .5em 0 0;color:#5fe08a}#tip td:nth-child(odd){color:#9aa6b8}
#tip .tm{color:#5fe08a;margin-top:.2em}#tip .tb{color:#5fb4ff;margin-top:.25em}#tip .tg{color:#ffc428;margin-top:.2em}#tip .ts{color:#9aa6b8;margin-top:.35em;font-size:.95em}
.gr{color:#5fe08a}.bl{color:#5fb4ff}.go{color:#ffc428}
blockquote{background:#1b2230;margin:.6em 0;padding:.45em .85em;border-left:3px solid #6a7890;font-size:.93em}.qs{font-size:.88em;color:#9aa6b8}
.cmpbox{border:1.5px solid #ffc428;border-radius:8px;padding:.3em .9em .6em;margin:.9em 0;background:#17150d}.cmpbox h3{margin:.4em 0 .3em;font-size:1em;color:#ffc428}
section{max-width:1500px;margin:0 auto;padding:.5em 1.6em}section h2{border-bottom:1px solid #334;padding-bottom:.25em;margin-top:1.6em;font-size:1.35em}
.g2{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,560px);gap:1.4em;align-items:start}@media(max-width:1100px){.g2{grid-template-columns:1fr}.app{grid-template-columns:1fr;height:auto}aside{max-height:none}canvas{height:80vh;flex:none}}
.tw{overflow-x:auto;margin:.8em 0}table.ck{border-collapse:collapse;font-size:.84em;width:100%}table.ck td,table.ck th{border:1px solid #2a3344;padding:.3em .45em;white-space:nowrap}
table.ck th{background:#161c27;color:#c9d4e3;font-weight:600}table.ck td.n{text-align:right;font-variant-numeric:tabular-nums}
table.ck td.gr{background:rgba(95,224,138,.06)}table.ck td.bl{background:rgba(95,180,255,.06)}table.ck td.go{background:rgba(255,196,40,.07)}
table.kv{border-collapse:collapse;width:100%;font-size:.92em}table.kv td{padding:.2em .4em;border-bottom:1px solid #2a2a1a}table.kv td:last-child{text-align:right}
svg.sc{width:100%;max-width:560px;background:#111620;border:1px solid #2a3344;border-radius:8px}svg.sc text{fill:#b8c2d0;font-size:12px;font-family:system-ui,sans-serif}
svg.sc .gl{stroke:#263042;stroke-width:1}svg.sc .lab{fill:#e8edf4;font-weight:600}svg.sc .ax{font-size:13px;font-weight:600}
figure{margin:0}figcaption{font-size:.85em;color:#9aa6b8;margin-top:.3em}ul.refs li{margin:.35em 0;font-size:.9em;word-break:break-word}
body.sheetmode .gonly{opacity:.45}"""

bar = """<div class=bar>
<div class=grp><span class=lb>Map</span><button data-g=mode data-v=globe class=on>Globe</button><button data-g=mode data-v=sheet>Dual-pole sheet</button></div>
<div class=grp><span class=lb>View</span><button data-g=view data-v=def class=on>Default</button><button data-g=view data-v=north>North pole</button><button data-g=view data-v=south>South pole</button><button data-g=view data-v=pac>Pacific</button></div>
<div class="grp gonly"><span class=lb>Model field lines</span><button data-g=field data-v=full class=on>Full IGRF-14</button><button data-g=field data-v=dip>Dipole only</button><button data-g=field data-v=off>Off</button></div>
<div class=grp><span class=lb>Labels</span><button data-g=labels data-v=full class=on>Code, I, D</button><button data-g=labels data-v=code>Code</button><button data-g=labels data-v=off>Off</button></div>
<div class=grp><label class=gonly><input type=checkbox data-t=eq checked> magnetic equator</label><label class=gonly><input type=checkbox data-t=poles checked> poles</label><label><input type=checkbox data-t=conj checked> conjugate points (sheet)</label><button id=sheetreset>Reset sheet</button></div>
<div class=grp><a href="#check">Check panel ↓</a></div>
</div>"""

legend = f"""<div class=legend id=legend-globe>
<div><span class=sw style="border-color:#5fe08a"></span><b class=gr>Measured</b> field, {len(obs)} INTERMAGNET observatories (arrow = north end; length set by F)</div>
<div><span class=sw style="border-color:#5fb4ff"></span><b class=bl>Model</b> field lines, IGRF-14, 2026.0 (full or dipole only)</div>
<div><span class=sw style="border-color:#5fb4ff;border-top-style:dashed"></span><b class=bl>Model</b> magnetic equator, I = 0</div>
<div><span style="color:#5fb4ff">◆</span> dip pole (model) &nbsp; <span style="color:#5fb4ff">⊕</span> geomagnetic pole (model)</div>
<div class=m>Drag to turn, wheel to zoom, hover a needle for its numbers.</div></div>
<div class=legend id=legend-sheet>
<div><span class=sw style="border-color:#5fe08a"></span><b class=gr>Measured</b> level field H on the presenter's sheet (arrow = north end; length set by H)</div>
<div><span class=gr>⊗</span> field goes down into the sheet &nbsp; <span class=gr>⊙</span> comes up out of it</div>
<div><span style="color:#5fb4ff">○</span> <b class=bl>model</b> conjugate point (code′), dotted to its observatory</div>
<div class=m>Drag to pan, wheel to zoom, hover a station for its numbers.</div></div>"""

DATA = ("const OBS=" + json.dumps(obs, separators=(",", ":")) + ";\nconst MOD=" +
        json.dumps({k: MOD[k] for k in ("lines_full", "lines_dip", "equator_full", "equator_dip", "poles", "check", "conj")}, separators=(",", ":")) +
        ";\nconst SHEET=" + json.dumps(SH, separators=(",", ":")) + ";\nconst LAND=" + json.dumps(LAND, separators=(",", ":")) + ";\n")
JS = open(os.path.join(HERE, "scripts", "globe.js")).read()
sys.path.insert(0, os.path.join(HERE, "scripts"))
import page_extra
PX = page_extra.build(obs, CMP, CK, CJ, SST, VREF, BUILT, BUILD_ISO)

page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>The measured geomagnetic field on a 3D globe</title><style>{CSS}{PX["css"]}</style></head><body>
<header><h1>The measured geomagnetic field on a 3D globe</h1>
<p class=m>Aether Cosmology Research Group. Built {BUILT}. <span class=gr>Green = measured</span> (INTERMAGNET observatories). <span class=bl>Blue = model</span> (IGRF-14). <span class=go>Gold = comparison</span>. Every number on this page comes from the data or from a script run on it.</p></header>
<div class=app><aside>{side}</aside>
<div class=stage>{bar}<canvas id=cv></canvas>{legend}<div id=tip></div></div></div>
{check}
{PX["axes"]}
{PX["sensor"]}
{method}
{PX["sources"]}
{PX["lightbox"]}
<script type="application/json" id=dljson>{PX["json"]}</script>
<script>{DATA}{JS}</script>
<script>{PX["js"]}</script></body></html>"""

# ---------------------------------------------------------------- checks
txt = re.sub(r"<script>.*?</script>", "", page, flags=re.S)
for bad in ("/ho" + "me/", "fi" + "le://", "al" + "an", "spaceaudits", "@gmail", "claude", "—"):
    for m_ in re.finditer(r"\b" + re.escape(bad) if bad.isalpha() else re.escape(bad), page, re.I):
        print("PRIVACY HIT", bad, repr(page[max(0, m_.start() - 80):m_.end() + 40]))
txt = re.sub(r"<[^>]+>", " ", txt)
for w in (r"load.bearing", r"honest", r"\brotat", r"\bspin", r"\bappears? to\b", r"\bmay suggest", r"\barguabl", r"\bcould imply"):
    for m_ in re.finditer(w, txt, re.I):
        print("WORD HIT", w, repr(txt[max(0, m_.start() - 60):m_.end() + 40]))
page = page.replace("</body>", '<script src="../shared/claims_data.js"></script><script src="../shared/claim_panel.js" data-key="magnetic"></script>' + "</body>", 1)  # Claim and test panel (shared/)
open(os.path.join(HERE, "Magnetic_Field_Globe.html"), "w").write(page)
open(os.path.join(HERE, page_extra.JSON_NAME), "w").write(PX["json"])
print(round(len(page) / 1e6, 2), "MB")
print(f"IGRF dI mean|.| {SM['dI_igrf']['mean_abs']:.2f} rms {SM['dI_igrf']['rms']:.2f} max {SM['dI_igrf']['max_abs']:.2f}; within .5: {n05}, within 1: {n1}")
print(f"dipole dI mean|.| {SM['dI_dip']['mean_abs']:.2f} rms {SM['dI_dip']['rms']:.2f}; sheet/globe conj: globe<=25 {g25}/{len(cj_codes)}, sheet<=25 {s25}, sheet>90 {s90}")
