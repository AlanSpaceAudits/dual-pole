"""Builds Tarawa_Nauru_Measured_Distance.html (self-contained) and tarawa_nauru_everything.kml from the data folder."""
import base64, csv, html, json, math, os, re, datetime as dt
E = html.escape
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
M = os.path.join(os.path.dirname(H), "measurements")
J = lambda p: json.load(open(os.path.join(H, p)))
C_VAC, C_FIB = 299792.458, 204218.0
g = J("data/gnss_baseline_stats.json"); spp = J("data/gnss_raw_spp.json"); cs = J("data/computed_sats_transits.json")
noon = J("data/nauru_solar_noon_envelope.json"); adsb = J("data/adsb_nauru_airlines_summary.json")
SHEET = cs["sheet"]["presenter_grid_straight_km"]; GAP = cs["sheet"]["presenter_vertical_gap_km"]; GL = g["geodesic_mean_m"] / 1000
acc = open(os.path.join(H, "data/accessed.txt")).read().strip()
import importlib.util as _iu
_sp = _iu.spec_from_file_location("gx", os.path.join(H, "scripts", "10_gnss_sections.py")); GX = _iu.module_from_spec(_sp); _sp.loader.exec_module(GX)


def img(p, cap, w="100%"):
    b = base64.b64encode(open(os.path.join(H, p), "rb").read()).decode(); mime = "image/png" if p.endswith(".png") else "image/jpeg"
    return f'<figure><img src="data:{mime};base64,{b}" style="max-width:{w}"><figcaption>{cap}</figcaption></figure>'


def photo(p, cap, rot=0):
    import io
    from PIL import Image
    im = Image.open(os.path.join(H, p)).convert("RGB")
    if rot:
        im = im.rotate(rot, expand=True)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=82)
    return f'<figure><img src="data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}" style="width:100%"><figcaption>{cap}</figcaption></figure>'


LAL22 = "Lal et al. (2022), CC BY 4.0"; LAL23 = "Lal et al. (2023), CC BY 4.0"
SP = "figs/station_photos/"
photos = "".join([
    photo(SP + "KIRI_GNSS_pillar_Betio_2019.png", f"KIRI GNSS station, Betio, Tarawa, December 2019. Photo: {LAL22}."),
    photo(SP + "NAUR_GNSS_pillar_Yaren_2019.png", f"NAUR GNSS station, Yaren, Nauru, October 2019. Photo: {LAL23}."),
    photo(SP + "NAUR_reference_marks_sketch.png", f"NAUR and its three reference marks RM1 to RM3, 20.1 to 20.9 m away (magnetic bearings, not to scale). Sketch: {LAL23}."),
    photo(SP + "Betio_tide_gauge_2019.png", f"Betio tide gauge, Tarawa, December 2019. Photo: {LAL22}."),
    photo(SP + "Betio_tide_gauge_sensor_2019.png", f"Betio tide gauge sensor, December 2019 (turned upright here). Photo: {LAL22}.", rot=-90),
    photo(SP + "Nauru_tide_gauge_2019.png", f"Nauru tide gauge, October 2019. Photo: {LAL23}.")])


def raw(title, text, src):
    return f'<details><summary>Raw data: {E(title)}</summary><pre>{E(text)}</pre><p class=m>Source: {E(src)}</p></details>'


# ---------------- flights
fl = [r for r in csv.DictReader(open(f"{M}/flights.csv")) if {r["from_iata"], r["to_iata"]} == {"INU", "TRW"}]
f0 = fl[0]; blk = float(f0["block_from_schedule_min"]); fgl = float(f0["globe_km"])
# ---------------- traces
tr = {}
for fn in sorted(os.listdir(os.path.join(H, "data/traces"))):
    if fn.endswith(".json"):
        d = json.load(open(os.path.join(H, "data/traces", fn))); tr[d["target"]] = d
def hops(target, city):
    for r in tr[target]["results"]:
        if r["probe"]["city"] == city:
            return r["result"].get("hops") or []
    return []
def last_min(target, city):
    hs = [h for h in hops(target, city) if h.get("resolvedAddress") == target and (h.get("stats") or {}).get("min")]
    return hs[-1]["stats"]["min"] if hs else None
