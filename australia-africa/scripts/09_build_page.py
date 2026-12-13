"""Builds ../Australia_Africa_Size_Test.html (one self-contained file) from ../data/*.json and ../figs/*.png (made by 02 to 08),
and ../data/README.txt (every raw download with its URL and access date). Quote timestamps come from the word timings in the
video's caption file (sources/transcripts/20260130_O-JCeYxbzMs.en-orig.vtt). The build fails if any quoted video speech has no
timestamp link, or on a privacy, dash or banned-word hit."""
import base64, glob, html, io, re, sys
from PIL import Image
from common import *
E = html.escape
ACC = "11 December 2026"; VID = "O-JCeYxbzMs"
T1, DR, T2, T3, T4, T5, T6 = (J(n) for n in ("test1_areas.json", "test1_drawn.json", "test2_gnss.json", "test3_sun.json", "test4_doris.json", "test5_excess.json", "test6_vlbi.json"))
SRCJ = json.load(open(os.path.join(RAW, "sources.json")))

# ---------------------------------------------------------------- caption word timings
VTT = os.path.join(DOS, "sources", "transcripts", "20260130_O-JCeYxbzMs.en-orig.vtt")
norm = lambda w: re.sub(r"[^a-z0-9']", "", html.unescape(w).lower())
WORDS = []
cue = None
for ln in open(VTT, encoding="utf-8"):
    m = re.match(r"(\d\d):(\d\d):(\d\d)\.(\d+) -->", ln)
    if m:
        cue = int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + int(m.group(4)) / 1000; continue
    if "<c>" in ln and cue is not None:
        first = ln.split("<")[0]
        for w in first.split():
            if norm(w):
                WORDS.append((cue, norm(w)))
        for t, w in re.findall(r"<(\d\d:\d\d:\d\d\.\d+)><c>([^<]*)</c>", ln):
            h, mi, s = t.split(":")
            for ww in w.split():
                if norm(ww):
                    WORDS.append((int(h) * 3600 + int(mi) * 60 + float(s), norm(ww)))


def start_of(phrase, after=0):
    p = [norm(w) for w in phrase.split() if norm(w)][:6]
    for i in range(len(WORDS) - len(p)):
        if WORDS[i][0] >= after and all(WORDS[i + k][1] == p[k] for k in range(len(p))):
            return int(WORDS[i][0])
    sys.exit("phrase not found in captions: " + phrase)


def ts(sec):
    return f'<a class=ts href="https://www.youtube.com/watch?v={VID}&amp;t={sec}s">[{sec // 60}:{sec % 60:02d}]</a>'


def say(who, text, after=2400):
    return f'<p class=sp><b>{who}:</b> "{E(text)}" {ts(start_of(text, after))}</p>'


def qblock(parts):
    return "<blockquote>" + "".join(say(*p) for p in parts) + "</blockquote>"


# ---------------------------------------------------------------- figures and helpers
def b64(path, w=1500):
    im = Image.open(path).convert("RGB")
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=84)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def fig(name, cap, w=1500):
    return f'<figure><img src="{b64(os.path.join(FIGS, name), w)}"><figcaption>{cap}</figcaption></figure>'


LABEL = {"FALSE": "Failed to falsify H₀", "TRUE": "H₀ falsified"}


def badge(v):
    return f'<span class="badge {"bt" if v == "TRUE" else "bf"}">{LABEL.get(v, v)}</span>'


def table(head, rows):
    return '<div class=tw><table class=sum><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table></div>"


def grid(rows):
    """# | Presenter's words | H1 | H0 | Outcome | Reason, one row per statement."""
    head = "".join(f"<th>{h}</th>" for h in ("#", "Presenter's words", "H₁", "H₀", "Outcome", "Reason"))
    body = "".join(f'<tr><td>{i}</td><td>{words(a)}</td><td>{E(HYP[a][0])}</td><td>{E(HYP[a][1])}</td><td>{badge(v)}</td><td>{r}</td></tr>'
                   for i, (a, v, r) in enumerate(rows, 1))
    return f'<div class=tw><table class=grid><tr>{head}</tr>{body}</table></div>'


def concl(rows, text):
    return f'<div class=concl><h4>Outcome</h4>{grid(rows)}<p>{text}</p></div>'


M = lambda x: f"{x / 1e6:,.2f} million km²"
km = lambda x, d=0: f"{x:,.{d}f} km"
S1 = "Australia's width is about Africa's"; S2 = "Distances on his map are a fixed multiple of real ones"; S3 = "Measurements work out except in the anomalous areas"
# classical Popperian framing: H1 the statement is true, H0 the statement is false; each test lists the results that would falsify H0
HYP = {
    S1: ("Australia's east-west width is about Africa's.", "Australia's east-west width is not about Africa's.",
         ["Measured east-west widths of the two continents (GNSS baselines, longitude from the Sun's timing) within 10% of each other."]),
    S2: ("A distance on the presenter's map is one fixed multiple k of the real distance.", "A distance on the presenter's map is not one fixed multiple of the real distance.",
         ["One value of k (sheet distance ÷ measured distance) for every measured station pair, within the measurement spread.",
          "An Africa ÷ Australia area ratio on the sheet equal to the measured ratio (one fixed k keeps the ratio).",
          "One satellite speed on the sheet for every DORIS and laser segment across both continents.",
          "Triangle angle sums of 180° from the measured surveys across both continents (one fixed k keeps every angle)."]),
    S3: ("Measurements on the presenter's map work out except in the anomalous areas.", "Measurements on the presenter's map do not work out outside the anomalous areas.",
         ["Sheet distances that match the measured GNSS, VLBI and survey distances across Australia and Africa, which lie outside the anomalous areas.",
          "One satellite speed on the sheet across each continent, equal to the measured speed."]),
}


# the presenter's words for each statement, with the caption time where they start
WORDS_OF = {
    S1: ("maybe the width is the same, but not the the actual square footage area size of it", 2520),
    S2: ("of course. Yes, except for one little", 2550),
    S3: ("the the measurements all work out perfectly as far as um if you're in the northern hemisphere and you're crossing over into the southern hemisphere, as long as you don't go into those anomalous areas", 2560),
}


def words(s):
    q, after = WORDS_OF[s]
    return f'"{E(q)}" {ts(start_of(q, after))}'


def hpair(s):
    h1, h0, _ = HYP[s]
    return f"<b>H₁:</b> {E(h1)}<br><b>H₀:</b> {E(h0)}"


def hyp_blocks():
    out = ""
    for s, (h1, h0, conds) in HYP.items():
        out += (f'<div class=hyp><h3>Statement: {E(s)}</h3><h4>Hypotheses</h4><p><b>H₁:</b> {E(h1)}</p><p><b>H₀:</b> {E(h0)}</p>'
                f'<h4>Conditions for falsifiability of H₀</h4><p>H₀ is falsified if the measurements show:</p><ol>'
                + "".join(f"<li>{E(c)}</li>" for c in conds) + "</ol></div>")
    return out

# ---------------------------------------------------------------- numbers
A, S = T1["globe"], T1["sheet"]; BD = T1["bounds"]; W = T1["widths"]; K = T1["k"]
PUB_AUS, PUB_AFR = 7_688_287, 30_365_000; PUB_RATIO = PUB_AFR / PUB_AUS
kA_area = math.sqrt(S["aus"] / A["aus"]); kF_area = math.sqrt(S["afr"] / A["afr"])
kA_draw = math.sqrt(DR["aus"]["km2_centre"] / A["aus"]); kF_draw = math.sqrt(DR["afr"]["km2_centre"] / A["afr"])
PA_, PF_ = T1["poly_aus"], T1["poly_afr"]
allk = [p["k"] for p in T1["pairs_aus"] + T1["pairs_afr"]]
NM = lambda c: E(T1["stations"].get(c, {}).get("name", c))

