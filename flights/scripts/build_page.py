"""Builds ../Pacific_Equator_Flights_ADSB.html: one self-contained file (data, land, sheet grid and screenshots inlined; no
network). Reads ../flights_adsb_data.json (build_data.py), ../data/archive_members.json (verify_archive.py), the web page
screenshots in ../shots/web/ (shots_sources.sh), the presenter's grid and land outlines of the dossier, and the two review PDFs
for page images. Renders the raw-record views with headless Chromium into ../shots/. Run with: python3 -I build_page.py"""
import base64, collections, gzip, html, io, json, math, os, pathlib, shutil, site, statistics, subprocess, sys, tempfile
sys.path.append(site.getusersitepackages())
from PIL import Image
import numpy as np
from matplotlib.path import Path as MPath
from scipy.spatial import cKDTree

H = pathlib.Path(__file__).resolve().parent
FL = H.parent; FU = FL.parent; DOSS = FU.parent.parent
sys.path.insert(0, str(DOSS / "doris_sim" / "scripts"))
from presenter_proj import proj  # noqa: E402
SH = FL / "shots"; SH.mkdir(exist_ok=True)
TMP = pathlib.Path(tempfile.mkdtemp(prefix="flightspage_"))
D = json.load(open(FL / "flights_adsb_data.json"))
MEM = json.load(open(FL / "data" / "archive_members.json"))
FBY = {f["id"]: f for f in D["flights"]}
COL = {c["name"]: i for i, c in enumerate(D["_fix_columns"])}
e = html.escape
f1 = lambda v, n=1: f"{v:,.{n}f}"


def jpg(img, name, maxw=1400, q=82):
    img = img.convert("RGB")
    if img.width > maxw:
        img = img.resize((maxw, round(img.height * maxw / img.width)), Image.LANCZOS)
    img.save(SH / name, "JPEG", quality=q, optimize=True)
    return SH / name