gn = last_min("[address removed]", "Dededo Village"); gt = last_min("[address removed]", "Dededo Village")
bound_vac = (gn + gt) / 2 / 1000 * C_VAC; bound_fib = (gn + gt) / 2 / 1000 * C_FIB
def hop_table(target, city):
    rows = []
    for i, h in enumerate(hops(target, city), 1):
        st = h.get("stats") or {}
        if not h.get("resolvedAddress"):
            rows.append(f"<tr><td>{i}</td><td class=m colspan=4>no reply</td></tr>"); continue
        asn = ",".join(str(a) for a in (h.get("asn") or []))
        rows.append(f"<tr><td>{i}</td><td>{E(h['resolvedAddress'])}</td><td>{E((h.get('resolvedHostname') or '')[:48])}</td><td>{E(asn)}</td><td>{st.get('min')}</td></tr>")
    return f'<table class=sum><tr><th>Hop</th><th>Address</th><th>Name</th><th>ASN</th><th>Min RTT (ms)</th></tr>{"".join(rows)}</table>'
pings = [r for r in csv.DictReader(open(f"{M}/pings/pings_summary.csv")) if r["target_country"] in ("KI", "NR") and r["target_site_ok"] == "True"]
best = {}
for r in pings:
    k = (r["probe_city"], r["target_ip"])
    if k not in best or float(r["rtt_min_ms"]) < float(best[k]["rtt_min_ms"]):
        best[k] = r
ping_rows = "".join(f'<tr><td>{E(r["probe_city"])}</td><td>{E(r["target_ip"])} ({E(r["target_network"])}, {E(r["target_site"])})</td><td>{float(r["rtt_min_ms"]):.1f}</td><td>{float(r["globe_km"]):,.0f}</td></tr>'
                    for r in sorted(best.values(), key=lambda r: (r["target_site"], float(r["rtt_min_ms"]))))
# ---------------- cable
cb = next(r for r in csv.DictReader(open(f"{M}/cables.csv")) if r["id"].startswith("east-micronesia"))
cbl = float(cb["published_length_km"])
# ---------------- DORIS
ds = J("../doris_sim/data/doris_summary.json")["segments"]
dor = [s for s in ds if "BETB" in (s["a"], s["b"])]
dor_rows = "".join(f'<tr><td>{E(s["a"])} to {E(s["b"])}</td><td>{s["dt"]:.2f}</td><td>{s["wgs84_km"]:,.1f}</td><td>{s["wgs84_kms"]:.3f}</td><td>{s["presenter_km"]:,.0f}</td><td>{s["presenter_kms"]:.2f}</td></tr>' for s in dor)
# ---------------- ground
sl = {r["code"]: r for r in csv.DictReader(open(f"{M}/ground_raw/picks_sealevel.csv"))}
tsu = [sl["tara"], sl["nauu"]]
pp = next(r for r in csv.DictReader(open(f"{M}/ground_raw/picks_pressure.csv")) if r["station"] == "TARA")
# ---------------- raw excerpts
kiri_lines = open(os.path.join(H, "data/KIRI.txyz2")).read().splitlines(); naur_lines = open(os.path.join(H, "data/NAUR.txyz2")).read().splitlines()
rin = open(os.path.join(H, "data/rinex/KIRI_2026305.rnx")).read().splitlines()
hdr_end = next(i for i, l in enumerate(rin) if "END OF HEADER" in l)
ep = next(i for i in range(hdr_end, len(rin)) if rin[i].startswith("> 2026 11 01 12 00"))
bsrn = [l for l in open(os.path.join(H, "data/bsrn_NAU_2003-06_PANGAEA.806845.txt")).read().splitlines()]
bstart = next(i for i, l in enumerate(bsrn) if l.startswith("2003-06-01T00:50"))
# ---------------- KML
def gcl(a, b, n=40):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    v1 = [math.cos(la1) * math.cos(lo1), math.cos(la1) * math.sin(lo1), math.sin(la1)]; v2 = [math.cos(la2) * math.cos(lo2), math.cos(la2) * math.sin(lo2), math.sin(la2)]
    w = math.acos(sum(x * y for x, y in zip(v1, v2))); pts = []
    for i in range(n + 1):
        t = i / n; s1, s2 = math.sin((1 - t) * w) / math.sin(w), math.sin(t * w) / math.sin(w)
        x, y, z = [s1 * p + s2 * q for p, q in zip(v1, v2)]
        pts.append(f"{math.degrees(math.atan2(y, x)):.6f},{math.degrees(math.atan2(z, math.hypot(x, y))):.6f},0")
    return " ".join(pts)
K = (g["kiri_last"]["lat"], g["kiri_last"]["lon"]); N = (g["naur_last"]["lat"], g["naur_last"]["lon"]); GU = (13.51, 144.80)
def pm(name, desc, coords, style):
    return f"<Placemark><name>{E(name)}</name><description><![CDATA[{desc}]]></description><styleUrl>#{style}</styleUrl>{coords}</Placemark>"
