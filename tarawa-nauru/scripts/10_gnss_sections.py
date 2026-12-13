"""HTML for section 2 additions: how the GNSS distance is made (2a), Doppler closest approaches (2b), the GNSS simulator (2c),
and section 2d "What the processed data shows" (screenshots from figs/shots/ with breakdowns). Values are read from data/."""
import base64, html, json, os, re
E = html.escape
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
J = lambda p: json.load(open(os.path.join(H, p)))
f3 = lambda v, n=3: f"{v:,.{n}f}"


def gu(hm):
    """RINEX epoch "HH:MM" or "HH:MM:SS" (GPS time) -> "HH:MM:SS GPS time (HH:MM:SS UTC)"; UTC = GPS - 18 s."""
    p = [int(x) for x in hm.split(":")] + [0]; s = p[0] * 3600 + p[1] * 60 + p[2]; u = (s - 18) % 86400
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d} GPS time ({u // 3600:02d}:{u % 3600 // 60:02d}:{u % 60:02d} UTC)"


def mrow(*cells):
    return "<mrow>" + "".join(cells) + "</mrow>"


def mi(s): return f"<mi>{s}</mi>"
def mo(s): return f"<mo>{s}</mo>"
def mn(s): return f"<mn>{s}</mn>"
def sub(a, b): return f"<msub>{a}{b}</msub>"
def sup(a, b): return f"<msup>{a}{b}</msup>"
def frac(a, b): return f"<mfrac>{a}{b}</mfrac>"
def sqrt(a): return f"<msqrt>{a}</msqrt>"
def math(x): return f'<math display="block">{x}</math>'


def rinex_line():
    L = open(os.path.join(H, "data/rinex/KIRI_2026305.rnx")).read().splitlines()
    hdr = {}; types = []
    for l in L:
        if "END OF HEADER" in l: break
        if "REC # / TYPE" in l: hdr["rec"] = l[20:40].strip()
        if "ANT # / TYPE" in l: hdr["ant"] = l[20:40].strip()
        if "SYS / # / OBS TYPES" in l and (l[0] == "G" or (types and l[0] == " " and len(types) < 22)):
            types += l[7:58].split()
    i = next(k for k, l in enumerate(L) if l.startswith("> 2026 11 01 00 00  0.0"))
    n = int(L[i].split()[8]) if len(L[i].split()) > 8 else int(L[i][32:35])
    g = next(l for l in L[i + 1:i + 1 + 80] if l.startswith("G19"))
    vals = {t: g[3 + 16 * q:3 + 16 * q + 14].strip() for q, t in enumerate(types)}
    return hdr, g.rstrip(), vals


def explanation():
    hdr, line, v = rinex_line()
    spp = J("data/gnss_raw_spp.json"); g = J("data/gnss_baseline_stats.json")
    kl = open(os.path.join(H, "data/KIRI.txyz2")).read().splitlines()[-1].split()
    pr = math(mrow(mi("P"), mo("="), mi("ρ"), mo("+"), mi("c"), mo("·"), mo("("), sub(mi("dt"), mi("r")), mo("−"), sub(mi("dt"), mi("s")), mo(")"), mo("+"), mi("I"), mo("+"), mi("T"), mo("+"), mi("ε")))
    rho = math(mrow(mi("ρ"), mo("="), sqrt(mrow(sup(mrow(mo("("), sub(mi("X"), mi("s")), mo("−"), mi("X"), mo(")")), mn(2)), mo("+"), sup(mrow(mo("("), sub(mi("Y"), mi("s")), mo("−"), mi("Y"), mo(")")), mn(2)), mo("+"), sup(mrow(mo("("), sub(mi("Z"), mi("s")), mo("−"), mi("Z"), mo(")")), mn(2))))))
    pif = math(mrow(sub(mi("P"), mi("IF")), mo("="), frac(mrow(sup(sub(mi("f"), mn(1)), mn(2)), sub(mi("P"), mn(1)), mo("−"), sup(sub(mi("f"), mn(2)), mn(2)), sub(mi("P"), mn(2))), mrow(sup(sub(mi("f"), mn(1)), mn(2)), mo("−"), sup(sub(mi("f"), mn(2)), mn(2))))))
    chord = math(mrow(mi("chord"), mo("="), sqrt(mrow(sup(mrow(mo("("), sub(mi("X"), mi("KIRI")), mo("−"), sub(mi("X"), mi("NAUR")), mo(")")), mn(2)), mo("+"), sup(mrow(mo("("), sub(mi("Y"), mi("KIRI")), mo("−"), sub(mi("Y"), mi("NAUR")), mo(")")), mn(2)), mo("+"), sup(mrow(mo("("), sub(mi("Z"), mi("KIRI")), mo("−"), sub(mi("Z"), mi("NAUR")), mo(")")), mn(2)))), mo("="), mn(f3(g["chord_mean_m"], 1)), mi("m")))
    return f"""
<h3 id="how">2a. How the distance is made, from the raw signal up</h3>
<p><b>The hardware.</b> KIRI (Betio, Tarawa) and NAUR (Nauru) are permanent GNSS receivers on fixed monuments. KIRI is a {E(hdr.get('rec',''))} receiver with a {E(hdr.get('ant',''))} antenna. Both run all day, every day, and log every satellite in view (GPS, Galileo, GLONASS, BeiDou) every 30 seconds.</p>
<p><b>The raw data (RINEX observation file).</b> This is the line for GPS satellite G19 in KIRI's file at 00:00:00 GPS time on 1 November 2026 (31 October, 23:59:42 UTC):</p>
<pre>{E(line[:150])}</pre>
<table class=sum><tr><th>Field</th><th>Value</th><th>What it is</th></tr>
<tr><td>C1C</td><td>{E(v.get('C1C',''))} m</td><td>Pseudorange: the travel time of the signal multiplied by the speed of light, read on the receiver's own clock</td></tr>
<tr><td>L1C</td><td>{E(v.get('L1C',''))} cycles</td><td>Carrier phase: a count of the radio wave's cycles; precise to millimetres, but it starts with an unknown whole number of cycles</td></tr>
<tr><td>D1C</td><td>{E(v.get('D1C',''))} Hz</td><td>Doppler shift: negative here, so the satellite was moving away</td></tr>
<tr><td>S1C</td><td>{E(v.get('S1C',''))}</td><td>Signal strength (dB-Hz)</td></tr>
<tr><td>C2W, L2W ...</td><td></td><td>The same on the second and third frequencies</td></tr></table>
<p>A full day is 2,880 epochs × about 10 satellites × several frequencies for each station.</p>
<p><b>The equations.</b> For each satellite at each epoch, the measured pseudorange P is the true range plus the clock errors and the delays in the air:</p>
{pr}{rho}
<ul><li>X<sub>s</sub>, Y<sub>s</sub>, Z<sub>s</sub>: the satellite's position at the moment it sent the signal, from the orbit data (the broadcast message, or the more precise orbit files).</li>
<li>X, Y, Z: the antenna's position. This is what is solved for.</li>
<li>dt<sub>r</sub>: the receiver clock error, also solved for. dt<sub>s</sub>: the satellite clock error, from the orbit and clock data.</li>
<li>I: the delay in the ionosphere. It scales as 1/f², so two frequencies remove it:</li></ul>
{pif}
<ul><li>T: the delay in the lower air (troposphere), modelled and estimated.</li></ul>
<p>That leaves 4 unknowns per epoch (X, Y, Z and the receiver clock) against 8 to 14 satellites in view. A least-squares fit finds the X, Y, Z that make every measured range agree. It is trilateration: many measured ranges to known points, solved for the one point that fits them all. Nothing in this fit assumes a shape for the Earth: it places a point in three dimensions against satellites at known three-dimensional positions.</p>
<p><b>The daily solutions.</b> The Nevada Geodetic Laboratory runs the carrier phase of the whole day through precise point positioning with the precise orbit and clock files of NASA's Jet Propulsion Laboratory. That brings each daily position from metres down to millimetres. Its output is one line per day; the last line for KIRI:</p>
<pre>{E(' '.join(kl[:6]))}  (σ {float(kl[6])*1000:.1f}, {float(kl[7])*1000:.1f}, {float(kl[8])*1000:.1f} mm)</pre>
<p>That is X, Y, Z in metres in the IGS20 reference frame (origin at the Earth's centre of mass), with the uncertainty of each.</p>
<p><b>Our step: the distance.</b> For every day on which both stations have a position ({g['days']:,} days):</p>
{chord}
<p>That is the straight line in three dimensions between the two antennas, from X, Y, Z alone: no ellipsoid, no map. Converted to latitude, longitude and height on the WGS84 ellipsoid, the shortest path over the surface is {f3(g['geodesic_mean_m'],1)} m. In the plot above each dot is one day minus the mean: within about 1 cm for {g['last_year']-g['first_year']:.0f} years, with a slow {g['trend_mm_per_year']:+.2f} mm a year drift as the two islands ride the Pacific plate.</p>
<p><b>Our own check from the raw files.</b> We downloaded the raw RINEX files of both stations for 1 November 2026 and the broadcast navigation file, and solved each position ourselves with the equations above (ionosphere-free pseudorange, least squares, every 5 minutes, then the median). The chord comes out at <b class=gr>{f3(spp['chord_from_raw_m'],1)} m</b>, {abs(spp['diff_m']):.1f} m from the laboratory's millimetre solution ({f3(spp['ngl_mean_chord_m'],1)} m): the expected accuracy of this simpler, code-only method. At every epoch the two receivers tracked a median of {spp['common_gps_median']:.0f} of the same GPS satellites; at {E(gu(spp['example_epoch'][11:19]))} both saw {", ".join(spp['example_common'])}.</p>
<p><b>What it rests on.</b> The satellite positions and clocks come from the orbit data, itself solved from a worldwide network of ground stations, and the ranges from signal timing at the speed of light. No assumption about the Earth's shape enters the X, Y, Z solution or the chord. The ellipsoid enters only when X, Y, Z are turned into latitude, longitude and the surface distance.</p>"""


def doppler():
    d = J("data/gnss_doppler.json"); s = d["summary"]; P = d["passes"]
    within = sum(1 for r in P if abs(r["diff_s"]) < 10)
    sheet_v = [r["sheet_speed_needed_km_s"] for r in P if r["sheet_speed_needed_km_s"]]
    sheet_v.sort(); med_v = sheet_v[len(sheet_v) // 2]
    rows = "".join(f"<tr><td>{r['sv']}</td><td>{r['kiri_tca_utc'][11:]}</td><td>{r['naur_tca_utc'][11:]}</td><td>{r['dtca_s']:+.1f}</td><td>{r['dtca_pred_s']:+.1f}</td><td>{r['diff_s']:+.1f}</td><td>{r['sat_speed_ecef_km_s']:.2f}</td><td>{r['sheet_speed_needed_km_s']:,.0f}</td></tr>"
                   for r in sorted(P, key=lambda r: r["kiri_tca_utc"]))
    b64 = base64.b64encode(open(os.path.join(H, "figs/gnss_doppler.png"), "rb").read()).decode()
    return f"""
<h3 id="doppler">2b. The raw Doppler: closest approach of each satellite at both stations</h3>
<p><b>Do the stations time meridian or zenith transits?</b> No. A GNSS receiver does not wait for a satellite to cross the meridian or the zenith. It measures ranges to all the satellites in view at the same moment, and the position comes from those ranges (trilateration, section 2a). But the raw files also hold the Doppler shift (D1C) of every satellite every 30 s, and the Doppler crosses zero at the moment the satellite is closest to the receiver. That moment of closest approach is the nearest thing to a "transit" in the data, and it is measured directly, not computed.</p>
<p>For every GPS satellite that both KIRI and NAUR tracked on 1 November 2026, we found the time the measured Doppler crosses zero at each station (straight-line fit over ±10 minutes of data, as in the DORIS chain), and the time between the two stations' closest approaches. The prediction is the time of minimum range from the broadcast orbit to each station's measured position.</p>
<figure><img src="data:image/png;base64,{b64}" style="max-width:100%"><figcaption>Measured Doppler of three satellites at Tarawa (yellow) and Nauru (blue); the vertical lines are the two zero crossings, the closest approaches.</figcaption></figure>
<table class=sum><tr><th>Quantity</th><th>Value</th></tr>
<tr><td>Satellite passes with a closest approach at both stations</td><td>{s['passes']} passes of {s['satellites']} satellites</td></tr>
<tr><td>Time between the two closest approaches</td><td>median {s['dtca_abs_median_s']:.0f} s; {s['dtca_abs_range_s'][0]:.0f} to {s['dtca_abs_range_s'][1]:.0f} s</td></tr>
<tr><td>Measured minus orbit prediction (globe, measured positions)</td><td>median {s['measured_minus_predicted_median_s']:+.1f} s; {within} of {s['passes']} passes within 10 s; rms {s['measured_minus_predicted_rms_s']:.1f} s</td></tr>
<tr><td>Each station alone against the orbit</td><td>median {s['station_vs_pred_median_s'][0]:+.1f} s (KIRI), {s['station_vs_pred_median_s'][1]:+.1f} s (NAUR)</td></tr>
<tr><td>Satellite speed (Earth-fixed frame, from the orbit)</td><td>about {s['sat_speed_km_s']:.2f} km/s</td></tr></table>
<p>The measured times agree with the orbit prediction for the two measured station positions, about 700 km apart, to a median of {abs(s['measured_minus_predicted_median_s']):.1f} s. On the presenter's map the stations are {s['sheet_km']:,.0f} km apart. If the satellite's two closest approaches were that far apart, the satellite would have to cover them in the measured time: a median of <b class=rd>{med_v:,.0f} km/s</b>, against the {s['sat_speed_km_s']:.2f} km/s of its orbit. And through the whole pass both receivers track the same satellite at the same moments, which needs both stations under the same patch of sky.</p>
<p class=m>The closest-approach times come from the RINEX epochs and are GPS time, 18 s ahead of UTC.</p>
<details><summary>All {s['passes']} passes</summary><table class=sum><tr><th>Sat</th><th>KIRI closest (GPS time)</th><th>NAUR closest (GPS time)</th><th>Measured Δ (s)</th><th>Orbit Δ (s)</th><th>Difference (s)</th><th>Sat speed (km/s)</th><th>Presenter's map needs (km/s)</th></tr>{rows}</table></details>"""


def simulator():
    sim = open(os.path.join(H, "data/gnss_sim.json")).read()
    land = json.load(open("TOOLS/fe_model/assets/ne_110m_land.geojson"))
    rings = []
    for f in land["features"]:
        geo = f["geometry"]; polys = geo["coordinates"] if geo["type"] == "MultiPolygon" else [geo["coordinates"]]
        for p in polys:
            rings.append([[round(x, 1), round(y, 1)] for x, y in p[0][::2]])
    js = open(os.path.join(H, "scripts/gnss_sim.js")).read()
    return f"""
<h3 id="sim">2c. Simulator: the raw GPS data of 1 November 2026, step by step</h3>
<p>Every 5 minutes of the day: the GPS satellites (positions from the broadcast orbit), the satellites each station used, the measured ionosphere-free pseudoranges, the computed ranges and residuals, the least-squares solution of each station, and the chord between them. Drag the globe to turn it; click a satellite or a table row to follow it. "Presenter's map" shows the same two stations on the hand-drawn dual-pole sheet.</p>
<div class=gs-ctl><button id="gs-play">Play</button> <input id="gs-slider" type="range" min="0" max="287" value="144" style="width:40%"> <b id="gs-time"></b>
 <label><input type=radio name=gs-view value=globe checked> Globe</label> <label><input type=radio name=gs-view value=sheet> Presenter's map</label>
 <label>zoom <input id="gs-zoom" type="range" min="0.6" max="3" step="0.1" value="1"></label></div>
<div class=gs-wrap><canvas id="gs-canvas" width="900" height="640"></canvas><div id="gs-panel"></div></div>
<canvas id="gs-chord" width="1100" height="110"></canvas><canvas id="gs-dop" width="1100" height="150"></canvas>
<script type="application/json" id="gnss-data">{sim}</script><script type="application/json" id="gnss-land">{json.dumps(rings, separators=(',', ':'))}</script>
<script>{js}</script>"""


SHOTS = [
    ("globe_1200.png", "The globe at 12:00 GPS time", "globe"),
    ("sheet.png", "The presenter's map toggle", "sheet"),
    ("panel.png", "The epoch panel with the worked range example", "panel"),
    ("chord.png", "The chord every 5 minutes", "chord"),
    ("doppler.png", "The Doppler zero crossings", "doppler"),
    ("doris_betb.png", "DORIS: Sentinel-6A timed at Betio", "doris"),
    ("doris_laser.png", "DORIS + laser", "laser"),
]


def shots():
    d = J("data/gnss_doppler.json")["summary"]; sim = J("data/gnss_sim.json"); spp = J("data/gnss_raw_spp.json")
    e = sim["epochs"][144]; ch = [x["chord"] for x in sim["epochs"] if "chord" in x]
    import statistics as st
    kiri = {q["sv"] for q in (e["st"]["KIRI"] or {"sats": []})["sats"]}; naur = {q["sv"] for q in (e["st"]["NAUR"] or {"sats": []})["sats"]}
    ex = sim["epochs"][144]["st"]["KIRI"]["sats"][0]
    dor = [s for s in J("../doris_sim/data/doris_summary.json")["segments"] if "BETB" in (s["a"], s["b"])]
    gd = os.path.join(os.path.dirname(H), "measurements", "gnss_doppler")
    text = {
        "globe": f"At {gu(e['t'])} KIRI used {len(kiri)} satellites and NAUR {len(naur)}; {len(kiri & naur)} of them ({', '.join(sorted(kiri & naur))}) were used by both at the same moment. The satellites are about 20,200 km up and the two stations about 700 km apart, so they share most of the sky.",
        "sheet": f"The same two stations on the presenter's sheet: Tarawa at the top edge, Nauru at the bottom, {sim['sheet']['km']:,.0f} km apart, against {e.get('chord', 0)/1000:,.3f} km measured at that epoch. Two receivers that far apart could not track the same satellites at the same moments, which the raw files show they do all day.",
        "panel": f"Each row is one measured range: the ionosphere-free pseudorange, the satellite clock term, the range computed from the solved position, and the residual left after the fit. For {ex['sv']} at {gu(e['t'])}: measured {ex['pif']:,.3f} m, computed {ex['rho']:,.3f} m, residual {ex['res']:+.3f} m. The residuals are metres, the size of the unmodelled troposphere, on ranges of more than 20,000 km.",
        "chord": f"The chord from our own solution, every 5 minutes for 24 hours: median {st.median(ch):,.2f} m, spread {st.pstdev(ch):.2f} m, against {spp['ngl_mean_chord_m']:,.1f} m from the laboratory's daily solutions over 23 years.",
        "doppler": f"For one satellite the measured Doppler at Tarawa and at Nauru crosses zero a few minutes apart. Over the day: {d['passes']} passes, the measured time between the two closest approaches matches the orbit prediction for stations 700 km apart to a median of {abs(d['measured_minus_predicted_median_s']):.1f} s.",
        "doris": f"The public pass simulator with a Betio segment selected. Sentinel-6A's closest approaches to the Betio beacon, measured from its raw DORIS Doppler, give the same speed as every other segment of the orbit on the globe ({', '.join(f'{s['a']} to {s['b']}: {s['wgs84_kms']:.3f} km/s' for s in dor)}); on the presenter's map the same segments need {', '.join(f'{s['presenter_kms']:.1f}' for s in dor)} km/s.",
        "laser": "The DORIS + laser tab: windows where a laser station and DORIS beacons measured Sentinel-6A at the same moments. No laser station is on Tarawa or Nauru, and none of the matched windows of 1 December 2026 is in this region; the tab shows that the orbit used for the Betio times is the one the laser ranges confirm (to 0.77 km at worst).",
    }
    out = ['<h3 id="shows">2d. What the processed data shows</h3><p>Screenshots of the simulator above and of the public DORIS pass simulator, each followed by what it shows.</p>']
    for fn, title, key in SHOTS:
        p = os.path.join(H, "figs/shots", fn)
        if not os.path.exists(p):
            continue
        b64 = base64.b64encode(open(p, "rb").read()).decode()
        out.append(f'<h4>{E(title)}</h4><figure><img src="data:image/png;base64,{b64}" style="max-width:100%"></figure><p>{E(text[key])}</p>')
    rows = [("Shared satellites at 12:00 GPS time", f"{len(kiri & naur)} used by both stations", "needs both stations under one sky"),
            ("Chord from raw pseudoranges, 24 h", f"{st.median(ch):,.1f} m ± {st.pstdev(ch):.1f} m", f"presenter's map {sim['sheet']['km']:,.0f} km"),
            ("Doppler closest approaches, both stations", f"{d['passes']} passes, median {abs(d['measured_minus_predicted_median_s']):.1f} s from the orbit prediction", "stations 700 km apart"),
            ("DORIS at Betio", f"{len(dor)} segments at {min(s['wgs84_kms'] for s in dor):.3f} to {max(s['wgs84_kms'] for s in dor):.3f} km/s on the globe", f"up to {max(s['presenter_kms'] for s in dor):.1f} km/s on the presenter's map")]
    out.append('<table class=sum><tr><th>Processed data</th><th>Result</th><th>Against the presenter\'s map</th></tr>' + "".join(f"<tr><td>{E(a)}</td><td class=gr>{E(b)}</td><td class=rd>{E(c)}</td></tr>" for a, b, c in rows) + "</table>")
    import glob as _g
    if os.path.isdir(gd) and (_g.glob(os.path.join(gd, "*.json")) or _g.glob(os.path.join(gd, "*.png"))):
        out.append(gnss_chains(gd))
    else:
        out.append('<p class=m>GPS Doppler closest-approach chains across more Pacific stations are being prepared separately and are not included yet.</p>')
    return "\n".join(out)


def gnss_chains(gd):
    """Many-station GPS Doppler closest approaches (measurements/gnss_doppler): Tarawa-Nauru pairs, equator-crossing segments, figure."""
    import statistics as st
    summ = json.load(open(os.path.join(gd, "summary.json")))
    pairs = json.load(open(os.path.join(gd, "pairs.json")))
    segs = json.load(open(os.path.join(gd, "segments.json")))
    kn = [p for p in pairs if {p["a"], p["b"]} == {"KIRI", "NAUR"}]
    rr = [p["resid_s"] for p in kn]
    rms = (sum(x * x for x in rr) / len(rr)) ** 0.5 if rr else float("nan")
    acr = sorted([g for g in segs if g["crosses_equator_near_180"]], key=lambda g: -g["presenter_kms"])
    sp, pr = summ["station_tca_resid"], summ["pair_resid"]
    out = ["<h4>2e. GPS Doppler closest approaches at 21 Pacific stations</h4>",
           f"<p>The same method, run on the raw receiver files of {summ['stations']} permanent stations across the Pacific for 1 November 2026 (Geoscience Australia archive). "
           f"{summ['tcas']} closest approaches were read from the zero crossing of each station's measured Doppler. Here the ground stations measure the satellites.</p>",
           "<table class=sum><tr><th>Check</th><th>Count</th><th>Measured minus orbit prediction, median</th><th>rms</th><th>95% within</th></tr>"
           f"<tr><td>Each station's closest approach</td><td>{sp['n']:,}</td><td>{sp['median']:+.3f} s</td><td>{sp['rms']:.3f} s</td><td>{sp['p95_abs']:.3f} s</td></tr>"
           f"<tr><td>Time between two stations, same satellite</td><td>{pr['n']:,}</td><td>{pr['median']:+.3f} s</td><td>{pr['rms']:.3f} s</td><td>{pr['p95_abs']:.3f} s</td></tr>"
           f"<tr><td>Tarawa (KIRI) and Nauru (NAUR) only</td><td>{len(kn)}</td><td>{st.median(rr):+.3f} s</td><td>{rms:.3f} s</td><td></td></tr></table>",
           f"<p>The predictions use the broadcast orbit and the stations' measured positions on the globe. Measured and predicted agree to under a second across all {summ['stations']} stations. "
           f"Between consecutive stations a satellite's sub-point moves at a near-constant {summ['segment_globe_kms']['median']:.3f} km/s on the globe; "
           f"on the presenter's map the same measured times need up to {summ['segment_presenter_kms']['max_abs']:.0f} km/s.</p>",
           "<table class=sum><tr><th>Satellite</th><th>Segment</th><th>Measured time</th><th>Globe km</th><th>Globe km/s</th><th>Presenter's map km</th><th>Needed km/s</th></tr>"
           + "".join(f"<tr><td>{E(g['sat'])}</td><td>{E(g['from_station'])} to {E(g['to_station'])}</td><td>{g['dt_s']:.1f} s</td><td>{g['globe_km']:,.0f}</td><td class=gr>{g['globe_kms']:.3f}</td>"
                     f"<td>{g['presenter_km']:,.0f}</td><td class=rd>{g['presenter_kms']:.1f}</td></tr>" for g in acr[:8]) + "</table>"]
    f = os.path.join(gd, "gps_doppler_chain.png")
    if os.path.exists(f):
        out.append(f'<figure><img src="data:image/png;base64,{base64.b64encode(open(f, "rb").read()).decode()}" style="max-width:100%">'
                   "<figcaption>One GPS satellite (G09): the measured range rate at nine stations, each crossing zero at that station's closest approach, and the chain of sub-points.</figcaption></figure>")
    return "\n".join(out)


PX = os.path.join(os.path.dirname(H), "pair_explorer", "data")
DK = os.path.join(os.path.dirname(H), "measurements", "gnss_doppler", "doppler_kit")
hm = lambda k: f"{k * 300 // 3600:02d}:{k * 300 % 3600 // 60:02d}"


def three_ways():
    """2f: KIRI-NAUR distance from single differences, one satellite, and Doppler zero crossings (pair_explorer outputs)."""
    v = J("data/explorer_values.json"); db = json.load(open(os.path.join(PX, "dopbase.json")))
    km = lambda m: f"{m / 1000:,.3f} km"
    s9, g28, g10, dd, pj, mx = v["sd_0900"], v["one_G28"], v["one_G10"], v["one_G28_G10"], v["proj_G28"], v["max_dr"]
    rows = [("Shared-satellite pseudorange single differences", "satellite clock cancels",
             f"{km(v['sd_median'])}, day median over {v['sd_n']} epochs (5 min); at {hm(s9['k'])} GPS time {km(s9['len'])} from {s9['n']} satellites", "explorer, data/explorer_values.json"),
            ("One satellite over its pass: G28 alone", "each station's receiver clock from its own solution", f"{km(g28['len'])} ± {g28['sig']:.1f} m ({g28['n']} epochs)", "explorer, data/explorer_values.json"),
            ("One satellite over its pass: G10 alone", "each station's receiver clock from its own solution", f"{km(g10['len'])} ± {g10['sig']:.1f} m ({g10['n']} epochs)", "explorer, data/explorer_values.json"),
            ("Double difference G28 minus G10", "satellite and receiver clocks cancel", f"{km(dd['len'])} ± {dd['sig']:.1f} m ({dd['n']} epochs)", "explorer, data/explorer_values.json"),
            ("Doppler zero crossings only", "no pseudoranges", f"{db['base_km']:,.3f} ± {db['sigma_km']:.3f} km ({db['n']} pass pairs)", "explorer, dopbase.json (10_doppler_baseline.py)"),
            ("Survey (NGL IGS20 positions)", "", f"{db['survey_km']:,.3f} km", "explorer, dopbase.json")]
    b = pj["blen"] / 1000
    return f"""
<h3 id="three">2f. Three independent ways to the same distance</h3>
<p>The interactive explorer solves the KIRI to NAUR distance from the raw files of 1 November 2026 in three more ways. Each way uses a different part of the signal.</p>
<table class=sum><tr><th>Method</th><th>What cancels or is not used</th><th>Result</th><th>Source</th></tr>{"".join(f"<tr><td>{E(a)}</td><td>{E(c)}</td><td class=gr>{E(r)}</td><td class=m>{E(s)}</td></tr>" for a, c, r, s in rows)}</table>
<p><b>Why one satellite's Δr is not {b:,.1f} km.</b> For one satellite, the measured Δr = r<sub>KIRI</sub> − r<sub>NAUR</sub> is the distance projected on the direction to that satellite: Δr ≈ {b:,.3f} km × cos θ, where θ is the angle between the KIRI to NAUR line and the direction to the satellite.
Example: G28 at {hm(pj['k'])} GPS time is {pj['el']:.1f}° high at KIRI, θ = {pj['th']:.3f}°, so the predicted Δr is {pj['proj'] / 1000:,.3f} km; the measured Δr is {pj['dr'] / 1000:,.3f} km.
The largest |Δr| of the day is {mx['sv']} at {hm(mx['k'])} GPS time: {mx['dr'] / 1000:,.3f} km at {mx['el']:.1f}° elevation (θ = {mx['th']:.2f}°). A low satellite nearly in line with the two islands gives a |Δr| near the full distance.</p>"""


def doppler_alone():
    """2g: model-free range change from Doppler (pair_explorer rangechange.json, Doppler Kit all_passes.json)."""
    rc = json.load(open(os.path.join(PX, "rangechange.json"))); kit = json.load(open(os.path.join(DK, "all_passes.json")))["passes"]
    kq = next(q for q in kit if q["sat"] == "G29" and q["station"] == "KIRI" and q["pass_no"] == 1)["range_change"]
    a, b = rc["KIRI_G29_1"], rc["NAUR_G29_1"]
    assert abs(-kq["first_to_closest_m"] - a["shrank"]) < 5 and abs(kq["closest_to_last_m"] - a["grew"]) < 5
    mb = {q[0]: q for q in b["s"]}; com = [q for q in a["s"] if q[0] in mb]
    ref = min(com, key=lambda q: abs(q[0] - a["tz"])); rb = mb[ref[0]]
    pts = [(q[0], (q[1] - ref[1]) - (mb[q[0]][1] - rb[1]), (q[2] - ref[2]) - (mb[q[0]][2] - rb[2])) for q in com]
    gap = max(abs(p[1] - p[2]) for p in pts)
    t = lambda s: f"{int(s) // 3600:02d}:{int(s) % 3600 // 60:02d}"
    k1 = lambda m: f"{abs(m) / 1000:,.1f}"
    b64 = base64.b64encode(open(os.path.join(H, "figs/G29_KIRI_range_doppler.png"), "rb").read()).decode()
    return f"""
<h3 id="dopalone">2g. Distance change from Doppler alone (no model)</h3>
<p>The measured Doppler D gives the range rate directly: ṙ = −(c/f₀)·D, with f₀ = 1575.42 MHz. The sum of ṙ over the pass gives the change of distance: Δr = ∫ṙ dt, set to zero at the closest approach. No orbit, no coordinates and no shape of the Earth enter. The measured C1C pseudorange change is a comparison only.</p>
<table class=sum><tr><th>Pass</th><th>Shrank to closest approach</th><th>Grew after</th><th>Pseudorange change (comparison)</th></tr>
<tr><td>G29 at KIRI</td><td class=gr>{k1(a['shrank'])} km</td><td class=gr>{k1(a['grew'])} km</td><td>{k1(a['p_shrank'])} / {k1(a['p_grew'])} km</td></tr>
<tr><td>G29 at NAUR</td><td class=gr>{k1(b['shrank'])} km</td><td class=gr>{k1(b['grew'])} km</td><td>{k1(b['p_shrank'])} / {k1(b['p_grew'])} km</td></tr></table>
<p><b>Both stations together.</b> From {t(pts[0][0])} to {t(pts[-1][0])} GPS time, r<sub>KIRI</sub> − r<sub>NAUR</sub> changed by <b class=gr>{pts[-1][1] - pts[0][1]:,.0f} m</b> from Doppler alone, and by {pts[-1][2] - pts[0][2]:,.0f} m from the measured C1C single difference. The largest gap between the two over {len(pts)} common 4-minute epochs is {gap:,.0f} m.</p>
<figure><img src="data:image/png;base64,{b64}" style="max-width:100%"><figcaption>Doppler Kit, G29 at KIRI, 1 November 2026. Top: range change from the received frequency alone (blue) and the measured pseudorange change (orange, comparison only). Middle: range rate. Bottom: the difference between the two, in metres. Time from the closest approach (s).</figcaption></figure>
<p class=m>Source: Doppler Kit all_passes.json; explorer rangechange.json (11_rangechange.py).</p>"""


SIM_CSS = """.gs-ctl{margin:.6em 0}.gs-ctl button{background:#ffc428;color:#111;border:0;border-radius:5px;padding:.3em .9em;font-weight:700;cursor:pointer}
.gs-wrap{display:grid;grid-template-columns:900px 1fr;gap:.8em;align-items:start}#gs-canvas{background:#05070b;border-radius:6px;cursor:grab;max-width:100%}
#gs-panel{max-height:640px;overflow:auto;font-size:.88em}#gs-panel table.sum td,#gs-panel table.sum th{font-size:.85em;padding:.2em .4em}
#gs-chord,#gs-dop{display:block;margin:.4em 0;max-width:100%;border-radius:6px}.gs-row{cursor:pointer}.gs-sel td{background:#3a3110}.work{font-size:.92em}
math{font-size:1.15em;margin:.5em 0}@media(max-width:1500px){.gs-wrap{grid-template-columns:1fr}}"""
