"""Build DORIS_Pass_Simulator.html: page shell + inline CSS/JS; data in data/*.js (loaded with <script src>, works when opened from disk)."""
import json, html, pathlib, re

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
E = html.escape

# corroboration hook: data/corroboration.json (list) -> data/corroboration.js
cj = ROOT / "data" / "corroboration.json"
cor = json.load(open(cj)) if cj.exists() else []
if isinstance(cor, dict):
    cor = cor.get("items", [])
(ROOT / "data" / "corroboration.js").write_text("window.CORROBORATION = " + json.dumps(cor, separators=(",", ":")) + ";\n")
cor_readme = (ROOT / "data" / "README_corroboration.txt").read_text() if (ROOT / "data" / "README_corroboration.txt").exists() else ""

G = json.load(open(ROOT / "data" / "presenter_grid.json"))
S = json.load(open(ROOT / "data" / "doris_summary.json"))
info = dict(rings_fit=G["rings_fit"], theta=G["rings_theta_for_lon"])

ring_rows = "".join(
    f"<tr><td>{'North' if l == 'N' else 'South'}</td><td class='n'>{r['lat']}°</td><td>{E(r['method'])}</td><td class='n'>{r['n_points']}</td><td class='n'>{r['rms_px']:.2f}</td><td class='n'>{r['rms_px'] * G['km_per_px']:.0f}</td></tr>"
    for l in "NS" for r in G["rings_fit"][l])
lons = list(range(0, 181, 15))
theta_rows = "".join(
    f"<tr><td>{k[0]} {k[1:]}°</td><td class='n'>{v.get('found', '')}</td>" + "".join(f"<td class='n'>{v['theta_for_lon'][str(L)] if str(L) in v['theta_for_lon'] else v['theta_for_lon'][L]:.0f}</td>" for L in lons) + "</tr>"
    for k, v in G["rings_theta_for_lon"].items())

lightbox = (ROOT.parent.parent / "footage_gallery" / "lightbox.html").read_text()
lightbox = lightbox.replace("document.querySelector('main')", "document.body").replace(
    "const a = e.target.closest('a')", "if (e.target.closest('#lb')) return;\n    const a = e.target.closest('a')").replace("main img{cursor:zoom-in}", "figure img{cursor:zoom-in}")

css = (HERE / "style.css").read_text()
js = (HERE / "app.js").read_text() + "\n" + (HERE / "app_live.js").read_text() + "\n" + (HERE / "app_public.js").read_text()
import base64
def datauri(p):
    return "data:image/jpeg;base64," + base64.b64encode(pathlib.Path(p).read_bytes()).decode()
IMGS = dict(m_dateline=datauri(ROOT.parent / "figs" / "m_dateline_on_map.jpg"))
(ROOT / "data" / "images.js").write_text("window.IMG = " + json.dumps(IMGS) + ";\n")
(ROOT / "data" / "public.js").write_text("window.PUB = " + (ROOT / "data" / "public_data.json").read_text() + ";\n")
(ROOT / "data" / "rawfiles.js").write_text("window.RAWFILES = " + (ROOT / "data" / "rawfiles.json").read_text() + ";\n")