# ---------------------------------------------------------------- statements
anc = 2480
quotes = f"""
<section id="statements"><h2>1. The statements</h2>
<p>Video: <i>E One Visits EA (Prt 4)</i>, New Perspective, 30 January 2026. The captions do not name the speakers; the host who asks is Tony. Each link opens the video at the moment the words start.</p>
<h3 id="q0">Context: the test he accepts</h3>
{qblock([("Host (Tony)", "it shows that if you are on plus one uh degree latitude and minus one degree latitude, you know, and around Africa, you're very close to each other, but then you get as far as apart as you can when you get to the international date line. Is that accurate or no?", 2455),
         ("Presenter", "Yes. as far as the separation from the north and the south at hemispheres or quadrants, whatever you're talking about, uh, one north and one south, as you get to the international day, you're going to be very far away from each other. Yes.", 2470),
         ("Host (Tony)", "And so if we could show that that's not the case, then that would falsify that map.", 2490),
         ("Presenter", "Oh, yeah, for sure.", 2490)])}
<h3 id="q1">Statement 1: the size of Australia and Africa</h3>
{qblock([("Host (Tony)", "And on that map it shows that Australia is about the size of Africa. What would you say to that?", 2500),
         ("Presenter", "Australia is the size of Africa. What do you mean by that?", 2510),
         ("Presenter", "Uh, it shouldn't be the I don't think it should be the same size as Africa. Uh, maybe the width is the same, but not the the actual square footage area size of it. No, not even close.", 2520)])}
<h3 id="q2">Statement 2: a distance on his map is a multiple of the real distance</h3>
{qblock([("Host (Tony)", "if your if your map is accurate, do you accept that if you measure a distance on your map between two points, that should be um some multiple of the real world different distance", 2530),
         ("Presenter", "of course. Yes, except for one little", 2550)])}
<h3 id="q3">Statement 3: the exception, the anomalous areas</h3>
{qblock([("Presenter", "the the measurements all work out perfectly as far as um if you're in the northern hemisphere and you're crossing over into the southern hemisphere, as long as you don't go into those anomalous areas that I'm talking about, like what we're talking about the uh furthest west along the celestial equator and the furthest east along the celestial equator.", 2560),
         ("Presenter", "when you cross over that area and you're doing your measurements, that's where we have uh the problems", 2575),
         ("Presenter", "But the problem is is that even the ball has that problem when you transfer in those areas. I'm not saying that they have exact measurement problems. They have timing problems.", 2590),
         ("Presenter", "So when you when you get on a boat and you're like from the French Polynesians um and you traverse from the southern uh area to the top along those anomalous areas, you do have problems with with measurements.", 2600)])}
<p class=m>His named zone: the equator near the 180° line, with Tonga, French Polynesia, Jarvis and Kiribati. That zone is tested on the <a href="../claim-tests/Dual_Pole_Claim_Tests.html#claim4">claim-tests page, claim 4</a>.</p>
{hyp_blocks()}
</section>"""

# ---------------------------------------------------------------- the contradiction (lead)
lead = f"""
<section id="contradiction"><h2>2. The two answers side by side</h2>
<div class=key>
<p><b>Line 1.</b> He agrees that every distance on his map is a fixed multiple k of the real distance ("of course. Yes" {ts(start_of("of course. Yes, except", 2550))}). Then every area on his map is k² times the real area, and every ratio of two areas is the same on his map as in the real world.</p>
<p><b>Line 2.</b> Africa is {A["ratio"]:.2f} times Australia in the real world ({PUB_RATIO:.2f} from the published areas). He agrees the real sizes are "not even close" {ts(start_of("No, not even close", 2525))}. On his map Africa is only <b class=rd>{DR["ratio"]["centre"]:.2f}</b> times Australia as he drew it, and <b class=rd>{S["ratio"]:.2f}</b> times with real outlines placed through his own grid.</p>
<p><b>So both answers cannot be true.</b> If the multiple is fixed, his map must show Africa {A["ratio"]:.2f} times Australia. It shows a different ratio, so the multiple is not fixed.</p>
</div>
{table(["Area", "Australia (mainland and Tasmania)", "Africa (continent)", "Africa ÷ Australia", "k implied (√ of map area ÷ real area)"], [
    ("Published (Geoscience Australia, 2026; Encyclopaedia Britannica, 2026)", f"{PUB_AUS:,} km² (with all islands)", f"{PUB_AFR:,} km²", f"<b class=gr>{PUB_RATIO:.2f}</b>", "real"),
    ("Computed from Natural Earth outlines, on the WGS84 ellipsoid", f"{A['aus']:,.0f} km²", f"{A['afr']:,.0f} km²", f"<b class=gr>{A['ratio']:.2f}</b>", "real"),
    ("A map with one fixed multiple k (his Line 1)", f"k² × {A['aus']:,.0f}", f"k² × {A['afr']:,.0f}", f"<b>{A['ratio']:.2f}</b>", "the same k for both"),
    ("His map as drawn (measured on his scan, line centre)", f"{DR['aus']['km2_centre']:,.0f} km²", f"{DR['afr']['km2_centre']:,.0f} km²", f"<b class=rd>{DR['ratio']['centre']:.2f}</b>", f"Australia {kA_draw:.2f}, Africa {kF_draw:.2f}"),
    ("Real outlines placed through his grid", f"{S['aus']:,.0f} km²", f"{S['afr']:,.0f} km²", f"<b class=rd>{S['ratio']:.2f}</b>", f"Australia {kA_area:.2f}, Africa {kF_area:.2f}")])}
<p><b>Where the two continents lie.</b> His exception is the zone at the far west and far east of the equator on his map: the equator near the 180° line (Tonga, French Polynesia, Jarvis, Kiribati). Australia, with Tasmania, lies from {abs(BD['aus_main']['lat_max']):.1f}° S to {abs(BD['tas']['lat_min']):.1f}° S and from {BD['aus_main']['lon_min']:.1f}° E to {BD['aus_main']['lon_max']:.1f}° E (Natural Earth). It does not touch the equator, and its east coast is {180 - BD['aus_main']['lon_max']:.1f}° of longitude west of the 180° line. Africa lies from {abs(BD['afr']['lon_min']):.1f}° W to {BD['afr']['lon_max']:.1f}° E. It crosses the equator between about 9° E and 42° E, on the 0° side of his map, where he says north and south are "very close to each other" ({ts(start_of("very close to each other", 2455))}; the host's words, which he answers with "Yes" {ts(start_of("Yes. as far as the separation", 2470))}). Neither continent is in his anomalous areas, so his own rule says the fixed multiple must hold for both.</p>
<p>The tests below measure the areas, the widths and the distances with instruments, and show the multiple is not one number.</p>
</section>"""