pt = lambda p: f"<Point><coordinates>{p[1]},{p[0]},0</coordinates></Point>"
ln = lambda a, b: f"<LineString><tessellate>1</tessellate><coordinates>{gcl(a, b)}</coordinates></LineString>"
kml = ['<?xml version="1.0" encoding="UTF-8"?><kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Tarawa and Nauru: every measurement</name>',
       '<Style id="st"><IconStyle><color>ff00d4ff</color><scale>1.3</scale></IconStyle></Style><Style id="g"><LineStyle><color>ff66ff66</color><width>5</width></LineStyle></Style>',
       '<Style id="b"><LineStyle><color>ffff9933</color><width>3</width></LineStyle></Style><Style id="p"><LineStyle><color>ff33ccff</color><width>3</width></LineStyle></Style>',
       pm("KIRI, Tarawa (GNSS)", f"Measured position (IGS20, NGL): {K[0]:.6f}, {K[1]:.6f}", pt(K), "st"),
       pm("NAUR, Nauru (GNSS)", f"Measured position (IGS20, NGL): {N[0]:.6f}, {N[1]:.6f}", pt(N), "st"),
       pm(f"Survey baseline {GL:,.3f} km", f"{g['days']:,} daily solutions {g['first_year']:.1f} to {g['last_year']:.1f}: mean {GL*1000:,.3f} m, spread {g['geodesic_std_m']*1000:.1f} mm. Presenter's map: {SHEET:,.0f} km.", ln(K, N), "g"),
       pm(f"Flight {f0['airline']} {f0['flight_numbers']}: {blk:.0f} min", f"Scheduled block time {blk:.0f} min for {fgl:,.0f} km ({fgl/(blk/60):,.0f} km/h). Presenter's map needs {SHEET/(blk/60):,.0f} km/h.", ln(N, K), "b"),
       pm(f"Guam to Nauru: {gn:.2f} ms", "Globalping mtr minimum RTT, Guam probe to [address removed] (Cenpac Net, Yaren).", ln(GU, N), "p"),
       pm(f"Guam to Tarawa: {gt:.2f} ms", f"Globalping mtr minimum RTT, Guam probe to [address removed] (Ocean Link Kiribati). Sum with Guam-Nauru bounds Tarawa-Nauru: at most {bound_vac:,.0f} km even at the vacuum speed of light.", ln(GU, K), "p"),
       pm("Guam probe (Globalping)", "Probe in Dededo, Guam", pt(GU), "st"),
       pm("Kosrae (EMCS landing)", "East Micronesia Cable System landing", pt((5.32, 162.98)), "st"), pm("Pohnpei (EMCS landing)", "East Micronesia Cable System landing", pt((6.96, 158.21)), "st"),
       "</Document></kml>"]
