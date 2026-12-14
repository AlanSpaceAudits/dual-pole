"""Builds ../Dual_Pole_Claim_Tests.html (one self-contained file). Reads ../data/*.json (made by 01 to 05), the dossier sources,
the Tarawa-Nauru data and figures, the pair explorer data, the measurements folder and the Star Trails footage gallery."""
import base64, csv, html, io, json, math, os, re, sys
from PIL import Image
E = html.escape
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DOS = os.path.dirname(HERE)
TN = os.path.join(DOS, "tarawa_nauru"); M = os.path.join(DOS, "measurements")
GAL = "TESTDATA/footage_gallery"; GADD = "TESTDATA/gallery_additions/CraterLake_Brummel_2020"
J = lambda p: json.load(open(p))
D = lambda name: J(os.path.join(HERE, "data", name))
SAT, SUN, EQ, CMP, PR = D("sat.json"), D("sun.json"), D("equinox_computed.json"), D("compass.json"), D("pairs.json")
SLR = D("slr.json"); SLRP = list(csv.DictReader(open(os.path.join(HERE, "data", "slr_passes.csv"))))
ACC = "11 December 2026"
import importlib.util as iu
def load(name, path):
    sp = iu.spec_from_file_location(name, path); m = iu.module_from_spec(sp); sp.loader.exec_module(m); return m
GX = load("gx", os.path.join(TN, "scripts", "10_gnss_sections.py"))
D12 = load("d12", os.path.join(DOS, "dossier_2026_12.py"))

# ---------------------------------------------------------------- sources and quote links (as the dossier gives them)
SRC_URL = {k: v[1] for k, v in D12.SOURCES_ADD.items()}
bd = open(os.path.join(DOS, "build_dossier.py")).read()
for k in ("S2", "S3", "S11", "S12"):
    SRC_URL[k] = re.search(rf'"{k}": \(".*?",\s*"(https?://[^"]+)"\)', bd, re.S).group(1)
VID = {k: re.search(r"(?:v=|youtu\.be/)([\w-]{11})", u).group(1) for k, u in SRC_URL.items() if u}


def secs(t):
    s = 0
    for p in t.split(":"):
        s = s * 60 + int(p)
    return s


def yt(src, t):
    return f'<a class=ts href="https://www.youtube.com/watch?v={VID[src]}&amp;t={secs(t)}s">{src} {t}</a>'


def q(src, t, text, t2=None):
    tl = yt(src, t) + (f" to {yt(src, t2)}" if t2 else "")
    return f'<blockquote>"{E(text)}" <span class=qs>({tl})</span></blockquote>'


# ---------------------------------------------------------------- images
def b64(path, w=1500, q_=82, crop=None, rot=0):
    im = Image.open(path).convert("RGB")
    if rot:
        im = im.rotate(rot, expand=True)
    if crop:
        im = im.crop(crop)
    if im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, "JPEG", quality=q_)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def fig(path, cap, w=1500, width="100%", **k):
    return f'<figure><img src="{b64(path, w, **k)}" style="max-width:{width}"><figcaption>{cap}</figcaption></figure>'


def grid(items, cols=3):
    return f'<div class="g{cols}">' + "".join(f'<figure><img src="{b64(p, 900)}"><figcaption>{c}</figcaption></figure>' for p, c in items) + "</div>"


F = lambda n: os.path.join(HERE, "figs", n)
TF = lambda n: os.path.join(TN, "figs", n)
GI = lambda n: os.path.join(GAL, "img", n)


SPH_CAP = ("Sky sphere from the same run: left, inside (observer at the centre, looking at the fitted pole); right, outside (the observer and the one fitted axis). "
           "Each pixel is placed at its direction on the sky by the fitted lens rule. Source: Star Trails app.")


def sph(key, credit):
    """Sky-sphere pair (off-screen render of the app's Sky sphere tab, 3D view only) under a footage triple."""
    k = key.replace(".", "p")
    return (f'<div class="g2">' + "".join(f'<figure><img src="{b64(F(f"sphere/{k}_sphere_{s}.png"), 1100)}"></figure>' for s in ("inside", "outside"))
            + f'</div><p class=m>{SPH_CAP} {credit}</p>')

# ---------------------------------------------------------------- badges and tables
LABEL = {"FALSE": "Failed to falsify H₀", "TRUE": "H₀ falsified"}


def badge(v):
    cls = {"TRUE": "bt", "FALSE": "bf"}.get(v, "bo")
    return f'<span class="badge {cls}">{E(LABEL.get(v, v))}</span>'