# ---------------------------------------------------------------- Test 1
cov = T1["coverage"]
t1 = f"""
<section id="t1"><h2>3. Test 1: areas on his sheet and the multiple k</h2>
<h3>Test</h3>
<p>If one multiple k turns real distances into sheet distances, then (a) the sheet area ratio of Africa to Australia equals the real ratio, and (b) sheet distance ÷ real distance gives the same k for every pair of points.</p>
<h3>Analysis of data</h3>
<h4>1a. His drawing, measured on his own scan</h4>
<p>We measured the two coastlines as he drew them on his map scan (4608 × 3456 px). The drawn meridians and the equator line cut each continent into cells; each cell inside the coast was filled and the cells joined. Scale: the map's own 0° side scale, {DR['km_per_px']:.3f} km per pixel (the scale used for his grid). The pen line is about 10 px wide, so we give the area to the inner edge, the centre and the outer edge of the line.</p>
{fig("t1_drawn.png", f"His map scan with the filled areas (computed from the scan). Africa {DR['afr']['km2_centre']/1e6:.1f} million km², Australia {DR['aus']['km2_centre']/1e6:.1f} million km² on his sheet; Africa ÷ Australia = {DR['ratio']['centre']:.2f}.")}
{table(["Measured on his scan", "Inner edge", "Line centre", "Outer edge"], [
    ("Australia", f"{DR['aus']['km2_inner']:,.0f} km²", f"{DR['aus']['km2_centre']:,.0f} km²", f"{DR['aus']['km2_outer']:,.0f} km²"),
    ("Africa", f"{DR['afr']['km2_inner']:,.0f} km²", f"{DR['afr']['km2_centre']:,.0f} km²", f"{DR['afr']['km2_outer']:,.0f} km²"),
    ("Africa ÷ Australia", f"{DR['ratio']['inner']:.2f}", f"<b class=rd>{DR['ratio']['centre']:.2f}</b>", f"{DR['ratio']['outer']:.2f}"),
    ("Real ratio (Natural Earth, computed)", f"{A['ratio']:.2f}", f"<b class=gr>{A['ratio']:.2f}</b>", f"{A['ratio']:.2f}")])}
<p>Width as drawn (east-west extent on his sheet): Australia {km(DR['aus']['width_km'])}, Africa {km(DR['afr']['width_km'])}. On his own drawing the widths are not the same either: Africa is {DR['afr']['width_km']/DR['aus']['width_km']:.2f} times as wide.</p>
<h4>1b. Real outlines through his grid</h4>
<p>We took the Natural Earth 1:10m outlines: Australia's mainland and Tasmania, and the African continent (islands dropped, Sinai cut off along the Suez Canal, {A['sinai_cut']:,.0f} km²). Each edge was cut into steps of 0.05° and each point placed on his sheet with the digitised grid of his map (rings every 15° of latitude, drawn meridians every 15° of longitude). The grid covers every latitude and longitude, and all {cov['aus_main']['points'] + cov['tas']['points']:,} Australian and {cov['afr']['points']:,} African outline points fall inside his scanned sheet; no part is outside. His sheet has a tear along the equator (the north and south lobes meet only near the centre line), so Africa was cut at the equator and each half drawn on its own lobe. Where Africa's coast crosses the equator the two lobes are {T1['tear'][0]['km']:,.0f} km apart at {T1['tear'][0]['lon']}° E and {T1['tear'][1]['km']:,.0f} km apart at {T1['tear'][1]['lon']}° E.</p>
{fig("t1_same_scale.png", "Australia (mainland) and Africa at one scale: on the globe (equal-area view) and on his sheet through his grid (computed from Natural Earth outlines). The light seam across Africa on his sheet is the equator tear.")}
{fig("t1_area_bars.png", f"Areas, computed: globe from the Natural Earth outlines on the ellipsoid; sheet through his grid. Ratio {A['ratio']:.2f} on the globe, {S['ratio']:.2f} on his sheet.", 1100)}
<p>Through his grid Australia grows by {S['aus']/A['aus']:.2f} and Africa by {S['afr']/A['afr']:.2f}: one k² cannot do both. The north half of Africa grows by {T1['halves']['afr'][0]['area']/T1['halves']['afr'][0]['globe']:.2f} and the south half by {T1['halves']['afr'][1]['area']/T1['halves']['afr'][1]['globe']:.2f}.</p>
<h4>1c. k from distances: sheet distance ÷ measured distance</h4>
<p>Measured points: {len({p['a'] for p in T1['pairs_aus']} | {p['b'] for p in T1['pairs_aus']})} permanent GNSS stations in Australia and {len({p['a'] for p in T1['pairs_afr']} | {p['b'] for p in T1['pairs_afr']})} in Africa (Nevada Geodetic Laboratory IGS20 daily solutions, mean of each station's last year of data). For every pair in the same continent: the measured distance on the ellipsoid and the distance on his sheet.</p>
{fig("t1_k_spread.png", "k = sheet distance ÷ measured distance for every station pair in each continent (computed from measured positions). One fixed multiple would put every point on one vertical line.")}
{table(["Pairs of measured stations", "Number", "Smallest k", "Median k", "Largest k"], [
    ("Australia", K['aus']['n'], f"{K['aus']['min']:.2f}", f"{K['aus']['median']:.2f}", f"{K['aus']['max']:.2f}"),
    ("Africa, both stations on one side of the equator", K['afr_same_side']['n'], f"{K['afr_same_side']['min']:.2f}", f"{K['afr_same_side']['median']:.2f}", f"{K['afr_same_side']['max']:.2f}"),
    ("Africa, all pairs", K['afr']['n'], f"{K['afr']['min']:.2f}", f"{K['afr']['median']:.2f}", f"{K['afr']['max']:.2f}"),
    ("Widest line, coast to coast (Natural Earth end points)", "2", f"Australia {W['aus']['k']:.2f}", "", f"Africa {W['afr']['k']:.2f}")])}
<details><summary>Every station pair: measured distance, sheet distance, k</summary>{table(["Pair", "Measured, km", "His sheet, km", "k"], [(f"{NM(p['a'])} to {NM(p['b'])}", f"{p['globe_km']:,.1f}", f"{p['sheet_km']:,.0f}", f"{p['k']:.3f}") for p in sorted(T1['pairs_aus'] + T1['pairs_afr'], key=lambda p: p['k'])])}</details>
<h4>1d. Polygons of measured stations</h4>
<p>The same test with no coastline at all: a polygon through measured stations around each continent, its area on the ellipsoid (pyproj, WGS84) and on his sheet.</p>
{table(["Station polygon", "Stations", "Area on the ellipsoid", "Area on his sheet", "Sheet ÷ measured"], [
    ("Australia", ", ".join(NM(c) for c in PA_['codes']), f"{PA_['globe_km2']:,.0f} km²", f"{PA_['sheet_km2']:,.0f} km²", f"{PA_['ratio']:.2f}"),
    ("Africa", ", ".join(NM(c) for c in PF_['codes']), f"{PF_['globe_km2']:,.0f} km²", f"{PF_['sheet_km2']:,.0f} km²", f"{PF_['ratio']:.2f}"),
    ("Africa ÷ Australia", "", f"<b class=gr>{PF_['globe_km2']/PA_['globe_km2']:.2f}</b>", f"<b class=rd>{PF_['sheet_km2']/PA_['sheet_km2']:.2f}</b>", "")])}
<h3>Conclusion</h3>
{concl([(S2, "FALSE", f"k runs from {min(allk):.2f} to {max(allk):.2f} between measured stations; his drawing gives k = {kA_draw:.2f} for Australia and {kF_draw:.2f} for Africa.")],
       f"His map does not keep the area ratio: {DR['ratio']['centre']:.2f} as drawn and {S['ratio']:.2f} through his grid, against {A['ratio']:.2f} measured. So the multiple is not fixed, in both continents, outside his anomalous areas.")}
</section>"""

# ---------------------------------------------------------------- Test 2
g = T2
row2 = []
for k_, r in g.items():
    d = r["dop"]
    dop = (f"{d['geod_km']:,.2f} ± {d['sigma_km']:.2f} km ({d['n']} satellite passes)" if not d.get("skipped") else
           f"not run: {NM(r['a'])} logs no Doppler, and its carrier-phase rate carries the receiver clock drift ({d['clk_rate'][r['a']]:,.0f} m/s, read from the file)")
    row2.append((f"{NM(r['a'])} ({r['a']}) to {NM(r['b'])} ({r['b']}), {r['continent']}", f"<b class=gr>{r['ngl']['geod_mean_km']:,.3f} km</b><br>{r['ngl']['days']:,} days, spread {r['ngl']['geod_std_mm']:.1f} mm",
                 f"chord {r['sd']['median_km']:,.3f} km<br>(survey chord {r['sd']['chord_ngl_km']:,.3f}); {r['sd']['common_sats_median']:.0f} shared satellites (median)", dop, f"<span class=rd>{r['sheet_km']:,.0f} km</span>"))