kml = "".join(kml)
open(os.path.join(H, "tarawa_nauru_everything.kml"), "w").write(kml)
k_simple = open("WORK/kml/tarawa_nauru_measured.kml").read()
dl = lambda name, text: f'<a class=dl download="{name}" href="data:application/vnd.google-earth.kml+xml;base64,{base64.b64encode(text.encode()).decode()}">{name}</a>'
# ---------------- headline table
need = lambda km, mins: km / (mins / 60)
head = [
 ("Survey stations (GNSS), {:,} days, 2003 to 2026".format(g["days"]), f"{GL*1000:,.1f} m, spread {g['geodesic_std_m']*1000:.1f} mm", f"{GL:,.2f} km", f"{SHEET:,.0f} km", "the distance itself"),
 ("Raw GPS pseudoranges, 1 Nov 2026 (our own solution)", f"chord {spp['chord_from_raw_m']:,.1f} m", f"{spp['ngl_mean_chord_m']:,.1f} m chord", f"{SHEET:,.0f} km", "the distance itself"),
 ("Scheduled flight Nauru Airlines", f"{blk:.0f} min block", f"{need(fgl, blk):,.0f} km/h", f"{need(SHEET, blk):,.0f} km/h", "airliner speed"),
 ("Internet: Guam to Nauru + Guam to Tarawa (mtr)", f"{gn:.2f} + {gt:.2f} ms", f"{GL:,.0f} km fits", f"needs ≥ {2*SHEET/C_VAC*1000:,.0f} ms in total", f"≤ {bound_vac:,.0f} km at the speed of light"),
 ("Undersea cable EMCS (Tarawa, Nauru, Kosrae, Pohnpei)", f"{cbl:,.0f} km of cable in all", f"{GL:,.0f} km fits", f"{SHEET:,.0f} km does not", "cable length"),
 ("Tsunami, Tonga 2022 (tide gauges, same wave)", f"Betio {tsu[0]['pick_utc'][11:]}, Nauru {tsu[1]['pick_utc'][11:]} UTC", f"{float(tsu[0]['speed_globe_m_s']):.0f} and {float(tsu[1]['speed_globe_m_s']):.0f} m/s", f"{float(tsu[0]['speed_sheet_m_s']):,.0f} and {float(tsu[1]['speed_sheet_m_s']):,.0f} m/s", "one wave, one speed"),
 ("Sun: local noon at Nauru (BSRN 1-minute radiation)", f"{noon['envelope_noon_utc']} UTC", f"{noon['longitude_from_sun_deg']:.2f}° E (survey {noon['gnss_longitude_deg']:.2f}° E)", "same coordinates", "longitude, not distance"),
]
head_rows = "".join(f"<tr><td>{E(a)}</td><td>{E(b)}</td><td class=gr>{E(c)}</td><td class=rd>{E(d)}</td><td class=m>{E(e)}</td></tr>" for a, b, c, d, e in head)
ad_rows = "".join(f'<tr><td>{E(a["reg"] or a["hex"])}</td><td>{E(a["type"] or "")}</td><td>{a["reports"]}</td><td>{E(a["first"][0])} ({a["first"][1]}, {a["first"][2]})</td><td>{E(a["last"][0])} ({a["last"][1]}, {a["last"][2]})</td><td>{a["nearest"][3]:,}</td></tr>' for a in adsb)
tsu_rows = "".join(f'<tr><td>{E(r["name"])}</td><td>{E(r["pick_utc"])}</td><td>{float(r["geodesic_km"]):,.0f}</td><td>{float(r["speed_globe_m_s"]):.0f}</td><td>{float(r["presenter_sheet_km"]):,.0f}</td><td>{float(r["speed_sheet_m_s"]):,.0f}</td></tr>' for r in tsu)
T = cs["transits"]
CSS = """body{font:16px/1.55 system-ui,sans-serif;background:#0d1016;color:#dde3ec;margin:0}main{max-width:1180px;margin:auto;padding:1em 1.5em}
a{color:#7fb6ff}h1{font-size:2em;margin:.3em 0}h2{border-bottom:1px solid #334;padding-bottom:.2em;margin-top:2.2em}img{border-radius:6px}
figure{margin:1em 0}figcaption{font-size:.88em;color:#9aa6b8}.m{color:#9aa6b8}.gr{color:#5fe08a}.rd{color:#ff8a80}
table.sum{border-collapse:collapse;width:100%;margin:.6em 0}table.sum td,table.sum th{border:1px solid #2a3344;padding:.35em .55em;font-size:.92em;text-align:left;vertical-align:top}
.key{background:#1b2230;border-left:4px solid #ffc428;padding:.7em 1.1em;margin:1em 0}details{background:#141922;border:1px solid #273042;border-radius:6px;padding:.4em .8em;margin:.6em 0}
pre{white-space:pre;overflow-x:auto;font-size:.78em;color:#c9d1dc}.dl{display:inline-block;background:#ffc428;color:#111;padding:.35em .8em;border-radius:5px;font-weight:700;text-decoration:none;margin-right:.6em}
.pgrid{display:grid;grid-template-columns:repeat(3,1fr);gap:.8em;align-items:start}@media(max-width:800px){.pgrid{grid-template-columns:1fr}}
blockquote{background:#1b2230;margin:.6em 0;padding:.5em .9em;border-left:3px solid #6a7890}""" + GX.SIM_CSS
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tarawa and Nauru: the measured distance</title><style>{CSS}</style></head><body><main>
<h1>Tarawa and Nauru: the measured distance</h1>
<p class=m>Aether Cosmology Research Group. Built {acc}. Every value is computed from the data named in each section; values computed from a model (not measured) say so.</p>
<div class=key><p><b>The test.</b> Tarawa (Kiribati, {K[0]:.2f}° N, {K[1]:.2f}° E) and Nauru ({abs(N[0]):.2f}° S, {N[1]:.2f}° E) sit either side of the equator near the 180° line.
On the presenter's hand-drawn dual-pole map, places north of the equator there are at the top of the sheet and places south of it at the bottom. Measured with the map's own grid, the two islands are <b class=rd>{SHEET:,.0f} km</b> apart (straight line on the sheet; {GAP:,.0f} km by the vertical gap alone).
The survey stations on the two islands are <b class=gr>{GL:,.2f} km</b> apart.</p>
<p>The presenter says the coordinates on the map are the same as the globe's: "It's exactly the same and we can put it all on the map to where um it will represent exactly the same coordinates or data points that they have." (<a href="https://www.youtube.com/watch?v=qYaNg4izRtc&amp;t=424s">satellites video, part 1, 7:04</a>). So the coordinates are not in dispute. The distance is the test.</p></div>
<h2>1. Summary</h2>
<p><a href="../pair_explorer/Pacific_Pair_Evidence_Explorer.html">Interactive explorer: GPS signals, shared satellites, Doppler, raw RINEX</a></p>
<table class=sum><tr><th>Measurement</th><th>Measured</th><th>Globe</th><th>Presenter's map</th><th>What it tests</th></tr>{head_rows}</table>
{img("figs/region.png", "The two islands, the equator (red) and the 180° line (dashed). The East Micronesia Cable System also lands at Kosrae and Pohnpei.")}
{img("figs/presenter_sheet.jpg", "The presenter's map with Tarawa and Nauru placed by the digitised grid (rings every 15°, meridians every 15°). Tarawa is at the top edge, Nauru at the bottom.")}
{img("figs/globe_view.png", "The same two places on the globe, seen from above the equator at 170° E.", "70%")}
<p>{dl("tarawa_nauru_everything.kml", kml)}{dl("tarawa_nauru_measured.kml", k_simple)}<span class=m>Google Earth files, inside this page.</span></p>