def chromium_shot(html_text, name, w=1300, h=900):
    p = TMP / (name + ".html"); p.write_text(html_text, encoding="utf-8")
    prof = TMP / "prof"; out = TMP / (name + ".png")
    subprocess.run(["chromium", "--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={prof}", f"--window-size={w},{h}",
                    f"--screenshot={out}", p.as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    return jpg(Image.open(out), name + ".jpg")


# ---------------------------------------------------------------- worked example
WF = "flight-ANZ10-20261129"
wf = FBY[WF]; X = wf["fixes"]
wi = next(i for i, p in enumerate(X) if i and 20 <= (p[COL["step_dt_s"]] or 0) <= 60 and isinstance(p[COL["alt_baro_ft"]], int)
          and p[COL["alt_baro_ft"]] >= 35000 and p[COL["km_from_origin"]] > 500 and p[COL["gs_kt"]] is not None and X[i - 1][COL["gs_kt"]] is not None)
pa, pb = X[wi - 1], X[wi]
xa, xb = proj(pa[COL['lat_deg']], pa[COL['lon_deg']]), proj(pb[COL['lat_deg']], pb[COL['lon_deg']])
c = lambda p, k: p[COL[k]]
tclock = lambda t: __import__('datetime').datetime.fromtimestamp(t, __import__('datetime').timezone.utc).strftime('%H:%M:%S.%f')[:-4]

# ---------------------------------------------------------------- images
CSS_RAW = ("body{margin:0;background:#fff;color:#111;font:15px/1.45 ui-monospace,'DejaVu Sans Mono',monospace;padding:18px 22px}"
           "h1{font:600 17px system-ui;margin:0 0 6px}p{font:14px system-ui;margin:4px 0 10px;color:#333}"
           "pre{margin:0;white-space:pre-wrap;word-break:break-all;padding-left:6.5ch;text-indent:-6.5ch}mark{background:#ffe08a}.dim{color:#888}table{border-collapse:collapse;font-size:13.5px}"
           "td,th{border:1px solid #bbb;padding:3px 7px;text-align:left}th{background:#eee}")
raw_bytes = (FL / wf["raw_file"]).read_bytes(); rec = json.loads(gzip.decompress(raw_bytes))
day = wf["date_utc"]; hx = wf["icao_hex"]; member = wf["archive_member"]
mm = MEM[day]["members"][f"trace_full_{hx}.json"]
ia, ib = wf["equator_crossing_between_fixes"]; ka, kb = c(X[ia], "trace_index"), c(X[ib], "trace_index")
kw = c(pb, "trace_index")
hdr = {k: v for k, v in rec.items() if k != "trace"}
lines = [json.dumps(hdr, ensure_ascii=False)[:-1] + ', "trace": [']
show = sorted(set(range(c(X[0], "trace_index") - 1, c(X[0], "trace_index") + 3)) | set(range(kw - 2, kw + 2)) | set(range(ka - 2, kb + 3)) | set(range(c(X[-1], "trace_index") - 2, c(X[-1], "trace_index") + 2)))
prev = None
for k in show:
    if k < 0 or k >= len(rec["trace"]):
        continue
    if prev is not None and k != prev + 1:
        lines.append('<span class="dim">  ...</span>')
    row = "  " + json.dumps(rec["trace"][k], ensure_ascii=False) + ","
    mark = k in (ka, kb, kw - 1, kw)
    lines.append(f'<span class="dim">{k:5d}</span>' + (f"<mark>{e(row)}</mark>" if mark else e(row)))
    prev = k
lines.append("]}")
rawhtml = (f"<!DOCTYPE html><meta charset=utf-8><style>{CSS_RAW}</style><h1>Archive record {e(member)} (adsb.lol globe_history_2026, "
           f"release v{day.replace('-', '.')}-planes-readsb-prod-0)</h1>"
           f"<p>Decompressed record (gzip, {len(raw_bytes):,} bytes; sha256 {mm['sha256']}). One trace entry per line, index on the left; "
           f"... marks entries left out of this view. Highlighted: trace[{ka}] and trace[{kb}] either side of the equator, and trace[{kw - 1}], "
           f"trace[{kw}] (worked example on the page).</p><pre>{chr(10).join(lines)}</pre>")
chromium_shot(rawhtml, "raw_record_anz10", 1500, 60 + 23 * len(lines) + 260)

rows = "".join(f"<tr><td>{e(p['url'].rsplit('/', 1)[-1])}</td><td>{p['bytes']:,}</td><td>{p['sha256_computed']}</td></tr>" for p in MEM[day]["parts"])
gh = next(r for r in json.load(open(FL / "data" / "archive_release_assets.json"))["releases"] if r["day"] == day)
ghrows = "".join(f"<tr><td>{e(a['name'])}</td><td>{a['size_bytes']:,}</td><td>{a['sha256']}</td></tr>" for a in gh["assets"])
proof = (f"<!DOCTYPE html><meta charset=utf-8><style>{CSS_RAW}</style><h1>Archive check, release v{day.replace('-', '.')}-planes-readsb-prod-0 "
         f"(streamed {MEM[day]['checked_utc']} by verify_archive.py)</h1>"
         f"<p>sha256 computed over each downloaded part:</p><table><tr><th>part</th><th>bytes</th><th>sha256 (computed)</th></tr>{rows}</table>"
         f"<p>sha256 published by GitHub for the release assets:</p><table><tr><th>asset</th><th>bytes</th><th>sha256 (GitHub)</th></tr>{ghrows}</table>"
         f"<p>Record of {e(wf['callsign'])} in the joined tar (.aa then .ab):</p><table><tr><th>tar member</th><th>byte offset</th><th>size</th><th>sha256 (computed)</th></tr>"
         f"<tr><td>{e(mm['member'])}</td><td>{mm['offset_in_joined_tar']:,}</td><td>{mm['size']:,}</td><td>{mm['sha256']}</td></tr></table>"
         f"<p>sha256 of the copy in this package, {e(wf['raw_file'])}: {wf['raw_file_sha256']}</p>")
chromium_shot(proof, "archive_check_20261129", 1500, 560)

ap_lines = (FL / "data" / "airports_used.csv").read_text(encoding="utf-8").splitlines()
aphtml = (f"<!DOCTYPE html><meta charset=utf-8><style>{CSS_RAW}pre{{font-size:12px}}</style><h1>OurAirports airports.csv: header and the {len(ap_lines) - 1} lines used</h1>"
          f"<p>Lines unchanged from the copy downloaded 2026-12-02 (data/airports_used.csv).</p><pre>{e(chr(10).join(ap_lines))}</pre>")
chromium_shot(aphtml, "airports_lines", 2400, 120 + 18 * len(ap_lines))

web = FL / "shots" / "web"
crops = {"adsblol_repo": (0, 0, 1400, 1500), "ourairports": (0, 0, 1400, 900), "pyproj_geod": (0, 0, 1400, 1000), "karney": (0, 0, 1400, 890),
         "youtube_fn": (0, 0, 1000, 760), "youtube_s9": (0, 0, 1000, 720)}
for d in ["2026.11.29", "2026.11.30", "2026.12.01", "2026.12.02"]:
    crops[f"release_{d}"] = (0, 0, 1400, 1530)
for k, box in crops.items():
    im = Image.open(web / f"{k}.png"); jpg(im.crop((0, 0, min(box[2], im.width), min(box[3], im.height))), f"src_{k}.jpg")
for name, pdf, page in [("pdf_main_p4", DOSS / "claim_tests" / "paper" / "Dual_Pole_Claims_Review.pdf", 4),
                        ("pdf_followup_p15", FU / "Dual_Pole_Claims_Followup.pdf", 15), ("pdf_followup_p16", FU / "Dual_Pole_Claims_Followup.pdf", 16),
                        ("pdf_followup_p18", FU / "Dual_Pole_Claims_Followup.pdf", 18)]:
    subprocess.run(["pdftoppm", "-r", "130", "-png", "-f", str(page), "-l", str(page), "-singlefile", str(pdf), str(TMP / name)], check=True)
    jpg(Image.open(TMP / f"{name}.png"), f"{name}.jpg", 1100)
jpg(Image.open(DOSS / "sources" / "website" / "assets" / "normal_68f2fe07a5751.jpg"), "presenter_map_scan.jpg", 1600)
jpg(Image.open(DOSS / "claim_tests" / "paper" / "figs" / "presenter_sheet.jpg"), "presenter_sheet_review_fig.jpg", 1400)

YT_FN = "https://www.youtube.com/watch?v=foIN7Sh8Lvc"
SHOTS = {
    "release_2026.11.29": ("adsb.lol globe_history_2026 release v2026.11.29-planes-readsb-prod-0", "GitHub release page: description, ODbL 1.0 licence, the two tar parts with their sha256 digests and sizes. Screenshot taken 2026-12-13."),
    "release_2026.11.30": ("adsb.lol globe_history_2026 release v2026.11.30-planes-readsb-prod-0", "GitHub release page with the two tar parts and their sha256 digests. Screenshot taken 2026-12-13."),
    "release_2026.12.01": ("adsb.lol globe_history_2026 release v2026.12.01-planes-readsb-prod-0", "GitHub release page with the two tar parts and their sha256 digests. Screenshot taken 2026-12-13."),
    "release_2026.12.02": ("adsb.lol globe_history_2026 release v2026.12.02-planes-readsb-prod-0", "GitHub release page with the two tar parts and their sha256 digests. Screenshot taken 2026-12-13."),
    "adsblol_repo": ("adsb.lol globe_history_2026 repository", "Repository page: README (ODbL 1.0, how the daily tar parts are joined). Screenshot taken 2026-12-13."),
    "raw_record_anz10": (f"Archive record {member}", f"The raw readsb trace of {wf['callsign']} ({hx}), {day}, decompressed. Field order of each trace entry: [0] seconds after timestamp, [1] lat, [2] lon, [3] altitude ft, [4] ground speed kt, [5] track deg, [6] flags, [7] vertical rate, [8] aircraft details, [9] source, [10] geometric altitude, [11] geometric rate, [12] IAS, [13] roll."),
    "archive_check_20261129": ("Archive check of the 29 November 2026 release", "Part sha256 computed while streaming the release equals the digest GitHub publishes; the record's sha256 in the tar equals the sha256 of the copy in this package."),
    "airports_lines": ("OurAirports airports.csv lines used", "Header and one line per airport used (first large, medium or small airport with the IATA code)."),
    "ourairports": ("OurAirports data downloads page", "ourairports.com/data: airports.csv, public domain. Screenshot taken 2026-12-13."),
    "pyproj_geod": ("pyproj Geod documentation", "pyproj.Geod: forward and inverse geodesic computations on an ellipsoid. Screenshot taken 2026-12-13."),
    "karney": ("Karney (2013), Algorithms for geodesics", "Journal of Geodesy 87, 43-55; the algorithm pyproj.Geod.inv uses. Screenshot taken 2026-12-13 (cookie notice cropped)."),
    "youtube_fn": ("Video FN at 1:12:21", "Dual Pole Friday Night (New Perspective, 13 December 2026), opened at the claim 3 timestamp. Screenshot taken 2026-12-13."),
    "youtube_s9": ("Video S9 at 0:07:04", "I talk with E One about satellites and the ISS transits over a dual pole FE... (part 1), opened at the cue of the sheet-coordinates statement. Screenshot taken 2026-12-13."),
    "presenter_map_scan": ("The presenter's map scan", "The scan whose drawn rings and meridians were digitised into the sheet grid that proj(lat, lon) uses."),
    "presenter_sheet_review_fig": ("The presenter's sheet in the main review", "Main review, claim 4: the sheet with Tarawa and Nauru placed by the digitised grid."),
    "pdf_main_p4": ("Main review, section 1.4: Distances on the presenter's sheet", "Aether Cosmology Research Group (2026), A measurement review of the dual-pole flat Earth model's key claims, page 3."),
    "pdf_followup_p15": ("Follow-up review, claim 3: quotes, H1, H0, conditions", "Dual-pole model: Follow-up claim tests, PDF page 15 (claim 3, first page)."),
    "pdf_followup_p16": ("Follow-up review, claim 3: tables", "Dual-pole model: Follow-up claim tests, PDF page 16: the tables of flown flights, one per route and direction."),
    "pdf_followup_p18": ("Follow-up review, claim 3: outcome", "Dual-pole model: Follow-up claim tests, PDF page 18: claim 3 conclusion and sub-claim outcomes."),
}
b64 = lambda p: "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode()
shots = {k: dict(title=t, caption=e(cap), img=b64(SH / (f"src_{k}.jpg" if (SH / f"src_{k}.jpg").exists() else f"{k}.jpg"))) for k, (t, cap) in SHOTS.items()}

# ---------------------------------------------------------------- claim text (follow-up review, section claim 3)
Q = [dict(text="But he one checked all the flight and the shipping routes and he says they never crossed those areas that would actually you know debunk this.", t=4341, cue="01:12:21.520", label="FN 1:12:21"),
     dict(text="You can go you can go uh across the lines on the blue side of the ball, but you can't go over Kitty corner", t=4356, cue="01:12:36.800", label="FN 1:12:36"),
     dict(text="Like like who's going north and south from from uh from the Pacific Ocean. Like I want to know who's going to go past the equator. North who's going north to south past the equator in the Pacific Ocean because that's what would be necessary", t=5017, cue="01:23:37.520", label="FN 1:23:37"),
     dict(text="E1's checked all those flight routes as far as I can tell. All the ones that would actually debunk it and there's no wraparound required.", t=5566, cue="01:32:46.960", label="FN 1:32:46")]
for q in Q:
    q["url"] = f"{YT_FN}&t={q['t']}s"
SHEETQ = dict(text="It's exactly the same and we can put it all on the map to where um it will represent exactly the same coordinates or data points that they have", t=424, cue="00:07:04.080",
              url="https://www.youtube.com/watch?v=qYaNg4izRtc&t=424s", label="S9 7:04")
OUTCOME = dict(badge="Failed to falsify H₀")
named = sorted([f for f in D["flights"] if f["named_in_followup_table"]], key=lambda f: f["sheet_airports_kmh"])
gr = [f["globe_ratio"] for f in D["flights"]]; sr = [f["sheet_ratio"] for f in D["flights"]]
med = lambda a: sorted(a)[len(a) // 2] if len(a) % 2 else (sorted(a)[len(a) // 2 - 1] + sorted(a)[len(a) // 2]) / 2
n180 = sum(f["crosses_180"] for f in D["flights"])
META = dict(quotes=Q, default_flight=WF, worked=dict(flight=WF, fix=wi), outcome=OUTCOME)

qhtml = lambda q, who: (f'<div class="quote">“{e(q["text"])}” (<a href="{q["url"]}" target="_blank" rel="noopener">{q["label"]}</a>)'
                        f'<span class="who">{who} Caption cue {q["cue"]}, video {q["url"].split("v=")[1].split("&")[0]}.</span></div>')
WHO = "Speaker: a participant arguing for the dual-pole model; the captions write E One as he one and E1."
claim_html = f"""<section>
<h2>Claim 3. No flight crosses the kitty-corner zone</h2>
<p>Dual-pole model: Follow-up claim tests, claim 3 (Aether Cosmology Research Group, 2026). Every quote links to its moment in the video; the cue is the caption cue that holds the first quoted word.</p>
{''.join(qhtml(q, WHO if i < 2 else "Speaker: a participant arguing for the dual-pole model.") for i, q in enumerate(Q))}
<div class="box"><b>Reading of the claim</b> (follow-up review). On the presenter's sheet the 180° meridian is torn at the outer edge. A route from
Hawaii or the North American west coast (north of the equator, west longitudes) to New Zealand or Australia (south of the equator, east
longitudes) crosses the equator and the 180° line together: the diagonal across the Pacific that the stream calls the kitty corner.
The claim is that no flight makes this crossing.</div>
<p class="muted">Popperian form used in the reviews: H₁, the dual-pole claim is true; H₀, the dual-pole claim is false. Each test states the measurement results that would falsify H₀.</p>
<div class="box h1box"><b>H₁:</b> No flight crosses the Pacific kitty corner: north to south past the equator across the 180° line, between Hawaii or the North American west coast and New Zealand or Australia.</div>
<div class="box h0box"><b>H₀:</b> Flights cross the Pacific kitty corner, north to south past the equator across the 180° line.</div>
<div class="box fbox"><h3>Conditions for falsifiability of H₀</h3>H₀ is falsified if the measurements show:<ol>
<li>No flown flight in the ADS-B archive of 29 November to 2 December 2026 with position reports on both sides of the equator in the Pacific between the two quadrants.</li>
<li>Flight times that fit the sheet distances at the aircraft's own broadcast ground speed (813 to 1,016 km/h), not the globe distances.</li></ol></div>
<div class="box obox"><h3>Outcome, as the follow-up review states it <span class="badge">Failed to falsify H₀</span></h3>
<p>In four days the open ADS-B archive holds 170 flown flights that cross the equator in the Pacific between the two quadrants, 162 of them across the 180° line as well: Honolulu and Kona to Auckland, Sydney, Brisbane, Queenstown and Melbourne, and Los Angeles and San Francisco to Auckland and Sydney. Each flight's time fits the globe distance at the aircraft's own ground speed; the sheet distance needs 1.7 to 4.8 times that speed.</p>
<table><thead><tr><th class="l">Sub-claim</th><th class="l">Outcome for H₀</th><th class="l">Reason</th></tr></thead><tbody>
<tr><td class="l" style="white-space:normal">No flight crosses the kitty corner (north to south past the equator in the Pacific, across the 180° line)</td><td class="l">Failed to falsify H₀</td><td class="l" style="white-space:normal">162 flown flights in 4 days, with the aircraft's own reports on both sides.</td></tr>
<tr><td class="l" style="white-space:normal">The distances fit the presenter's sheet</td><td class="l">Failed to falsify H₀</td><td class="l" style="white-space:normal">Sheet distances need 2,206 to 4,204 km/h on the flights of the review's table; the aircraft broadcast 813 to 1,016 km/h. Island round trips need at least 6,011 km/h on the sheet.</td></tr></tbody></table>
<p><b>Conditions for falsifiability checked:</b> 1 to 2. None is met. <b>H₁ cannot be true.</b></p></div>
<div class="box"><h3>The same numbers in this data set</h3>
<p>Flights: <b>{len(D['flights'])}</b>; crossing the 180° line: <b>{n180}</b>. Globe speed / cruise GS: {min(gr):.3f} to {max(gr):.3f} (median {med(gr):.4f}); sheet speed / cruise GS: {min(sr):.3f} to {max(sr):.3f} (median {med(sr):.3f}).
The twelve flights of the review's table (<a href="#" onclick="document.getElementById('fnamed').checked=true;document.getElementById('fnamed').onchange();location.hash='flight-{named[0]['id'][7:]}';return false;">show in the flight list</a>): sheet speed {f1(named[0]['sheet_airports_kmh'])} to {f1(named[-1]['sheet_airports_kmh'])} km/h; broadcast cruise GS {f1(min(f['gs_cruise_median_kmh'] for f in named))} to {f1(max(f['gs_cruise_median_kmh'] for f in named))} km/h.
The island round trips are not part of this flight set (follow-up review, claim 3.3).</p>
<p>Review pages: <button class="btn view" data-shot="pdf_followup_p15">View p. 15</button><button class="btn view" data-shot="pdf_followup_p16">View p. 16</button><button class="btn view" data-shot="pdf_followup_p18">View p. 18</button></p></div>
</section>"""

# ---------------------------------------------------------------- coverage numbers (all from the flight data)
FS = D["flights"]; NF = len(FS)
smed = lambda a: statistics.median(a)
hm = lambda mins: f"{int(round(mins)) // 60} h {int(round(mins)) % 60:02d} min"
fo = [f["first_fix_km_from_origin"] for f in FS]; ld = [f["last_fix_km_from_destination"] for f in FS]
n_go = sum(f["origin_last_ground_report"] is not None for f in FS); n_gd = sum(f["destination_first_ground_report"] is not None for f in FS)
go_km = [f["origin_last_ground_report"]["km_from_airport"] for f in FS if f["origin_last_ground_report"]]
gd_km = [f["destination_first_ground_report"]["km_from_airport"] for f in FS if f["destination_first_ground_report"]]
n_eqgap = sum(f["equator_crossing_in_gap"] for f in FS); eqstep = [f["equator_crossing_step_s"] / 60 for f in FS]
recp = [f["recorded_pct"] for f in FS]; lgap = [f["longest_gap_min"] for f in FS]
n_fix = sum(len(f["fixes"]) for f in FS); n_mlat = sum(f["mlat_fixes"] for f in FS); n_ocean = sum(f["oceanic_fixes"] for f in FS)
n_tk_est = sum(f["takeoff"]["kind"] == "estimated" for f in FS); n_ld_est = sum(f["landing"]["kind"] == "estimated" for f in FS)
REAS = [f for f in FS if f["airport_reassigned"]]
# radio horizon (computed): d = sqrt(2 k a h1) + sqrt(2 k a h2), a = 6,371 km
HOR = {k: (math.sqrt(2 * k * 6371000 * 11000) + math.sqrt(2 * k * 6371000 * 10)) / 1000 for k in (1, 4 / 3)}
# fixes more than 500 km from both airports: over land (inside a Natural Earth outline) or over sea (nearest land outline)
_L = json.loads((FL / "data" / "land.json").read_text()); _rings = []; _pts = []; _nm = []
for ni, enc in _L["rings"]:
    x, y = enc[0], enc[1]; r = [(x / 1000, y / 1000)]
    for i in range(2, len(enc), 2):
        x += enc[i]; y += enc[i + 1]; r.append((x / 1000, y / 1000))
    a = np.array(r); _rings.append((ni, MPath(a), a[:, 0].min(), a[:, 0].max(), a[:, 1].min(), a[:, 1].max()))
    _pts += [(la, lo) for lo, la in r]; _nm += [ni] * len(r)
COLF = {c["name"]: i for i, c in enumerate(D["_fix_columns"])}
from pyproj import Geod
_G = Geod(ellps="WGS84")
def _ocean(f):
    X = np.array([(p[COLF["lat_deg"]], p[COLF["lon_deg"]]) for p in f["fixes"]]); A, B = f["airport_origin"], f["airport_destination"]
    dA = _G.inv(X[:, 1], X[:, 0], np.full(len(X), A["lon"]), np.full(len(X), A["lat"]))[2] / 1000; dB = _G.inv(X[:, 1], X[:, 0], np.full(len(X), B["lon"]), np.full(len(X), B["lat"]))[2] / 1000
    return X[(dA > 500) & (dB > 500)][:, ::-1]
oc = np.concatenate([_ocean(f) for f in FS])
assert len(oc) == n_ocean
onl = np.zeros(len(oc), bool)
for ni, _rp, x0, x1, y0, y1 in _rings:
    m = (oc[:, 0] >= x0) & (oc[:, 0] <= x1) & (oc[:, 1] >= y0) & (oc[:, 1] <= y1) & ~onl
    if m.any():
        k = np.where(m)[0]; onl[k[_rp.contains_points(oc[k])]] = True
uv = lambda la, lo: np.c_[np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]
_P = np.radians(np.array(_pts)); sea = oc[~onl]; _Q = np.radians(sea)
dd, ii = cKDTree(uv(_P[:, 0], _P[:, 1])).query(uv(_Q[:, 1], _Q[:, 0])); sea_km = 2 * np.arcsin(dd / 2) * 6371
GROUPS = [("the Hawaiian Islands", r"^(Hawai‘i|O‘ahu|Kaua‘i|Ni‘ihau|Moloka‘i|Läna‘i|Maui|Nihoa|Kaho‘olawe),"), ("the Channel Islands of California", r"^Channel Islands, United States"),
          ("Fraser Island", r"^Fraser I\.,"), ("the Coral Sea Islands", r"^Coral Sea Islands"), ("New Caledonia", r"New Caledonia"), ("the Kermadec Islands", r"^Kermadec Islands"),
          ("the Australian mainland", r"^Australia$"), ("the New Zealand mainland", r"^New Zealand$"), ("the North American mainland", r"^(United States of America|Mexico|Canada)$")]
import re
gcount = collections.Counter()
for j in ii:
    n = _L["names"][_nm[j]]; g = next((t for t, rx in GROUPS if re.search(rx, n)), n); gcount[g] += 1
isl_txt = ", ".join(f"{g} ({c:,})" for g, c in gcount.most_common())

# ---------------------------------------------------------------- how this was computed
hr = wf["airborne_min"] / 60
how_html = f"""<section>
<h2>How this was computed</h2>
<p>Colour and labels: <span class="me">measured</span> values come from the ADS-B archive records; <span class="co">globe</span> values are computed on the WGS84 ellipsoid; <span class="sh">sheet</span> values are computed on the presenter's sheet.</p>
<h3>1. Flights and fixes</h3>
<p>A fix is one airborne position report in the archive record (trace entry) of one aircraft. The record is split into flights at a ground report, a callsign change, a gap over 14 h, or a gap over 30 min whose implied speed is under 400 km/h. A flight is kept when its first and last airborne fixes are within 60 km of two named airports on opposite sides of the equator, and the line through its fixes (gaps joined by a great circle) crosses the equator between 90° E and 90° W. The airborne time is the last airborne report time minus the first airborne report time.</p>
<p>These two reports are not the gate times and not always the wheels-off and touchdown times. The first airborne report is at a median {smed(fo)} km (max {max(fo)} km) from the origin airport, the last airborne report at a median {smed(ld)} km (max {max(ld)} km) from the destination. Gate (scheduled) departure and arrival times are not part of the ADS-B data and are not used.</p>
<p>Ground reports: the report just before the first airborne report is kept as the last ground report at the origin when its altitude field is "ground" and it is within 60 km of the origin ({n_go} of {NF} flights; median {smed(go_km)} km, max {max(go_km)} km from the airport). The report just after the last airborne report is kept the same way as the first ground report at the destination ({n_gd} of {NF}; median {smed(gd_km)} km, max {max(gd_km)} km). Where no such report is in the archive record, the table says "not in archive", or "takeoff (landing) not recorded" with the distance and altitude of the first (last) airborne report when that report is above 1,000 ft.</p>
<p>Takeoff and landing columns: the first (last) airborne report time when a ground report is next to it or it is at or below 1,000 ft. Otherwise <b>estimated</b>: t = t<sub>report</sub> − (h<sub>report</sub> − h<sub>field</sub>) / v<sub>z</sub> for takeoff (+ for landing), with h<sub>report</sub> the barometric altitude of the report (ft), h<sub>field</sub> the OurAirports field elevation (ft) and v<sub>z</sub> the median broadcast vertical rate (trace entry [7], ft/min) of the airborne reports within 120 s of that report; no estimate if v<sub>z</sub> is under 300 ft/min. Estimated: {n_tk_est} takeoffs, {n_ld_est} landings. Airborne time and every speed use the airborne reports, not these estimates.</p>
<p>Airport at each end: the airport of the flight record is checked against the aerodrome (OurAirports large, medium or small airport) nearest the low-altitude report at that end: the ground report, else the first (last) airborne report at or below 1,000 ft. Where that aerodrome is within 5 km and differs, it replaces the listed airport, and the airport distances, speeds and ratios of the flight are computed again ({len(REAS)} flight{"s" if len(REAS) != 1 else ""}: {"; ".join(f"{e(f['callsign'])} {f['date_utc']}, {f['airport_reassigned']['c3_flights_values']['route']} to {f['route']}" for f in REAS)}; the replaced values are in the JSON field airport_reassigned).</p>
<p>Recorded and not recorded: two consecutive airborne reports 10 min (600 s) apart or less form a recorded stretch; a longer step is a gap with no reports in between. Recorded % = sum of the steps of 600 s or less / airborne time × 100 (range {min(recp)} to {max(recp)} %, median {smed(recp)} %). On the maps the recorded stretches are the bright bands; a gap is a thin dashed connector between the two real reports either side, labelled with its duration. The connector is not data. During playback the aircraft icon inside a gap is placed along the connector in proportion to time, for display only.</p>
<h3>2. Geodesic distance on the WGS84 ellipsoid</h3>
<div class="eq">d<sub>globe</sub> = s<sub>12</sub>(φ<sub>1</sub>, λ<sub>1</sub>, φ<sub>2</sub>, λ<sub>2</sub>; a, f)</div>
<ul class="vars"><li>d<sub>globe</sub>: length of the shortest path on the ellipsoid between the two points, km.</li>
<li>φ, λ: geodetic latitude and longitude, degrees (WGS84, as broadcast; airports from OurAirports).</li>
<li>a = 6,378,137 m: equatorial radius; f = 1/298.257223563: flattening (WGS84).</li>
<li>s<sub>12</sub>: solution of the inverse geodesic problem by Karney (2013), as implemented in pyproj.Geod(ellps="WGS84").inv.</li></ul>
<h3>3. Distance on the presenter's sheet</h3>
<div class="eq">d<sub>sheet</sub> = √((x<sub>A</sub> − x<sub>B</sub>)² + (y<sub>A</sub> − y<sub>B</sub>)²), &nbsp; (x, y) = proj(φ, λ)</div>
<div class="eq">i = φ + 90, j = λ + 180, i₀ = ⌊i⌋, j₀ = ⌊j⌋, u = i − i₀, w = j − j₀<br>
x = (1 − u)[(1 − w)X<sub>i₀,j₀</sub> + wX<sub>i₀,j₀+1</sub>] + u[(1 − w)X<sub>i₀+1,j₀</sub> + wX<sub>i₀+1,j₀+1</sub>] &nbsp; (y the same with Y)</div>
<ul class="vars"><li>d<sub>sheet</sub>: straight-line distance between two points on the sheet, km at the map's own scale.</li>
<li>proj: bilinear lookup in the digitised grid X, Y (km) of the presenter's map scan, one node per degree of latitude and longitude; for −1° &lt; φ &lt; 0° the upper row is the south side of the equator tear. Main review, section 1.4.</li>
<li>Along the fixes, d<sub>sheet</sub> of a flight is the sum of the straight lines between proj() of consecutive fixes.</li></ul>
<p>Sources of the sheet: <button class="btn view" data-shot="pdf_main_p4">View main review 1.4</button><button class="btn view" data-shot="presenter_map_scan">View map scan</button><button class="btn view" data-shot="presenter_sheet_review_fig">View sheet figure</button>
The presenter on the coordinates of the map: {qhtml(SHEETQ, "Speaker: the presenter.")}</p>
<h3>4. Speed over the measured time</h3>
<div class="eq">v = d / Δt</div>
<ul class="vars"><li>v: average speed that the distance needs, km/h.</li><li>d: d<sub>globe</sub> or d<sub>sheet</sub>, km (airport to airport, or between two consecutive fixes).</li>
<li>Δt: measured time, h (airborne time of the flight, or time between two consecutive fixes).</li></ul>
<h3>5. Broadcast ground speed and the ratio</h3>
<div class="eq">v<sub>GS</sub> = 1.852 × median(gs<sub>kt</sub> of fixes at or above 25,000 ft), &nbsp; r = v / v<sub>GS</sub></div>
<ul class="vars"><li>gs<sub>kt</sub>: ground speed broadcast by the aircraft, knots (trace entry [4]); 1 kt = 1.852 km/h.</li>
<li>r: ratio of the speed a distance needs to the aircraft's broadcast cruise ground speed (globe / GS and sheet / GS in the tables).</li>
<li>GS mean: mean of gs<sub>kt</sub> over all fixes with a ground speed, × 1.852. GS max: largest gs<sub>kt</sub>, × 1.852.</li></ul>
<h3>6. Equator crossing</h3>
<p>For the two consecutive fixes either side of the equator, p = (φ<sub>1</sub>, λ<sub>1</sub>) and q = (φ<sub>2</sub>, λ<sub>2</sub>), with unit vectors v<sub>1</sub>, v<sub>2</sub>: k = z<sub>1</sub> / (z<sub>1</sub> − z<sub>2</sub>), v = v<sub>1</sub> + k(v<sub>2</sub> − v<sub>1</sub>), longitude = atan2(v<sub>y</sub>, v<sub>x</sub>). The crossing time is t<sub>1</sub> + (t<sub>2</sub> − t<sub>1</sub>) × angle(v<sub>1</sub>, v) / angle(v<sub>1</sub>, v<sub>2</sub>). This longitude and time are <b>computed</b>: they assume the aircraft followed the great circle between the two reports at a constant rate. For {n_eqgap} of {NF} flights the two reports are more than 10 min apart, so the crossing lies inside a gap with no reports (step median {hm(smed(eqstep))}, range {hm(min(eqstep))} to {hm(max(eqstep))}); the JSON gives the step for each flight (equator_crossing_step_s, equator_crossing_in_gap).</p>
<h3 id="worked1">7. Worked example 1: one flight, airport to airport</h3>
<p>{e(wf['callsign'])} ({wf['icao_hex']}, {e(wf['registration'] or '')}), {wf['route']}, {wf['date_utc']}: first airborne report {wf['first_fix_utc']}, last airborne report {wf['last_fix_utc']}; airborne <span class="me">{f1(wf['airborne_min'])} min</span> = {hr:.3f} h (measured).</p>
<div class="eq">globe: v = {f1(wf['globe_airports_km'])} km / {hr:.3f} h = {f1(wf['globe_airports_km'] / hr)} km/h<br>sheet: v = {f1(wf['sheet_airports_km'])} km / {hr:.3f} h = {f1(wf['sheet_airports_km'] / hr)} km/h<br>
broadcast cruise GS = {f1(wf['gs_cruise_median_kmh'])} km/h (median of {wf['gs_cruise_reports']} fixes, measured); r<sub>globe</sub> = {wf['globe_ratio']:.3f}, r<sub>sheet</sub> = {wf['sheet_ratio']:.3f}</div>
<p>Airports (OurAirports): {wf['airport_origin']['iata']} {wf['airport_origin']['lat']}, {wf['airport_origin']['lon']}; {wf['airport_destination']['iata']} {wf['airport_destination']['lat']}, {wf['airport_destination']['lon']}. Sheet points: {wf['sheet_airports_xy_km'][0]} and {wf['sheet_airports_xy_km'][1]} km.</p>
<h3 id="worked2">8. Worked example 2: one pair of consecutive fixes</h3>
<p>{e(wf['callsign'])}, {wf['date_utc']}: fixes trace[{c(pa, 'trace_index')}] and trace[{c(pb, 'trace_index')}] of the archive record (<a href="#{WF}&pos={(c(pb, 't_unix_s') - c(X[0], 't_unix_s')) / (c(X[-1], 't_unix_s') - c(X[0], 't_unix_s')):.5f}">show on the views</a>; <button class="btn view" data-shot="raw_record_anz10">View the raw lines</button>).</p>
<table><thead><tr><th class="l">Fix</th><th>UTC</th><th>lat<span class="u">deg</span></th><th>lon<span class="u">deg</span></th><th>alt<span class="u">ft</span></th><th>gs<span class="u">kt</span></th><th>gs<span class="u">km/h</span></th><th>sheet x<span class="u">km</span></th><th>sheet y<span class="u">km</span></th></tr></thead><tbody>
{''.join(f"<tr><td class='l'>trace[{c(p, 'trace_index')}]</td><td class='me'>{c(p, 't_unix_s')} ({tclock(c(p, 't_unix_s'))})</td><td class='me'>{c(p, 'lat_deg')}</td><td class='me'>{c(p, 'lon_deg')}</td><td class='me'>{c(p, 'alt_baro_ft')}</td><td class='me'>{c(p, 'gs_kt')}</td><td class='me'>{c(p, 'gs_kmh')}</td><td class='sh'>{xy[0]:.3f}</td><td class='sh'>{xy[1]:.3f}</td></tr>" for p, xy in ((pa, xa), (pb, xb)))}</tbody></table>
<div class="eq">Δt = {c(pb, 't_unix_s')} − {c(pa, 't_unix_s')} = {c(pb, 'step_dt_s')} s = {c(pb, 'step_dt_s') / 3600:.6f} h<br>
globe: d = {c(pb, 'step_globe_km')} km, v = {c(pb, 'step_globe_km')} / {c(pb, 'step_dt_s') / 3600:.6f} = {c(pb, 'step_globe_kmh')} km/h<br>
sheet: d = √(({xb[0]:.3f} − ({xa[0]:.3f}))² + ({xb[1]:.3f} − ({xa[1]:.3f}))²) = {c(pb, 'step_sheet_km')} km, v = {c(pb, 'step_sheet_km')} / {c(pb, 'step_dt_s') / 3600:.6f} = {c(pb, 'step_sheet_kmh')} km/h<br>
broadcast at the second fix: {c(pb, 'gs_kt')} kt × 1.852 = {c(pb, 'gs_kmh')} km/h</div>
<p class="muted">Sheet points to 0.001 km from proj(); the JSON stores them to 0.1 km.</p>
</section>"""

# ---------------------------------------------------------------- data sources
src = D["_sources"]; A = src[0]
rel_rows = "".join(f"<tr><td class='l'><a href='{r['release_url']}' target='_blank' rel='noopener'>{r['tag']}</a></td><td class='l'>{a['name'][-6:]}</td><td>{a['size_bytes']:,}</td><td class='l'><code>{a['sha256']}</code></td>"
                   f"<td class='l'><code>{next(p['sha256_computed'] for p in MEM[r['day']]['parts'] if p['url'] == a['download_url'])}</code></td><td class='l'><a href='{a['download_url']}'>download</a></td>"
                   f"<td><button class='btn view' data-shot='release_{r['day'].replace('-', '.')}'>View</button></td></tr>"
                   for r in A["releases"] for a in r["assets"] if a["name"].endswith((".aa", ".ab")))
file_rows = "".join(f"<tr><td class='l'><a href='{x['path']}' download>{x['path'][9:]}</a></td><td class='l'>{x['archive_member']}</td><td>{x['archive_member_offset_bytes']:,}</td><td>{x['size_bytes']:,}</td><td class='l'><code>{x['sha256']}</code></td></tr>" for x in A["files"])
tar = FL / "data" / "flights_adsb_raw.tar"
import hashlib
tar_sha = hashlib.sha256(tar.read_bytes()).hexdigest()
json_sha = hashlib.sha256((FL / "flights_adsb_data.json").read_bytes()).hexdigest()
REF = [
    ("adsb.lol. (2026). <i>globe_history_2026: daily readsb archives, 29 November to 2 December 2026</i> [Data set]. GitHub. ODbL 1.0. <a href='https://github.com/adsblol/globe_history_2026'>https://github.com/adsblol/globe_history_2026</a> (archives streamed 3 December 2026; checked 13 December 2026)",
     ["adsblol_repo", "release_2026.11.29", "release_2026.11.30", "release_2026.12.01", "release_2026.12.02", "raw_record_anz10", "archive_check_20261129"]),
    ("OurAirports. (2026). <i>airports.csv</i> [Data set]. Public domain. <a href='https://davidmegginson.github.io/ourairports-data/airports.csv'>https://davidmegginson.github.io/ourairports-data/airports.csv</a> (accessed 2 December 2026)", ["ourairports", "airports_lines"]),
    ("Karney, C. F. F. (2013). Algorithms for geodesics. <i>Journal of Geodesy, 87</i>(1), 43–55. <a href='https://doi.org/10.1007/s00190-012-0578-z'>https://doi.org/10.1007/s00190-012-0578-z</a>", ["karney"]),
    (e(src[2]["citation"][1]).replace("https://pyproj4.github.io/pyproj/", "<a href='https://pyproj4.github.io/pyproj/'>https://pyproj4.github.io/pyproj/</a>"), ["pyproj_geod"]),
    ("ITU-R. (2017). <i>Recommendation ITU-R P.834-9: Effects of tropospheric refraction on radiowave propagation</i>. International Telecommunication Union. <a href='https://www.itu.int/rec/R-REC-P.834'>https://www.itu.int/rec/R-REC-P.834</a>", []),
    ("National Imagery and Mapping Agency. (2000). <i>Department of Defense World Geodetic System 1984: Its definition and relationships with local geodetic systems</i> (NIMA TR8350.2, 3rd ed., amendment 1). <a href='https://earth-info.nga.mil/'>https://earth-info.nga.mil/</a>", []),
    ("Aether Cosmology Research Group. (2026). <i>A measurement review of the dual-pole flat Earth model's key claims</i> [Review, 11 December 2026], section 1.4, Distances on the presenter's sheet. <a href='https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Review.pdf'>https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Review.pdf</a>", ["pdf_main_p4", "presenter_map_scan", "presenter_sheet_review_fig"]),
    ("Aether Cosmology Research Group. (2026). <i>Dual-pole model: Follow-up claim tests</i> [Review], claim 3. <a href='https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Followup.pdf'>https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Followup.pdf</a>", ["pdf_followup_p15", "pdf_followup_p16", "pdf_followup_p18"]),
    ("<i>I talk with E One about satellites and the ISS transits over a dual pole FE... (part 1)</i> [Video]. (2026, October 27). YouTube. <a href='https://www.youtube.com/watch?v=qYaNg4izRtc&t=424s'>https://www.youtube.com/watch?v=qYaNg4izRtc</a>", ["youtube_s9"]),
    ("New Perspective. (2026, December 13). <i>Dual Pole Friday Night: “Model” Misinterpretations, Nuh-uhs/Hate, Star Trails, Distances &amp; Pac Man</i> [Video]. YouTube. <a href='https://www.youtube.com/watch?v=foIN7Sh8Lvc&t=4341s'>https://www.youtube.com/watch?v=foIN7Sh8Lvc</a>", ["youtube_fn"]),
]
LABEL = {"adsblol_repo": "repository", "release_2026.11.29": "release 29 Nov", "release_2026.11.30": "release 30 Nov", "release_2026.12.01": "release 1 Dec",
         "release_2026.12.02": "release 2 Dec", "raw_record_anz10": "raw record (ANZ10)", "archive_check_20261129": "archive check (29 Nov)",
         "ourairports": "download page", "airports_lines": "lines used", "karney": "article page", "pyproj_geod": "Geod docs",
         "pdf_main_p4": "section 1.4", "presenter_map_scan": "map scan", "presenter_sheet_review_fig": "sheet figure",
         "pdf_followup_p15": "PDF p. 15 (claim, H)", "pdf_followup_p16": "PDF p. 16 (tables)", "pdf_followup_p18": "PDF p. 18 (outcome)",
         "youtube_s9": "video at 7:04", "youtube_fn": "video at 1:12:21"}
ref_html = "".join(f"<li>{t} {''.join(f'<button class=\"btn view\" data-shot=\"{s}\">View {LABEL[s]}</button>' for s in sh)}</li>" for t, sh in REF)
pre_html = f"""<div class="box"><h3>Where the data comes from and what is recorded</h3>
<p><b>Source.</b> The data comes from adsb.lol, a community network of volunteer receivers. Each receiver is a 1090 MHz antenna and a software-defined radio receiver, often on a small computer. The receivers share what they receive. adsb.lol is not an official aviation-authority or airline data set. adsb.lol publishes the data of each day as an open archive on GitHub under the Open Database License (ODbL) 1.0 (adsb.lol, 2026). The {NF} flights on this page come from the archives of 29 November to 2 December 2026. The sha256 value of each archive part was checked against the value that GitHub publishes (table below).</p>
<p><b>What is recorded.</b> Each aircraft broadcasts its own position: its GNSS latitude and longitude, barometric and geometric altitude, ground speed, track and callsign, about once per second. The receivers record these broadcasts. Positions computed by ground receivers from arrival times (multilateration): {n_mlat:,} of the {n_fix:,} fixes.</p>
<p><b>Where reports stop.</b> Reception needs a line of sight from the aircraft to a receiver. Line-of-sight distance (computed): d = √(2kah<sub>1</sub>) + √(2kah<sub>2</sub>), with a = 6,371 km and the heights h in metres. With k = 1 this is d ≈ 3.57(√h<sub>1</sub> + √h<sub>2</sub>) km; with the effective Earth radius factor k = 4/3 of the standard atmosphere (ITU-R, 2017) it is d ≈ 4.12(√h<sub>1</sub> + √h<sub>2</sub>) km. For an aircraft at 11,000 m and a ground antenna at 10 m: <b>{HOR[1]:,.0f} km</b> (k = 1) and <b>{HOR[4/3]:,.0f} km</b> (k = 4/3). Over open ocean with no receiver in range there are no reports. Longest gap per flight: median {hm(smed(lgap))} (range {hm(min(lgap))} to {hm(max(lgap))}).</p>
<p>Fixes more than 500 km from both airports of their flight: {n_ocean:,}. Of these, {int(onl.sum()):,} are over land (inside a Natural Earth land outline) and {len(sea):,} are over sea. Nearest land to the fixes over sea (Natural Earth outlines; fixes per land): {isl_txt}. Distance from these fixes to the nearest land: median {smed(sea_km.tolist()):,.0f} km, max {sea_km.max():,.0f} km (computed). The archive does not give the receiver of each report.</p>
<p><b>What is computed and what is drawn.</b> Every distance, time and speed in the tables comes from recorded reports. The equator crossing longitude and time are computed: the great circle between the last report on one side of the equator and the first report on the other side meets latitude 0 at the crossing longitude, and the time is interpolated along that arc in proportion to its length (How this was computed, 6). On the maps the dashed connector joins two recorded reports and is not data. The moving aircraft icon inside a gap is placed along that connector in proportion to time, for display only.</p></div>"""
src_html = f"""<section>
<h2>Data sources</h2>
{pre_html}
<p><button class="btn dl" id="dljson">Download data (JSON)</button> flights_adsb_data.json, {(FL / 'flights_adsb_data.json').stat().st_size / 1e6:.1f} MB, sha256 <code>{json_sha}</code>. Fields: _about, _fields, _fix_columns, _sources, _reproduce, routes, flights (every fix).
Also next to this page: <a href="flights_adsb_data.json" download>flights_adsb_data.json</a>.</p>
<p><a class="btn dl" href="data/flights_adsb_raw.tar" download>Download raw data (tar)</a> flights_adsb_raw.tar, {tar.stat().st_size / 1e6:.1f} MB, sha256 <code>{tar_sha}</code>: the {len(A['files'])} archive records used, unchanged (gzip JSON), in the folder <a href="data/raw/">data/raw/</a>.</p>
<div class="box"><h3>Reproduce</h3><ol>
<li>For each day D of 2026.11.29, 2026.11.30, 2026.12.01, 2026.12.02, download the two parts and check them against the table below:
<pre class="code">B=https://github.com/adsblol/globe_history_2026/releases/download/vD-planes-readsb-prod-0/vD-planes-readsb-prod-0.tar
curl -LO $B.aa; curl -LO $B.ab; sha256sum vD-planes-readsb-prod-0.tar.a?</pre></li>
<li>Join the parts and take one record out of the tar; its sha256 equals the copy here:
<pre class="code">cat vD-planes-readsb-prod-0.tar.aa vD-planes-readsb-prod-0.tar.ab | tar -xf - ./traces/d1/trace_full_c820d1.json
sha256sum traces/d1/trace_full_c820d1.json      # 2026.11.29: {MEM['2026-11-29']['members']['trace_full_c820d1.json']['sha256']}</pre>
Or stream the joined parts through <a href="scripts/stream_filter.py">scripts/stream_filter.py</a> (as in <a href="scripts/run_days.sh">scripts/run_days.sh</a>), which keeps the Pacific records without storing the archive. <a href="scripts/verify_archive.py">scripts/verify_archive.py</a> streams a release and writes the part sha256, each record's tar member name, byte offset and sha256 (results: <a href="data/archive_members.json">data/archive_members.json</a>).</li>
<li>Select the flights with the follow-up script c3_flights.py (dual-pole repository, papers/followup/scripts/), then run <a href="scripts/build_data.py">scripts/build_data.py</a>, which rebuilds each flight from its raw record and checks every summary number against c3_flights.json, and <a href="scripts/build_page.py">scripts/build_page.py</a> for this page.</li></ol></div>
<h3>References</h3><ul class="refs">{ref_html}</ul>
<h3>Archive releases used</h3>
<div class="tblwrap"><table><thead><tr><th class="l">Release</th><th class="l">Part</th><th>Bytes</th><th class="l">sha256 published by GitHub</th><th class="l">sha256 computed while streaming (2026-12-13)</th><th class="l">URL</th><th></th></tr></thead><tbody>{rel_rows}</tbody></table></div>
<h3>Archive records used ({len(A['files'])})</h3>
<p>Each file is the tar member's bytes, unchanged (the archive stores the records gzip-compressed under the name .json; here the name ends in .json.gz). Byte offset: position of the member's data in the joined tar (.aa then .ab).</p>
<div class="tblwrap"><table><thead><tr><th class="l">File (data/raw/)</th><th class="l">Tar member</th><th>Byte offset</th><th>Bytes</th><th class="l">sha256 (file = tar member)</th></tr></thead><tbody>{file_rows}</tbody></table></div>
<p>Airport coordinates: OurAirports airports.csv saved 2026-12-02, {src[1]['saved_copy_size_bytes']:,} bytes, sha256 <code>{src[1]['saved_copy_sha256']}</code>; the lines used are in <a href="data/airports_used.csv">data/airports_used.csv</a>. The publisher updates the file; a new download can differ. No timetable data enters the numbers of this page.</p>
<p>Land outlines and names: Natural Earth 1:10m admin-0 countries, minor islands and geography regions (public domain), built by <a href="scripts/build_land.py">scripts/build_land.py</a> into <a href="data/land.json">data/land.json</a> (rings over 150 points thinned to 0.01°). Island group labels sit at the centre of their Natural Earth outlines; airport labels at the OurAirports coordinates.</p>
<p>Country borders: Natural Earth. (2022). <i>Admin 0 – Boundary lines, land</i> (ne_10m_admin_0_boundary_lines_land, version 5.1.0) [Data set]. https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-0-boundary-lines/ (public domain). Simplified to 0.02° (Douglas-Peucker) by <a href="scripts/build_borders.py">scripts/build_borders.py</a>; result: <a href="data/borders.json">data/borders.json</a>.</p>
<div id="selftest"></div>
</section>"""

# ---------------------------------------------------------------- assemble
pg = json.load(open(DOSS / "doris_sim" / "data" / "presenter_grid.json"))
r1 = lambda A: [[round(v, 1) for v in row] for row in A]
pgrid = dict(x=r1(pg["x_km"]), y=r1(pg["y_km"]), x0s=[round(v, 1) for v in pg["x0s_km"]], y0s=[round(v, 1) for v in pg["y0s_km"]])
land = (FL / "data" / "land.json").read_text()
borders = (FL / "data" / "borders.json").read_text()
data_text = (FL / "flights_adsb_data.json").read_text(encoding="utf-8")
assert "</" not in data_text
blocks = {"d-data": data_text, "d-pg": json.dumps(pgrid, separators=(",", ":")), "d-land": land, "d-borders": borders,
          "d-meta": json.dumps(META, ensure_ascii=False), "d-shots": json.dumps(shots)}
blk = "".join(f'<script type="application/json" id="{k}">{v.replace("</", "<\\/")}</script>\n' for k, v in blocks.items())
page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pacific Equator Flights (ADS-B)</title><style>{(H / 'page.css').read_text()}</style></head>
<body><div id="app">
<header id="top"><h1>Pacific equator flights: ADS-B, 29 Nov to 2 Dec 2026</h1><nav id="tabs"></nav></header>
<div id="banner"></div>
<main style="min-height:0;overflow:hidden">
<div class="view" id="v-flights">
 <div id="listwrap"><div id="filters"><label for="froute">Route</label><select id="froute"></select><label for="fdate">Date</label><select id="fdate"></select>
  <label for="fmodel" title="The flat map the flights are compared with: DP, the presenter's dual-pole sheet; AE, the one-pole flat disc with 111.195 km per degree north-south and each ring 2πR(90° − φ) around">Compare with</label><select id="fmodel"><option value="dp">DP: presenter's sheet</option><option value="ae">AE: flat disc</option></select><label for="fmin" id="fminlab">DP speed needed from</label><input id="fmin" type="number" step="100"><label for="fmax">to</label><input id="fmax" type="number" step="100"><span class="u">km/h</span>
  <label for="ftext">Callsign, hex</label><input id="ftext" type="text"><label for="fareas" title="Separate receiver areas that heard the flight: the departure coverage, each island in mid-ocean heard between two blind stretches, and the arrival coverage">Heard by</label><select id="fareas"><option value="0">any</option><option value="3">3 or more areas (an island in the middle)</option><option value="4">4 or more areas</option></select><label><input id="fnamed" type="checkbox"> review table only</label><span id="count"></span></div>
  <div id="tablewrap"><table id="ftab"><thead id="fhead"></thead><tbody id="fbody"></tbody></table></div></div>
 <div class="hgrip" id="g-list" title="Drag to resize"></div>
 <div id="panes">
  <div class="pane" id="pg"><canvas id="gcv"></canvas><div class="cap" id="gcap"></div><div class="readout" id="gro"></div>
   <div class="tip"></div><div class="leg"><span class="sw rec"></span>recorded (ADS-B reports)<span class="sw d" style="color:#aab2be"></span>no reports (connector between two real reports; not data, great circle)<span class="sw" style="background:#b58cff"></span>recorded, before the slider<span class="sw ac"></span>aircraft inside recorded data (reports under 10 min apart)<span class="sw acg"></span>aircraft in a gap (no reports for over 10 min; position not recorded)
   <span class="sw" style="background:#ff5050"></span>equator<span class="sw" style="background:rgba(255,170,40,.6);height:7px"></span>claim's zone (equator 90° E to 90° W through 180°, the area the presenter's claim covers)<span class="sw d" style="color:#ffd84a"></span>180° line
   <span class="sw land"></span>land (hover: name)<span class="sw bord"></span>borders. Drag: turn; wheel: zoom.</div></div>
  <div class="vgrip" id="g-1" title="Drag to resize"></div>
  <div class="pane" id="ps"><canvas id="scv"></canvas><div class="cap" id="scap"></div><div class="readout" id="sro"></div>
   <div class="tip"></div><div class="leg"><span class="sw rec"></span>recorded (ADS-B reports)<span class="sw d" style="color:#aab2be"></span>no reports (connector between two real reports; not data, straight on the sheet)<span class="sw" style="background:#b58cff"></span>recorded, before the slider<span class="sw ac"></span>aircraft inside recorded data (reports under 10 min apart)<span class="sw acg"></span>aircraft in a gap (no reports for over 10 min; position not recorded)
   <span class="sw" style="background:#ff5050"></span>equator<span class="sw" style="background:rgba(255,170,40,.6);height:7px"></span>claim's zone (equator 90° E to 90° W through 180°, the area the presenter's claim covers)<span class="sw d" style="color:#ffd84a"></span>180° line
   <span class="sw land"></span>land (hover: name)<span class="sw bord"></span>borders. Drag: pan; wheel: zoom.</div></div>
  <div class="vgrip" id="g-2" title="Drag to resize"></div>
  <div id="side"><div id="speedbox"><div id="speedhead"><b>Speed</b><span><span class="sw" style="background:#4fd1ff"></span>broadcast GS (measured)<span class="sw" style="background:#ff3fb4"></span>fix-to-fix, GE<span class="sw" style="background:#39ff14"></span><span id="sleg">fix-to-fix, DP</span></span><label><input type="checkbox" id="logtog" checked> log scale</label></div>
   <canvas id="speedcv"></canvas><div id="speedsum"></div></div>
   <div class="hgrip" id="g-side" title="Drag to resize"></div>
   <div id="rawbox"><div id="rawhead"></div><div id="rawwrap"><table id="rawtab"></table></div></div></div>
 </div>
 <footer id="time"><button id="play">▶ Play</button><span id="rates"></span><input type="range" id="scrub"><span id="clock"></span></footer>
</div>
<div class="view doc" id="v-routes"><section><h2>Route summary</h2><p>One row per route and direction (origin to destination). Click a row to list its flights. Ranges are over the flights of the route. Each row has the anchor #route-ORIG-DEST.</p>
 <div class="tblwrap" style="max-height:none"><table id="routetab"></table></div></section></div>
<div class="view doc" id="v-summary"></div>
<div class="view doc" id="v-claim">{claim_html}</div>
<div class="view doc" id="v-how">{how_html}</div>
<div class="view doc" id="v-sources">{src_html}</div>
</main></div>
<div id="lb"><div class="in"><div class="bar"><b id="lbt"></b><button class="btn" id="lbx">Close (Esc)</button></div><div class="imgwrap"><img id="lbimg" alt=""></div><div class="lcap" id="lbc"></div></div></div>
{blk}<script>{(H / 'page.js').read_text()}</script></body></html>"""
out = FL / "Pacific_Equator_Flights_ADSB.html"
page = page.replace("</body>", '<script src="../shared/claims_data.js"></script><script src="../shared/claim_panel.js" data-key="flights" data-tabbar="#tabs"></script>' + "</body>", 1)  # Claim and test panel (shared/)
out.write_text(page, encoding="utf-8")
shutil.rmtree(TMP, ignore_errors=True)
print(out.name, round(out.stat().st_size / 1e6, 2), "MB; worked fix", wi)