PS, KT, YD, ND = g["PERT-SYDN"], g["KARR-TOW2"], g["YKRO-DJIG"], g["NKLG-DJIG"]
t2 = f"""
<section id="t2"><h2>4. Test 2: the widths by GNSS</h2>
<h3>Test</h3>
<p>"maybe the width is the same" {ts(start_of("maybe the width is the same", 2520))}. We measure east-west baselines across each continent with the three methods used on Tarawa to Nauru: (a) long-run daily positions, (b) shared-satellite pseudorange single differences from the raw files of one day, (c) Doppler zero crossings only.</p>
<h3>Analysis of data</h3>
<p><b>(a)</b> Nevada Geodetic Laboratory IGS20 daily positions; distance on the WGS84 ellipsoid on every day both stations have a solution. <b>(b)</b> Raw RINEX of 1 November 2026 (Geoscience Australia archive; BKG IGS mirror). Every 5 minutes, for every GPS satellite both receivers track at the same instant, single difference = pseudorange at A minus pseudorange at B (ionosphere-free combination; the satellite clock cancels). B is held at its survey position, A starts at B's position and is solved, with the receiver clock difference, by least squares. Satellite positions: broadcast orbit (computed). <b>(c)</b> The moment of closest approach of each satellite at each station, where the measured Doppler crosses zero; A's latitude and longitude and one common time offset are solved from the differences of those moments (no pseudoranges).</p>
{table(["East-west baseline", "(a) Daily positions (measured)", "(b) Single differences, 1 Nov 2026", "(c) Doppler zero crossings only", "His sheet"], row2)}
<p>The three methods agree. Method (b) gives the straight chord through the ground; the survey chord is shown beside it. Across Australia: {km(PS['ngl']['geod_mean_km'])} (Perth to Sydney) and {km(KT['ngl']['geod_mean_km'])} (Karratha to Townsville). Across Africa: {km(YD['ngl']['geod_mean_km'])} (Yamoussoukro to Djibouti) and {km(ND['ngl']['geod_mean_km'])} (Libreville to Djibouti). The two receivers {km(YD['ngl']['geod_mean_km'])} apart in Africa shared a median of {YD['sd']['common_sats_median']:.0f} GPS satellites at every epoch.</p>
<h4>Coast to coast</h4>
{table(["Widest line", "West end", "East end", "Ellipsoid distance (computed from the end points)", "His sheet"], [
    ("Australia", f"Steep Point ({abs(W['aus']['w'][0]):.2f}° S, {W['aus']['w'][1]:.2f}° E)", f"Cape Byron ({abs(W['aus']['e'][0]):.2f}° S, {W['aus']['e'][1]:.2f}° E)", f"<b>{km(W['aus']['globe_km'])}</b>", f"<span class=rd>{km(W['aus']['sheet_km'])}</span>"),
    ("Africa", f"Cap-Vert ({W['afr']['w'][0]:.2f}° N, {abs(W['afr']['w'][1]):.2f}° W)", f"Ras Hafun ({W['afr']['e'][0]:.2f}° N, {W['afr']['e'][1]:.2f}° E)", f"<b>{km(W['afr']['globe_km'])}</b>", f"<span class=rd>{km(W['afr']['sheet_km'])}</span>"),
    ("Africa ÷ Australia", "", "", f"<b class=gr>{W['afr']['globe_km']/W['aus']['globe_km']:.2f}</b>", f"{W['afr']['sheet_km']/W['aus']['sheet_km']:.2f}")])}
<p class=m>End points: the westmost and eastmost points of the Natural Earth outlines. The published east-west extent of Africa is about 7,400 km (Encyclopaedia Britannica, 2026).</p>
<h3>Conclusion</h3>
{concl([(S1, "FALSE", f"Measured stations {km(YD['ngl']['geod_mean_km'])} apart still sit well inside Africa's width; the widest line is {km(W['afr']['globe_km'])} against Australia's {km(W['aus']['globe_km'])} ({W['afr']['globe_km']/W['aus']['globe_km']:.2f} times)."),
        (S2, "FALSE", f"Sheet ÷ measured for these baselines: {', '.join(f'{r['sheet_km']/r['ngl']['geod_mean_km']:.2f}' for r in g.values())}.")],
       f"Three independent GNSS methods give the same east-west distances: single differences to within {max(abs(r['sd']['median_km'] - r['sd']['chord_ngl_km']) for r in g.values()) * 1000:.0f} m of the survey chord, Doppler alone to within {max(abs(r['dop']['geod_km'] - r['ngl']['geod_mean_km']) for r in g.values() if not r['dop'].get('skipped')):.1f} km. Africa is not the width of Australia.")}
</section>"""

# ---------------------------------------------------------------- Test 3
P3 = T3["pairs"]; DS = T3["darwin_sydney"]; ST3 = T3["stations"]
r3 = []
for k_, r in P3.items():
    if not r["used"]:
        continue
    r3.append((f"{E(ST3[r['west']]['name'])} to {E(ST3[r['east']]['name'])}", f"{r['used']}", f"{r['dt_h_mean']*60:.2f} min", f"<b class=gr>{r['dlon_mean']:.3f}°</b> ± {r['dlon_sem']:.3f}°",
               f"{r['dlon_catalogue']:.3f}°", f"{r['diff_arcmin']:+.0f}′"))
CD = T3["deg"]["cook_deakin"]; WA, WF = T3["widths"]["aus"], T3["widths"]["afr"]
t3 = f"""
<section id="t3"><h2>5. Test 3: the widths by the Sun's timing</h2>
<h3>Test</h3>
<p>Local noon comes later the further west a place is, at 15° of longitude per hour: the Sun's period is 24 hours for 360°. Two stations that record the Sun on the same day give their longitude difference with no map and no model. A measured length of one degree of longitude then turns degrees into kilometres.</p>
<h3>Analysis of data</h3>
<h4>3a. Measured noon at Sun stations</h4>
<p>Baseline Surface Radiation Network (BSRN) stations record the Sun's radiation every minute. On a clear day the curve is symmetric about local noon; the time of symmetry is the measured noon (searched in 0.1 min steps over ±30 to ±240 min from the peak). Clear day: peak above 600 W/m², mean minute-to-minute change under 4 W/m², symmetry misfit under 15 W/m². July to December 2018. Days used: Alice Springs {T3['noons']['ASP']}, Darwin {T3['noons']['DAR']}, Tamanrasset {T3['noons']['TAM']}, De Aar {T3['noons']['DAA']}; Cocos Island had no day that passed the clear-sky test. Open BSRN stations in Australia are Alice Springs and Darwin only (Cocos Island is 2,000 km off the west coast); in Africa, Tamanrasset and De Aar have data in the same months.</p>
{table(["Pair (west to east)", "Same days used", "Noon later in the west by", "Longitude difference from the Sun (15° per hour)", "Station-list longitudes", "Difference"], r3)}
{fig("t3_sun.png", "Each day's longitude difference from the measured noon times minus the difference of the station-list longitudes (measured).")}
<p>The Sun's timing gives the longitude differences to within {max(abs(r['diff_arcmin']) for r in P3.values() if r['used']):.0f} minutes of arc, which is {max(abs(r['diff_arcmin']) for r in P3.values() if r['used'])/15:.1f} minutes of time; on the 18.5° span from Tamanrasset to De Aar that is {max(abs(r['diff_arcmin'])/60/r['dlon_catalogue']*100 for r in P3.values() if r['used'] and r['dlon_catalogue'] > 10):.1f} %. The equation of time changes by at most about 30 s a day, so between two noons {max(abs(r['dt_h_mean']) for r in P3.values() if r['used']):.1f} h apart it adds at most {max(r['eot_bound_arcmin'] for r in P3.values() if r['used']):.1f}′.</p>
<h4>3b. The 1883 to 1913 longitude chain across Australia</h4>
<p>Star transits timed against telegraph clock signals: Port Darwin 8 h 43 min 22.316 s and Sydney 10 h 4 min 49.366 s east of Greenwich; the eastward and westward routes round the world close to 0.079 s (Baracchi, 1913, p. 53). Darwin to Sydney: {DS['dt_s']:,.2f} s of time = <b class=gr>{DS['dlon_deg']:.4f}°</b> of longitude.</p>
<h4>3c. Degrees to kilometres</h4>
<p>Measured length of one degree of longitude at 30.7° S: Cook to Deakin on the Trans-Australian Railway, 86¾ miles of straight track (139.6 km; 138.6 km east-west) over 1° 27′ of longitude by star and wireless signal: <b>95.6 km per degree</b> (Commonwealth Railways, 1961, p. 10; Fisk, 1927, p. 55; Porter, 1990, p. 9). Open point stated in that work: the Deakin longitude is measured by star and signal (1921); the printed Cook longitude of the same month has no method in the records in hand (Adelaide Observatory, 1924, p. 8). The measured arcs of parallel in the northern hemisphere give 86.6 km per degree at 39° N (Schott, 1900, p. 853) and 68.7 km at 52° N (Helmert, 1895): the measured degree grows toward the equator.</p>
{table(["Width", "Longitude span (Natural Earth end points; longitudes as the Sun gives them, 3a)", "× 95.6 km per degree (measured at 30.7° S)", "Ellipsoid distance", "His sheet"], [
    ("Australia, Steep Point to Cape Byron (26° to 29° S)", f"{WA['dlon']:.2f}°", f"{km(WA['cook_deakin_km'])}", km(WA['globe_km']), f"<span class=rd>{km(WA['sheet_km'])}</span>"),
    ("Africa, Cap-Vert to Ras Hafun (10° to 15° N)", f"{WF['dlon']:.2f}°", f"{km(WF['cook_deakin_km'])} (at least: its line is nearer the equator, where the measured degree is longer)", km(WF['globe_km']), f"<span class=rd>{km(WF['sheet_km'])}</span>"),
    ("Darwin to Sydney", f"{DS['dlon_deg']:.2f}° (star and telegraph)", "", f"{km(DS['globe_km'])} (straight, not east-west)", f"<span class=rd>{km(DS['sheet_km'])}</span>")])}
{fig("t3_widths.png", "East-west widths: longitude span × the measured Cook to Deakin degree, the ellipsoid distance, and his sheet (computed).", 1200)}
<p>On his sheet one degree of longitude at Cook and Deakin is {T3['sheet_deg_at_cook']['km']:.1f} km, against 95.6 km measured on the ground.</p>
<h3>Conclusion</h3>
{concl([(S1, "FALSE", f"Africa spans {WF['dlon']:.1f}° of longitude and Australia {WA['dlon']:.1f}°, as the Sun's timing gives longitude; Africa's line lies nearer the equator, where each measured degree is longer."),
        (S2, "FALSE", f"One degree at 30.7° S is 95.6 km on the ground and {T3['sheet_deg_at_cook']['km']:.1f} km on his sheet; Darwin to Sydney is {DS['sheet_km']/DS['globe_km']:.2f} times its real distance on his sheet, the widest lines {W['aus']['k']:.2f} (Australia) and {W['afr']['k']:.2f} (Africa).")],
       f"By the Sun's timing Africa is about {WF['dlon']/WA['dlon']:.1f} times as many degrees wide as Australia, and each of its degrees is at least as long.")}
</section>"""