<h2>2. Surveys: the GNSS stations KIRI and NAUR</h2>
<p>Both islands carry permanent geodetic GNSS stations (KIRI at Betio, Tarawa; NAUR on Nauru). The Nevada Geodetic Laboratory solves each station's position every day from its raw satellite data (IGS20 frame). The distance below is computed from those positions for every day both stations have one.</p>
{img("figs/gnss_baseline.png", f"Tarawa to Nauru on {g['days']:,} days from {g['first_year']:.1f} to {g['last_year']:.1f}. Mean {GL*1000:,.3f} m on the WGS84 ellipsoid; day-to-day spread {g['geodesic_std_m']*1000:.1f} mm; trend {g['trend_mm_per_year']:+.2f} mm a year.")}
<table class=sum><tr><th>Quantity</th><th>Value</th></tr>
<tr><td>Common days</td><td>{g['days']:,} ({g['first']} to {g['last']})</td></tr>
<tr><td>Ellipsoid distance, mean</td><td>{g['geodesic_mean_m']:,.3f} m</td></tr>
<tr><td>Range over all days</td><td>{g['geodesic_min_m']:,.3f} to {g['geodesic_max_m']:,.3f} m</td></tr>
<tr><td>Straight chord through the Earth, mean</td><td>{g['chord_mean_m']:,.3f} m</td></tr>
<tr><td>Trend (plate motion)</td><td>{g['trend_mm_per_year']:+.2f} mm a year</td></tr></table>
{raw("NGL txyz2 files, first and last lines", "\n".join(kiri_lines[:2] + ["..."] + kiri_lines[-2:] + [""] + naur_lines[:2] + ["..."] + naur_lines[-2:]), f"Nevada Geodetic Laboratory, https://geodesy.unr.edu/gps_timeseries/IGS20/txyz/KIRI.txyz2 and NAUR.txyz2, accessed {acc}. Columns: station, date, decimal year, X, Y, Z (m), sigmas, correlations.")}

<h3 id="photos">The stations on the ground</h3>
<p>Survey teams from the Pacific Community and Geoscience Australia visited both GNSS stations and their tide gauges in 2019 for levelling and GNSS monitoring surveys (Lal et al., 2022; Lal et al., 2023).</p>
<div class=pgrid>{photos}</div>
{GX.explanation()}{GX.doppler()}{GX.simulator()}{GX.shots()}{GX.three_ways()}{GX.doppler_alone()}
<h2>3. Satellites</h2>
<h3>3a. GPS satellites seen by both stations at the same time (raw data)</h3>
<p>We took the raw observation files of both stations for 1 November 2026 (Geoscience Australia archive, RINEX 3, 30 s) and the broadcast navigation file, and solved each station's position ourselves from the GPS pseudoranges (ionosphere-free combination, standard single-point method, every 5 minutes).</p>
<table class=sum><tr><th>Quantity</th><th>Value</th></tr>
<tr><td>Positions solved</td><td>KIRI {spp['stations']['KIRI']['epochs']} epochs (median scatter {spp['stations']['KIRI']['spread_m']:.1f} m); NAUR {spp['stations']['NAUR']['epochs']} epochs ({spp['stations']['NAUR']['spread_m']:.1f} m)</td></tr>
<tr><td>Chord from our raw solution</td><td>{spp['chord_from_raw_m']:,.1f} m (NGL daily solutions: {spp['ngl_mean_chord_m']:,.1f} m; difference {spp['diff_m']:+.1f} m)</td></tr>
<tr><td>GPS satellites tracked by both at the same epoch</td><td>median {spp['common_gps_median']:.0f} (range {spp['common_gps_min']} to {spp['common_gps_max']}) over {spp['epochs_compared']} epochs</td></tr>
<tr><td>Example, {E(spp['example_epoch'][:10])} {E(GX.gu(spp['example_epoch'][11:19]))}</td><td>both: {", ".join(spp['example_common'])}; Tarawa only: {", ".join(spp['example_kiri_only']) or "none"}; Nauru only: {", ".join(spp['example_naur_only']) or "none"}</td></tr></table>
<p>The same satellites are above both islands at the same moment, about 20,200 km up. Two receivers about {GL:,.0f} km apart share most of their sky; two receivers {SHEET:,.0f} km apart could not.</p>
{raw("KIRI RINEX header and one epoch", "\n".join(rin[:12] + ["..."] + rin[ep:ep + 6]), "Geoscience Australia GNSS data archive, https://data.gnss.ga.gov.au, file KIRI00KIR_R_20263050000_01D_30S_MO.crx.gz, accessed " + acc)}
<h3>3b. DORIS: Sentinel-6A timed over Betio, Tarawa</h3>
<p>A DORIS beacon (BETB) stands at Betio. Sentinel-6A logged its Doppler on 1 December 2026; the closest approaches below are measured from that raw Doppler. Nauru has no DORIS beacon, so these segments link Tarawa with the other beacons on the same orbit.</p>
<table class=sum><tr><th>Segment</th><th>Measured time (s)</th><th>Ellipsoid km</th><th>Speed on the globe (km/s)</th><th>Presenter's map km</th><th>Speed there (km/s)</th></tr>{dor_rows}</table>
<p class=m>The globe speed is the same on every segment. Laser ranging (ILRS) checks the same orbit from the ground to about 0.5 km; no laser station is on either island.</p>