page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pacific distance measurements simulator: satellites, pings, flights, cables, survey stations and the 2022 Tonga pressure wave</title><style>{css}</style></head><body>
<header class="top"><h1>Pacific distance measurements: one sphere, three flat maps</h1>
<p>Measured times and lengths across the Pacific, each set against four maps: the globe, a flat disc, a dual-pole sheet, and a hand-drawn dual-pole map ("the presenter's map"). Satellite passes logged by DORIS beacons and laser stations, internet round trips, flight times, undersea cable lengths, survey-station positions, GPS closest approaches timed by ground stations from their raw Doppler, and the 2022 Hunga Tonga pressure wave. Every original file is inside this page.</p></header>
<div class="wrap"><div id="mapbox"><canvas id="map"></canvas><div id="tip"></div>
<div class="toolbar"><div class="seg" id="projbtns"><button data-p="globe" class="on">Globe</button><button data-p="disc">Flat disc</button><button data-p="dualpole">Dual-pole</button><button data-p="presenter">Presenter's map</button></div></div>
<div class="projnote" id="projnote"></div>
<div class="legend"><div class="satleg"><span class="dot" style="background:#ffc428"></span>DORIS beacon (larger: heard now)</div><div><span class="dot" style="background:#4fd18b;border-radius:0;clip-path:polygon(50% 0,100% 100%,0 100%)"></span>GNSS survey station</div><div><span class="dot" style="background:#38d6e0;border-radius:2px"></span>Airport</div><div class="satleg"><span class="dot" style="background:#b48cff;transform:rotate(45deg);border-radius:1px"></span>Laser ranging station (ILRS)</div><div class="satleg"><span style="display:inline-block;width:18px;border-top:2px solid #ffc428"></span>Satellite track, one lap</div><div class="satleg"><span style="display:inline-block;width:18px;border-top:2px solid #38d6e0"></span>Beacon being heard</div><div><span style="display:inline-block;width:18px;border-top:3px solid #4fd18b"></span><span style="display:inline-block;width:18px;border-top:3px solid #ff5c5c"></span><span style="display:inline-block;width:18px;border-top:3px solid #7d8798"></span> green: fits this map, red: does not fit, grey: not testable</div><div id="tearnote" style="display:none;color:#ff6b6b">✕ - - ✕ the track jumps here: the map tears</div></div>
<div class="layers"><b>Layers</b>
<label><input type="checkbox" id="l_land"> Land</label><label><input type="checkbox" id="l_grat"> Grid, 15°</label><label><input type="checkbox" id="l_labels"> Labels</label><label><input type="checkbox" id="l_fitcol"> Colour lines by fit</label><label><input type="checkbox" id="l_fals"> <b style="color:#ffc428">Falsifier region only</b></label><label><input type="checkbox" id="l_focus"> <b style="color:#7fd6ff">Tarawa and Nauru</b></label>
<div id="satlayers" style="display:none"><b>Satellite</b><label><input type="checkbox" id="l_beacons"> DORIS beacons</label><label><input type="checkbox" id="l_slr"> Laser stations</label><label><input type="checkbox" id="l_track"> Track</label><label><input type="checkbox" id="l_wholeday"> Whole day</label><label><input type="checkbox" id="l_links"> Beacons heard</label></div>
<details><summary class="muted">More</summary><label><input type="checkbox" id="l_gnss"> GNSS stations</label><label><input type="checkbox" id="l_airports"> Airports</label></details>
<div id="scanrow" style="display:none"><label><input type="checkbox" id="l_scan"> Scan: rings</label><label><input type="checkbox" id="l_scan2"> Scan: meridians</label></div></div>
<div class="timebar"><div class="row"><button id="play">Play</button><select id="speed"><option value="1">1×</option><option value="10">10×</option><option value="60" selected>60×</option><option value="300">300×</option><option value="600">600×</option><option value="1200">1200×</option></select><span class="clock" id="clock"></span><span id="mnav" style="display:none;gap:6px"><button id="mprev" title="Previous matched window">◀ match</button><button id="mnext" title="Next matched window">match ▶</button></span><input type="range" id="slider" min="0" max="86399" step="1"></div><div id="ticks" title="Laser ranges and receptions on 1 December"></div><div id="mticks" title="DORIS + laser matched windows (click to jump)"></div><div class="satread" id="satread"></div></div>
</div>
<aside><div id="asidegrip" title="Drag to resize"></div><nav id="tabs" class="tabs"></nav><section id="dspanel" style="display:none"></section><section id="station"></section><section id="dist"></section><section id="beaconlist"></section><section id="stationtools"><button id="clear" style="background:#1a2234;color:#dde3ec;border:1px solid #263043;border-radius:7px;padding:4px 12px;cursor:pointer">Clear selection</button> <span class="muted">Drag to turn or move the map, wheel to zoom. Click a station; click a second one for the distance.</span></section></aside></div>