# ---------------------------------------------------------------- Test 4
SG = T4["segments"]; BX = T4["box"]; SLR = T4["slr"]
r4 = [(r["continent"], f"{E(r['a_name'].split(',')[0])} to {E(r['b_name'].split(',')[0])}", f"{r['tca_a']} to {r['tca_b']}", f"<b class=gr>{r['dt_s']:.3f} s</b>",
       f"{r['globe_km']:,.0f}", f"{r['globe_kms']:.3f}", f"{r['sheet_km']:,.0f}", f"<span class=rd>{r['sheet_kms']:.2f}</span>") for r in SG]
gk = [r["globe_kms"] for r in SG]; sk = [r["sheet_kms"] for r in SG]
t4 = f"""
<section id="t4"><h2>6. Test 4: one satellite timed across each continent (DORIS and laser)</h2>
<h3>Test</h3>
<p>One satellite in one orbit has one speed. Time it at a beacon on one side of a continent and at a beacon on the other side; the distance between the two sub-points ÷ the measured time is the speed that distance needs. If his sheet were the real world scaled by one k, the speed on his sheet would be the same over Australia and over Africa.</p>
<h3>Analysis of data</h3>
<p>Sentinel-6A, {T4['date']}. DORIS beacons on the ground send a steady tone; the receiver on the satellite logs its Doppler. The Doppler crosses zero at the moment of closest approach: that moment is measured (σ about 0.01 s). Beacons: Yarragadee (west Australia) and Mount Stromlo (east Australia); Libreville (west Africa), Djibouti (east Africa) and Hartebeesthoek (south Africa). The sub-point at each moment comes from the element set (computed); the element set matches the measured moments to a few milliseconds. Period from the measured equator crossings: {T4['period_min']:.2f} min.</p>
{table(["Continent", "Segment", "Closest approaches, UTC (measured)", "Time between (measured)", "Globe km", "Globe km/s", "His sheet km", "Sheet km/s"], r4)}
{fig("t4_speeds.png", f"Sentinel-6A sub-point speed for every 20 s step over each continent (computed from the element set). Globe: {BX['Australia']['globe_min']:.2f} to {BX['Australia']['globe_max']:.2f} km/s over Australia and {BX['Africa']['globe_min']:.2f} to {BX['Africa']['globe_max']:.2f} km/s over Africa. His sheet: median {BX['Australia']['sheet_med']:.2f} km/s over Australia and {BX['Africa']['sheet_med']:.2f} km/s over Africa.")}
<p><b>Laser.</b> The laser station at Yarragadee ranged Sentinel-6A on {SLR['YARL']['n']} passes ({SLR['YARL']['first']} to {SLR['YARL']['last']}) and Hartebeesthoek on {SLR['HARL']['n']} ({SLR['HARL']['first']} to {SLR['HARL']['last']}). Speed from the laser ranges alone (Doppler Kit straight-line fit): {SLR['YARL']['speed_min']:.2f} to {SLR['YARL']['speed_max']:.2f} km/s at Yarragadee and {SLR['HARL']['speed_min']:.2f} to {SLR['HARL']['speed_max']:.2f} km/s at Hartebeesthoek (measured). The Mount Stromlo laser station has no normal points in these files, so the laser test across Australia has one end only; DORIS gives both ends.</p>
<h3>Conclusion</h3>
{concl([(S2, "FALSE", f"Globe speeds {min(gk):.3f} to {max(gk):.3f} km/s on every segment; his sheet needs {min(sk):.2f} to {max(sk):.2f} km/s for the same satellite."),
        (S3, "FALSE", "None of these segments is in his anomalous areas, and his sheet still needs a different speed over each continent.")],
       f"One satellite, one speed on the globe ({min(gk):.2f} to {max(gk):.2f} km/s). On his sheet the speed must change from segment to segment and from continent to continent.")}
</section>"""

# ---------------------------------------------------------------- Test 5
def trow(lab, v, names):
    return (lab, " / ".join(f"{E(n)} {a:.4f}°" for n, a in zip(names, v["angles"])), f"<b class=gr>{v['sum']:.4f}°</b>", f"{v['excess_deg']:.4f}° ({v['excess_arcsec']:,.0f}″)",
            f"{v['area_km2']:,.0f} km²", f"{v['R_km']:,.0f} km", f"<span class=rd>{v['sheet_sum']:.4f}°</span>")
t5rows = [trow("Australia, GNSS", T5["aus_gnss"], ["Darwin", "Perth", "Sydney"]), trow("Australia, VLBI", T5["aus_vlbi"], ["Katherine", "Yarragadee", "Hobart"]),
          trow("Australia, GNSS (smaller)", T5["aus_small"], ["Alice Springs", "Ceduna", "Yarragadee"]),
          trow("Africa, GNSS", T5["afr_gnss"], ["Rabat", "Djibouti", "Sutherland"]), trow("Africa, GNSS (smaller)", T5["afr_small"], ["Libreville", "Lusaka", "Windhoek"])]
t5 = f"""
<section id="t5"><h2>7. Test 5: Gauss's angle test across each continent</h2>
<h3>Test</h3>
<p>On a flat sheet the three angles of a triangle add to exactly 180°. On a curved surface they add to more, and the excess grows with the area: excess (in radians) = area ÷ R² (Gauss, 1827; Legendre). This is the test of the Theorema Egregium: it needs only angles measured on the surface.</p>
<h3>Analysis of data</h3>
<p>Vertices: measured station positions (Nevada Geodetic Laboratory; for the VLBI triangle the Paris Observatory IVS solution opa2026c). At each vertex the two other vertices are taken into the local horizon, the plane square to the plumb line (taken as the ellipsoid normal; the two differ by seconds of arc). The horizontal angle between them is what a theodolite at that vertex reads (computed from the measured positions). Area: WGS84 geodesic area of the triangle (computed). R = √(area ÷ excess).</p>
{table(["Triangle", "Angles at the vertices", "Sum", "Excess", "Area", "R from the excess", "Same triangle on his flat sheet"], t5rows)}
{fig("t5_excess.png", "Angle sum minus 180° from the measured station vectors and on his flat sheet (computed).", 1300)}
<p>Every triangle gives a radius of {min(v['R_km'] for v in T5.values()):,.0f} to {max(v['R_km'] for v in T5.values()):,.0f} km, small triangles and large, in both continents. A flat sheet gives no excess and no finite radius.</p>
<h4>Published triangulation</h4>
<p>The 1966 Australian Geodetic Datum adjustment: average triangle closure about 1.0″ with an angle standard error of 0.7″; 2,506 stations, 533 Laplace stations, 33,100 miles of Tellurometer traverse, loop closures averaging 2.2 ppm (Bomford, 1967). The Arc of the 30th Meridian in South Africa: triangle closures printed against 180° plus the spherical excess, as counts in half-second bins, with single-angle probable errors of ±0.33″ to ±0.59″ (Gill, 1906, pp. 239-240). Individual angle sums of the large Natmap or Gill triangles are not printed in the sources found.</p>
<h3>Conclusion</h3>
{concl([(S3, "FALSE", f"The angle sums across Australia ({T5['aus_gnss']['sum']:.2f}°) and Africa ({T5['afr_gnss']['sum']:.2f}°) are not 180°; on his sheet every triangle is 180°."),
        (S2, "FALSE", "A map that scales every distance by one k keeps every angle; a flat sheet cannot keep these angles, so no single k exists.")],
       f"The surface of both continents bends with one radius, {min(v['R_km'] for v in T5.values()):,.0f} to {max(v['R_km'] for v in T5.values()):,.0f} km, from angles alone.")}
</section>"""