<h2>4. Flights</h2>
<table class=sum><tr><th>Route</th><th>Flights</th><th>Aircraft</th><th>Block time</th><th>Globe km</th><th>Source</th></tr>
{"".join(f'<tr><td>{E(r["from_iata"])} to {E(r["to_iata"])}</td><td>{E(r["airline"])} {E(r["flight_numbers"])}</td><td>{E(r["aircraft"])}</td><td>{E(r["block_from_schedule_min"])} min</td><td>{float(r["globe_km"]):,.0f}</td><td>FlightConnections, accessed {E(r["accessed"])}</td></tr>' for r in fl)}</table>
<p>{blk:.0f} minutes gate to gate for {fgl:,.0f} km is {need(fgl, blk):,.0f} km/h on the globe. On the presenter's map the same flight would need <b class=rd>{need(SHEET, blk):,.0f} km/h</b>.</p>
<h3>ADS-B (aircraft position broadcasts)</h3>
<p>We searched one full day of the adsb.lol open archive (1 December 2026, {J('data/adsb/2026-12-01/found.json')['traces']:,} aircraft) for Nauru Airlines aircraft and for any aircraft reported within 600 km of either island.</p>
<table class=sum><tr><th>Aircraft</th><th>Type</th><th>Reports</th><th>First report (UTC, lat, lon)</th><th>Last report</th><th>Nearest report to either island (km)</th></tr>{ad_rows}</table>
<p>No aircraft at all was reported within 600 km of Tarawa or Nauru: no open ADS-B receiver is on or near the islands, so the Nauru to Tarawa flights are not in the open archives. The Nauru Airlines aircraft are heard over Queensland and the Northern Territory. OpenSky's flight-history endpoint needs an account (HTTP 403), so it was not used.</p>

<h2>5. Pings and traceroutes</h2>
<p>Globalping probes ran mtr (traceroute with repeated pings) on {acc} to hosts on both islands. No traceroute passed through one island on its way to the other. But the probe in Guam reaches both islands, so its two round trips bound the Tarawa to Nauru distance directly: the signal paths Tarawa to Guam and Guam to Nauru together are at least as long as the distance between the islands, whatever the shape of the Earth.</p>
<table class=sum><tr><th>Path</th><th>Min RTT (ms)</th></tr><tr><td>Guam to Nauru ([address removed], Cenpac Net)</td><td>{gn:.2f}</td></tr><tr><td>Guam to Tarawa ([address removed], Ocean Link Kiribati)</td><td>{gt:.2f}</td></tr>
<tr><td><b>Tarawa to Nauru, at most</b></td><td>({gn:.2f} + {gt:.2f}) / 2 ms × c = <b class=gr>{bound_vac:,.0f} km</b> at the vacuum speed of light; {bound_fib:,.0f} km at the speed in fibre</td></tr>
<tr><td>Presenter's map</td><td class=rd>{SHEET:,.0f} km: would need at least {2*SHEET/C_VAC*1000:,.0f} ms for the two round trips together</td></tr></table>
<p class=m>The bound uses the vacuum speed of light because part of a path may run over satellites. Some Tarawa paths run through AS14593 (Starlink); the Nauru path from Guam is two hops.</p>
<details><summary>Traceroute: Guam to Nauru</summary>{hop_table("[address removed]", "Dededo Village")}</details>
<details><summary>Traceroute: Guam to Tarawa (Ocean Link Kiribati)</summary>{hop_table("[address removed]", "Dededo Village")}</details>
<details><summary>Traceroute: Sydney to Tarawa (ATH Kiribati, via Starlink AS14593)</summary>{hop_table("[address removed]", "Sydney")}</details>
<h3>Earlier pings (2 December 2026)</h3>
<table class=sum><tr><th>Probe</th><th>Target</th><th>Min RTT (ms)</th><th>Globe km</th></tr>{ping_rows}</table>