<main class="below">
<h2>How the times are measured</h2>
<div class="card"><p>Each DORIS beacon on the ground sends a steady tone at 2,036.25 MHz and 401.25 MHz. The receiver on the satellite counts the phase of each tone every 10 seconds. As the satellite comes nearer the phase count runs one way, as it goes away the other. The rate of change is the range rate. It is zero at the moment of closest approach (TCA).</p>
<div class="formula">range rate      = λ1 × dL1/dt,   λ1 = c / f1 = 299,792,458 m/s / 2,036,250,000 Hz = 14.7225 cm
(L1 = phase in cycles from the raw file; the sign and a small constant of each pass are fitted against the element-set model)
TCA             = the time where the measured range rate crosses zero (straight-line fit within ±40 s)
UTC             = receiver time + clock offset (on each &gt; line) − 37 s (TAI − UTC)
foot point      = the point under the satellite at the measured TCA (element set, SGP4)
segment speed   = distance between consecutive foot points on a map / (TCA₂ − TCA₁)</div>
<p>The times are measured. The element set (CelesTrak, SGP4) gives the foot points and the drawn track; it agrees with the measured TCA within a fraction of a second (shown for each pass). The distances depend on the map, the times do not.</p>
<p>Passes: <b id="passcount"></b>. <span id="passstatus"></span></p></div>

<h2>One lap, every map</h2>
<div class="card"><div class="ctrl"><label>Lap: <select id="orbit"></select></label><span class="muted">A lap starts at an ascending equator crossing. Click a row to move the map to that time.</span></div>
<canvas class="plot" id="lapplot" style="height:280px"></canvas>
<div class="grid2"><div><h3>This lap</h3><div id="lapstats"></div></div><div><h3>Whole day, every segment</h3><div id="daystats"></div></div></div>
<h3>Segments</h3><div class="tw" style="max-height:420px" id="laptable"></div>
<h3>Period</h3><div id="period"></div></div>