# ---------------------------------------------------------------- Test 6
BL = T6["baselines"]; nm6 = {"HOBART12": "Hobart", "KATH12M": "Katherine", "YARRA12M": "Yarragadee", "HART15M": "Hartebeesthoek", "PARKES": "Parkes", "HOBART26": "Hobart 26 m"}
r6 = []
for k_ in ("HOBART12-YARRA12M", "HOBART12-KATH12M_", "KATH12M_-YARRA12M", "HART15M_-YARRA12M", "HART15M_-HOBART12", "HART15M_-KATH12M_"):
    v = BL[k_]
    r6.append((f"{nm6[v['a']]} to {nm6[v['b']]}", f"{v['n']:,}", f"{v['first']:.1f} to {v['last']:.1f}", f"<b class=gr>{v['last_km'] * 1000:,.3f} m</b> ± {v['last_sig_mm']:.1f} mm",
               f"{v['spread_mm']:.0f} mm", f"<span class=rd>{v['sheet_km']:,.0f} km</span>", f"{v['sheet_km'] / v['geod_km']:.2f}"))
t6 = f"""
<section id="t6"><h2>8. Test 6: fresh geodetic surveying</h2>
<h3>Test</h3>
<p>Recent measured geodesy, openly published, in both continents: radio telescopes (VLBI), the national survey of Australia, and the survey of South Africa. Each measured length is set against his sheet.</p>
<h3>Analysis of data</h3>
<h4>6a. VLBI: radio telescopes timing the same quasars</h4>
<p>Each antenna records the same distant radio source; the difference in arrival time gives the baseline to millimetres. Paris Observatory IVS analysis centre, solution opa2026c, one length per session.</p>
{table(["Baseline", "Sessions", "Years", "Last session length (measured)", "Session spread (±1σ)", "His sheet", "Sheet ÷ measured"], r6)}
<p>The AuScope array (Lovell et al., 2013): the two Hobart antennas are 295.917 m apart by VLBI and 295.918 ± 0.001 m by the local tie survey (p. 13).</p>
<h4>6b. Australia</h4>
<ul>
<li>GDA2020: the Australian Fiducial Network has 109 stations, with coordinates and velocities printed in Appendix A (ICSM, 2021, p. 11, pp. 60-66). The current national adjustment uses about 2.5 million measurements at almost 340 thousand stations (Harrison et al., 2025, p. 1).</li>
<li>1966 adjustment: 161 sections of average length 313 km between 101 junction points in 58 loops; loop closures 2.2 ppm on average, 4.3 ppm at most; 120 reciprocal Laplace azimuths with a mean misclosure of 1.18″ (Bomford, 1967).</li>
<li>Satellite triangulation check: Perth to Narrabri 3,200 km and Thursday Island to Narrabri 2,308 km; they differ from the 1966 survey by −1.2 m (−0.4 ppm) and +2.2 m (+0.9 ppm) (Leppert, 1973, p. A4).</li>
</ul>
<p>Perth to Narrabri on his sheet: <span class=rd>{km(sheet_dist((-31.95, 115.86), (-30.32, 149.78)))}</span> (point coordinates for the two towns).</p>
<h4>6c. Africa</h4>
<ul>
<li>Arc of the 30th Meridian: from Buffelsfontein (33° 59′ 32″ S) to north-east of Cairo (30° 01′ 43″ N), about 7,120 km over 64° 01′ 15″ of latitude, 608 main stations, 23 base lines and 42 astronomic stations (Smith, 2005, p. 7).</li>
<li>Survey of South Africa: base lines measured from 5,999.185 ft (Kimberley) to 71,165.270 ft (Gwibi), and base comparisons through the triangle chains, for example Zwartland −1.37 ft (1 in 31,250) (Gill, 1906, pp. 234, 241).</li>
<li>Hartebeesthoek to the Australian antennas by VLBI: {BL['HART15M_-YARRA12M']['last_km']:,.3f} km to Yarragadee, {BL['HART15M_-HOBART12']['last_km']:,.3f} km to Hobart and {BL['HART15M_-KATH12M_']['last_km']:,.3f} km to Katherine (6a).</li>
</ul>
<h3>Conclusion</h3>
{concl([(S2, "FALSE", f"Sheet ÷ VLBI length: {', '.join(f'{BL[k]['sheet_km']/BL[k]['geod_km']:.2f}' for k in ('HOBART12-YARRA12M', 'HOBART12-KATH12M_', 'KATH12M_-YARRA12M'))} inside Australia; {', '.join(f'{BL[k]['sheet_km']/BL[k]['geod_km']:.2f}' for k in ('HART15M_-YARRA12M', 'HART15M_-HOBART12', 'HART15M_-KATH12M_'))} from Hartebeesthoek."),
        (S3, "FALSE", "These surveys close to parts per million across both continents, with no exception zone.")],
       "Measured surveys in both continents close to millimetres and parts per million. His sheet stretches their lengths by different amounts.")}
</section>"""

# ---------------------------------------------------------------- summary
summary = f"""
<section id="summary"><h2>Summary</h2>
{table(["Test", "Measured", "Presenter's sheet", "Outcome for H₀"], [
    ("Lead: his two answers", f"Africa ÷ Australia = {A['ratio']:.2f} (published {PUB_RATIO:.2f}); a fixed k keeps it", f"{DR['ratio']['centre']:.2f} as drawn, {S['ratio']:.2f} through his grid", f"{badge('FALSE')} fixed multiple"),
    ("1. Areas and k", f"k from measured station pairs: {min(allk):.2f} to {max(allk):.2f}", f"area factor Australia {S['aus']/A['aus']:.2f}, Africa {S['afr']/A['afr']:.2f}", f"{badge('FALSE')} fixed multiple"),
    ("2. Widths by GNSS", f"Africa {km(YD['ngl']['geod_mean_km'])} between stations; widest {km(W['afr']['globe_km'])} vs Australia {km(W['aus']['globe_km'])}", f"{km(W['afr']['sheet_km'])} and {km(W['aus']['sheet_km'])}", f"{badge('FALSE')} same width"),
    ("3. Widths by the Sun", f"Africa {WF['dlon']:.1f}° vs Australia {WA['dlon']:.1f}° of longitude; 95.6 km per degree at 30.7° S", f"{T3['sheet_deg_at_cook']['km']:.1f} km per degree at Cook", f"{badge('FALSE')} same width"),
    ("4. DORIS and laser", f"one speed, {min(gk):.2f} to {max(gk):.2f} km/s", f"{min(sk):.2f} to {max(sk):.2f} km/s", f"{badge('FALSE')} fixed multiple"),
    ("5. Angle excess", f"sums {T5['aus_gnss']['sum']:.2f}° and {T5['afr_gnss']['sum']:.2f}°; R {min(v['R_km'] for v in T5.values()):,.0f} to {max(v['R_km'] for v in T5.values()):,.0f} km", "180° exactly", f"{badge('FALSE')} work out"),
    ("6. Survey and VLBI", "lengths to mm, loops to ppm", f"k {min(BL[k]['sheet_km']/BL[k]['geod_km'] for k in BL if 'sheet_km' in BL[k]):.2f} to {max(BL[k]['sheet_km']/BL[k]['geod_km'] for k in BL if 'sheet_km' in BL[k]):.2f}", f"{badge('FALSE')} fixed multiple")])}
{grid([(s, "FALSE", "Conditions for falsifiability checked: " + (f"1 to {len(HYP[s][2])}" if len(HYP[s][2]) > 1 else "1") + "; none is met.") for s in (S1, S2, S3)])}
<p class=outc><b>Failed to falsify H₀ · H₁ cannot be true.</b></p>
</section>"""

# ---------------------------------------------------------------- sources
bsrn = {}
for f in sorted(glob.glob(os.path.join(RAW, "bsrn", "*.tab"))):
    t = open(f).read(3000); c = re.search(r"Citation:\t(.+?) \[dataset\]\. (.+?), PANGAEA, (https://doi\.org/\S+?),?\s", t)
    code = os.path.basename(f)[:3]
    if c:
        bsrn.setdefault(code, []).append((c.group(1), c.group(3)))