<h2>6. Undersea cable</h2>
<p>The East Micronesia Cable System (EMCS) lands at {E(cb['landing_points'])}. Its published length is {cbl:,.0f} km for the whole system (TeleGeography, accessed {E(cb['accessed'])}). The cable path from Tarawa to Nauru is part of it, so it is at most {cbl:,.0f} km: three times the surveyed {GL:,.0f} km, and less than one seventeenth of the presenter's {SHEET:,.0f} km.</p>

<h2>7. The Sun and the stars</h2>
<h3>Measured: local noon at Nauru from the Sun itself</h3>
<p>Nauru had a Baseline Surface Radiation Network station (NAU, 1998 to 2013). Its 1-minute global irradiance for June 2003 gives a clear-sky envelope (the brightest 5% of each minute over the month), which is symmetric about local solar noon.</p>
{img("figs/nauru_solar_noon.png", f"Local solar noon at Nauru: {noon['envelope_noon_utc']} UTC (mean over June 2003). With the Sun's Greenwich meridian time from the almanac, this gives {noon['longitude_from_sun_deg']:.2f}° E, against {noon['gnss_longitude_deg']:.2f}° E from the survey station ({abs(noon['diff_deg']):.2f}° apart).")}
{raw("BSRN NAU 1-minute data, 1 June 2003 around local noon", "\n".join(bsrn[bstart:bstart + 10]), "Long, C. (2013), PANGAEA.806845, accessed " + acc + ". Columns: time (UTC), height, global, direct, diffuse, long-wave, humidity, pressure.")}
<p>The Sun puts Nauru at the longitude the survey station measures, with Greenwich as zero. A hidden 33° shift would put local noon 2 h 12 min away.</p>
<h3>Computed: transits on 1 December 2026 (astropy)</h3>
<table class=sum><tr><th></th><th>Tarawa</th><th>Nauru</th><th>Difference</th></tr>
<tr><td>Sun on the meridian (UTC)</td><td>{T['Tarawa']['Sun']['transit_utc'][11:]}</td><td>{T['Nauru']['Sun']['transit_utc'][11:]}</td><td>{cs['sun_transit_difference_min']:.2f} min = {cs['longitude_difference_deg']:.2f}° of longitude</td></tr>
<tr><td>Sun's meridian altitude</td><td>{T['Tarawa']['Sun']['meridian_altitude_deg']:.2f}°</td><td>{T['Nauru']['Sun']['meridian_altitude_deg']:.2f}°</td><td>{cs['latitude_difference_deg']:.2f}° of latitude</td></tr>
<tr><td>Sirius on the meridian (UTC)</td><td>{T['Tarawa']['Sirius']['transit_utc'][11:]}</td><td>{T['Nauru']['Sirius']['transit_utc'][11:]}</td><td>same 24 min</td></tr>
<tr><td>Polaris altitude (approx.)</td><td>{cs['polaris_altitude_deg']['Tarawa']:.1f}°</td><td>{cs['polaris_altitude_deg']['Nauru']:.1f}°</td><td>Polaris on the horizon at Nauru; σ Octantis just below</td></tr></table>
<p class=m>Transits fix coordinates: 24 minutes of time is 6° of longitude, 1.9° of altitude is 1.9° of latitude. They do not fix the distance by themselves; the distance follows from the coordinates only on a given surface. The presenter accepts the globe's coordinates, so the measured distance decides.</p>

<h2>8. Ground waves: Hunga Tonga, 15 January 2022</h2>
<p>The same tsunami reached the tide gauges on both islands (IOC raw sea-level data; first disturbance picked from the raw records).</p>
<table class=sum><tr><th>Gauge</th><th>First arrival (UTC)</th><th>Globe km from the volcano</th><th>Globe m/s</th><th>Presenter's map km</th><th>Presenter's map m/s</th></tr>{tsu_rows}</table>
<p>On the globe one wave moves at one speed to both islands. On the presenter's map the same wave would need {float(tsu[0]['speed_sheet_m_s']):,.0f} m/s to Tarawa and {float(tsu[1]['speed_sheet_m_s']):,.0f} m/s to Nauru. No ocean wave moves faster than about 330 m/s.</p>
<p>The pressure wave reached the Tarawa barometer (IU.TARA) {float(pp['geodesic_km']):,.0f} km from the volcano at {float(pp['speed_globe_peak_m_s']):.0f} m/s on the globe; on the presenter's map it would need {float(pp['speed_sheet_peak_m_s']):,.0f} m/s. No open barometer or seismometer on Nauru recorded these events (IRIS station search: none).</p>