# ---------------------------------------------------------------- classical Popperian framing (same text as the review paper)
# H1: the claim is true. H0: the claim is false. Each test lists the results that would falsify H0.
HYP = {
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
  "h1": "After the crossing the Sun's declination changes by one degree a day (one degree south, then two, three, four and five degrees south on the following days) until it reaches 23.45°, and the Sun crosses the equator on March 21 and September 21 every year.",
  "h0": "The Sun's declination does not change by one degree a day, and the crossing is not fixed on March 21 and September 21 every year.",
  "conds": [
   "A measured daily change of the Sun's declination near 1° a day between the crossing and the solstice.",
   "A measured climb of the Sun's declination from the crossing to 23.45° in about 23 days.",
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


def table(head, rows, cls="sum"):
    return f'<div class=tw><table class={cls}><tr>' + "".join(f"<th>{h}</th>" for h in head) + "</tr>" + "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table></div>"


# sub-claims, each with its own H1 and H0: the cells of the review paper's sub-claim tables (tab:c1v ... tab:c5v)
SUBS = {
 "claim1": {
  "caption": "Claim 1: sub-claims, each with its own H₁ and H₀.",
  "rows": [
   {
    "n": "1",
    "words": "\"These things are literally on a circuit that come through every 90 minutes\" (<a class=ts href=\"https://www.youtube.com/watch?v=CejUuLaoXmQ&amp;t=2646s\">S13 44:06</a>)",
    "h1": "Satellites come through every 90 minutes.",
    "h0": "Satellites do not all come through every 90 minutes.",
    "outcome": "FALSE",
    "reason": "Sentinel-6A period 112.4 min (measured); GPS 718 min (computed)."
   },
   {
    "n": "2",
    "words": "\"These things are literally on a circuit that come through every 90 minutes and there's 60 of them, sometimes 32 of them on the circuit at an exact latitude.\" (<a class=ts href=\"https://www.youtube.com/watch?v=CejUuLaoXmQ&amp;t=2646s\">S13 44:06</a>)",
    "h1": "60 or 32 of them run on a circuit at an exact latitude.",
    "h0": "Satellites do not hold one exact latitude.",
    "outcome": "FALSE",
    "reason": "28 northbound and 22 southbound GPS passes; Sentinel-6A beacons from 78° S to 79° N in one day."
   },
   {
    "n": "3",
    "words": "\"as it goes across every time that it goes across it moves 15° Oh, I'm sorry. No, that's wrong. It moves 60° over.\" (<a class=ts href=\"https://www.youtube.com/watch?v=CejUuLaoXmQ&amp;t=2453s\">S13 40:53</a>)",
    "h1": "Each pass moves the next one 60° over (first said 15°).",
    "h0": "Successive passes are not 60° (or 15°) apart.",
    "outcome": "FALSE",
    "reason": "28.35° per orbit for Sentinel-6A (computed); one beacon recurs after 111 to 121 min."
   },
   {
    "n": "4",
    "words": "\"you're going to have all of these satellites that are at this exact latitude at 2500 amps charge on the outside.\" (<a class=ts href=\"https://www.youtube.com/watch?v=CejUuLaoXmQ&amp;t=2312s\">S13 38:32</a>)",
    "h1": "The charge fixes the latitude a satellite circles at.",
    "h0": "Satellites do not circle at a latitude fixed by a charge.",
    "outcome": "FALSE",
    "reason": "Every satellite crosses tens of degrees of latitude in one pass."
   },
   {
    "n": "5",
    "words": "\"And it's actually moving up there at 62 62 mi above the surface of the plane of existence.\" (<a class=ts href=\"https://www.youtube.com/watch?v=CejUuLaoXmQ&amp;t=2340s\">S13 39:00</a>)",
    "h1": "Satellites move 62 miles above the surface.",
    "h0": "Satellites are not 62 miles above the surface.",
    "outcome": "FALSE",
    "reason": "Shortest laser range 443 km (20 satellites); shortest GPS range 20,056 km."
   },
   {
    "n": "6",
    "words": "\"when they get out to these points, they can't hold it. There's nothing there.\" (<a class=ts href=\"https://www.youtube.com/watch?v=CejUuLaoXmQ&amp;t=4101s\">S13 68:21</a>)",
    "h1": "Out at the edges nothing can hold a satellite.",
    "h0": "Satellites hold their paths at the outer points (high latitudes).",
    "outcome": "FALSE",
    "reason": "Sentinel-6A passed Belgrano (77.9° S) and Ny-Alesund (78.9° N) on one day at 5.75 to 5.76 km/s."
   }
  ]
 },
 "claim2": {
  "caption": "Claim 2: sub-claims, each with its own H₁ and H₀.",
  "rows": [
   {
    "n": "1",
    "words": "\"But it'll be one degree south.\" (<a class=ts href=\"https://www.youtube.com/watch?v=OiFwuwn59oU&amp;t=374s\">S14 6:14</a>)",
    "h1": "One day after the crossing the Sun is one degree from the equator.",
    "h0": "One day after the crossing the Sun is not one degree from the equator.",
    "outcome": "FALSE",
    "reason": "Measured 0.32° to 0.44° a day at the crossings."
   },
   {
    "n": "2",
    "words": "\"But it'll be one degree south. [...] Then it'll be like two degrees south, three, four, five.\" (<a class=ts href=\"https://www.youtube.com/watch?v=OiFwuwn59oU&amp;t=374s\">S14 6:14</a>)",
    "h1": "Then two, three, four and five degrees on the following days, one degree a day.",
    "h0": "The Sun is not two, three, four and five degrees from the equator on the following days.",
    "outcome": "FALSE",
    "reason": "At the measured 0.32° to 0.44° a day, the Sun is about 2° from the equator five days after the crossing, not 5°."
   },
   {
    "n": "3",
    "words": "\"It literally picks one way or the other and it does it exactly on the same day every single day from time of memorial March 21st and September 21st.\" (<a class=ts href=\"https://www.youtube.com/watch?v=OiFwuwn59oU&amp;t=454s\">S14 7:34</a>)",
    "h1": "The crossing is exactly March 21 and September 21 every year.",
    "h0": "The crossing is not fixed on March 21 and September 21.",
    "outcome": "FALSE",
    "reason": "Computed March 20 and September 22 or 23 in every year 2016 to 2030."
   }
  ]
 },
 "claim3": {
  "caption": "Claim 3: sub-claims, each with its own H₁ and H₀.",
  "rows": [
   {
    "n": "1",
    "words": "\"If you move your compass from level and you move it at any direction, where's it's got to be over, you know, 10° or so, your compass doesn't work.\" (<a class=ts href=\"https://www.youtube.com/watch?v=-NaQcW4upnA&amp;t=4614s\">S15 1:16:54</a>)",
    "h1": "A compass works only when held level.",
    "h0": "A compass also works when tilted far from level.",
    "outcome": "TRUE",
    "reason": "A level compass reads the level field H; tilted far from level the needle binds."
   },
   {
    "n": "2",
    "words": "\"as soon as you pull it down to the earth, it doesn't work right. [...] You' be pointing at your feet.\" (<a class=ts href=\"https://www.youtube.com/watch?v=-NaQcW4upnA&amp;t=4656s\">S15 1:17:36</a>)",
    "h1": "On a ball the needle would point at your feet, so a compass could not work.",
    "h0": "On a ball a level compass would still work.",
    "outcome": "FALSE",
    "reason": "H is never zero at the 22 observatories; dip up to 87°."
   },
   {
    "n": "3",
    "words": "\"your compass only goes to the north. There's it doesn't go to the south.\" (<a class=ts href=\"https://www.youtube.com/watch?v=OiFwuwn59oU&amp;t=88s\">S14 1:28</a>)",
    "h1": "A compass only points north; reversed, it does not point south.",
    "h0": "A compass needle lies along one line and points both north and south.",
    "outcome": "FALSE",
    "reason": "One horizontal field line; the dip changes sign from north to south."
   }
  ]
 },
 "claim4": {
  "caption": "Claim 4: sub-claims, each with its own H₁ and H₀.",
  "rows": [
   {
    "n": "1",
    "words": "\"Yes. [...] one north and one south, as you get to the international day, you're going to be very far away from each other.\" (<a class=ts href=\"https://www.youtube.com/watch?v=O-JCeYxbzMs&amp;t=2481s\">S17 41:21</a>)",
    "h1": "1° N and 1° S are very far apart near the date line.",
    "h0": "1° N and 1° S are not very far apart near the date line.",
    "outcome": "FALSE",
    "reason": "Tarawa to Nauru 700.1 km measured; sheet 39,853 km."
   },
   {
    "n": "2",
    "words": "\"Oh, yeah, for sure.\" (<a class=ts href=\"https://www.youtube.com/watch?v=O-JCeYxbzMs&amp;t=2503s\">S17 41:43</a>)",
    "h1": "Showing they are not far apart falsifies the map.",
    "h0": "Showing they are not far apart does not falsify the map.",
    "outcome": "TRUE",
    "reason": "The presenter's own test, applied in this section."
   },
   {
    "n": "3",
    "words": "\"the fossil viable uh data is going to be when you get to those positions like where um above let's say Tonga on the east [...] Jarvis and Kabati in those areas that's where it's going to be\" (<a class=ts href=\"https://www.youtube.com/watch?v=UuCCfi7FeiY&amp;t=5596s\">S18 1:33:16</a>)",
    "h1": "The falsifiable data is near Tonga, French Polynesia, Jarvis and Kiribati.",
    "h0": "The falsifiable data is not in that zone.",
    "outcome": "TRUE",
    "reason": "Zone pairs measure 700 to 4,611 km; sheet 37,000 to 40,000 km."
   }
  ]
 },
 "claim5": {
  "caption": "Claim 5: sub-claims, each with its own H₁ and H₀.",
  "rows": [
   {
    "n": "1",
    "words": "\"No, they don't. Show me that. [...] They converge and diverge no matter what you do with star trails.\" (<a class=ts href=\"https://www.youtube.com/watch?v=SOtjq61iKbo&amp;t=10335s\">S19 2:52:15</a>)",
    "h1": "North and south trails converge and diverge, whatever is done.",
    "h0": "North and south trails do not converge and diverge once the projection is removed.",
    "outcome": "FALSE",
    "reason": "One rotation lays 123 of 125 footage flat; miss 0.69 px against 11.28 px."
   },
   {
    "n": "2",
    "words": "\"well the problem is with that is you're on a ball and you're not on a flat pane with the two spheres spinning above you\" (<a class=ts href=\"https://www.youtube.com/watch?v=ouXf0ftgeRE&amp;t=222s\">S2 3:42</a>)",
    "h1": "Time-lapse footage shows two separate rotations.",
    "h0": "Time-lapse footage shows one rotation.",
    "outcome": "FALSE",
    "reason": "Axes from each hemisphere are one line within 0.29° to 1.23°."
   },
   {
    "n": "3",
    "words": "\"So you can't you can't say that you're going to look out at the sky and see that star from the s southern celestial uh disc come around and then meet up with another star that's from the northern.\" (<a class=ts href=\"https://www.youtube.com/watch?v=-NaQcW4upnA&amp;t=5571s\">S15 1:32:51</a>)",
    "h1": "The southern sky turns as its own disc, apart from the northern one.",
    "h0": "The southern sky does not turn as its own disc.",
    "outcome": "FALSE",
    "reason": "Southern footage turns about one pole within 2.0° of the site latitude in 7 of 9."
   },
   {
    "n": "4",
    "words": "\"the whole thing is corrected for with the Williams and PLA [...] The south actually literally is counterclockwise as opposed to clockwise.\" (<a class=ts href=\"https://www.youtube.com/watch?v=SOtjq61iKbo&amp;t=10773s\">S19 2:59:33</a>)",
    "h1": "Facing north and facing south the stars turn opposite ways.",
    "h0": "The stars do not turn opposite ways facing north and facing south.",
    "outcome": "TRUE",
    "reason": "Observed: one rotation seen from its two ends."
   },
   {
    "n": "5",
    "words": "\"the whole thing is corrected for with the Williams and PLA [...] Williams and Pla has those star wheels the north on one side and the south on on the other. [...] they're separate completely\" (<a class=ts href=\"https://www.youtube.com/watch?v=SOtjq61iKbo&amp;t=10773s\">S19 2:59:33</a>)",
    "h1": "The star wheels show the hemispheres separate completely.",
    "h0": "The star wheels do not show two separate hemispheres.",
    "outcome": "FALSE",
    "reason": "One hour-angle setting drives both sides of the wheels."
   },
   {
    "n": "6",
    "words": "\"So then where's your rectilinear lens at the equator showing them all parallel then?\" (<a class=ts href=\"https://www.youtube.com/watch?v=nvuEbv_QKaU&amp;t=2659s\">NP 44:19</a>)",
    "h1": "No rectilinear image shows north and south equator stars parallel (Dave, 12 December 2026).",
    "h0": "A rectilinear image shows north and south equator stars parallel.",
    "outcome": "FALSE",
    "reason": "162 SDSS raw frames: no cross-scan drift over 287 s."
   },
   {
    "n": "7",
    "words": "\"I found a paper on it.\" (<a class=ts href=\"https://www.youtube.com/watch?v=SOtjq61iKbo&amp;t=11215s\">S19 3:06:55</a>)",
    "h1": "The cited paper supports divergence.",
    "h0": "The cited paper does not support divergence.",
    "outcome": "FALSE",
    "reason": "The paper derives the curve from one pole (R = cot δ) and removes it with lenses."
   }
  ]
 }
}
GRID_CSS = (".grid{border-collapse:collapse;font-size:.85em;margin:.6em 0}.grid th,.grid td{border:1px solid #8b95a3;padding:.25em .45em;vertical-align:top;text-align:left}"
            ".grid th{background:#222b38}.grid .badge,.grid .b{white-space:nowrap;margin-left:0}")


def subgrid(sub):
    """# | Presenter's words | H1 | H0 | Outcome | Reason, one row per sub-claim."""
    head = "".join(f"<th>{h}</th>" for h in ("#", "Presenter's words", "H₁", "H₀", "Outcome", "Reason"))
    body = "".join(f'<tr><td>{r["n"]}</td><td>{r["words"]}</td><td>{r["h1"]}</td><td>{r["h0"]}</td><td>{badge(r["outcome"])}</td><td>{r["reason"]}</td></tr>'
                   for r in sub["rows"])
    return f'<p><b>{sub["caption"]}</b></p><div class=tw><table class=grid><tr>{head}</tr>{body}</table></div>'


def verdicts(rows, overall, why, key=None):
    if key in SUBS:
        t = subgrid(SUBS[key])
    else:
        t = table(["Sub-claim", "Outcome for H₀", "Reason"], [(E(a), badge(v), r) for a, v, r in rows])
    return f'<div class=concl><h3>Outcome {badge(overall)}</h3><p>{why}</p>{t}{outcome_line(key) if key else ""}</div>'



n0 = lambda x, d=0: f"{x:,.{d}f}"
km = lambda x: f"{x:,.0f} km"

# ---------------------------------------------------------------- common Tarawa-Nauru values
gst = J(os.path.join(TN, "data/gnss_baseline_stats.json")); spp = J(os.path.join(TN, "data/gnss_raw_spp.json"))
cs = J(os.path.join(TN, "data/computed_sats_transits.json")); ev = J(os.path.join(TN, "data/explorer_values.json"))
db = J(os.path.join(DOS, "pair_explorer/data/dopbase.json")); gd = J(os.path.join(TN, "data/gnss_doppler.json"))["summary"]
GL = gst["geodesic_mean_m"] / 1000; SHEET = cs["sheet"]["presenter_grid_straight_km"]
C_VAC, C_FIB = 299792.458, 204218.0
tr = {}
for fn in sorted(os.listdir(os.path.join(TN, "data/traces"))):
    if fn.endswith(".json"):
        d = J(os.path.join(TN, "data/traces", fn)); tr[d["target"]] = d


def hops(target, city):
    for r in tr[target]["results"]:
        if r["probe"]["city"] == city:
            return r["result"].get("hops") or []
    return []


def last_min(target, city):
    hs = [h for h in hops(target, city) if h.get("resolvedAddress") == target and (h.get("stats") or {}).get("min")]
    return hs[-1]["stats"]["min"] if hs else None


gn_ms = last_min("[address removed]", "Dededo Village"); gt_ms = last_min("[address removed]", "Dededo Village")
bound_vac = (gn_ms + gt_ms) / 2 / 1000 * C_VAC; bound_fib = (gn_ms + gt_ms) / 2 / 1000 * C_FIB


def hop_rows(target, city):
    out = []
    for i, h in enumerate(hops(target, city), 1):
        st = h.get("stats") or {}
        if not h.get("resolvedAddress"):
            out.append((str(i), "no reply", "", "", "")); continue
        out.append((str(i), "host on the path", E((h.get("resolvedHostname") or "")[:40]) if not re.match(r"^\d", h.get("resolvedHostname") or "") else "",
                     E(",".join(str(a) for a in (h.get("asn") or []))), str(st.get("min"))))
    return out


fl_tn = [r for r in csv.DictReader(open(f"{M}/flights.csv")) if {r["from_iata"], r["to_iata"]} == {"INU", "TRW"}]
blk = float(fl_tn[0]["block_from_schedule_min"]); fgl = float(fl_tn[0]["globe_km"])
cb = next(r for r in csv.DictReader(open(f"{M}/cables.csv")) if r["id"].startswith("east-micronesia")); cbl = float(cb["published_length_km"])
sl = {r["code"]: r for r in csv.DictReader(open(f"{M}/ground_raw/picks_sealevel.csv"))}
pp = {r["station"]: r for r in csv.DictReader(open(f"{M}/ground_raw/picks_pressure.csv"))}
noon = J(os.path.join(TN, "data/nauru_solar_noon_envelope.json")); adsb = J(os.path.join(TN, "data/adsb_nauru_airlines_summary.json"))
adsb_n = J(os.path.join(TN, "data/adsb/2026-12-01/found.json"))["traces"]


def gx_html(s, prefix):
    """Reuse a Tarawa-Nauru section: renumber its headings into this page and drop pointers to the old section numbers."""
    s = re.sub(r'<h3 id="(\w+)">2([a-g])\. ', lambda m: f'<h4 id="{prefix}-{m.group(1)}">4.{m.group(2)} ', s)
    s = s.replace("</h3>", "</h4>")
    s = re.sub(r"<h4>2e\. ", f'<h4 id="{prefix}-chains">4.e ', s)
    for a in ("explorer, data/explorer_values.json", "explorer, dopbase.json (10_doppler_baseline.py)", "explorer, dopbase.json"):
        s = s.replace(a, "pair explorer")
    s = s.replace("Source: Doppler Kit all_passes.json; explorer rangechange.json (11_rangechange.py).", "Source: Doppler Kit and pair explorer outputs.")
    s = s.replace("(trilateration, section 2a)", "(trilateration, see above)").replace("as in the DORIS chain", "as in the DORIS chain of claim 1")
    return s


# ================================================================ CLAIM 1: satellites
P = SAT["pseudo"]; O = SAT["gps_orbit"]; DR = SAT["doris"]; GDIR = SAT["gps_dir"]; SL = SAT["slr"]; G29 = SAT["g29"]
chA = [r for r in SAT["chains"] if r["chain"] == "A"]; chB = [r for r in SAT["chains"] if r["chain"] == "B"]


def chain_rows(ch):
    rows = []
    for r in ch:
        rows.append((E(r["beacon"]), E(r["beacon_name"].title().replace("Usa", "USA").replace(" And", " and")), f'{float(r["beacon_lat"]):+.2f}°', r["tca_utc"][11:22], f'±{float(r["tca_sigma_s"]):.3f}&nbsp;s',
                     (f'{float(r["segment_dt_s"]):.2f} s' if r["segment_dt_s"] else ""), (f'{float(r["globe_km"]):,.1f}' if r["globe_km"] else ""),
                     (f'<span class=gr>{float(r["ground_speed_kms"]):.3f}</span>' if r["ground_speed_kms"] else ""), f'{float(r["sat_height_km"]):,.1f}'))
    return table(["Beacon", "Place", "Beacon latitude (surveyed)", "Closest approach, UTC (measured)", "Timing σ", "Time from the last beacon (measured)",
                  "Ground distance, km (sub-points from the orbit)", "Speed, km/s", "Satellite height, km (from the orbit)"], rows)


ex_rows = []
for p in GDIR["examples"][:6]:
    h = lambda s: f"{int(s) // 3600:02d}:{int(s) % 3600 // 60:02d}"
    ex_rows.append((p["sv"], f'{p["st0"]} ({p["lat0"]:+.1f}°) at {h(p["t0"])}', f'{p["st1"]} ({p["lat1"]:+.1f}°) at {h(p["t1"])}', str(p["n"]),
                    f'{p["dirn"]}, {abs(p["rate"]):.1f}° of latitude an hour'))
slr_e = SL["with_elev"][0]
sys_names = {"G": "GPS", "E": "Galileo", "R": "GLONASS", "C": "BeiDou", "J": "QZSS"}
c1 = f"""
<section id="claim1"><h2>Claim 1. Satellites: a 90-minute circuit at one latitude, 62 miles up {badge("FALSE")}</h2>
<h3>(a) The claim</h3>
{q("S13", "44:06", "These things are literally on a circuit that come through every 90 minutes and there's 60 of them, sometimes 32 of them on the circuit at an exact latitude.")}
{q("S13", "40:53", "as it goes across every time that it goes across it moves 15° Oh, I'm sorry. No, that's wrong. It moves 60° over. So, the next wave will either be 60° past it this way or 60° pass over this way.")}
{q("S13", "38:32", "you're going to have all of these satellites that are at this exact latitude at 2500 amps charge on the outside.")}
{q("S13", "39:00", "And it's actually moving up there at 62 62 mi above the surface of the plane of existence.")}
{q("S13", "68:21", "when they get out to these points, they can't hold it. There's nothing there.")}
<p class=m>Register: S13.9 ({yt("S13", "43:39")} to {yt("S13", "44:32")}), S13.10 ({yt("S13", "40:24")} to {yt("S13", "40:53")}), S13.11 ({yt("S13", "38:05")} to {yt("S13", "39:29")}; {yt("S13", "44:59")} to {yt("S13", "45:27")}; {yt("S13", "68:21")} to {yt("S13", "68:51")}).</p>

{hyp_block("claim1")}
<h3>(b) Measured data and evidence</h3>
<p>Two kinds of value appear below. <b class=gr>Measured</b> values come from the receivers: signal travel time, Doppler shift, the moment of closest approach, laser time of flight. <b>Computed from the broadcast orbit</b> (or from the orbit element set) marks values that use the satellite's published orbit. Each table says which is which.</p>

<h4 id="c1-range">1.1 How far away the GPS satellites are: measured ranges at Tarawa and Nauru</h4>
<p>The permanent GNSS stations KIRI (Betio, Tarawa) and NAUR (Yaren, Nauru) log the signal travel time of every satellite in view every 30 seconds. Travel time multiplied by the speed of light is the pseudorange. We read every GPS pseudorange of 1 November 2026, every 5 minutes, at both stations.</p>
{fig(F("sat_pseudoranges.png"), "Every measured GPS pseudorange at KIRI and NAUR on 1 November 2026. The red line is 100 km, the height the presenter gives. No measured range comes near it.")}
{table(["Quantity", "KIRI (Tarawa)", "NAUR (Nauru)"], [
    ("Measured C1C pseudoranges used", n0(P["KIRI"]["n"]), n0(P["NAUR"]["n"])),
    ("GPS satellites in these ranges", str(P["KIRI"]["sats"]), str(P["NAUR"]["sats"])),
    ("Shortest measured pseudorange", f'<b class=gr>{P["KIRI"]["min_c1_km"]:,.1f} km</b> ({P["KIRI"]["min_sv"]}, {P["KIRI"]["min_el"]:.1f}° high)', f'<b class=gr>{P["NAUR"]["min_c1_km"]:,.1f} km</b> ({P["NAUR"]["min_sv"]}, {P["NAUR"]["min_el"]:.1f}° high)'),
    ("Shortest range after the satellite clock and receiver clock terms", f'{P["KIRI"]["min_rng_km"]:,.1f} km', f'{P["NAUR"]["min_rng_km"]:,.1f} km'),
    ("Measured ranges with the satellite more than 85° high", f'{P["KIRI"]["above85_km"][0]:,.0f} to {P["KIRI"]["above85_km"][1]:,.0f} km', f'{P["NAUR"]["above85_km"][0]:,.0f} to {P["NAUR"]["above85_km"][1]:,.0f} km'),
    ("Longest measured pseudorange (low satellite)", f'{P["KIRI"]["max_c1_km"]:,.0f} km at {P["KIRI"]["max_el"]:.0f}°', f'{P["NAUR"]["max_c1_km"]:,.0f} km at {P["NAUR"]["max_el"]:.0f}°'),
    ("Receiver clock term over the day", f'{P["KIRI"]["clk_m"][0]:.0f} to {P["KIRI"]["clk_m"][1]:.0f} m', f'{P["NAUR"]["clk_m"][0]:.0f} to {P["NAUR"]["clk_m"][1]:.0f} m'),
    ("Satellites logged in the raw file over the day", ", ".join(f"{sys_names[k]} {v}" for k, v in sorted(P["KIRI"]["systems"].items(), key=lambda kv: -kv[1])),
     ", ".join(f"{sys_names[k]} {v}" for k, v in sorted(P["NAUR"]["systems"].items(), key=lambda kv: -kv[1])))])}
<p>The shortest measured range is {min(P["KIRI"]["min_c1_km"], P["NAUR"]["min_c1_km"]):,.0f} km, with the satellite almost straight up. The receiver clock term is tens of metres, so it cannot move a 20,000 km range to 100 km. Elevations in this table are computed from the broadcast orbit; the ranges themselves are measured.</p>
<p>Standard definition used (the pseudorange equation): P = ρ + c·(dt<sub>r</sub> − dt<sub>s</sub>) + I + T + ε, where ρ is the true range. It is written out in full in section <a href="#c4-how">4.a</a>.</p>

<h4 id="c1-dop">1.2 Range change from Doppler alone, with no orbit and no model</h4>
<p>The measured Doppler shift D gives the range rate: ṙ = −(c/f₀)·D, with f₀ = 1575.42 MHz (standard definition, the GPS L1 frequency). The sum of ṙ over the pass is the change of distance. No orbit and no coordinates enter. The pseudorange change is a separate measurement and serves as a check.</p>
{table(["Pass of G29, 1 November 2026", "Distance shrank to closest approach (Doppler)", "Grew after (Doppler)", "Pseudorange change (check)", "Pseudorange at closest approach"], [
    ("KIRI (Tarawa)", f'<b class=gr>{G29["KIRI"]["shrank"]:,.1f} km</b>', f'<b class=gr>{G29["KIRI"]["grew"]:,.1f} km</b>', f'{G29["KIRI"]["p_shrank"]:,.1f} / {G29["KIRI"]["p_grew"]:,.1f} km', f'{G29["KIRI"]["p_tca"]:,.1f} km'),
    ("NAUR (Nauru)", f'<b class=gr>{G29["NAUR"]["shrank"]:,.1f} km</b>', f'<b class=gr>{G29["NAUR"]["grew"]:,.1f} km</b>', f'{G29["NAUR"]["p_shrank"]:,.1f} / {G29["NAUR"]["p_grew"]:,.1f} km', f'{G29["NAUR"]["p_tca"]:,.1f} km')])}
<p>Two independent measurements, the frequency of the signal and its travel time, agree to within 0.3 km on a change of about 5,100 km. At its closest the satellite was still {G29["KIRI"]["p_tca"]:,.0f} km from Tarawa. A satellite 100 km up cannot move 5,100 km closer to a station and stay 20,300 km away.</p>
{fig(TF("G29_KIRI_range_doppler.png"), "Doppler Kit, G29 at KIRI, 1 November 2026. Top: range change from the received frequency alone (blue) and the measured pseudorange change (orange). Middle: range rate. Bottom: the difference between the two, in metres. Time from the closest approach (s).")}

<h4 id="c1-dir">1.3 Which way the GPS satellites move: north and south, measured</h4>
<p>The Doppler crosses zero when a satellite is closest to a station. Before that moment the Doppler is positive (the satellite comes nearer, it rises); after it the Doppler is negative (it goes away, it sets). We read that moment at {GDIR["stations"]} Pacific stations, {n0(GDIR["tcas"])} closest approaches in all. The order in which stations at different latitudes see the closest approach shows the direction of travel. Only station positions (surveyed) and measured times enter.</p>
{fig(F("sat_gps_direction.png"), "Measured closest approaches of ten GPS satellites, 1 November 2026. Each line is one satellite; each dot is one station. Lines that go down move south; lines that go up move north.")}
{table(["Satellite", "First station (latitude) and time", "Last station (latitude) and time", "Stations", "Direction from the measured order"], ex_rows)}
<p>Of {GDIR["passes"]} passes that cross 20° or more of station latitude, <b class=gr>{GDIR["north"]} move north and {GDIR["south"]} move south</b>. {len(GDIR["both"])} satellites do both on the same day. One pass spans {GDIR["span_max"]:.1f}° of station latitude, from Mauna Kea (19.8° N) to Auckland (36.6° S). A satellite on a circuit at one latitude cannot do this. The presenter's own night-vision clip shows the same thing: "just the position it's going that's going from south to north" ({yt("S13", "44:59")}).</p>
{fig(os.path.join(M, "gnss_doppler/gps_doppler_chain.png"), "One GPS satellite (G09): the measured range rate at nine stations, each crossing zero at that station's closest approach, and the chain of sub-points.")}
<p><b>Computed from the broadcast orbit</b> for all {O["n"]} GPS satellites: height {O["h_km"][0]:,.0f} to {O["h_km"][1]:,.0f} km above a 6,371 km sphere; sub-points reach {O["lat_reach"][0]:.1f}° to {O["lat_reach"][1]:+.1f}° of latitude; period {O["period_median"]:.1f} min ({O["period_median"] / 60:.2f} h), not 90 min.</p>

<h4 id="c1-doris">1.4 Sentinel-6A timed at 57 DORIS beacons in one day</h4>
<p>DORIS beacons on the ground send a steady radio tone. The receiver on Sentinel-6A logs the Doppler of each beacon. The Doppler crosses zero at the moment of closest approach to that beacon. Those moments are measured, to about {DR["sigma_med_s"]:.3f} s (median).</p>
{fig(F("sat_doris_day.png"), f"All {DR['passes_ok']} measured closest approaches of 1 December 2026, plotted at the surveyed latitude of each beacon. The satellite reaches beacons from {abs(DR['lat_min']):.1f}° S to {DR['lat_max']:.1f}° N, every orbit, north and south.")}
{table(["Quantity", "Value", "Kind"], [
    ("Beacons in the network / beacons with a measured pass on 1 December 2026", f'{DR["beacons"]} / {DR["beacons_with_pass"]}', "measured"),
    ("Southernmost and northernmost beacon with a measured closest approach", f'{E(DR["south_name"])} ({DR["lat_min"]:.2f}°); {E(DR["north_name"])} ({DR["lat_max"]:+.2f}°)', "measured times, surveyed beacons"),
    ("Consecutive closest approaches, beacon to beacon, moving north / moving south", f'{DR["legs_north"]} / {DR["legs_south"]}', "measured times, surveyed beacons"),
    ("Time until the same beacon is passed again one orbit later", f'{DR["one_orbit_range_min"][0]:.1f} to {DR["one_orbit_range_min"][1]:.1f} min (median {DR["one_orbit_med_min"]:.1f} min, {DR["one_orbit_n"]} cases)', "measured"),
    ("Orbit period from the measured closest approaches (sub-points from the element set)", f'{DR["period"]["median_min"]:.2f} min', "measured times"),
    ("Orbit period from the element set", f'{DR["period"]["element_set_min"]:.2f} min', "computed"),
    ("Inclination of the orbit (element set); sub-point latitude reach", f'{DR["incl_deg"]:.2f}°; {DR["track_lat_reach"][0]:.1f}° to {DR["track_lat_reach"][1]:+.1f}°', "computed"),
    ("Shift of the equator crossing from one orbit to the next", f'{abs(DR["asc_shift_deg"][2]):.2f}° west, every orbit', "computed"),
    ("Satellite height at the closest approaches", f'{DR["sat_h"][0]:,.0f} to {DR["sat_h"][1]:,.0f} km', "computed"),
    ("Element set against the measured closest approaches", f'{DR["tle_minus_meas_med_s"]:.3f} s (median difference)', "check")])}
<p><b>Two chains across the Pacific, in opposite directions on the same day.</b> Chain A runs north from the Chatham Islands to Kauai; chain B runs south from Guam to the Chatham Islands, twelve hours earlier.</p>
<h5>Chain A, northbound</h5>{chain_rows(chA)}
<h5>Chain B, southbound</h5>{chain_rows(chB)}
<p>Every segment of both chains gives 5.753 to 5.761 km/s on the ground. The same satellite crosses the equator northbound and southbound in one day and passes beacons at both {abs(DR["lat_min"]):.0f}° S and {DR["lat_max"]:.0f}° N. The time from one orbit to the next is about 112 minutes, not 90; the track moves {abs(DR["asc_shift_deg"][2]):.1f}° per orbit, not 15° or 60°.</p>
{fig(os.path.join(M, "doppler/doppler_chain.png"), "The measured DORIS range rate at each beacon of the two chains. Each curve crosses zero at that beacon's closest approach.")}

<h4 id="c1-slr">1.5 Laser ranging: the height measured with light</h4>
<p>Laser stations of the International Laser Ranging Service fire short pulses at Sentinel-6A and time the echo from its reflectors. Half the round-trip time multiplied by the speed of light is the range. This is a direct measurement of distance.</p>
{table(["Quantity", "Value"], [
    ("Laser passes, 23 November to 2 December 2026", f'{SL["passes"]} passes from {SL["stations"]} stations'),
    ("Shortest measured range of all", f'<b class=gr>{SL["min"]["km"]:,.1f} km</b>, {E(SL["min"]["name"])}, {SL["min"]["t"][:16].replace("T", " ")} UTC'),
    (f'Station {slr_e["st"]}: range with the pointing angle measured by the telescope encoders', f'{slr_e["km"]:,.1f} km at {slr_e["el"]:.1f}° elevation, {slr_e["t"][:16].replace("T", " ")} UTC'),
    ("Height from that range and angle", f'{slr_e["h_flat"]:,.1f} km on a flat plane (range × sin elevation); {slr_e["h_globe"]:,.1f} km on the globe')])}
<p>Even on a flat plane the measured height is {slr_e["h_flat"]:,.0f} km. 62 miles is 100 km. The presenter's figure is short by a factor of about 13.</p>

<p><b>Every satellite, every direction.</b> The same laser method, run through Doppler Kit, covers {SLR["satellites"]} satellites from {SLR["stations"]} stations in both hemispheres: {SLR["passes"]:,} passes, {SLR["points"]:,} measured ranges. The shortest range of any satellite is <b class=gr>{SLR["min_all"]:,.0f} km</b>; the farthest satellites are never closer than {SLR["sat"][-1]["rmin"]:,.0f} km. The same satellites are measured at stations far south and far north of the equator minutes apart. The near satellites return to the same station after {min(r["rep_min"] for r in SLR["sat"] if r["rmin"] < 3000 and r["rep_n"] > 20):.1f} to {max(r["rep_min"] for r in SLR["sat"] if r["rmin"] < 3000 and r["rep_n"] > 20):.1f} min at the shortest (measured). See <a href="#a8">A8</a>.</p>
<h4 id="c1-90">1.6 "Every 90 minutes" <span class=qs>({yt("S13", "44:06")})</span></h4>
<p>NASA gives the ISS "orbiting Earth about every 90 minutes" (NASA, 2024). Other satellites have other periods: Sentinel-6A {DR["period"]["median_min"]:.1f} min (measured times), GPS {O["period_median"]:.0f} min (computed from the broadcast orbit). One repeat time for all satellites is not what the data show. In S12.1 the presenter said: "I wouldn't say I time out the satellites" ({yt("S12", "1:48:03")}).</p>
{verdicts([
    ("Satellites come through every 90 minutes", "FALSE", f"Sentinel-6A: {DR['period']['median_min']:.1f} min, measured. GPS: {O['period_median']:.0f} min, computed. The ISS is near 90 min (NASA, 2024)."),
    ("60 or 32 of them on a circuit at an exact latitude", "FALSE", f"Measured closest approaches move north and south: {GDIR['north']} northbound and {GDIR['south']} southbound GPS passes; Sentinel-6A reached beacons from {abs(DR['lat_min']):.0f}° S to {DR['lat_max']:.0f}° N in one day."),
    ("Each pass moves the next over 15°, corrected to 60°", "FALSE", f"{abs(DR['asc_shift_deg'][2]):.2f}° per orbit for Sentinel-6A (computed); the same beacon recurs after {DR['one_orbit_range_min'][0]:.0f} to {DR['one_orbit_range_min'][1]:.0f} min (measured)."),
    ("The charge fixes the latitude a satellite circles at", "FALSE", "No satellite in the data holds one latitude. Every one crosses tens of degrees of latitude in one pass."),
    ("62 miles up", "FALSE", f"Laser: {SL['min']['km']:,.0f} km shortest range; {slr_e['h_flat']:,.0f} km height even on a flat plane. Laser on {SLR['satellites']} satellites (A8): no range below {SLR['min_all']:,.0f} km. GPS: shortest measured range {min(P['KIRI']['min_c1_km'], P['NAUR']['min_c1_km']):,.0f} km."),
    ("Out at the edges nothing can hold it", "FALSE", f"Sentinel-6A passed closest to {E(DR['south_name'])} ({abs(DR['lat_min']):.1f}° S) and {E(DR['north_name'])} ({DR['lat_max']:.1f}° N) on the same day, at one steady ground speed of 5.75 to 5.76 km/s on the measured chains.")],
    "FALSE", f"Measured ranges, Doppler and laser times put the satellites {SLR['min_all']:,.0f} to {SLR['sat'][-1]['rmin']:,.0f} km and more away, moving north and south across the whole Pacific. They do not circle at one latitude 62 miles up.", key="claim1")}
</section>"""

# ================================================================ CLAIM 2: the Sun
Y = SUN["years"]
rate_rows = []
for k, nm in (("fpk", "Fort Peck (48.3° N)"), ("bon", "Bondville (40.1° N)")):
    for y, e in sorted(Y[k].items()):
        g = lambda key: f'{e[key]["rate"]:+.3f}' if key in e else "no data"
        rate_rows.append((nm, y, g("march"), g("june"), g("september"), g("december"), f'{e["h0"]:.2f}°', f'{e["solstice_dec"]:.2f}°'))
cross_rows = []
for k, nm in (("fpk", "Fort Peck"), ("bon", "Bondville")):
    for y, e in sorted(Y[k].items()):
        cr = lambda key: (f'{e[key]["date"]} ± {e[key]["sigma_h"] / 24:.1f} d' if key in e else "")
        cross_rows.append((nm, y, cr("march"), cr("september")))
eq_rows = [(str(r["year"]), r["march"][5:] .replace("03-", "March ") + " UTC", r["september"][5:].replace("09-", "September ") + " UTC") for r in EQ["equinoxes"]]
tab = Y["fpk"]["2023"]["march"]["rows"]
day_rows = []
prev = None
for r in tab:
    if not r["kept"]:
        continue
    ch = "" if prev is None else f'{r["dec"] - prev:+.2f}'
    day_rows.append((r["date"], f'{int(round(r["L"])) // 60} h {int(round(r["L"])) % 60:02d} min', f'{r["dec"]:+.2f}°', ch)); prev = r["dec"]
day_rows = day_rows[8:30]
stn = SUN["stations"]
eqr = [abs(e[k]["rate"]) for st_ in Y.values() for e in st_.values() for k in ("march", "september") if k in e]
fpr = [abs(e[k]["rate"]) for e in Y["fpk"].values() for k in ("march", "september") if k in e]
sor = [abs(e[k]["rate"]) for st_ in Y.values() for e in st_.values() for k in ("june", "december") if k in e]
fso = [abs(e[k]["rate"]) for e in Y["fpk"].values() for k in ("june", "december") if k in e]
mdates = [e["march"]["utc"][5:10] for st_ in Y.values() for e in st_.values() if "march" in e]
sdates = [e["september"]["utc"][5:10] for st_ in Y.values() for e in st_.values() if "september" in e]
sig_h = [e[k]["sigma_h"] for st_ in Y.values() for e in st_.values() for k in ("march", "september") if k in e]
MON = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
md = lambda x: f"{MON[int(x[:2])]} {int(x[3:])}"
h_per_01 = [0.1 / math.sin(math.radians(stn[k]["lat"])) / 0.39 * 24 for k in ("fpk", "bon")]
c2 = f"""
<section id="claim2"><h2>Claim 2. The Sun: one degree a day, and the crossing on the same date every year {badge("FALSE")}</h2>
<h3>(a) The claim</h3>
{q("S14", "6:14", "But it'll be one degree south. Um and then it'll go all the way around here one day. Then it'll be like two degrees south, three, four, five.")}
{q("S14", "7:34", "It literally picks one way or the other and it does it exactly on the same day every single day from time of memorial March 21st and September 21st.")}
<p class=m>Register: S14.2 ({yt("S14", "5:43")} to {yt("S14", "6:42")}), S14.3 ({yt("S14", "7:34")} to {yt("S14", "8:02")}); summary row 6: "Figure-8 Sun path between two fields; equinox on the same day every year".</p>

{hyp_block("claim2")}
<h3>(b) Measured data and evidence</h3>
<h4 id="c2-data">2.1 The measurement: day length from sunlight sensors</h4>
<p>NOAA's SURFRAD network logs the sunlight that falls on a level sensor every minute. We used two stations on open plains: {stn["fpk"]["name"]} ({stn["fpk"]["lat"]:.2f}° N) and {stn["bon"]["name"]} ({stn["bon"]["lat"]:.2f}° N), {stn["fpk"]["days"] + stn["bon"]["days"]} days in all, 2021 to 2025, in four windows each year: around the March crossing, the June solstice, the September crossing and the December solstice.</p>
<ul><li>Each day, sunrise is the first minute the global irradiance reaches {SUN["threshold_w_m2"]:.0f} W/m² and stays there; sunset is the last such minute. The difference is the measured day length.</li>
<li>At a fixed latitude the day length depends on the Sun's declination. The standard sunrise equation (Bowditch, 2019; Meeus, 1998, ch. 15) gives the declination from the day length: cos H₀ = (sin h₀ − sin φ sin δ) / (cos φ cos δ), with H₀ = 7.5° per hour of day length, φ the station latitude and δ the declination.</li>
<li>h₀ is the Sun's height at which the light meets the threshold. It is not assumed. For each station and year it is solved from the measured June and December day lengths, on the one condition that the Sun's June and December limits are equal and opposite. The presenter gives the southern limit as 23.45°: "But the sun only goes to 23 uh 6 or 23.4 whatever five uh 23.45 south." ({yt("S14", "11:13")})</li></ul>
{fig(F("sun_year.png"), "Fort Peck, the Sun's declination from the measured day length, 2021 to 2025 drawn on one calendar. The points climb or fall steeply near the March and September crossings and lie flat near the solstices.")}

<h4 id="c2-rate">2.2 How fast the Sun's declination changes, measured</h4>
{table(["Station", "Year", "March (°/day)", "June (°/day)", "September (°/day)", "December (°/day)", "h₀ solved", "Solstice declination solved"], rate_rows)}
<p>Near the crossings the measured change is <b class=gr>{min(eqr):.2f} to {max(eqr):.2f}° a day</b> (Fort Peck, every year: {min(fpr):.2f} to {max(fpr):.2f}°). Near the solstices it is {min(sor):.2f} to {max(sor):.2f}° a day (Fort Peck {min(fso):.2f} to {max(fso):.2f}°), close to zero. The change is never 1° a day. The Sun's motion against the stars along its yearly path is about 0.986° a day (360° in 365.24 days); the claim states the change in declination. At 1° a day the Sun would reach 23.4° in 23 days; the measured climb takes about 93 days.</p>

<details><summary>Fort Peck, March 2023, day by day (measured)</summary>{table(["Date", "Measured day length", "Declination from it", "Change from the day before"], day_rows)}
<p class=m>Single days scatter by about 1° because clouds at sunrise or sunset shorten the measured day; the fitted rate over the 40-day window is the value in the table above.</p></details>

<h4 id="c2-date">2.3 The crossing date</h4>
{fig(F("sun_crossings.png"), "Declination from the measured day length near each crossing, each year and station, drawn against days from that year's fitted crossing.")}
{table(["Station", "Year", "March crossing, measured", "September crossing, measured"], cross_rows)}
<p><b>What the measured data can and cannot settle.</b> The fitted crossings fall between {md(min(mdates))} and {md(max(mdates))} and between {md(min(sdates))} and {md(max(sdates))}, with a statistical spread of {min(sig_h):.0f} to {max(sig_h):.0f} hours. h₀ is solved from the solstice days and held fixed for the year. A change of 0.1° in h₀ between seasons moves the crossing by about {min(h_per_01):.0f} to {max(h_per_01):.0f} hours, and the March fits sit later than the September fits in every year at both stations. This method therefore fixes the crossing to within a few days, not to one day. Missing: a measured record of the Sun's height (for example a calibrated meridian-altitude series) good to 0.1°, which would fix the crossing date within hours. Without it, the date below is <b>computed</b>.</p>
<h5>Computed equinox times (astropy; Sun's apparent ecliptic longitude 0° and 180°): not measured</h5>
{table(["Year", "March crossing (UTC)", "September crossing (UTC)"], eq_rows)}
<p>Computed: the March crossing is on March 20 (UTC) in every year from 2016 to 2030, never March 21. The September crossing is on September 22 or 23, never September 21. The time moves about 6 hours later each year and steps back after each leap day, so the crossing is not "exactly on the same day" ({yt("S14", "7:34")}) in the way the presenter states. Computed daily change on 20 March 2025: {EQ["rates"]["march_equinox_2025"]["per_day"]:.3f}° a day; on 21 June 2025: {abs(EQ["rates"]["june_solstice_2025"]["per_day"]):.4f}° a day. The measured rates in 2.2 agree with these.</p>
{verdicts([
    ("One day after the crossing the Sun is one degree from the equator", "FALSE", f"Measured: {min(eqr):.2f} to {max(eqr):.2f}° a day at the crossings."),
    ("Then two, three, four and five degrees on the following days, one degree a day", "FALSE", f"Measured: {min(eqr):.2f} to {max(eqr):.2f}° a day; about 2° from the equator five days after the crossing, not 5°."),
    ("The crossing is exactly March 21 and September 21 every year", "FALSE", "Computed: March 20 and September 22 or 23 in every year 2016 to 2030. The measured day lengths place the crossings within a few days and cannot fix the date to one day.")],
    "FALSE", "Measured sunlight shows the Sun's declination changing by about 0.4° a day at the crossings and by almost nothing at the solstices.", key="claim2")}
</section>"""

# ================================================================ CLAIM 3: compass
cmp_rows = [(r["code"], E(r["name"].title() if r["name"].isupper() else r["name"]), f'{r["lat"]:+.2f}°', E(r["type"]), r["date"], f'{r["H"]:,.0f}', f'{r["Z"]:+,.0f}', f'<b>{r["I"]:+.2f}°</b>', f'{r["D"]:+.2f}°') for r in CMP]
north = [r for r in CMP if r["Z"] > 0]; south = [r for r in CMP if r["Z"] < 0]
mag_eq = min(CMP, key=lambda r: abs(r["I"]))
hmin = min(CMP, key=lambda r: r["H"]); hmax = max(CMP, key=lambda r: r["H"])
c3 = f"""
<section id="claim3"><h2>Claim 3. The compass: only level, it would point at your feet, and only north {badge("FALSE")}</h2>
<h3>(a) The claim</h3>
<blockquote>"A compass works only level; on a ball it would point at your feet; it points only north." <span class=qs>(dual-pole model summary, item S1.4; summary row 4)</span></blockquote>
{q("S15", "1:16:54", "If you move your compass from level and you move it at any direction, where's it's got to be over, you know, 10° or so, your compass doesn't work.", "1:17:03")}
{q("S15", "1:17:28", "as soon as you pull it down to the earth, it doesn't work right. And if you that's what you would have to do if you were on a ball. It would continuously you would have you would be pointing at the earth. >> Yeah. You' be pointing at your feet.")}
{q("S14", "1:28", "your compass only goes to the north. There's it doesn't go to the south. [...] if you reversed the compass, you should be pointing to the south and it doesn't work that way.")}
<p class=m>Register: S1.4 (summary), S14.1 ({yt("S14", "0:30")} to {yt("S14", "2:27")}), S11.8. The S15 quote is from the stream transcript; "You'd be pointing at your feet" ({yt("S15", "1:17:47")}) is said by the other speaker and agreed. In S14 the speaker at 1:28 is unclear in the captions (dossier note).</p>

{hyp_block("claim3")}
<h3>(b) Measured data and evidence</h3>
<p>INTERMAGNET observatories measure the full magnetic field vector every minute: X (toward geographic north), Y (east) and Z (down), in nanotesla. We took one day of 1-minute data from {len(CMP)} observatories, from {CMP[0]["lat"]:.1f}° N to {abs(CMP[-1]["lat"]):.1f}° S, through the British Geological Survey's INTERMAGNET web service. Only definitive, quasi-definitive and provisional data are used; "variation" data have no absolute baseline and are left out (Mbour, Antananarivo and Dumont d'Urville had only variation data for these days).</p>
<p>Standard definitions (IAGA): horizontal strength H = √(X² + Y²); inclination (dip) I = atan(Z / H), positive when the field points down; declination D = atan(Y / X), the angle of a level needle from geographic north.</p>
{fig(F("compass_dip.png"), "Measured inclination against latitude. The field points down into the ground in the north (positive), passes through level near the magnetic equator, and points up out of the ground in the south (negative).")}
{table(["Code", "Observatory", "Latitude", "Data type", "Day", "H (nT)", "Z (nT), + down", "Inclination I", "Declination D"], cmp_rows)}
{fig(F("compass_needles.png"), "Side view of the measured field at eight observatories. A free dip needle (red) lines up with the whole field and tilts with it. A level needle (blue) can only turn in the level plane and lines up with H.")}
<h4 id="c3-what">3.1 What the measurements say about a compass</h4>
<ul>
<li><b>The field dips, measured.</b> At {len(north)} northern observatories the field points down into the ground (Z positive); at {len(south)} southern ones it points up (Z negative). The dip reaches {max(r["I"] for r in CMP):+.1f}° at {E(max(CMP, key=lambda r: r["I"])["name"])} and {min(r["I"] for r in CMP):+.1f}° at {E(min(CMP, key=lambda r: r["I"])["name"])}. Near {E(mag_eq["name"])} it is {mag_eq["I"]:+.2f}°, almost level.</li>
<li><b>A free needle points into the ground.</b> A needle free to tilt (a dip needle) lines up with the whole field. At {E(max(CMP, key=lambda r: r["I"])["name"])} it points {max(r["I"] for r in CMP):.0f}° below level, almost at the feet. This is the measured field on the ground people stand on. It is the reason compasses are made with a level card or a balanced needle.</li>
<li><b>A level needle has a level field to follow everywhere.</b> H is {hmin["H"]:,.0f} nT at {E(hmin["name"])} and {hmax["H"]:,.0f} nT at {E(hmax["name"])}, and it is not zero at any of the {len(CMP)} observatories. A level compass lines up with H at all of them. "Level" at each observatory means perpendicular to the local plumb line there.</li>
<li><b>A needle has two ends.</b> The measured horizontal field gives one line through each observatory. The needle's north end points one way along it, its south end the other way. In the north the field dips under the north end; in the south it dips under the south end. At {E(next(r for r in CMP if r["code"] == "SBA")["name"])} the level field points {next(r for r in CMP if r["code"] == "SBA")["D"]:.0f}° east of geographic north, so there the north end of a needle points to the south-east.</li>
</ul>
{verdicts([
    ("A compass works only when held level", "TRUE", "A standard compass reads the level part of the field, H. Tilted far from level the needle binds. This holds at every observatory."),
    ("On a ball the needle would point at your feet, so a compass could not work", "FALSE", f"The measured field already dips into the ground, by up to {max(r['I'] for r in CMP):.0f}°. Level compasses work at all {len(CMP)} observatories because H is never zero."),
    ("A compass only points north; reversed, it does not point south", "FALSE", "The measured horizontal field is one line; the two ends of a needle point both ways along it. The dip changes sign from north to south.")],
    "FALSE", f"The measured field dips into the ground in the north and out of it in the south, and it has a level part at every observatory from {CMP[0]['lat']:.0f}° N to {abs(CMP[-1]['lat']):.0f}° S. That is what a compass needs; the measured field does not match the claim that it cannot work.", key="claim3")}
</section>"""

# ================================================================ gallery parse (for claim 5)
gt = open(os.path.join(GAL, "Star_Trails_Before_After_Gallery.html")).read()
seg = gt[gt.index('id="all"'):]; seg = seg[:seg.index("</table>")]
GROWS = []
for n, r in re.findall(r'<tr><td><a href="#c(\d+)">\d+</a></td>(.*?)</tr>', seg):
    c = [html.unescape(re.sub("<[^>]+>", "", x)) for x in re.findall(r"<td[^>]*>(.*?)</td>", r)]
    if len(c) == 11:  # gallery with the "Listed lon." column
        c = c[:4] + c[5:]
    GROWS.append(dict(n=int(n), name=c[0], region=c[1], set=c[2], listed=c[3], lat=c[4], rot=c[5], rotd=c[6], slope=c[7], sloped=c[8], verdict=c[9]))
from collections import Counter
VC = Counter(r["verdict"] for r in GROWS)
fv = lambda s: VC.get(s, 0)
V_FIX, V_CLOSE, V_DRIFT, V_NONE = (fv("The trails measure like the fixed sky"), fv("The trail slope is closer to the fixed sky than to the drifting sky"),
                                   fv("The trail slope is closer to the drifting sky than to the fixed sky"), fv("No verdict"))
rotp = [(float(r["rot"]), float(r["rotd"])) for r in GROWS if r["rot"] and r["rotd"]]
import statistics as stt
rot_med = stt.median(a for a, b in rotp); rotd_med = stt.median(b for a, b in rotp); rot_better = sum(1 for a, b in rotp if a < b)
slp = [(float(r["slope"]), float(r["sloped"])) for r in GROWS if r["slope"] and r["sloped"]]
slope_med = stt.median(a for a, b in slp); sloped_med = stt.median(b for a, b in slp)
southl = [r for r in GROWS if r["region"] == "South" and r["lat"] not in ("", "n.m.")]

# southern footage with a measured latitude (claim 5)
s_dif = [abs(float(r["lat"]) - float(r["listed"])) for r in southl]
s_tol = 2.0; s_ok = sum(1 for d in s_dif if d <= s_tol)
s_bad = [(r, d) for r, d in zip(southl, s_dif) if d > s_tol]
s_bad_txt = ("The other " + str(len(s_bad)) + " miss by " + " and ".join(f"{d:.2f}° ({E(r['name'])})" for r, d in s_bad) + ".") if s_bad else ""
s_rows = [(str(r["n"]), E(r["name"]), r["listed"] + "°", r["lat"] + "°", f'{float(r["lat"]) - float(r["listed"]):+.2f}°', E(r["verdict"])) for r in southl]

# ================================================================ CLAIM 5: the named zone
nauru_map = TF("presenter_sheet.jpg")
three = GX.three_ways(); dalone = GX.doppler_alone()
photos = [(os.path.join(TN, "figs/station_photos", a), c) for a, c in (
    ("KIRI_GNSS_pillar_Betio_2019.png", "KIRI GNSS station, Betio, Tarawa, December 2019. Photo: Lal et al. (2022), CC BY 4.0."),
    ("NAUR_GNSS_pillar_Yaren_2019.png", "NAUR GNSS station, Yaren, Nauru, October 2019. Photo: Lal et al. (2023), CC BY 4.0."),
    ("NAUR_reference_marks_sketch.png", "NAUR and its three reference marks RM1 to RM3, 20.1 to 20.9 m away (magnetic bearings, not to scale). Sketch: Lal et al. (2023), CC BY 4.0."))]
gnss_rows = [(f'{E(g["an"])} ({g["a"]}) to {E(g["bn"])} ({g["b"]})', f'<b class=gr>{g["geod"]:,.1f}</b>', f'<span class=rd>{g["sheet"]:,.0f}</span>', f'{g["sheet"] / g["geod"]:.0f}×')
             for g in PR["gnss"] if g["a"] in ("KIRI", "KRTM")]
gps_rows = [(g["sat"], f'{g["a"]} to {g["b"]}', f'{g["dt"]:.1f} s', f'{g["globe_km"]:,.0f}', f'<span class=gr>{g["globe_kms"]:.3f}</span>', f'{g["sheet_km"]:,.0f}', f'<span class=rd>{g["sheet_kms"]:.1f}</span>') for g in PR["gps_segments"]]
dor_rows = [(f'{d["chain"]}', f'{d["a"]} to {d["b"]}', f'{d["dt"]:.2f} s', f'{d["globe_km"]:,.1f}', f'<span class=gr>{d["globe_kms"]:.3f}</span>', f'{d["sheet_km"]:,.0f}',
             (f'<span class=rd>{d["sheet_kms"]:.1f}</span>' if d["cross"] else f'{d["sheet_kms"]:.1f}'), "yes" if d["cross"] else "no") for d in PR["doris"]]
fl_rows = [(f'{f["frm"]} to {f["to"]}', E(f["airline"]), f'{f["block"]:.0f} min', f'{f["globe_km"]:,.0f}', f'<span class=gr>{f["globe_kmh"]:,.0f}</span>', f'{f["sheet_km"]:,.0f}', f'<span class=rd>{f["sheet_kmh"]:,.0f}</span>')
           for f in PR["flights"] if f["frm"] < f["to"] or (f["to"], f["frm"]) not in {(x["frm"], x["to"]) for x in PR["flights"]}]
cab_rows = [(E(c["cable"]), f'{E(c["a"])} to {E(c["b"])}', f'{c["globe_km"]:,.0f}', f'<span class=gr>{c["max_km"]:,.0f}</span>', f'<span class=rd>{c["sheet_km"]:,.0f}</span>')
            for c in PR["cables"] if any(w in c["a"] + c["b"] for w in ("Kiribati", "Tonga", "Polynesia", "Samoa", "Tokelau", "Nauru"))]
png = [p for p in PR["pings"] if p["rtt"] < 120]
ping_rows = [(E(p["probe"]), E(p["target"]), f'{p["rtt"]:.1f} ms', f'{p["globe_km"]:,.0f}', f'<span class=gr>{p["dmax_vac"]:,.0f}</span>', f'<span class=rd>{p["sheet_km"]:,.0f}</span>') for p in png]
DL = PR["dateline"]; JV = PR["jarvis"]
dsum = gd
c4 = f"""
<section id="claim4"><h2>Claim 4. The named zone: 1° N and 1° S very far apart near the date line {badge("FALSE")}</h2>
<h3>(a) The claim</h3>
<blockquote>Caller: +1° and −1° latitude are close near Africa but far apart at the date line, is that accurate? Reply: "Yes. [...] one north and one south, as you get to the international day, you're going to be very far away from each other. Yes." <span class=qs>({yt("S17", "41:21")} to {yt("S17", "41:33")})</span> Caller: "And so if we could show that that's not the case, then that would falsify that map." <span class=qs>({yt("S17", "41:37")})</span> Reply: "Oh, yeah, for sure." <span class=qs>({yt("S17", "41:43")})</span></blockquote>
{q("S18", "1:33:16", "the fossil viable uh data is going to be when you get to those positions like where um above let's say Tonga on the east and then on the west let's say uh French Polynesian up towards uh [...] Jarvis and Kabati in those areas that's where it's going to be")}
<p class=m>Register: S17.1, S18.1. "fossil viable" ({yt("S18", "1:33:02")}) and "Kabati" ({yt("S18", "1:33:02")}) are caption errors for "falsifiable" and "Kiribati". The presenter also says the map's coordinates are the globe's: "It's exactly the same and we can put it all on the map to where um it will represent exactly the same coordinates or data points that they have." ({'<a class=ts href="https://www.youtube.com/watch?v=qYaNg4izRtc&amp;t=424s">S9 7:04</a>'})</p>

{hyp_block("claim4")}
<h3>(b) Measured data and evidence</h3>
<h4 id="c4-sheet">4.1 The presenter's sheet</h4>
{fig(nauru_map, "The presenter's map with Tarawa and Nauru placed by the digitised grid (rings every 15°, meridians every 15°). Tarawa is at the top edge, Nauru at the bottom.", w=1300)}
<p>Distances on the sheet come from the digitised grid of the presenter's own map scan: each latitude and longitude goes to a point on the sheet in km, and the distance is the straight line between the two points. On the 180° line, 1° N and 1° S are <b class=rd>{DL["sheet_km"]:,.0f} km</b> apart on the sheet; on the 0° line they are {DL["sheet_km_0"]:,.0f} km apart. On the globe both pairs are {DL["globe_km"]:,.0f} km apart.</p>

<h4 id="c4-tn">4.2 Tarawa and Nauru: the measured distance</h4>
<p>Tarawa (Kiribati, {gst["kiri_last"]["lat"]:.2f}° N, {gst["kiri_last"]["lon"]:.2f}° E) and Nauru ({abs(gst["naur_last"]["lat"]):.2f}° S, {gst["naur_last"]["lon"]:.2f}° E) are either side of the equator near the 180° line, inside the presenter's zone. Each island has a permanent GNSS survey station.</p>
{table(["Measurement", "Measured", "Presenter's sheet"], [
    (f'Survey stations, {gst["days"]:,} daily solutions, {gst["first_year"]:.1f} to {gst["last_year"]:.1f}', f'<b class=gr>{gst["geodesic_mean_m"]:,.3f} m</b> on the ellipsoid; day-to-day spread {gst["geodesic_std_m"] * 1000:.1f} mm', f'<span class=rd>{SHEET:,.0f} km</span>'),
    ("Straight chord between the antennas", f'{gst["chord_mean_m"]:,.3f} m', ""),
    ("Our own solution from raw pseudoranges, 1 November 2026", f'chord {spp["chord_from_raw_m"]:,.1f} m ({spp["diff_m"]:+.1f} m from the survey)', ""),
    ("Shared-satellite single differences", f'{ev["sd_median"] / 1000:,.3f} km', ""),
    ("Double difference G28 minus G10", f'{ev["one_G28_G10"]["len"] / 1000:,.3f} km ± {ev["one_G28_G10"]["sig"]:.1f} m', ""),
    ("Doppler zero crossings only (no pseudoranges)", f'{db["base_km"]:,.3f} ± {db["sigma_km"]:.3f} km', ""),
    ("GPS satellites tracked by both stations at the same moment", f'median {spp["common_gps_median"]:.0f} (range {spp["common_gps_min"]} to {spp["common_gps_max"]})', "two receivers 39,853 km apart could not share one sky")])}
{fig(TF("gnss_baseline.png"), f"Tarawa to Nauru on {gst['days']:,} days from {gst['first_year']:.1f} to {gst['last_year']:.1f}. Mean {gst['geodesic_mean_m']:,.3f} m; trend {gst['trend_mm_per_year']:+.2f} mm a year (plate motion).")}
<div class=g3>{''.join(f'<figure><img src="{b64(p, 900)}"><figcaption>{c}</figcaption></figure>' for p, c in photos)}</div>
<p class=m>Survey teams from the Pacific Community and Geoscience Australia visited both stations and their tide gauges in 2019 (Lal et al., 2022; Lal et al., 2023).</p>
{gx_html(GX.explanation(), "c4")}
{gx_html(GX.doppler(), "c4")}
{gx_html(three, "c4")}
{gx_html(dalone, "c4")}
{fig(TF("shots/doris_betb.png"), "The public DORIS pass simulator with the Betio to Futuna segment selected (measured 343.08 s). On the presenter's map the segment needs 112.65 km/s; on the globe 5.79 km/s along the lap.")}

<h4 id="c4-zone">4.3 More pairs in the named zone</h4>
<p><b>Jarvis.</b> Jarvis Island (0.37° S, 160.00° W) has no GNSS station, no DORIS beacon, no airport and no cable landing in our sources. The nearest station is Kiritimati, Kiribati (KRTM), {JV["km_to_krtm"]:,.0f} km away. Kiritimati stands in for Jarvis below.</p>
<h5>GNSS survey stations (Nevada Geodetic Laboratory daily positions; Kiritimati's last solution is from 2015)</h5>
{table(["Pair (north to south of the equator)", "Measured, ellipsoid km", "Presenter's sheet km", "Sheet ÷ measured"], gnss_rows)}
<h5>DORIS: Sentinel-6A segments between beacons (measured times; sub-points from the element set)</h5>
{table(["Chain", "Segment", "Measured time", "Globe km", "Globe km/s", "Sheet km", "Sheet km/s", "Crosses the equator near 180°"], dor_rows)}
<p>One satellite, one orbit: {min(d["globe_kms"] for d in PR["doris"]):.3f} to {max(d["globe_kms"] for d in PR["doris"]):.3f} km/s on every segment on the globe. On the sheet the speed jumps to {" and ".join(f"{d['sheet_kms']:.1f}" for d in PR["doris"] if d["cross"])} km/s on exactly the segments that cross the equator near the 180° line ({", ".join(f"{d['a']} to {d['b']}" for d in PR["doris"] if d["cross"])}) and stays at {min(d["sheet_kms"] for d in PR["doris"] if not d["cross"]):.1f} to {max(d["sheet_kms"] for d in PR["doris"] if not d["cross"]):.1f} km/s on all the others.</p>
<h5>GPS: closest-approach segments across the equator near 180° (21 stations, 1 November 2026)</h5>
{table(["Satellite", "Segment", "Measured time", "Globe km", "Globe km/s", "Sheet km", "Sheet km/s"], gps_rows)}
<p>Over all {PR["gps_segments_all"]["n"]} GPS segments the sub-point speed on the globe has a median of {PR["gps_segments_all"]["med"]:.3f} km/s. The {len(gps_rows)} segments that cross the equator near 180° give the same value on the globe and {min(g["sheet_kms"] for g in PR["gps_segments"]):.0f} to {max(g["sheet_kms"] for g in PR["gps_segments"]):.0f} km/s on the sheet.</p>
<h5>Scheduled flights across the equator in the zone</h5>
{table(["Route", "Airline", "Fastest block time", "Globe km", "Globe km/h", "Sheet km", "Sheet km/h"], fl_rows)}
<h5>Undersea cables across the equator in the zone (the cable between two landings is at most the system's published length)</h5>
{table(["Cable", "Landings", "Globe km", "Published length of the whole system, km", "Sheet km"], cab_rows)}
<p>The Honotua cable joins Tahiti to Hawaii with 4,805 km of cable in all; the sheet puts its two ends about 36,000 km apart. The East Micronesia Cable System joins Tarawa, Nauru, Kosrae and Pohnpei with 2,250 km in all; the sheet puts Tarawa and Nauru 39,857 km apart.</p>
<h5>Internet round trips across the equator near 180° (fastest)</h5>
{table(["Probe", "Target", "Minimum round trip", "Globe km", "Most the path can be, at the vacuum speed of light, km", "Sheet km"], ping_rows)}
<p>A signal cannot go faster than light. Half the round trip times c is the longest the one-way path can be. Every pair is shorter than its sheet distance by a wide margin. The Guam probe bounds Tarawa to Nauru directly: Guam to Nauru {gn_ms:.2f} ms plus Guam to Tarawa {gt_ms:.2f} ms gives at most <b class=gr>{bound_vac:,.0f} km</b> between the two islands, against the sheet's {SHEET:,.0f} km (amendment <a href="#a5">A5</a>).</p>
{fig(F("pairs_zone.png"), "Measured or bounded distance (green) against the presenter's sheet (red), for pairs across the equator in the named zone.")}
{verdicts([
    ("1° N and 1° S are very far apart near the date line", "FALSE", f"Tarawa to Nauru: {GL:,.1f} km measured by survey and by three independent GNSS methods; sheet {SHEET:,.0f} km. On the globe 1° N to 1° S is {DL['globe_km']:,.0f} km; on the sheet {DL['sheet_km']:,.0f} km."),
    ("Showing they are not far apart falsifies the map", "TRUE", "The presenter's own test; the measurements in this section apply it."),
    ("The falsifiable data is near Tonga, French Polynesia, Jarvis and Kiribati", "TRUE", f"The zone carries survey stations, DORIS beacons, flights, cables and pings. Every pair across the equator there measures {min(g['geod'] for g in PR['gnss'] if g['a'] in ('KIRI', 'KRTM')):,.0f} to {max(g['geod'] for g in PR['gnss'] if g['a'] in ('KIRI', 'KRTM')):,.0f} km, not the sheet's 37,000 to 40,000 km.")],
    "FALSE", f"In the zone the presenter chose, every measured pair across the equator matches the globe distance and is {min(g['sheet'] / g['geod'] for g in PR['gnss'] if g['a'] in ('KIRI', 'KRTM')):.0f} to {max(g['sheet'] / g['geod'] for g in PR['gnss'] if g['a'] in ('KIRI', 'KRTM')):.0f} times shorter than the sheet. By the test the presenter accepted, the sheet distance does not match the measurements.", key="claim4")}
</section>"""

# ================================================================ CLAIM 6: star trails
how = re.search(r'<div class="concl"><p><b>How to read a star-trail image\.</b>(.*?)</div>', bd, re.S).group(0)
how = how.replace('reads the "magnetic field line" look as', f'reads the look of "magnetic field lines" ({yt("S14", "4:21")}) as')
assert "magnetic field lines\" (<a" in how
how = how.replace("completely, so it is not physical.", "completely, so the look is not a property of the sky.")
how = how.replace('<div class="concl">', '<div class=key>').replace("in the Star Trails before-and-after gallery ", "in the Star Trails before-and-after gallery ")
hr_q = lambda pg, txt: f'<blockquote>"{E(txt)}" <span class=qs>(Hickson &amp; Richardson, 1998, p. {pg})</span></blockquote>'
mc = J(os.path.join(GADD, "CraterLake_StabilizedSky_Brummel_zRTJ5ISmVXE_mount_conversion.json"))
ang = float(re.search(r"pole of the trails[^:]*: ([0-9.]+)°", open(os.path.join(GADD, "run.log")).read()).group(1))
DF = lambda n: os.path.join(DOS, "figs", n)
rows2 = json.load(open(os.path.join(DOS, "dp_rows.json")))
r2 = next(r for r in rows2 if r[0] == "2"); r7 = next(r for r in rows2 if r[0] == "7")
# ---------------------------------------------------------------- one axis for both hemispheres (Star Trails app test hemisphere_split)
KF = "One axis lays both hemispheres flat: the north and south poles are the two ends of one line, so the trails do not converge or diverge."
HS = lambda k: J(os.path.join(HERE, "data", "hemisphere_split", k + "_split.json"))
HS_ROWS = [("Paranal, Chile (two poles; Heyer, ESO)", "Paranal_Chile_S24.6_Heyer_ESO_twopole"), ("Kenya (0°; Zimmerman, 2002)", "Kenya_N0_Zimmerman_2002_APOD_panorama"),
           ("Quilotoa, Ecuador (0.9° S; Patrier, 2013)", "Quilotoa_Ecuador_S0.9_Patrier_2013"), ("Tatacoa, Colombia (3.2° N; Toro, 2024)", "Tatacoa_Colombia_N3.2_Toro_2024"),
           ("Ecuador, pole to pole (0.0°; Guisard, 2010), image circle taken as 90°", "Equator_Ecuador_0.0_Guisard_2010_TWAN_poletopole_allsky")]
GF = HS("Equator_Ecuador_0.0_Guisard_2010_TWAN_poletopole_allsky_lensfitted")["lens_free"]
pair = lambda d, k: f'{d["miss_near"][k]:.2f} / {d["miss_far"][k]:.2f}'
hs_rows = []
for nm, k in HS_ROWS:
    d = HS(k)
    if "Guisard" in k:
        hs_rows.append(("Ecuador, pole to pole (0.0°; Guisard, 2010), lens fitted", f'{d["near_points"]:,} / {d["far_points"]:,}', f'<b class=gr>{GF["angle_near_far_deg"]:.2f}°</b> ± {GF["angle_near_far_boot_sd_deg"]:.2f}', pair(GF, "common"), pair(GF, "own"), "", "", ""))
        nm, pts = "same, image circle taken as 90°", ""
    else:
        pts = f'{d["near_points"]:,} / {d["far_points"]:,}'
    hs_rows.append((nm, pts, (f'<b class=gr>{d["angle_near_far_deg"]:.2f}°</b>' if "Guisard" not in k else f'{d["angle_near_far_deg"]:.2f}°') + f' ± {d["angle_near_far_boot_sd_deg"]:.2f}',
                    pair(d, "common"), pair(d, "own"), f'<span class=gd>{pair(d, "off5")}</span>', f'<span class=gd>{pair(d, "off20")}</span>', f'<span class=gd>{pair(d, "drift")}</span>'))
HS_ANG = [HS(k)["angle_near_far_deg"] for _, k in HS_ROWS[:4]] + [GF["angle_near_far_deg"]]
KEYF = f"""<div class=kf><p><b>Key finding. {KF}</b> At the equator one photo holds the trails of both hemispheres. The Star Trails app fits one axis from all trails at once, north and south together, and every trail of both hemispheres lands on its own flat row of declination, from −90° to +90°. Fitted from each hemisphere alone, the two axes are one line within <b class=gr>{min(HS_ANG):.2f}°</b> to <b class=gr>{max(HS_ANG):.2f}°</b> in {len(HS_ANG)} equator photos (<a href="#c5-split">5.2</a>). If the two hemispheres turned about two different axes, the one-axis fit would leave one half curved: a second axis only 5° off misses that half by up to 4.4°, and the drifting sky by 14° to 19°.</p></div>"""

c5 = f"""
<section id="claim5"><h2>Claim 5. Star trails: north and south converge and diverge, two separate rotations {badge("FALSE")}</h2>
{KEYF}
<h3>(a) The claim</h3>
<blockquote>"well the problem is with that is you're on a ball and you're not on a flat pane with the two spheres spinning above you are two discs spinning above you you would have these lines would be completely straight you could not get it curved lines completely opposite directions from you" <span class=qs>({yt("S2", "3:42")} to {yt("S2", "4:07")})</span></blockquote>
<blockquote>"when they move to the West they diverge away from each other and then if you go to the other side ... they converge right here" <span class=qs>({yt("S2", "3:24")} to {yt("S2", "3:42")})</span></blockquote>
{q("S15", "1:32:51", "So you can't you can't say that you're going to look out at the sky and see that star from the s southern celestial uh disc come around and then meet up with another star that's from the northern. It's not going to do that.")}
{q("S19", "2:52:15", "No, they don't. Show me that. Show me the the north and the south of stars staying parallel around a 360 degree ball. They converge and diverge no matter what you do with star trails.")}
{q("S19", "2:59:33", "the whole thing is corrected for with the Williams and PLA official company that's does the nautical suppliers that they're not just some kind of like pseudocience company. Williams and Pla has those star wheels the north on one side and the south on on the other. The south actually literally is counterclockwise as opposed to clockwise. They literally go the opposite direction and they're separate completely and they do converge and diverge unless you can show me any different.")}
{q("S19", "3:06:55", "I found a paper on it.")}
<blockquote>Summary rows: "{E(r2[1])}" (row 2); "{E(r7[1])}" (row 7). <span class=qs>(dual-pole model summary, S1.2 and S1.7)</span></blockquote>
<p class=m>Register: S2.1, S2.3, S19.1 ({yt("S19", "2:51:47")} to {yt("S19", "2:52:42")}; {yt("S19", "2:59:33")} to {yt("S19", "3:00:01")}), S19.2, S19.3, rows 2 and 7. The S19 stream captions do not name the speakers; the dossier gives these lines to the stream's speakers arguing for the model (Tayler and Dave), not to the presenter. "Williams and PLA" ({yt("S19", "2:59:33")}) is the caption for Weems &amp; Plath. The paper posted at {yt("S19", "3:06:55")} is Hickson and Richardson (1998).</p>

{hyp_block("claim5")}
<h3>(b) Measured data and evidence</h3>
{how}
<h4 id="c5-gal">5.1 The footage gallery: {len(GROWS)} footage through the Star Trails app</h4>
<p>Each footage is run through the Star Trails app (v0.2.7). The app finds one rotation from the footage alone and redraws the image about that rotation's pole. It then runs two checks against a fixed sky (one rotation) and a drifting sky (stars that move 0.25° away from the celestial equator for each degree turned): a rotation test (how far one rotation misses each star after the longest frame gap) and a slope test (how much the trails tilt in the declination layout).</p>
{table(["App verdict", "Footage"], [
    ("The trails measure like the fixed sky", f"<b class=gr>{V_FIX}</b>"),
    ("The trail slope is closer to the fixed sky than to the drifting sky", f"<b class=gr>{V_CLOSE}</b>"),
    ("The trail slope is closer to the drifting sky than to the fixed sky", f"<b class=rd>{V_DRIFT}</b>"),
    ("No verdict: the fit is not good enough (pole at the frame edge, lens not known, streak directions disagree)", str(V_NONE)),
    ("All footage", f"<b>{len(GROWS)}</b>")])}
<ul><li>Rotation test, {len(rotp)} videos with both values: one rotation misses by a median of <b class=gr>{rot_med:.2f} px</b> on the footage; the drifting sky drawn from the same footage misses by {rotd_med:.2f} px. The footage fits one rotation better in {rot_better} of {len(rotp)}.</li>
<li>Slope test, {len(slp)} footage: median trail slope in the declination layout <b class=gr>{slope_med:.4f}°/°</b> on the footage, against {sloped_med:.4f}°/° for the drifting sky.</li>
<li>The {V_DRIFT} drift-like results: Bromo, Indonesia, 2020 (one stacked photo, slope 0.1395°/°, latitude not measurable) and ESO Roque de los Muchachos fulldome, 2015 (slope 0.3246°/°, above the drifting sky's own 0.2481°/°; latitude not measurable). A slope above the drifting control's own value does not match a drifting sky either.</li></ul>
<h5>Equator: Quilotoa, Ecuador (0.9° S)</h5>
{grid([(GI("Quilotoa_Ecuador_S0.9_Patrier_2013_before.jpg"), "Before: the stacked photo (Patrier, 2013)."), (GI("Quilotoa_Ecuador_S0.9_Patrier_2013_dec_real.jpg"), "After: declination layout about the one fitted pole. Flat rows."), (GI("Quilotoa_Ecuador_S0.9_Patrier_2013_dec_drift.jpg"), "Drifting sky from the same photo: chevrons that cross the rows.")])}
{sph("Quilotoa_Ecuador_S0.9_Patrier_2013", "Photo: Patrier (2013).")}
<h5>Equator, both poles in one frame: all-sky at 0.0°, Ecuador</h5>
{grid([(GI("Equator_Ecuador_0.0_Guisard_2010_TWAN_poletopole_allsky_before.jpg"), "Before: both celestial poles in one frame (Guisard, 2010, TWAN)."), (GI("Equator_Ecuador_0.0_Guisard_2010_TWAN_poletopole_allsky_dec_real.jpg"), "After: one rotation about one axis lays every trail of both halves flat."), (GI("Equator_Ecuador_0.0_Guisard_2010_TWAN_poletopole_allsky_dec_drift.jpg"), "Drifting sky: chevrons.")])}
{sph("Equator_Ecuador_0.0_Guisard_2010_TWAN_poletopole_allsky", "Photo: Guisard (2010), TWAN.")}
<h5>South: Paranal, Chile (24.6° S), two poles</h5>
{grid([(GI("Paranal_Chile_S24.6_Heyer_ESO_twopole_before.jpg"), "Before: trails about both poles (Heyer, ESO)."), (GI("Paranal_Chile_S24.6_Heyer_ESO_twopole_dec_real.jpg"), "After: flat rows about one axis."), (GI("Paranal_Chile_S24.6_Heyer_ESO_twopole_dec_drift.jpg"), "Drifting sky: chevrons.")])}
{sph("Paranal_Chile_S24.6_Heyer_ESO_twopole", "Photo: Heyer, ESO.")}
<h5>North: Delicate Arch, Utah (38.7° N), 360 footage</h5>
{grid([(GI("ARCHES_203_1110_orig.jpg"), "Original 360 frame. Footage: Brady (2017)."), (GI("ARCHES_203_1110_dec_real.jpg"), "After: declination layout, flat rows."), (GI("ARCHES_203_1110_dec_drift.jpg"), "Drifting sky: chevrons.")])}
{sph("ARCHES_203_1110", "Footage: Brady (2017).")}
<h5>North: VERITAS, Arizona (31.7° N), all-sky camera</h5>
{grid([(GI("VERITAS_20261127_orig.jpg"), "Original frame. Credit: VERITAS all-sky camera, Fred Lawrence Whipple Observatory basecamp, Arizona, 27 November 2026, https://veritas.sao.arizona.edu. Used for non-commercial scientific review."), (GI("VERITAS_20261127_dec_real.jpg"), "After: flat rows; latitude from the stars 29.82° N."), (GI("VERITAS_20261127_dec_drift.jpg"), "Drifting sky: chevrons.")])}
{sph("VERITAS_20261127", "Credit: VERITAS all-sky camera, Fred Lawrence Whipple Observatory basecamp, Arizona, 27 November 2026, https://veritas.sao.arizona.edu. Used for non-commercial scientific review.")}
<h4 id="c5-split">5.2 One axis for both hemispheres, measured</h4>
<p>At the equator both celestial poles stand on the horizon, and one photo holds the trails of both hemispheres. The dual-pole model has the two hemispheres turn about two separate axes. If that were so, an axis fitted from the northern trails alone and an axis fitted from the southern trails alone would point in different directions, and one axis fitted from all trails would leave one hemisphere curved. The test fits the axis three times on each photo: from one hemisphere, from the other, and from both.</p>
<p><b>Photos and tool.</b> The equator stacked photos of the gallery that show trails on both sides of the celestial equator; the Star Trails app (photo mode: the pole from the direction of the trails), run again on each photo with the current build.</p>
<ol><li>The app measures the direction of the trail at 20,000 points of the photo and fits the lens rule and one axis to all of them (equation 1).</li>
<li>The points are split by the fitted celestial equator: the trails of one hemisphere on one side, the other hemisphere on the other.</li>
<li>With the lens held, the axis is fitted again from each hemisphere alone.</li>
<li>The angle between the two one-hemisphere axes is taken as lines (equation 2); 30 resamples of the points give its spread.</li>
<li>Each hemisphere's median miss (equation 3) is computed under the common axis, under its own axis, under a second axis 5° and 20° off, and under the drifting sky.</li></ol>
<p><b>Equation 1, axis fitted to the trail directions (standard definition used).</b> ŝ = argmin<sub>s</sub> Σ<sub>i</sub> ρ(sin(φ<sub>i</sub> − ψ<sub>i</sub>(s))), where ψ<sub>i</sub>(s) is the direction in the image of s × v<sub>i</sub>.<br><i>where</i> ŝ: fitted axis, a unit vector in the camera frame; s: trial axis; φ<sub>i</sub>: measured direction of the trail at point i in the image, degrees; v<sub>i</sub>: direction on the sky of the pixel of point i, a unit vector, from the fitted lens rule; ψ<sub>i</sub>(s): direction in the image that a turn about s gives at point i, degrees; ρ: soft-L1 loss (scale 0.1), which limits the weight of stray points (ground lights, a meteor).</p>
<p><b>Equation 2, angle between two axes (standard definition used).</b> θ = arccos |ŝ<sub>1</sub> · ŝ<sub>2</sub>|.<br><i>where</i> ŝ<sub>1</sub>, ŝ<sub>2</sub>: axes fitted from hemisphere 1 alone and hemisphere 2 alone, unit vectors; θ: angle between the two axes as lines, degrees. θ = 0: one line; the north pole of one and the south pole of the other are then 180° apart.<br><b>Worked example.</b> Paranal (two poles; Heyer, ESO): ŝ<sub>1</sub> = (−0.8975, 0.4398, −0.0344), ŝ<sub>2</sub> = (−0.8981, 0.4387, −0.0296); ŝ<sub>1</sub> · ŝ<sub>2</sub> = 0.999987, so θ = arccos 0.999987 = <b class=gr>0.29°</b>: the two hemispheres turn about one line.</p>
<p><b>Equation 3, median miss of a hemisphere under an axis (standard definition used).</b> m(s) = median<sub>i</sub> |arcsin sin(φ<sub>i</sub> − ψ<sub>i</sub>(s))|.<br><i>where</i> m(s): median angle between the measured trail direction and the direction that the axis s gives, over the points of one hemisphere, degrees. Drifting sky: ψ<sub>i</sub> is replaced by the direction of a star whose declination moves 0.25° away from the celestial equator for each degree turned (the control of the Star Trails app).<br><b>Worked example.</b> Quilotoa, hemisphere 2: m = <b class=gr>0.39°</b> under the common axis and <b class=gr>0.39°</b> under its own axis; under a second axis 5° off, <span class=gd>2.7°</span>; under the drifting sky, <span class=gd>15.7°</span>.</p>
{table(["Photo", "Points (hemisphere 1 / 2)", "Angle θ between the two axes", "Common axis", "Own axis", "Axis 5° off", "Axis 20° off", "Drifting sky"], hs_rows)}
<p class=m>Median miss of each hemisphere in degrees (hemisphere 1 / hemisphere 2). Green: measured. Gold: comparison with the two-axis model and the drifting sky.</p>
<p>In all {len(HS_ANG)} photos the axis from the northern trails alone and the axis from the southern trails alone are one line within <b class=gr>{min(HS_ANG):.2f}°</b> to <b class=gr>{max(HS_ANG):.2f}°</b>. The common axis misses each hemisphere by at most 0.06° more than that hemisphere's own axis, with the lens fitted. A second axis 5° off misses by <span class=gd>1.2°</span> to <span class=gd>4.4°</span>, one 20° off by <span class=gd>4.2°</span> to <span class=gd>20.3°</span>, and the drifting sky by <span class=gd>14.0°</span> to <span class=gd>19.4°</span>.</p>
<p>On the pole-to-pole all-sky photo (Guisard, 2010) both poles sit at the edge of the image circle. With the circle taken as 90° from the lens axis, the two hemisphere axes come out 3.68° apart. With the lens scale and centre fitted from the trails (scale {GF["scale_ratio"]:.3f} times, centre moved {(GF["centre_shift_px"][0] ** 2 + GF["centre_shift_px"][1] ** 2) ** 0.5:.0f} px), the median miss of all points falls from 0.74° to {GF["fit_median_deg"]:.2f}° and the two axes are <b class=gr>{GF["angle_near_far_deg"]:.2f}°</b> apart: the 3.68° came from the assumed lens field, not from the sky. Two more equator photos are left out of the table: in one hemisphere their trail directions miss the fit by a median of 3.4° (Lembeh, Indonesia) and 11.0° (Paranal, Wesson, 2014), too scattered to fix an axis to under a degree.</p>
{fig(F("split/split_guisard.png"), "Pole-to-pole all-sky photo at the equator (Guisard, 2010, TWAN), declination layout about the one fitted axis. Top: measured; every trail of both hemispheres lies on its own flat row, from the pole at the bottom to the other pole at the top. Middle and bottom: where the upper hemisphere's trails would run if that hemisphere turned about a second axis 5° or 20° off (red). Source: Star Trails app.", w=1400, width="80%")}
{fig(F("split/split_quilotoa.png"), "Quilotoa, Ecuador (0.9° S; Patrier, 2013), the same three panels: measured, both hemispheres flat about one axis (top); a second axis 5° or 20° off for the upper hemisphere (red, middle and bottom). Source: Star Trails app.", w=1400, width="80%")}
<h4 id="c5-south">5.3 The southern sky: one pole at the site's latitude</h4>
<p>The Star Trails app finds the one axis the stars turn about, from the footage alone, and the height of that axis above the horizon. The height of the visible pole above the horizon is the site's latitude. Southern footage from the gallery with a measured latitude (ESO La Silla and Paranal, Chile; the Greendale Observatory all-sky camera, New Zealand):</p>
{table(["Card", "Footage", "Listed latitude", "Latitude from the stars", "Difference", "App verdict"], s_rows)}
{grid([(GI("ESO4K_orig.jpg"), "ESO La Silla, Chile (29.26° S), fisheye: original frame. Footage: ESO."), (GI("ESO4K_dec_real.jpg"), "Declination layout about the one fitted pole: flat rows; latitude from the stars 28.64° S."), (GI("ESO4K_dec_drift.jpg"), "Drifting sky drawn from the same footage: chevrons.")])}
{sph("ESO4K", "Footage: ESO.")}
{grid([(GI("ESO-PARANAL_vltfisheyetimelapse_orig.jpg"), "Paranal, Chile (24.63° S), fisheye: original frame. Footage: ESO/J. F. Salgado."), (GI("ESO-PARANAL_vltfisheyetimelapse_dec_real.jpg"), "Declination layout: flat rows; latitude from the stars 24.45° S."), (GI("ESO-PARANAL_vltfisheyetimelapse_dec_drift.jpg"), "Drifting sky: chevrons.")])}
{sph("ESO-PARANAL_vltfisheyetimelapse", "Footage: ESO/J. F. Salgado.")}
{grid([(GI("ASK056_20261128_orig.jpg"), "Greendale Observatory, New Zealand (44.0° S), all-sky camera: original frame. Credit: Greendale Observatory, AllSkyKamera camera ASK056, Greendale, New Zealand, 28 November 2026, https://www.allskykamera.space/kamera.php?k=ASK056. Used for non-commercial scientific review."), (GI("ASK056_20261128_dec_real.jpg"), "Declination layout: flat rows; latitude from the stars 42.76° S."), (GI("ASK056_20261128_dec_drift.jpg"), "Drifting sky: chevrons.")])}
{sph("ASK056_20261128", "Credit: Greendale Observatory, AllSkyKamera camera ASK056, Greendale, New Zealand, 28 November 2026, https://www.allskykamera.space/kamera.php?k=ASK056. Used for non-commercial scientific review.")}
<p>In {s_ok} of {len(southl)} southern footage with a measured latitude, the pole of the one rotation stands within {s_tol:.1f}° of the site's listed latitude. {s_bad_txt} In all {len(southl)} the app verdict is the fixed sky, or closer to the fixed sky than to the drifting sky: the trails lie on rows of fixed declination about one south celestial pole.</p>
<h4 id="c5-t1">5.4 Tracked footage turned back to a fixed camera: Crater Lake</h4>
<p>A sky-stabilized time lapse holds the stars still and lets the ground turn, as a tracking mount does. The app measures the camera's turn in every frame from the ground, undoes it, and so rebuilds the view of a fixed camera (Brummel, 2020; {mc["last"] - mc["first"] + 1} frames).</p>
{fig(DF("t1_crater_side_by_side.jpg"), "Left: the published tracked footage. Right: the same frame turned back to a fixed camera.")}
{fig(DF("t1_crater_declination.jpg"), "The turned-back trails laid out by declination about one pole: each trail is a level row.", width="70%")}
{table(["Measured from the ground", "Value"], [
    ("Ground pairs that fit one rotation per frame", f'{100 * mc["inlier_share"]:.1f}%'),
    ("Turn per frame, and in all", f'{mc["rate_deg"]:.5f}° per frame; {mc["total_deg"]:.2f}° in all'),
    ("Miss of one rotation about one fixed axis", f'rms {mc["resid_rms_deg"]:.3f}°; largest {mc["resid_max_deg"]:.3f}°'),
    ("Spread of the rate between keyframes", f'<b class=gr>{100 * mc["rate_spread"]:.1f}%</b>'),
    ("Mount axis (from the ground) against the pole of the trails (from the stars)", f'<b class=gr>{ang:.3f}°</b> apart')])}
<p>The ground turns about one fixed axis at one steady rate: the motion of a polar-aligned mount. Two independent measurements, the camera's turn from the ground and the turn of the stars, give axes {ang:.1f}° apart. The curved look of the trails comes and goes with the camera's motion and the lens; the sky's one rotation is the same in both views.</p>
<h4 id="c5-arches">5.5 The presenter's own scene: Delicate Arch 360</h4>
<p>The S2 video uses a 360° image of Delicate Arch, Utah (Brady, 2014). The same photographer's 2017 footage of the scene, run through the app as a 360 frame: one rotation about one axis predicts each star 90 frames later to 3.06 px (a drifting control sky misses by 18.52 px); trail slope in the declination layout 0.0085°/° (fixed sky 0.0002°/°, drifting sky 0.2383°/°). The publisher of the image gives the cause of the look: "The space warp occurs because the picture is actually a full 360 degree panorama, horizontally compressed to fit your browser." (Nemiroff &amp; Bonnell, 2014)</p>
{grid([(DF("apod_arches.jpg"), "Delicate Arch 360° panorama (Brady, 2014; APOD 2014 March 17)."), (DF("arches_run_77.jpg"), "Declination layout of the Delicate Arch footage: flat, parallel rows.")], 2)}
<h4 id="c5-paper">5.6 The paper cited for divergence: Hickson and Richardson (1998)</h4>
<p>The paper concerns the Large Zenith Telescope, a 6 m liquid-mirror telescope that points straight up and cannot track. The stars drift across its camera and their trails curve. The paper derives that curve and removes it.</p>
{hr_q(3, "The circle represents the celestial sphere, which for convenience we take to have unit radius. Its center is the origin of a three-dimensional Cartesian coordinate system (x, y, z). The z-axis is aligned with the North Celestial Pole (NCP) hence the x-y plane intersects the sphere at the celestial equator.")}
{hr_q(4, "As the Earth rotates, the line of sight to the star sweeps out a cone, indicated in Figure 1 by the ‘*’ symbol. The intersection of this cone with the tangent plane defines the track of the star’s image on the focal plane. This track is by definition a conic section, which is an ellipse, parabola or hyperbola depending on whether the declination δ is greater than, equal to, or less than the co-angle π − δ0 (for a zenith telescope, the co-latitude).")}
{hr_q(4, "Note that this curvature depends only on the declination of the object, and is independent of the pointing direction or location of the telescope.")}
{hr_q(3, "By offsetting and tilting the lenses of a suitably-designed corrector, one can introduce an asymmetric field distortion which compensates for the nonlinear motion of the images. As a result, the images track in parallel straight lines at a common constant rate with high accuracy.")}
{hr_q(7, "It can be seen from the table that the distortion errors are typically a few tens of milliarcsec, the maximum error being 0.074′′. Since these residuals are much less than the seeing diameter, the corrector effectively eliminates star-trail curvature and rate differentials as a source of image degradation.")}
<ul><li>The paper's sky is one celestial sphere turning about one pole at one rate. No second pole, no field and no refraction term appear in it.</li>
<li>The curve of a trail is the projection of the star's circle of fixed declination onto the flat focal plane. Its radius at the track centre is R = cot δ (the paper's equation 6; F cot δ in the focal plane).</li>
<li>Lenses remove the curve to within 0.074″: the trails become parallel straight lines at one rate. A lens can change how a fixed pattern of stars is drawn. It cannot undo a real change in the distances between the stars.</li></ul>
{table(["Said in the stream", "What the cited paper says"], [
    (f'North and south trails "converge and diverge no matter what you do" ({yt("S19", "2:52:15")})', "The curvature and rate differences are removed by a lens design; trails run \"in parallel straight lines at a common constant rate\" (p. 3), error at most 0.074″ (p. 7)"),
    (f'Two separate hemispheres turning opposite ways ({yt("S19", "2:59:33")})', "One celestial sphere, one pole, one constant rate (pp. 3, 5); the Southern Hemisphere is the mirror case of the same geometry (p. 5)"),
    (f'Stars separate further as the observer moves west or east ({yt("S19", "2:57:45")})', "Curvature \"independent of the pointing direction or location of the telescope\" (p. 4)"),
    (f'"It\'s from atmospheric refraction" ({yt("S19", "3:00:01")})', "No refraction term; the curve is the cone of each star's circle meeting the flat focal plane (p. 4)")])}
<p>The Weems &amp; Plath star wheel (2102-D) has a northern side and a southern side. They are one celestial sphere seen from its two poles: one setting of the local hour angle of Aries drives both sides, and the southern scale is the northern one mirrored (dossier N1.1, N1.2). Facing north the stars turn counterclockwise; facing south, clockwise. One wheel seen from its two sides gives both senses.</p>
{verdicts([
    ("North and south trails converge and diverge, whatever is done", "FALSE", f"One rotation lays the trails flat in {V_FIX + V_CLOSE} of {len(GROWS) - V_NONE} footage with a verdict; the median rotation miss is {rot_med:.2f} px against {rotd_med:.2f} px for a drifting sky."),
    ("Time-lapse footage shows two separate rotations", "FALSE", f"Fitted from each hemisphere alone, the two axes are one line within {min(HS_ANG):.2f}° to {max(HS_ANG):.2f}° ({len(HS_ANG)} equator photos); Crater Lake: mount axis and trail pole {ang:.2f}° apart, rate spread {100 * mc['rate_spread']:.1f}%."),
    ("The southern sky turns as its own disc, apart from the northern one", "FALSE", f"Measured southern footage turns about one pole at the site's latitude: within {s_tol:.1f}° in {s_ok} of {len(southl)}, all {len(southl)} on the fixed-sky side."),
    ("Facing north and facing south the stars turn opposite ways", "TRUE", "Observed. It is one rotation seen from its two ends."),
    ("The star wheels show the hemispheres separate completely", "FALSE", "One hour-angle setting drives both sides; the southern scale mirrors the northern one."),
    ("The cited paper supports divergence", "FALSE", "Hickson and Richardson derive the curve from one sphere about one pole (R = cot δ) and remove it with lenses, so the trails run in parallel straight lines.")],
    "FALSE", "One axis lays both hemispheres flat: the north and south poles are the two ends of one line, so the trails do not converge or diverge. Star-trail curvature is the projection of one rotation onto a flat image. The footage, the turned-back tracked footage and the paper cited for divergence all show one rotation about one axis.", key="claim5")}
</section>"""

# ================================================================ AMENDMENTS
tsu = [sl["tara"], sl["nauu"]] if "nauu" in sl else [sl["tara"]]
prs = list(csv.DictReader(open(f"{M}/ground_raw/pairs_pressure.csv")))
pr_rows = [(f'{r["south"]} to {r["north"]}', f'{float(r["dt_s"]):,.0f} s', f'{float(r["globe_dd_km"]):,.0f}', f'<span class=gr>{float(r["speed_globe_m_s"]):.0f}</span>', f'{float(r["sheet_dd_km"]):,.0f}', f'<span class=rd>{float(r["speed_sheet_m_s"]):,.0f}</span>') for r in prs]
tsu_rows = [(E(r["name"]), r["pick_utc"][11:] + " UTC", f'{float(r["geodesic_km"]):,.0f}', f'<span class=gr>{float(r["speed_globe_m_s"]):.0f}</span>', f'{float(r["presenter_sheet_km"]):,.0f}', f'<span class=rd>{float(r["speed_sheet_m_s"]):,.0f}</span>') for r in tsu]
ad_rows = [(E(a["reg"] or a["hex"]), E(a["type"] or ""), str(a["reports"]), f'{E(a["first"][0])} ({a["first"][1]}, {a["first"][2]})', f'{E(a["last"][0])} ({a["last"][1]}, {a["last"][2]})', f'{a["nearest"][3]:,}') for a in adsb]
seis = list(csv.DictReader(open(f"{M}/ground_raw/picks_seismic.csv")))


def amend(aid, title, what, claims, body, how, verdict_txt, verdict):
    links = ", ".join(f'<a href="#claim{c}">claim {c}</a>' for c in claims)
    return f"""<section id="{aid}" class=amend><h3>{aid.upper()}. {title} {badge(verdict)}</h3>
<p><b>What it is.</b> {what}</p><p><b>Applies to:</b> {links}.</p>{body}
<p><b>What it shows for the claim.</b> {how}</p><p><b>Related claim:</b> {verdict_txt} {badge(verdict)}</p></section>"""


am = "".join([
    amend("a1", "Hunga Tonga, 15 January 2022: the pressure wave and the tsunami",
          "The eruption of Hunga Tonga-Hunga Ha'apai sent a pressure wave through the air and a tsunami through the sea. Barometers and tide gauges across the Pacific timed both. The source is inside the presenter's zone.",
          [4], f"""{table(["Barometer pair across the equator near 180°", "Measured time between peaks", "Globe km (difference in distance from the volcano)", "Globe m/s", "Sheet km", "Sheet m/s"], pr_rows)}
{fig(os.path.join(M, "ground_raw/figs/pressure_time_vs_distance.png"), "Arrival time of the pressure-wave peak at 14 barometers against globe distance from the volcano: one straight line, 312.5 m/s.")}
{table(["Tide gauge", "First disturbance", "Globe km from the volcano", "Globe m/s", "Sheet km", "Sheet m/s"], tsu_rows)}
<p>The pressure peaks fit one speed, 312.5 m/s, against globe distance (r = 0.9998). Against sheet distance the same picks scatter by 45 minutes. The Tarawa barometer (IU.TARA) recorded the peak {float(pp["TARA"]["geodesic_km"]):,.0f} km from the volcano at {float(pp["TARA"]["speed_globe_peak_m_s"]):.0f} m/s on the globe; the sheet needs {float(pp["TARA"]["speed_sheet_peak_m_s"]):,.0f} m/s.</p>""",
          f"One wave, one speed on the globe ({min(float(r['speed_globe_m_s']) for r in prs):.0f} to {max(float(r['speed_globe_m_s']) for r in prs):.0f} m/s between barometer pairs). On the sheet the same pairs need {min(float(r['speed_sheet_m_s']) for r in prs):,.0f} to {max(float(r['speed_sheet_m_s']) for r in prs):,.0f} m/s.",
          "1° N and 1° S very far apart near the date line (claim 4):", "FALSE"),
    amend("a2", "Measured local noon at Nauru (BSRN)",
          "Nauru had a Baseline Surface Radiation Network station (1998 to 2013). Its 1-minute global irradiance for June 2003 gives a clear-sky envelope, symmetric about local solar noon.",
          [4, 2], f"""{fig(TF("nauru_solar_noon.png"), f"Local solar noon at Nauru: {noon['envelope_noon_utc']} UTC (mean over June 2003). This gives {noon['longitude_from_sun_deg']:.2f}° E, against {noon['gnss_longitude_deg']:.2f}° E from the survey station ({abs(noon['diff_deg']):.2f}° apart).")}""",
          "The Sun puts Nauru at the longitude the survey station measures, with Greenwich as zero. It fixes coordinates, which the presenter accepts; it does not fix distance. For claim 2 it shows the same instruments that time the Sun to the minute.",
          "1° N and 1° S very far apart near the date line (claim 4):", "FALSE"),
    amend("a3", "Flights and ADS-B",
          "Scheduled block times (FlightConnections) and one day of open ADS-B position reports (adsb.lol, 1 December 2026).",
          [4], f"""<p>Nauru Airlines flies Nauru to Tarawa in {blk:.0f} minutes gate to gate for {fgl:,.0f} km: {fgl / (blk / 60):,.0f} km/h. On the sheet the flight would need <b class=rd>{SHEET / (blk / 60):,.0f} km/h</b>.</p>
{table(["Aircraft", "Type", "Reports", "First report (UTC, lat, lon)", "Last report", "Nearest report to either island (km)"], ad_rows)}
<p>We searched {adsb_n:,} aircraft traces of 1 December 2026. No aircraft was reported within 600 km of Tarawa or Nauru: no open ADS-B receiver covers the islands. Missing: a flown ADS-B track of a Nauru to Tarawa flight.</p>""",
          f"On the globe the zone's block times give {min(f['globe_kmh'] for f in PR['flights']):,.0f} to {max(f['globe_kmh'] for f in PR['flights']):,.0f} km/h gate to gate. The sheet needs {min(f['sheet_kmh'] for f in PR['flights']):,.0f} to {max(f['sheet_kmh'] for f in PR['flights']):,.0f} km/h (claim 5 table).",
          "1° N and 1° S very far apart near the date line (claim 4):", "FALSE"),
    amend("a4", "Undersea cables",
          "Published cable lengths (TeleGeography Submarine Cable Map). The cable path between two landings of one system is at most the system's total length.",
          [4], f"""<p>The East Micronesia Cable System lands at {E(cb["landing_points"])}. Its whole length is {cbl:,.0f} km. The path from Tarawa to Nauru is part of it, so it is at most {cbl:,.0f} km: less than one seventeenth of the sheet's {SHEET:,.0f} km. The zone table in <a href="#c4-zone">4.3</a> gives the other systems.</p>""",
          "A cable shorter than the sheet distance joins the two places. The sheet distance cannot be the ground distance.",
          "1° N and 1° S very far apart near the date line (claim 4):", "FALSE"),
    amend("a5", "Pings and traceroutes: the Guam bound",
          "Globalping probes ran mtr (traceroute with repeated pings) to hosts on both islands. No probe sits on either island, but the probe in Guam reaches both.",
          [4], f"""{table(["Path", "Minimum round trip (ms)"], [("Guam to Nauru (Cenpac Net)", f"{gn_ms:.2f}"), ("Guam to Tarawa (Ocean Link Kiribati)", f"{gt_ms:.2f}"),
              ("<b>Tarawa to Nauru, at most</b>", f"({gn_ms:.2f} + {gt_ms:.2f}) / 2 ms × c = <b class=gr>{bound_vac:,.0f} km</b> at the vacuum speed of light; {bound_fib:,.0f} km at the speed in fibre"),
              ("Presenter's sheet", f"<span class=rd>{SHEET:,.0f} km: needs at least {2 * SHEET / C_VAC * 1000:,.0f} ms for the two round trips together</span>")])}
<details><summary>Traceroute: Guam to Nauru (hop round trips)</summary>{table(["Hop", "Reply", "Name", "ASN", "Min RTT (ms)"], hop_rows("[address removed]", "Dededo Village"))}</details>
<details><summary>Traceroute: Guam to Tarawa</summary>{table(["Hop", "Reply", "Name", "ASN", "Min RTT (ms)"], hop_rows("[address removed]", "Dededo Village"))}</details>
<p>The paths Guam to Tarawa and Guam to Nauru together are at least as long as Tarawa to Nauru, on any shape of the Earth (triangle inequality). The bound uses the vacuum speed of light because part of a path may run over satellites.</p>""",
          f"The signal timing caps Tarawa to Nauru at {bound_vac:,.0f} km; the sheet puts them {SHEET:,.0f} km apart.",
          "1° N and 1° S very far apart near the date line (claim 4):", "FALSE"),
    amend("a6", "Earthquake P waves in the Tonga-Fiji region",
          f"Raw seismometer records (IRIS/EarthScope) of three Tonga-Fiji earthquakes: {len(seis)} P-wave picks read from the raw traces.",
          [4], f"""{fig(os.path.join(M, "ground_raw/figs/seismic_time_vs_distance.png"), "P-wave arrival time against globe distance for the three events.")}
<p>Residuals against the ak135 travel-time table for the globe distances: median −2.6 s, range −10.2 to 6.5 s (two triggers more than 30 s from ak135 are rejected and flagged as noise).</p>""",
          "Seismic waves through the ground arrive at the times the globe distances give, across the equator in the zone.",
          "1° N and 1° S very far apart near the date line (claim 4):", "FALSE"),
    amend("a7", "DORIS and laser ranging together",
          "Windows where an ILRS laser station and DORIS beacons measured Sentinel-6A at the same moments.",
          [1], f"""{fig(TF("shots/doris_laser.png"), "The DORIS + laser tab of the public pass simulator.")}
<p>The orbit used for the beacon times is the one the laser ranges confirm, to 0.77 km at worst. No laser station is on Tarawa or Nauru.</p>""",
          f"Two independent measurement systems, radio Doppler and laser time of flight, fix one orbit {DR['sat_h'][0]:,.0f} to {DR['sat_h'][1]:,.0f} km up.",
          "Satellites 62 miles up at one latitude (claim 1):", "FALSE"),
])

# ---------------------------------------------------------------- A8: laser ranging, every satellite (06_slr.py)
SU = SLR["stations_used"]
latf = lambda v: f'{abs(v):.1f}° {"S" if v < 0 else "N"}'
stn = lambda k: f'{E(SU[k]["name"])} ({latf(SU[k]["lat"])})'
a8_sat = []
for r in SLR["sat"]:
    el = r["el"]
    a8_sat.append((E(r["name"]), f'{r["stations"]} ({latf(r["st_south"])} to {latf(r["st_north"])})', str(r["passes"]),
                   f'<b class=gr>{r["rmin"]:,.1f} km</b><br>{E(SU[r["rmin_st"]]["name"])}, {r["rmin_t"][:16]} UTC',
                   f'{r["st_min_lo"]:,.0f} to {r["st_min_hi"]:,.0f} km',
                   (f'<b class=gr>{r["h_flat"]:,.0f} km</b><br>{r["h_flat_r"]:,.0f} km at {r["h_flat_el"]:.1f}°, {E(SU[r["h_flat_st"]]["name"])}' if r["h_flat"] else "no measured angles in the files"),
                   (f'{r["rep_min"]:,.1f} min' if r["rep_min"] else "one pass per station"),
                   (f'{r["ns_pairs"]} ({r["ns_north"]} north, {r["ns_south"]} south)' if r["ns_pairs"] else "none: no southern pass in the window" if r["st_south"] > 0 else "none under 60 min"),
                   f'{el["h_lo"]:,.0f} to {el["h_hi"]:,.0f} km; {el["period_min"]:.1f} min; {el["incl"]:.1f}°',
                   f'{r["ratio_100"]:,.0f} ×'))
ns_row = lambda q: (E(q["name"]), f'{stn(q["first"])}<br>{q["t_first"][5:16]} UTC', f'{stn(q["second"])}<br>{q["t_second"][5:16]} UTC',
                    f'<b class=gr>{q["gap_min"]:.1f} min</b>', f'{q["r_first"]:,.0f} / {q["r_second"]:,.0f} km', f'moving {q["dirn"]}')
a8_ns = [ns_row(q) for q in SLR["ns"][:14]]
a8_ns_all = [ns_row(q) for q in SLR["ns"]]
a8_zone = [(E(q["name"]), f'{stn(q["first"])} {q["t_first"][5:16]}<br>{stn(q["second"])} {q["t_second"][5:16]}', f'{q["gap_min"]:.1f} min',
            f'{q["r_first"]:,.0f} / {q["r_second"]:,.0f} km', f'{abs(q["cross_lon"]):.0f}° {"W" if q["cross_lon"] < 0 else "E"}',
            f'{q["globe_chord_km"]:,.0f} km', f'<span class=gr>{q["v_globe_bound"]:.2f}</span>', f'{q["sheet_km"]:,.0f} km', f'<span class=rd>{q["v_sheet_bound"]:.2f}</span>',
            f'{min(q["v_dk"]):.2f} to {max(q["v_dk"]):.2f}') for q in SLR["zone"]]
hi_ns = [q for q in SLR["ns"] if not q["v_dk"] and q["v_sheet_bound"] > 0]
a8_circ = [(E(c["name"]), stn(c["s_st"]), c["t_s"][5:16], stn(c["n_st"]), c["t_n"][5:16], f'{c["gap_min"]:.1f} min', f'{c["r_s"]:,.0f} / {c["r_n"]:,.0f} km')
           for c in sorted(SLR["circ"], key=lambda c: c["gap_min"])[:8]]
pp_ = lambda sat, st, t0: next(r for r in SLRP if r["satellite"] == sat and r["station"] == st and r["start_utc"].startswith(t0))
dk1, dk2 = pp_("Stella", "YARL", "2026-12-06 14:27"), pp_("Sentinel-6A", "THTL", "2026-11-24 06:16")
st_list = ", ".join(f'{E(v["name"])} ({latf(v["lat"])})' for k, v in sorted(SU.items(), key=lambda kv: kv[1]["lat"]))
far = SLR["sat"][-1]; s_hi = [r for r in SLR["sat"] if r["rmin"] > 5000]
lo_h = min((r for r in SLR["sat"] if r["h_flat"]), key=lambda r: r["h_flat"])
a8_body = f"""<p><b>The claim restated.</b></p>
{q("S13", "38:32", "So, you'd have to be at 3600 degree uh 3600 amps or whatever the static charge is on the outside of the item that you're sitting up there going in this C circuit.")}
{q("S13", "65:02", "just like a rocket going up to whatever it was 61 62 miles.")}
<p><b>Method.</b> A laser station fires a short pulse at a satellite that carries reflectors and times the echo. The range is the two-way time multiplied by c/2 (c = 299,792.458 km/s). Each normal point is the mean of many echoes over a few seconds to a few minutes. Every pass below was run through Doppler Kit's laser mode (<code>doppler-kit laser FILE</code>). It reads the same records and fits a straight path past the station, r² = d² + (v·t)², within 3 minutes of the shortest range. That gives the closest distance d and the speed v from the ranges alone. Station positions come from the ILRS site logs. Some stations also log the telescope's own pointing angle from its encoders (CRD record 30, origin 3 = measured). Where they do, the range and the measured elevation give the height on a flat plane: range × sin(elevation). No orbit and no globe enter.</p>
{table(["Data", "Value"], [
    ("Window", E(SLR["window"])),
    ("Satellites / stations / passes / measured ranges", f'{SLR["satellites"]} / {SLR["stations"]} / {SLR["passes"]:,} / {SLR["points"]:,}'),
    ("Stations, south to north (ILRS site log positions)", st_list),
    ("Repeated passes in the files counted once", str(SLR["duplicates_dropped"])),
    ("Shortest measured range of any satellite at any station", f'<b class=gr>{SLR["min_all"]:,.1f} km</b>, {SLR["min_all"] / 100:.1f} times 100 km (62 miles)')])}
{fig(F("slr_min_range.png"), f"Shortest measured laser range for each of the {SLR['satellites']} satellites (log scale). The red line is 100 km, the height the presenter gives. Each blue bar spans the shortest range at each station, from the lowest to the highest.")}
<h4 id="a8-sat">Per satellite</h4>
<p>The shortest range is a measured distance from the station. The satellite is never closer than that to any station that ranged it in the window. The flat-plane height uses only measured values. The last two columns are computed from the CelesTrak element sets (epochs {", ".join(SLR["el_epochs"])}) and serve only as a check.</p>
{table(["Satellite", "Stations (south to north)", "Passes", "Shortest measured range", "Each station's shortest range", "Height on a flat plane (measured range × sin measured elevation)", "Shortest repeat at one station (measured)", "North-south pairs under 60 min", "Height band, period, inclination (element set, computed)", "Shortest range ÷ 100 km"], a8_sat)}
<p>{len(s_hi)} satellites ({", ".join(E(r["name"]) for r in s_hi)}) were never closer than {min(r["rmin"] for r in s_hi):,.0f} km to any station. {E(far["name"])} was never closer than {far["rmin"]:,.0f} km. On a flat plane, with the telescope's own elevation, the heights are {min(r["h_flat"] for r in SLR["sat"] if r["h_flat"]):,.0f} to {max(r["h_flat"] for r in SLR["sat"] if r["h_flat"]):,.0f} km. The lowest of these is {E(lo_h["name"])}: {lo_h["h_flat_r"]:,.0f} km measured at {lo_h["h_flat_el"]:.1f}° elevation. At that elevation a satellite 100 km up would be {100 / math.sin(math.radians(lo_h["h_flat_el"])):,.0f} km away.</p>
<h4 id="a8-ns">North and south of the equator, minutes apart</h4>
<p>A north-south pair is one satellite ranged at a station 15° S or farther south and at a station 15° N or farther north, with the two shortest ranges under 60 minutes apart. {SLR["ns_pairs_all"]} such pairs were found; {len(SLR["ns"])} are different satellite and station pairs. The table gives the {len(a8_ns)} with the shortest time between them. The satellite crossed the equator between the two measurements.</p>
{table(["Satellite", "First station, UTC", "Second station, UTC", "Time between (measured)", "Shortest ranges (measured)", "Direction"], a8_ns)}
<details><summary>All {len(a8_ns_all)} north-south pairs</summary>{table(["Satellite", "First station, UTC", "Second station, UTC", "Time between (measured)", "Shortest ranges (measured)", "Direction"], a8_ns_all)}</details>
<p><b>Far south and far north within one orbit.</b> Pairs of a station 25° S or farther south and one 45° N or farther north, inside one element-set period.</p>
{table(["Satellite", "Southern station", "UTC", "Northern station", "UTC", "Time between", "Shortest ranges"], a8_circ)}
{fig(F("slr_map.png"), "The laser stations (positions from the ILRS site logs) and the north-south pairs. Each line joins two stations that ranged the same satellite under 60 minutes apart, along the great circle between them. Red: that line crosses the equator within 40° of the 180° line.")}
<h4 id="a8-zone">The presenter's zone: across the equator near the 180° line</h4>
<p>The lowest speed that links two passes follows from the measured ranges alone. If the stations are D apart and the satellite is r₁ from the first station and r₂ from the second, the satellite moved at least D − r₁ − r₂ between the two times (triangle inequality, true on any flat sheet or in any space). The script takes the largest such value over every pair of measured ranges in the two passes and divides by their time apart. D is the straight-line distance on the globe (ILRS site log positions) or the distance on the presenter's sheet (his grid, digitised). Doppler Kit gives the satellite's own speed past each station from the ranges of that pass.</p>
{table(["Satellite", "Stations and UTC (measured)", "Time between", "Shortest ranges", "Station line crosses the equator at", "Globe, straight line", "Lowest speed on the globe, km/s", "Presenter's sheet", "Lowest speed on the sheet, km/s", "Measured speed past the stations (Doppler Kit), km/s"], a8_zone)}
<p>In the zone, the sheet needs {min(q["v_sheet_bound"] for q in SLR["zone"]):.2f} to {max(q["v_sheet_bound"] for q in SLR["zone"]):.2f} km/s. The globe needs {min(q["v_globe_bound"] for q in SLR["zone"]):.2f} to {max(q["v_globe_bound"] for q in SLR["zone"]):.2f} km/s. Doppler Kit measures {min(min(q["v_dk"]) for q in SLR["zone"]):.2f} to {max(max(q["v_dk"]) for q in SLR["zone"]):.2f} km/s. Over all {SLR["ns_near"]} north-south pairs of the near satellites (shortest range under 3,000 km), <b class=rd>{len(SLR["impossible"])}</b> need more speed on the sheet than the satellite's measured speed. The globe needs less than the measured speed in all {SLR["globe_ok"]}. For the high satellites Doppler Kit's straight path does not apply. There the sheet still needs up to {max(q["v_sheet_bound"] for q in hi_ns):.1f} km/s ({", ".join(sorted({E(q["name"]) for q in hi_ns}))}); {"on the globe the station distance is shorter than the two ranges together, so no minimum speed follows" if max(q["v_globe_bound"] for q in hi_ns) <= 0 else f'the globe needs {max(q["v_globe_bound"] for q in hi_ns):.1f} km/s'}.</p>
{grid([(F("slr_dk_stella_yarragadee.png"), f'Doppler Kit, Laser tab: Stella past Yarragadee (29.0° S), {dk1["start_utc"][:16]} UTC. Measured ranges (blue), shortest {float(dk1["shortest_range_km"]):,.1f} km; straight-path fit d = {float(dk1["dk_closest_d_km"]):,.1f} km, v = {float(dk1["dk_speed_km_s"]):.3f} km/s.'),
       (F("slr_dk_sentinel6a_tahiti.png"), f"Doppler Kit, Laser tab: Sentinel-6A past Papeete, Tahiti (17.6° S), in the presenter's zone, {dk2['start_utc'][:16]} UTC. Shortest range {float(dk2['shortest_range_km']):,.1f} km; d = {float(dk2['dk_closest_d_km']):,.1f} km, v = {float(dk2['dk_speed_km_s']):.3f} km/s.")], cols=2)}
<p><b>Missing.</b> No GLONASS normal points on the archive used. No pass from Mount Stromlo, San Juan, McDonald or Ny-Ålesund in these files for 1 to 10 December 2026. Etalon, Galileo and BeiDou were ranged only from northern stations in the window. Sentinel-3A/3B and ICESat-2 files carry no measured angles.</p>"""
am += amend("a8", "Laser ranging: every satellite, every direction",
              f"ILRS laser normal points for {SLR['satellites']} satellites from {SLR['stations']} stations in both hemispheres, {E(SLR['window'])}. Every range is a measured light time.",
              [1, 4], a8_body,
              f"The presenter puts every satellite 62 miles (100 km) up, held at one latitude. The laser puts the nearest satellite {SLR['min_all']:,.0f} km from the nearest station and the farthest ones {SLR['sat'][-1]['rmin']:,.0f} km and more away. The same satellites cross the equator between stations in the south and the north minutes apart: {len(SLR['ns'])} station pairs. Across the equator near the 180° line his sheet needs speeds above the satellites' measured speeds.",
              "Satellites 62 miles up at one latitude (claim 1):", "FALSE")

# ================================================================ summary, toc, sources
SUMM = [
    ("claim1", "1. Satellites on a 90-minute circuit at one latitude, 62 miles up", "FALSE", f"Measured GPS ranges ≥ {min(P['KIRI']['min_c1_km'], P['NAUR']['min_c1_km']):,.0f} km; laser {SL['min']['km']:,.0f} km; laser on {SLR['satellites']} satellites from {SLR['stations']} stations: none closer than {SLR['min_all']:,.0f} km (A8); satellites move north and south from {abs(DR['lat_min']):.0f}° S to {DR['lat_max']:.0f}° N; Sentinel-6A period {DR['period']['median_min']:.1f} min."),
    ("claim2", "2. Sun moves 1°, 2°, 3° a day; crossing always March 21 and September 21", "FALSE", f"Measured {min(eqr):.2f} to {max(eqr):.2f}° a day at the crossings, {max(sor):.2f}° or less at the solstices; computed crossings March 20 and September 22 or 23 (2016 to 2030)."),
    ("claim3", "3. A compass works only level, would point at your feet on a ball, points only north", "FALSE", f"Measured dip +{max(r['I'] for r in CMP):.0f}° to {min(r['I'] for r in CMP):.0f}° at {len(CMP)} observatories; a level field H at every one."),
    ("claim4", "4. 1° N and 1° S very far apart near the date line, in the named zone", "FALSE", f"Tarawa to Nauru {GL:,.1f} km measured (sheet {SHEET:,.0f} km); every zone pair matches the globe."),
    ("claim5", "5. Star trails converge and diverge: two separate rotations", "FALSE", f"One axis lays both hemispheres flat: the north and south poles are the two ends of one line, so the trails do not converge or diverge. Axes from each hemisphere alone: one line within {min(HS_ANG):.2f}° to {max(HS_ANG):.2f}°. One rotation lays flat {V_FIX + V_CLOSE} of {len(GROWS) - V_NONE} footage with a verdict; the cited paper removes the curve with lenses."),
]
summary = table(["Claim", "Outcome for H₀", "Main evidence"], [(f'<a href="#{a}">{E(t)}</a>', badge(v), E(w)) for a, t, v, w in SUMM])
toc = "<nav class=toc><b>Contents</b><ol>" + "".join(f'<li><a href="#{a}">{E(t[3:])}</a> {badge(v)}</li>' for a, t, v, w in SUMM) + \
      '<li><a href="#amend">Amendments</a><ul>' + "".join(f'<li><a href="#a{i}">A{i}</a></li>' for i in range(1, 9)) + '</ul></li><li><a href="#sources">Sources</a></li></ol></nav>'

SOURCES = sorted([
    "Astropy Collaboration. (2022). The Astropy Project: Sustaining and growing a community-oriented open-source project and the latest major release (v5.0) of the core package. <i>The Astrophysical Journal, 935</i>(2), 167. https://doi.org/10.3847/1538-4357/ac7c74",
    "Blewitt, G., Hammond, W. C., &amp; Kreemer, C. (2018). Harnessing the GPS data explosion for interdisciplinary science. <i>Eos, 99</i>. https://doi.org/10.1029/2018EO104623 (Nevada Geodetic Laboratory IGS20 time series, accessed 3 to 11 December 2026)",
    "Bowditch, N. (2019). <i>The American practical navigator</i> (Pub. No. 9). National Geospatial-Intelligence Agency.",
    "Brady, V. (2014). Star trails over Delicate Arch [Photograph]. In R. Nemiroff &amp; J. Bonnell (Eds.), <i>Astronomy Picture of the Day</i>, 17 March 2014. https://apod.nasa.gov/apod/ap140317.html",
    "Brummel, E. (2020, November 3). <i>Crater Lake: Stabilized sky timelapse, visualization of Earth's rotation, 4K</i> [Video]. YouTube. https://youtu.be/zRTJ5ISmVXE",
    "Geoscience Australia. (2026). <i>GNSS data archive</i>: daily RINEX of 21 Pacific stations, 1 November 2026, and broadcast navigation [Data set]. https://data.gnss.ga.gov.au",
    "Hickson, P., &amp; Richardson, E. H. (1998). A curvature-compensated corrector for drift-scan observations. <i>Publications of the Astronomical Society of the Pacific</i> (in press). arXiv:astro-ph/9806303. https://arxiv.org/abs/astro-ph/9806303",
    "International DORIS Service. (2026). <i>Sentinel-6A RINEX DORIS data, 1 December 2026</i> [Data set]. ftp://doris.ign.fr/pub/doris/data/s6a/ (accessed 3 December 2026)",
    "International Laser Ranging Service. (2026). <i>Sentinel-6A normal points, 23 November to 2 December 2026</i> [Data set]. https://ilrs.gsfc.nasa.gov",
    "International Laser Ranging Service. (2026). <i>Normal points (CRD v2) for Ajisai, BeiDou-3 M3, CryoSat-2, Etalon-1, Etalon-2, Galileo 210, Galileo 214, ICESat-2, Jason-3, LAGEOS-1, LAGEOS-2, LARES, LARES-2, Sentinel-3A, Sentinel-3B, Sentinel-6A, Starlette, Stella, Swarm A and Swarm B, 1 to 10 December 2026</i> [Data set]. EUROLAS Data Center (EDC), DGFI-TUM. ftp://edc.dgfi.tum.de/pub/slr/data/npt_crd_v2/ (accessed 11 December 2026)",
    "International Laser Ranging Service. (2026). <i>ILRS site logs</i> [Data set]. EUROLAS Data Center (EDC), DGFI-TUM. ftp://edc.dgfi.tum.de/pub/slr/slrlog/ (accessed 11 December 2026)",
    "ILRS Data Format and Procedures Working Group. (2019). <i>Consolidated laser ranging data format (CRD), version 2.01</i> (revised 24 September 2026). International Laser Ranging Service. https://ilrs.gsfc.nasa.gov/docs/2026/crd_v2.01e5.pdf",
    "Pearlman, M. R., Noll, C. E., Pavlis, E. C., Lemoine, F. G., Combrink, L., Degnan, J. J., Kirchner, G., &amp; Schreiber, U. (2019). The ILRS: Approaching 20 years and planning for the future. <i>Journal of Geodesy, 93</i>(11), 2161–2180. https://doi.org/10.1007/s00190-019-01241-1",
    "CelesTrak. (2026). <i>Element sets for the 20 laser-ranged satellites</i> (accessed 11 December 2026). https://celestrak.org",
    "Natural Earth. (2026). <i>1:110m land polygons</i> [Data set]. https://www.naturalearthdata.com (public domain)",
    "Doppler Kit, v0.2.1. (2026). [Computer software]. MIT licence.",
    "INTERMAGNET. (2026). <i>One-minute geomagnetic data, " + str(len(CMP)) + " observatories</i> [Data set], via the British Geological Survey GIN web service. https://imag-data.bgs.ac.uk/GIN_V1/ (accessed 11 December 2026). https://intermagnet.org",
    "Lal, A., Rattan, V., Kalouniviti, M., Begg, Z., Brown, N. J., &amp; Thomas, B. R. (2022). <i>Pacific Sea Level and Geodetic Monitoring Project: Levelling &amp; GNSS monitoring survey report, Tarawa, Kiribati, December 2019</i> (Record 2022/24). Geoscience Australia. (CC BY 4.0)",
    "Lal, A., Rattan, V., Kalouniviti, M., Begg, Z., Brown, N. J., &amp; Thomas, B. R. (2023). <i>Pacific Sea Level and Geodetic Monitoring Project: Levelling &amp; GNSS monitoring survey report, Yaren, Nauru, October 2019</i> (Record 2023/21). Geoscience Australia. (CC BY 4.0)",
    "Long, C. (2013). <i>Basic measurements of radiation at station Nauru Island (2003-06)</i> [Data set]. PANGAEA. https://doi.org/10.1594/PANGAEA.806845",
    "Meeus, J. (1998). <i>Astronomical algorithms</i> (2nd ed.). Willmann-Bell.",
    "NASA. (2024, July 16). <i>International Space Station facts and figures</i>. https://www.nasa.gov/international-space-station/space-station-facts-and-figures/",
    "Nemiroff, R., &amp; Bonnell, J. (2014, March 17). <i>Star trails over Delicate Arch</i>. Astronomy Picture of the Day. https://apod.nasa.gov/apod/ap140317.html",
    "NOAA Global Monitoring Laboratory. (2026). <i>SURFRAD 1-minute radiation data, Fort Peck, Montana, and Bondville, Illinois, 2021 to 2025</i> [Data set]. https://gml.noaa.gov/aftp/data/radiation/surfrad/ (accessed 11 December 2026)",
    "adsb.lol. (2026). <i>globe_history_2026, 1 December 2026</i> [Data set]. https://github.com/adsblol/globe_history_2026 (ODbL 1.0)",
    "Albuquerque Seismological Laboratory/USGS. (2014). <i>Global Seismograph Network (GSN - IRIS/USGS)</i> [Data set]. https://doi.org/10.7914/SN/IU",
    "CelesTrak. (2026). <i>Sentinel-6A element set, NORAD 46984</i> (accessed 3 December 2026). https://celestrak.org",
    "FlightConnections. (2026). <i>Route pages for Pacific flights</i> (accessed 2 December 2026). https://www.flightconnections.com",
    "Globalping. (2026). <i>Measurements API</i> (mtr and ping) [Data set]. https://globalping.io",
    "IOC. (2026). <i>Sea Level Station Monitoring Facility</i> [Data set]. https://www.ioc-sealevelmonitoring.org",
    "TeleGeography. (2026). <i>Submarine Cable Map</i> (accessed 2 December 2026). https://www.submarinecablemap.com",
    "Star Trails app, v0.2.7. (2026). Aether Cosmology Research Group [Computer software].",
    "Greendale Observatory. (2026, November 28). <i>All-sky camera ASK056, Greendale, New Zealand</i> [Time-lapse video]. AllSkyKamera network. https://www.allskykamera.space/kamera.php?k=ASK056 (used for non-commercial scientific review)",
    "VERITAS Collaboration. (2026, November 27). <i>VERITAS all-sky camera, Fred Lawrence Whipple Observatory basecamp, Arizona</i> [Time-lapse video]. https://veritas.sao.arizona.edu (used for non-commercial scientific review)",
    "Brady, V. (2017). <i>Astro Arches 360: Nocturnal time-lapse video</i> [Video]. YouTube. https://www.youtube.com/watch?v=nB7XiD4e6TA",
    "ESO. (n.d.). <i>La Silla fulldome footage</i> [Video]. https://www.eso.org/public/videos/",
    "ESO/Salgado, J. F. (n.d.). <i>VLT fisheye time-lapse</i> [Video]. https://www.eso.org/public/videos/vltfisheyetimelapse/",
    "Guisard (2010). <i>Star trails photograph, Equator, Ecuador, all-sky</i>. The World at Night (TWAN).",
    "Heyer (n.d.). <i>Star trails photograph, Paranal, Chile</i>. ESO.",
    "Patrier (2013). <i>Star trails photograph, Quilotoa, Ecuador</i>.",
], key=lambda s: re.sub("<[^>]+>", "", s).lower())
VIDS = [("S2", "Stars on a flat earth (explanation) [Video]. YouTube. 18 July 2019. Used: 3:24 to 4:07."),
        ("S12", "Prt 1 Me &amp; E One field dual pole questions &amp; speculate all night, as the stars converge and diverge [Video]. YouTube. 11 October 2026. Used: 1:47:33."),
        ("S13", "Rough straight cut screen record condensed edit of Nov 17th, part 4: E One model explanation session [Video]. YouTube. 18 December 2025. Used: 38:05 to 45:27, 68:21 to 68:51."),
        ("S14", "E One short prezie screen recorded straight cuts, part 1 [Video]. YouTube. 25 October 2025. Used: 0:30 to 8:02, 11:13."),
        ("S15", "E One joins us at EA and fields questions about his 2 pole magnetic/electromagnetic FE model (part 1) [Video]. YouTube. 21 December 2025. Used: 1:16:41 to 1:17:28, 1:32:51 to 1:33:59."),
        ("S17", "E One visits EA (part 4) [Video]. YouTube. 30 January 2026. Used: 41:08 to 41:33."),
        ("S18", "(Cont.) E One and I talk AI etc.; cel-nav method steelman [Video]. YouTube. 5 May 2026. Used: 1:33:02."),
        ("S19", "Open discussion on cosmography [Video]. YouTube. 21 November 2026. Used: 2:51:47 to 3:06:55.")]
if "S12" not in SRC_URL:
    SRC_URL["S12"] = re.search(r'"S12": \(".*?",\s*"(https?://[^"]+)"\)', bd, re.S).group(1); VID["S12"] = re.search(r"v=([\w-]{11})", SRC_URL["S12"]).group(1)
vid_li = "".join(f'<li>{t} https://www.youtube.com/watch?v={VID[k]}</li>' for k, t in VIDS)
vid_li += '<li><i>I talk with E One about satellites and the ISS transits over a dual pole FE... (part 1)</i> [Video]. YouTube. 27 October 2026. Used: 6:54. https://www.youtube.com/watch?v=qYaNg4izRtc</li>'
vid_li += '<li>Dual-pole model summary (screenshots supplied to the authors, November 2026): items 2, 4, 6 and 7.</li>'
src_html = f'<section id="sources"><h2>Sources</h2><h3>Data, papers and software</h3><ul class=refs>{"".join(f"<li>{s}</li>" for s in SOURCES)}</ul><h3>Videos and statements tested</h3><ul class=refs>{vid_li}</ul></section>'

CSS = """body{font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;background:#0d1016;color:#dde3ec;margin:0}
main{max-width:1240px;margin:auto;padding:1em 1.6em 4em}a{color:#7fb6ff}h1{font-size:2.1em;margin:.3em 0 .1em}
h2{border-bottom:1px solid #334;padding-bottom:.25em;margin-top:2.6em;font-size:1.55em}h3{margin-top:1.6em;font-size:1.2em;color:#f0f4fa}
h4{margin-top:1.5em;font-size:1.08em;color:#ffd36b}h5{margin:1.1em 0 .3em;font-size:.98em;color:#c9d4e3}
figure{margin:1em 0}img{max-width:100%;border-radius:6px;display:block}figcaption{font-size:.87em;color:#9aa6b8;margin-top:.3em}
.m{color:#9aa6b8;font-size:.92em}.gr{color:#5fe08a}.rd{color:#ff8a80}.qs{font-size:.88em;color:#9aa6b8;white-space:nowrap}
.tw{overflow-x:auto;margin:.6em 0}table.sum{border-collapse:collapse;width:100%}table.sum td,table.sum th{border:1px solid #2a3344;padding:.35em .55em;font-size:.9em;text-align:left;vertical-align:top}
table.sum th{background:#161c27;color:#c9d4e3}blockquote{background:#1b2230;margin:.7em 0;padding:.55em 1em;border-left:3px solid #6a7890}
.kf{background:#12261a;border:2px solid #3fbf6a;border-radius:8px;padding:.5em 1.1em;margin:1em 0}.gd{color:#e8b84a;font-weight:600}.key{background:#1b2230;border-left:4px solid #ffc428;padding:.6em 1.1em;margin:1em 0}.concl{background:#141a24;border:1px solid #33405a;border-radius:8px;padding:.4em 1.1em .8em;margin:1.6em 0}
.badge{display:inline-block;font-size:.72em;font-weight:800;letter-spacing:.06em;padding:.12em .6em;border-radius:4px;vertical-align:middle;margin-left:.3em}
.bt{background:#1f6f3d;color:#eafff0}.bf{background:#9b2626;color:#fff0f0}.bo{background:#4a5263;color:#eef1f6}
details{background:#141922;border:1px solid #273042;border-radius:6px;padding:.4em .8em;margin:.6em 0}pre{white-space:pre;overflow-x:auto;font-size:.78em;color:#c9d4e3}
.g2,.g3{display:grid;gap:.8em;align-items:start}.g2{grid-template-columns:1fr 1fr}.g3{grid-template-columns:1fr 1fr 1fr}@media(max-width:900px){.g2,.g3{grid-template-columns:1fr}}
.toc{background:#141a24;border:1px solid #273042;border-radius:8px;padding:.6em 1.2em;margin:1.2em 0}.toc ol{margin:.3em 0;padding-left:1.4em}.toc li{margin:.15em 0}.toc ul{display:flex;gap:1em;list-style:none;padding:0;margin:.2em 0}
.amend{border-left:3px solid #5fb4ff;padding-left:1em;margin:1.4em 0}ul.refs li{margin:.35em 0;font-size:.92em}math{font-size:1.1em}
section{scroll-margin-top:1em}h2,h3,h4{scroll-margin-top:1em}"""
page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dual-pole model: five claims tested against measured data</title><style>{CSS}{HYP_CSS}{GRID_CSS}</style></head><body><main>
<h1>Dual-pole model: five claims tested against measured data</h1>
<p class=m>Aether Cosmology Research Group. Built {ACC}. Each claim is quoted as spoken, with a link to the moment in the video. Each value below comes from a named data set or from a computation on it; values computed from a model, an orbit or an almanac say so.</p>
<div class=key><p><b>The test.</b> The presenter of the dual-pole map makes claims about satellites, the Sun, the compass, the stars and distances near the 180° line. He names his own test: places either side of the equator near the date line, in the zone of Tonga, French Polynesia, Jarvis and Kiribati, are "very far away from each other" ({yt("S17", "41:33")}) on his map, and showing otherwise "would falsify that map. Oh, yeah, for sure." ({yt("S17", "41:39")}) Each claim below is set against what instruments measured. For the stars: one axis lays both hemispheres flat: the north and south poles are the two ends of one line, so the trails do not converge or diverge (<a href="#c5-split">claim 5</a>).</p></div>
<h2 id="summary">Summary</h2>{summary}{toc}
{c1}{c2}{c3}{c4}{c5}
<section id="amend"><h2>Amendments: supplemental evidence</h2>
<p>These measurements are not one of the five claims. Each one says which claim it bears on, how it bears on the presenter's evidence, and the outcome for the H₀ of that claim.</p>{am}</section>
{src_html}
</main></body></html>"""

# ---------------------------------------------------------------- checks
txt = re.sub(r'src="data:[^"]+"', "", page)
for bad in ("/ho" + "me/", "fi" + "le://", "al" + "an", "spaceaudits", "@gmail", "claude", "—"):
    for m_ in re.finditer(r"\b" + re.escape(bad) if bad.isalpha() else re.escape(bad), txt, re.I):
        print("PRIVACY HIT", bad, repr(txt[max(0, m_.start() - 80):m_.end() + 40]))
assert not re.search(r"load.bearing|honest", txt, re.I)


def quote_check(page):
    """Every quoted span spoken in a video (presenter, Dave, Tayler, callers) must sit next to a timestamp link.
    Exempt: quotes cited to a paper or web page by (Author, year) or page, the model-summary rows, and single defined terms."""
    t = re.sub(r'src="data:[^"]+"', "", page); t = re.sub(r"<style>.*?</style>|<title>.*?</title>", "", t, flags=re.S)
    t = re.sub(r"<a class=ts [^>]*>[^<]*</a>", "\x01", t)
    t = re.sub(r"<blockquote>\s*&quot;|<blockquote>\s*\"", "<blockquote>\x02", t)
    bad, n_ok = [], 0
    for m in re.finditer(r"<blockquote>\x02(.*?)</blockquote>", t, re.S):  # q() blockquotes: one quote, its link or citation at the end
        tail = m.group(1)[-260:]
        if "\x01" in tail or re.search(r"\(Hickson|\(NASA|\([A-Z][^()]*\d{4}|\(dual-pole model summary", tail):
            n_ok += 1
        else:
            bad.append(html.unescape(re.sub("<[^>]+>", "", m.group(1)))[:100])
    t = re.sub(r"<blockquote>\x02.*?</blockquote>", " ", t, flags=re.S)
    v = html.unescape(re.sub(r"<[^>]+>", " ", t))
    TERMS = {"variation", "Level", "transit", "falsifiable", "Kiribati"}
    for m in re.finditer(r'["\u201c]([^"\u201d\x01]{2,600})["\u201d]', v):
        span, after, before = m.group(1).strip(), v[m.end():m.end() + 70], v[max(0, m.start() - 40):m.start()]
        if span in TERMS or "\x01" in after[:20]:
            n_ok += 1; continue
        if re.match(r"\s*\((?:[A-Z][^()]*\d{4}|pp?\. \d|dual-pole model summary|row \d)", after) or re.search(r"[Ss]ummary rows?(?: \d+)?:\s*$", before):
            n_ok += 1; continue
        if re.fullmatch(r"\s*[^\w]{0,3}\s*", span) or span.startswith(("(", ";")):
            continue
        bad.append(span[:100])
    return n_ok, bad


n_q, bad_q = quote_check(page)
if bad_q:
    sys.exit("quoted span(s) with no timestamp link:\n  " + "\n  ".join(bad_q))
print(n_q, "quoted spans checked")
open(os.path.join(HERE, "Dual_Pole_Claim_Tests.html"), "w").write(page)
print(round(len(page) / 1e6, 2), "MB")