bsrn_src = []
for code, v in bsrn.items():
    auth_title = re.sub(r" \((\d{4}-\d\d)\)$", "", v[0][0]); y = re.search(r"\((\d{4})\)", auth_title)
    au, ti = auth_title.split(":", 1); m_ = re.match(r"(.+?) \((\d{4})\)$", au.strip())
    names = [n.strip() for n in m_.group(1).split(";")]
    names = [f"{n.split(',')[0]}, {' '.join(x[0] + '.' for x in n.split(',')[1].split())}" if "," in n else n for n in names]
    who = names[0] if len(names) == 1 else ", ".join(names[:-1]) + ", &amp; " + names[-1]
    bsrn_src.append(f"{who.rstrip('.')}. ({m_.group(2)}). <i>{E(ti.strip())}, 2018-07 to 2018-12</i> [Data sets]. PANGAEA. " + ", ".join(d for _, d in v) + f" (accessed {ACC})")
SOURCES = sorted([
    "Natural Earth. (2026). <i>1:10m cultural vectors: Admin 0, countries</i> [Data set]. https://www.naturalearthdata.com (public domain; accessed " + ACC + ")",
    "Blewitt, G., Hammond, W. C., &amp; Kreemer, C. (2018). Harnessing the GPS data explosion for interdisciplinary science. <i>Eos, 99</i>. https://doi.org/10.1029/2018EO104623 (Nevada Geodetic Laboratory IGS20 daily positions, https://geodesy.unr.edu, accessed " + ACC + ")",
    "Geoscience Australia. (2026). <i>GNSS data archive</i>: daily RINEX, 1 November 2026, and broadcast navigation [Data set]. https://data.gnss.ga.gov.au (accessed " + ACC + ")",
    "Bundesamt für Kartographie und Geodäsie. (2026). <i>IGS daily observation files, 1 November 2026</i> [Data set]. https://igs.bkg.bund.de/root_ftp/IGS/obs/2026/305/ (accessed " + ACC + ")",
    "Driemel, A., Augustine, J., Behrens, K., Colle, S., Cox, C., Cuevas-Agulló, E., et al. (2018). Baseline Surface Radiation Network (BSRN): Structure and data description (1992-2017). <i>Earth System Science Data, 10</i>, 1491-1501. https://doi.org/10.5194/essd-10-1491-2018",
    "International DORIS Service. (2026). <i>Sentinel-6A RINEX DORIS data, 1 December 2026</i> [Data set]. ftp://doris.ign.fr/pub/doris/data/s6a/ (accessed 3 December 2026)",
    "International Laser Ranging Service. (2026). <i>Normal points (CRD v2), Sentinel-6A, 23 November to 10 December 2026</i> [Data set]. EUROLAS Data Center (EDC), DGFI-TUM. ftp://edc.dgfi.tum.de/pub/slr/data/npt_crd_v2/ (accessed 11 December 2026)",
    "CelesTrak. (2026). <i>Sentinel-6A element set, NORAD 46984</i> (accessed 3 December 2026). https://celestrak.org",
    "Doppler Kit, v0.2.1. (2026). [Computer software]. MIT licence.",
    "Baracchi, P. (1913). Australian longitudes. <i>Report of the fourteenth meeting of the Australasian Association for the Advancement of Science, held at Melbourne, 1913</i>, 48-55. https://archive.org/details/reportofmeeting141913anza",
    "Commonwealth Railways. (1961). <i>Trans-Australian line: Working time table No. 14, effective from 23rd July, 1961 until further notice</i>. Commonwealth Railways.",
    "Fisk, H. W. (1927). Magnetic results, 1921-1926. In <i>Land magnetic and electric observations, 1918-1926</i> (Researches of the Department of Terrestrial Magnetism, Vol. VI). Carnegie Institution of Washington.",
    "Porter, J. R. (1990). Longitude 129 degrees east, and why it is not the longest, straight line in the world. <i>Technical papers, 32nd Australian Surveyors Congress</i>, Paper 8.",
    "Adelaide Observatory. (1924). <i>Report of the Government Astronomer to the Board of Visitors of the Adelaide Observatory</i> (read 16 February 1922). Government Printer. https://books.google.com.au/books?id=lVJOAAAAYAAJ",
    "Schott, C. A. (1900). <i>The transcontinental triangulation and the American arc of the parallel</i> (Special Publication No. 4). U.S. Coast and Geodetic Survey. https://library.oarcloud.noaa.gov/docs.lib/htdocs/rescue/cgs_specpubs/QB275U35no41900.pdf",
    "Helmert, F. R. (1895). Bericht über die Thätigkeit des Centralbureaus. In <i>Verhandlungen der Conferenz der Permanenten Commission der Internationalen Erdmessung, Innsbruck, 1894</i> (pp. 15-18). https://archive.org/details/verhandlungende00commgoog",
    "Gauss, C. F. (1827). <i>Disquisitiones generales circa superficies curvas</i>. Dieterich.",
    "Lovell, J. E. J., McCallum, J. N., Reid, P. B., McCulloch, P. M., Baynes, B. E., Dickey, J. M., et al. (2013). The AuScope geodetic VLBI array. <i>Journal of Geodesy, 87</i>, 527-538. https://doi.org/10.1007/s00190-013-0626-2",
    "Paris Observatory Geodetic VLBI Center. (2026). <i>IVS baseline and station coordinate time series, solution opa2026c</i> [Data set]. https://ivsopar.obspm.fr/baselines/index.html (accessed " + ACC + ")",
    "Intergovernmental Committee on Surveying and Mapping. (2021). <i>Geocentric Datum of Australia 2020 technical manual</i> (Version 1.7). ICSM.",
    "Harrison, C., Deane, A., &amp; Hall, L. (2025). The Australian Geospatial Reference System: A modern foundation for precise positioning. <i>FIG Working Week 2025</i>, TS03B. https://fig.net/resources/proceedings/fig_proceedings/fig2025/papers/ts03b/TS03B_harrison_deane_et_al_13100_abs.pdf",
    "Bomford, A. G. (1967). The geodetic adjustment of Australia, 1963-1966. <i>Survey Review, 19</i>(144).",
    "Leppert, K. (1973). Geodesy in Australia, 1956-72. <i>Technical papers, 16th Australian Survey Congress</i>, Canberra, A1-A6.",
    "Gill, D. (1906). On the origin and progress of geodetic survey in South Africa, and of the African arc of meridian. <i>Report of the seventy-fifth meeting of the British Association for the Advancement of Science, South Africa, 1905</i>, 228-248. https://archive.org/details/gill-1905-report-of-the-meeting-of-the-british-ass-1905-south-africa",
    "Smith, J. R. (2005). <i>The connection between the Struve Geodetic Arc and the Arc of the 30th Meridian</i>. International Institution for History of Surveying &amp; Measurement, FIG. https://www.fig.net/organisation/perm/hsm/history_of/measurements/struve/struve_30arc_smith_2005.pdf",
    "Geoscience Australia. (2026, November 4). <i>Areas of Australia</i>. https://www.ga.gov.au/scientific-topics/national-location-information/dimensions/area-of-australia-states-and-territories (accessed " + ACC + ")",
    "Gardiner, R. K. A., et al. (2026, January 1). Africa. In <i>Encyclopaedia Britannica</i>. https://www.britannica.com/place/Africa (archived copy of 3 January 2026, accessed " + ACC + ")",
] + bsrn_src, key=lambda s: re.sub("<[^>]+>", "", s).lower())
NOTF = ["Raw RINEX for Dakar (DAKR), Rabat (RABT) and Addis Ababa (ADIS), 1 November 2026: not in the Geoscience Australia archive or the BKG IGS mirror for that day.",
        "Malindi (MAL2) RINEX: downloaded, but written in Compact RINEX 3.1, which the decompressor in hand does not read; Libreville to Djibouti stands in.",
        "Doppler method (c) for Perth to Sydney: Perth logs no Doppler, and its carrier-phase rate carries the receiver clock drift; Karratha to Townsville stands in.",
        "Bureau of Meteorology one-minute solar data (more Australian Sun stations): download needs a registered account.",
        "ESMAP Sun station data, Dar es Salaam (east Africa): the download site answers with a browser challenge to scripts.",
        "Mount Stromlo laser station: no normal points in the files used.",
        "ITRF2020 site (HTTP 503) and the NASA GSFC VLBI solutions (timeout); the Paris Observatory IVS solution was used.",
        "AFREF station solutions: none published; individual angle sums of the large Natmap and Gill triangles are not printed in the sources found."]