<h2>Raw data</h2>
<div class="card"><p>The whole RINEX DORIS file for the day is loaded in this page (data/raw_rinex.js, from the original file). Look up any epoch and beacon; the beacon's record is highlighted, with one range rate worked out from two epochs.</p>
<div class="ctrl"><label>Time (UTC) <input id="rv_time" value="17:08:35" size="9"></label><label>Beacon <select id="rv_beacon"></select></label><button id="rv_go">Show</button><button id="rv_prev">◀ epoch</button><button id="rv_next">epoch ▶</button><button id="rv_hdr">File header</button></div>
<div id="rv_out" class="muted">Choose a time and beacon.</div>
<p class="muted">Original files in this page: <button class="btn" onclick="SIM.openFile('doris/s6arx26335.001',{{line:1}})">s6arx26335.001</button> (RINEX DORIS 3.0, Sentinel-6A, day 335 of 2026; ftp://doris.ign.fr/pub/doris/data/s6a/2026/s6arx26335.001.Z), <button class="btn" onclick="SIM.openFile('doris/ids_master13.0.snx',{{find:'+SITE/ID'}})">ids_master13.0.snx</button> (beacon positions), <button class="btn" onclick="SIM.openFile('doris/s6a_46984.tle',{{line:1}})">s6a_46984.tle</button> (element set).</p></div>
<div class="card" id="fv" style="display:none"><h3 id="fv_title"></h3><div class="muted" id="fv_meta"></div><div class="ctrl"><label>Go to line <input id="fv_line" size="7"></label><button id="fv_go">Go</button><label>Find <input id="fv_q" size="18"></label><button id="fv_find">Next</button><button id="fv_dl">Download the original file</button><button id="fv_close">Close</button></div><div id="fv_body"></div></div>

<h2>Independent measurements of the same satellite</h2>
<div class="card"><div id="cor"></div><div class="ctrl"><label>Load another corroboration file (JSON list): <input type="file" id="cor_file" accept=".json"></label></div>
<details><summary>About these measurements</summary><pre class="raw" style="max-height:420px;white-space:pre-wrap">{E(cor_readme)}</pre></details></div>

<h2>Laser height check</h2>
<div class="card" id="hcheck"></div>

<h2>The presenter's map, digitised</h2>
<div class="card"><p>Source: two photographs of a hand-drawn dual-pole map published online (latitude rings with continents; meridians with continents), 4,608 × 3,456 px, taken from the same position: the drawn equator line and centre line agree within 2 px between the two photos.</p>
<div class="formula">{E(G['method'])}</div>
<p>Drawn meridians: <b>12 on each side of the centre line, so 15° apart</b>, meeting at the two poles. The 180° line runs from each pole away from the equator, so 1° N and 1° S on it sit at the top and the bottom of the sheet.</p>
<div class="grid2"><figure><a href="img/rings_check.jpg"><img src="img/rings_check.jpg"></a><figcaption>Digitised rings (red: north, blue: south) on the ring photo.</figcaption></figure>
<figure><a href="img/land_overlay.jpg"><img src="img/land_overlay.jpg"></a><figcaption>Natural Earth coastlines put through the digitised grid (blue) on the presenter's drawing. Where blue and black part, the drawn land does not sit at its latitude and longitude on the drawn grid.</figcaption></figure></div>
<h3>Ring fits</h3><div class="tw"><table><tr><th>Lobe</th><th class="n">Ring</th><th>Method</th><th class="n">points</th><th class="n">median misfit (px)</th><th class="n">(km)</th></tr>{ring_rows}</table></div>
<h3>Angle of each drawn meridian on each ring (degrees about the pole; 0 = toward the equator)</h3><div class="tw"><table><tr><th>Ring</th><th class="n">found</th>{''.join(f"<th class='n'>{L}°</th>" for L in lons)}</tr>{theta_rows}</table></div>
<p class="muted">"found": crossings read on that ring; the other steps are filled from the rings on either side. In the simulator, a latitude and longitude is placed by interpolating between these grid points; scale 1 px = {G['km_per_px']:.3f} km (the map's own 0° side scale).</p></div>

<h2 id="srcsec">Sources and method</h2>
<div class="card"><p>Every original file used is embedded in this page (gzip, then base64; decompressed in the browser). Open any file to read it with line numbers and search, or to download the original bytes. Saved web pages had fields holding the requesting machine's address and location replaced with [removed]; nothing else was changed. Round trips measured from the requesting machine itself are not included.</p>
<div class="tw" style="max-height:420px" id="filelist"></div><div id="flownsrc" style="margin-top:12px"></div></div>
<h2>References</h2>
<div class="card"><ul>
<li>International DORIS Service. (2026). <i>Sentinel-6A RINEX DORIS data, 1 December 2026</i> [Data set]. IGN data centre. ftp://doris.ign.fr/pub/doris/data/s6a/</li>
<li>International DORIS Service. (2026). <i>ids_master13.0.snx: DORIS site list</i> [Data set]. IGN data centre.</li>
<li>CelesTrak. (2026). <i>Sentinel-6A (NORAD 46984) general perturbations element set</i> [Data set]. https://celestrak.org/</li>
<li>EUROLAS Data Center. (2026). <i>Sentinel-6A satellite laser ranging normal points, CRD v2</i> [Data set]. https://edc.dgfi.tum.de/</li>
<li>Nevada Geodetic Laboratory. (2026). <i>GNSS station positions, IGS20 daily solutions</i> [Data set]. https://geodesy.unr.edu/</li>
<li>Natural Earth. (n.d.). <i>1:110m land</i> [Data set]. Public domain. https://www.naturalearthdata.com/</li>
<li>Globalping. (2026). <i>Ping measurements from Pacific probes, 3 December 2026</i> [Data set]. jsDelivr. https://api.globalping.io/</li>
<li>RIPE NCC. (2026). <i>RIPEstat country resource list</i> [Data set]. https://stat.ripe.net/</li>
<li>FlightConnections. (2026). <i>Route pages, central Pacific</i> [Data set]. Accessed 2 December 2026. https://www.flightconnections.com/</li>
<li>OurAirports. (2026). <i>airports.csv</i> [Data set]. Public domain. https://ourairports.com/data/</li>
<li>TeleGeography. (2026). <i>Submarine Cable Map</i> [Data set]. CC BY-SA 4.0. https://www.submarinecablemap.com/</li>
<li>Blewitt, G., Hammond, W. C., &amp; Kreemer, C. (2018). Harnessing the GPS data explosion for interdisciplinary science. <i>Eos, 99</i>. https://doi.org/10.1029/2018EO104623</li>
<li>Albuquerque Seismological Laboratory/USGS. (2014). <i>Global Seismograph Network (GSN - IRIS/USGS)</i> [Data set]. https://doi.org/10.7914/SN/IU</li>
<li>Scripps Institution of Oceanography. (1986). <i>Global Seismograph Network - IRIS/IDA</i> [Data set]. https://doi.org/10.7914/SN/II</li>
<li>Institut de physique du globe de Paris &amp; Ecole et Observatoire des Sciences de la Terre de Strasbourg. (1982). <i>GEOSCOPE, French global network of broad band seismic stations</i> [Data set]. https://doi.org/10.18715/GEOSCOPE.G</li>
<li>IOC. (2026). <i>Sea Level Station Monitoring Facility</i> [Data set]. https://www.ioc-sealevelmonitoring.org</li>
<li>U.S. Geological Survey. (2022). <i>M 5.8 Volcanic Eruption, 68 km NNW of Nuku'alofa, Tonga (us7000gc8r)</i>. Public domain. https://earthquake.usgs.gov/earthquakes/eventpage/us7000gc8r</li>
<li>Kennett, B. L. N., Engdahl, E. R., &amp; Buland, R. (1995). Constraints on seismic velocities in the Earth from traveltimes. <i>Geophysical Journal International, 122</i>(1), 108-124.</li>
<li>Matoza, R. S., et al. (2022). Atmospheric waves and global seismoacoustic observations of the January 2022 Hunga eruption, Tonga. <i>Science, 377</i>(6601), 95-100. https://doi.org/10.1126/science.abo7063</li>
<li>adsb.lol. (2026). <i>globe_history_2026: daily readsb trace archives, 29 November to 2 December 2026 (equator-crossing and long southern flights)</i> [Data set]. GitHub. https://github.com/adsblol/globe_history_2026. Open Database License (ODbL) 1.0: data by adsb.lol contributors; derived databases share alike.</li>
<li>SatNOGS. (2026). <i>SatNOGS Network observations</i> [Data set]. CC BY-SA 4.0. https://network.satnogs.org/</li>
<li>Geoscience Australia. (2026). <i>GNSS data archive: daily 30 s RINEX 3 observation files and broadcast navigation file, 1 November 2026</i> [Data set]. https://data.gnss.ga.gov.au</li>
<li>Johnston, G., Riddell, A., &amp; Hausler, G. (2017). The International GNSS Service. In P. J. G. Teunissen &amp; O. Montenbruck (Eds.), <i>Springer handbook of global navigation satellite systems</i> (pp. 967-982). Springer. https://doi.org/10.1007/978-3-319-42928-1_33</li>
<li>Space Systems Command. (2022). <i>Interface specification IS-GPS-200N: Navstar GPS space segment / navigation user segment interfaces</i>. United States Space Force.</li>
<li>International GNSS Service RINEX Working Group &amp; RTCM-SC104. (2018). <i>RINEX: The receiver independent exchange format, version 3.04</i>. International GNSS Service.</li>
<li>Hatanaka, Y. (2008). A compression format and tools for GNSS observation data. <i>Bulletin of the Geographical Survey Institute, 55</i>, 21-30.</li>
<li>Vincenty, T. (1975). Direct and inverse solutions of geodesics on the ellipsoid with application of nested equations. <i>Survey Review, 23</i>(176), 88-93.</li>
</ul></div>
</main>
<script src="data/doris_data.js"></script><script src="data/presenter_grid.js"></script><script src="data/land.js"></script><script src="data/corroboration.js"></script><script src="data/matched.js"></script><script src="data/public.js"></script><script src="data/rawfiles.js"></script><script src="data/images.js"></script>
<script>window.SIMINFO = {json.dumps(info)};</script>
<script>{js}</script>
{lightbox}
</body></html>"""
assert "—" not in page and not re.search(r"load.bearing|honest", page, re.I)
out = ROOT / "DORIS_Pass_Simulator.html"
out.write_text(page)
print(out, round(len(page) / 1e6, 2), "MB; corroboration items", len(cor))