<h2>9. What is still missing</h2>
<ul><li>A flown (ADS-B) record of a Nauru to Tarawa flight: no open receiver covers the islands.</li>
<li>A direct ping or traceroute between the two islands: no Globalping probe is on either island.</li>
<li>A measured local noon at Tarawa: no open radiation station found there.</li>
<li>A DORIS beacon or laser station on Nauru.</li></ul>

<h2>10. Sources</h2>
<ul>
<li>Blewitt, G., Hammond, W. C., &amp; Kreemer, C. (2018). Harnessing the GPS data explosion for interdisciplinary science. <i>Eos, 99</i>. https://doi.org/10.1029/2018EO104623 (Nevada Geodetic Laboratory IGS20 time series, accessed {acc}).</li>
<li>Geoscience Australia. (2026). <i>GNSS data archive</i>: KIRI and NAUR daily RINEX, 1 November 2026 [Data set]. https://data.gnss.ga.gov.au</li>
<li>Lal, A., Rattan, V., Kalouniviti, M., Begg, Z., Brown, N. J., &amp; Thomas, B. R. (2022). <i>Pacific Sea Level and Geodetic Monitoring Project: Levelling &amp; GNSS monitoring survey report, Tarawa, Kiribati, December 2019</i> (Record 2022/24). Geoscience Australia. https://d28rz98at9flks.cloudfront.net/146976/146976_00_0.pdf (CC BY 4.0)</li>
<li>Lal, A., Rattan, V., Kalouniviti, M., Begg, Z., Brown, N. J., &amp; Thomas, B. R. (2023). <i>Pacific Sea Level and Geodetic Monitoring Project: Levelling &amp; GNSS monitoring survey report, Yaren, Nauru, October 2019</i> (Record 2023/21). Geoscience Australia. https://d28rz98at9flks.cloudfront.net/148872/148872_00_0.pdf (CC BY 4.0)</li>
<li>Long, C. (2013). <i>Basic measurements of radiation at station Nauru Island (2003-06)</i> [Data set]. PANGAEA. https://doi.org/10.1594/PANGAEA.806845</li>
<li>International DORIS Service. (2026). <i>Sentinel-6A RINEX DORIS data, 1 December 2026</i> [Data set]. IGN data centre.</li>
<li>adsb.lol. (2026). <i>globe_history_2026, 1 December 2026</i> [Data set]. GitHub. https://github.com/adsblol/globe_history_2026 (ODbL 1.0).</li>
<li>Globalping. (2026). <i>Measurements API</i> (mtr and ping) [Data set]. https://globalping.io</li>
<li>TeleGeography. (2026). <i>East Micronesia Cable System (EMCS)</i>. https://www.submarinecablemap.com/submarine-cable/east-micronesia-cable-system-emcs</li>
<li>FlightConnections. (2026). <i>Flights from Nauru to Tarawa</i>. https://www.flightconnections.com/flights-from-inu-to-trw</li>
<li>IOC. (2026). <i>Sea Level Station Monitoring Facility</i> [Data set]. https://www.ioc-sealevelmonitoring.org</li>
<li>Albuquerque Seismological Laboratory/USGS. (2014). <i>Global Seismograph Network (GSN - IRIS/USGS)</i> [Data set]. https://doi.org/10.7914/SN/IU</li>
<li>Astropy Collaboration. (2022). The Astropy Project: Sustaining and growing a community-oriented open-source project and the latest major release (v5.0) of the core package. <i>The Astrophysical Journal, 935</i>(2), 167. https://doi.org/10.3847/1538-4357/ac7c74</li>
<li><i>I talk with E One about satellites and the ISS transits over a dual pole FE (part 1)</i> [Video]. (2026, October 27). YouTube. https://www.youtube.com/watch?v=qYaNg4izRtc</li>
</ul></main></body></html>"""
for bad in ("/ho" + "me/", "fi" + "le://", "—"):
    assert bad not in page, bad
assert not re.search(r"load.bearing|honest", page, re.I)
open(os.path.join(H, "Tarawa_Nauru_Measured_Distance.html"), "w").write(page)
print(round(len(page) / 1e6, 2), "MB", round(bound_vac), round(bound_fib), gn, gt)