src_html = f'<section id="sources"><h2>Sources</h2><ul class=refs>{"".join(f"<li>{s}</li>" for s in SOURCES)}</ul><h3>Video</h3><ul class=refs><li>New Perspective. (2026, January 30). <i>E One Visits EA (Prt 4)</i> [Video]. YouTube. Used: 41:01 to 43:43. https://www.youtube.com/watch?v={VID}</li></ul><h3>Could not be fetched or used</h3><ul class=refs>{"".join(f"<li>{s}</li>" for s in NOTF)}</ul></section>'

CSS = """body{font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;background:#0d1016;color:#dde3ec;margin:0}
main{max-width:1240px;margin:auto;padding:1em 1.6em 4em}a{color:#7fb6ff}h1{font-size:2.05em;margin:.3em 0 .1em}
h2{border-bottom:1px solid #334;padding-bottom:.25em;margin-top:2.4em;font-size:1.5em}h3{margin-top:1.4em;font-size:1.18em;color:#f0f4fa}
h4{margin-top:1.3em;font-size:1.05em;color:#ffd36b}figure{margin:1em 0}img{max-width:100%;border-radius:6px;display:block}figcaption{font-size:.87em;color:#9aa6b8;margin-top:.3em}
.m{color:#9aa6b8;font-size:.92em}.gr{color:#5fe08a}.rd{color:#ff8a80}.ts{white-space:nowrap;font-size:.9em}
.tw{overflow-x:auto;margin:.6em 0}table.sum{border-collapse:collapse;width:100%}table.sum td,table.sum th{border:1px solid #2a3344;padding:.35em .55em;font-size:.9em;text-align:left;vertical-align:top}
table.sum th{background:#161c27;color:#c9d4e3}blockquote{background:#1b2230;margin:.7em 0;padding:.4em 1em;border-left:3px solid #6a7890}.sp{margin:.35em 0}
.key{background:#1b2230;border-left:4px solid #ffc428;padding:.6em 1.1em;margin:1em 0;font-size:1.04em}.concl{background:#141a24;border:1px solid #33405a;border-radius:8px;padding:.2em 1.1em .8em;margin:1.2em 0}
.badge{display:inline-block;font-size:.75em;font-weight:800;letter-spacing:.06em;padding:.12em .6em;border-radius:4px}.bt{background:#1f6f3d;color:#eafff0}.bf{background:#9b2626;color:#fff0f0}
details{background:#141922;border:1px solid #273042;border-radius:6px;padding:.4em .8em;margin:.6em 0}.toc{background:#141a24;border:1px solid #273042;border-radius:8px;padding:.5em 1.2em}
ul.refs li{margin:.35em 0;font-size:.92em}section{scroll-margin-top:1em}"""
toc = '<div class=toc><b>Contents</b>: <a href="#statements">1. Statements</a> · <a href="#contradiction">2. The two answers side by side</a> · <a href="#t1">3. Areas and k</a> · <a href="#t2">4. GNSS widths</a> · <a href="#t3">5. Sun widths</a> · <a href="#t4">6. DORIS and laser</a> · <a href="#t5">7. Angle excess</a> · <a href="#t6">8. Surveys and VLBI</a> · <a href="#summary">Summary</a> · <a href="#sources">Sources</a></div>'
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Australia and Africa on the dual-pole map: size and width tested</title><style>{CSS}.hyp{{border:1px solid #6b7280;border-radius:8px;padding:.3em 1.1em .5em;margin:1em 0}}.hyp h4{{color:#f08a4b;margin:.5em 0 .2em}}.grid{{border-collapse:collapse;font-size:.85em;margin:.6em 0}}.grid th,.grid td{{border:1px solid #8b95a3;padding:.25em .45em;vertical-align:top;text-align:left}}.grid th{{background:#222b38}}.grid .badge{{white-space:nowrap}}</style></head><body><main>
<h1>Australia and Africa on the dual-pole map: size and width tested</h1>
<p class=m>Aether Cosmology Research Group. Built {ACC}. Every number comes from a named data set or a computation on it; computed values say so. Related page: <a href="../claim-tests/Dual_Pole_Claim_Tests.html#claim4">Dual-pole claim tests, claim 4</a>.</p>
{toc}{quotes}{lead}{t1}{t2}{t3}{t4}{t5}{t6}{summary}{src_html}
</main></body></html>"""

# ---------------------------------------------------------------- checks
txt = re.sub(r'src="data:[^"]+"', "", page)
bad = []
for pat in (r"/ho" + "me/", r"fi" + "le://", r"\bal" r"an\b", r"spaceaudits", r"@gmail", r"\bclaude\b", r"\d+\.\d+\.\d+\.\d+(?![\d°])", "—", "–"):
    for m_ in re.finditer(pat, txt, re.I):
        ctx = txt[max(0, m_.start() - 60):m_.end() + 30]
        if pat.startswith(r"\d") and re.search(r"v0\.2\.1|\d\.\d+\.\d+°", ctx):
            continue
        bad.append((pat, ctx))
if re.search(r"load.bearing|honest", txt, re.I):
    bad.append(("banned word", ""))
vis = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<style>.*?</style>", "", txt, flags=re.S)))
if re.search(r"rotat|\bspin", vis, re.I):
    bad.append(("motion wording", re.search(r".{40}(rotat|\bspin).{40}", vis, re.I).group(0)))
# every quoted span of video speech must carry a timestamp link; other quotes must carry an (Author, year) citation
t = re.sub(r"<a class=ts [^>]*>\[[^<]*\]</a>", "\x01", re.sub(r"<style>.*?</style>", "", txt, flags=re.S))
t = html.unescape(re.sub(r"<(?!/?blockquote)[^>]+>", "", t))
nq = 0
for m_ in re.finditer(r'"([^"\x01]{2,900})"', t):
    after = t[m_.end():m_.end() + 40]; nq += 1
    if "\x01" in after[:6] or re.match(r"\s*\(([A-Z][^()]*\d{4}|the host's words)", after):
        continue
    bad.append(("quote without timestamp link", m_.group(1)[:90]))
if bad:
    sys.exit("BUILD CHECK FAILED:\n" + "\n".join(f"  {a}: {b!r}" for a, b in bad))
print(nq, "quoted spans checked")
open(os.path.join(HERE, "Australia_Africa_Size_Test.html"), "w").write(page)
print(round(len(page) / 1e6, 2), "MB")

# ---------------------------------------------------------------- data README
pub = open(os.path.join(HERE, "data", "published", "README_published.txt")).read()
lines = ["Raw data for Australia_Africa_Size_Test.html", "", "Raw downloads (data/raw/), path, URL, access date:"]
for k_, v in sorted(SRCJ.items()):
    if k_ != "_not_fetched":
        lines.append(f"  {k_}  {v['url']}  accessed {v['accessed']}")
lines += ["", "Not fetched:"] + [f"  {k}: {v}" for k, v in SRCJ.get("_not_fetched", {}).items()] + [f"  {s}" for s in NOTF]
lines += ["", "Read only, from other folders of the dossier: pair_explorer/data/doris.json (DORIS passes, track), claim_tests/data/slr_passes.csv (laser passes),",
          "doris_sim/scripts/presenter_proj.py and doris_sim/data/presenter_grid.json (his grid), sources/website/assets/normal_68f2fe07a5751.jpg (his map scan),",
          "measurements/gnss_doppler/scripts/03_tca.py (orbit and TCA functions), sources/transcripts (captions).", "",
          "Published sources (data/published/): see README_published.txt there.", "",
          "Outputs (data/): test1_areas.json, test1_drawn.json, test2_gnss.json, test3_sun.json, test4_doris.json, test5_excess.json, test6_vlbi.json.",
          "Scripts (scripts/), run in order: 01_fetch.py, 04_fetch_bsrn.py, 02_areas.py, 03_drawn.py, 05_gnss_widths.py, 06_sun.py, 07_doris.py, 08_excess.py, 09_build_page.py."]
open(os.path.join(HERE, "data", "README.txt"), "w").write("\n".join(lines) + "\n")
