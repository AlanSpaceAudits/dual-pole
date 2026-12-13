"""Side analysis: 'I Talk With E One About Satellites And The ISS Transits Over A Dual Pole FE' (New Perspective, 27 Oct 2026)."""
import csv, json, os
H = os.path.dirname(os.path.abspath(__file__))
D = os.path.dirname(H)
VID = "qYaNg4izRtc"
yt = lambda s: f'<a class=ts href="https://www.youtube.com/watch?v={VID}&t={s}s">[{s // 60}:{s % 60:02d}]</a>'

slr = list(csv.DictReader(open(os.path.join(D, "claim_tests/data/slr_passes.csv"))))
def overhead(sat):
    rs = [r for r in slr if r["satellite"] == sat and r["max_measured_elevation_deg"] and float(r["max_measured_elevation_deg"]) >= 75]
    return max(rs, key=lambda r: float(r["station_lat"])) if rs else None
north = max((float(r["station_lat"]), r["station"]) for r in slr)
ov = [(s, overhead(s)) for s in ("Stella", "LARES", "LARES-2", "Starlette", "LAGEOS-1")]
ov_rows = "".join(f'<tr><td>{s}</td><td>{r["station"]}</td><td>{float(r["station_lat"]):.1f}° N</td><td>{r["start_utc"][:16].replace("T", " ")}</td>'
                  f'<td>{float(r["max_measured_elevation_deg"]):.1f}°</td><td>{float(r["shortest_range_km"]):,.1f}</td></tr>' for s, r in ov if r)
n_sat = len({r["satellite"] for r in slr}); n_st = len({r["station"] for r in slr}); n_pass = len(slr)
iss = dict(obs=15106626, date="3 October 2026, 12:12 to 12:23 UTC", station="PE1RXU, the Netherlands", lat=51.6, maxel=83.0, v=7.074, d=423.8)

Q = [
 (10, "you can never leave this line 180 and go this way."),
 (41, "it's got to be at zero when it crosses here so that it can cross the the ecliptic"),
 (71, "It can't pass 23.4° up in here as it goes around the top"),
 (129, "They understand that they can bounce it back up. If the charge isn't it bounces it back up."),
 (155, "All of this had to be oscillating or a potentiometer to where the outside of whatever it is, the satellite, the ISS, whatever is literally changing the entire time it's moving."),
 (289, "And this is all what I believe is happening. I don't know this for a fact, by the way."),
 (300, "it needs to be three microfarads with two 2.5 amps at this certain moment while it's going through a circuit"),
 (316, "That all has to do with the exact same thing that I have to deal with when I'm dealing with the stars, and that's amplitude or magnetic declination."),
 (401, "It's the it's the exact same as whatever whatever they're using for latitude and longitude"),
 (426, "we can put it all on the map to where um it will represent exactly the same coordinates or data points that they have."),
]
quotes = "".join(f"<li>“{q}” {yt(s)}</li>" for s, q in Q)

BADGE = {"FALSE": "f", "TRUE": "t", "NO DATA GIVEN": "o"}
LABEL = {"FALSE": "Failed to falsify H₀", "TRUE": "H₀ falsified", "NO DATA GIVEN": "No data given"}
# classical Popperian framing: H1 the claim is true, H0 the claim is false; each test lists the results that would falsify H0
HYP = {
 1: ("Satellites and the ISS cannot pass more than 23.4° from the celestial equator.",
     "Satellites and the ISS pass more than 23.4° from the celestial equator.",
     ["No satellite or ISS pass measured 75° or more above the horizon at a station north of 23.4° N or south of 23.4° S.",
      "No DORIS closest approach of Sentinel-6A to a beacon north of 23.4° N or south of 23.4° S."]),
 2: ("A charge on the satellite's skin (microfarads, amps) holds each satellite on its circuit and bounces it back.",
     "No such charge holds the satellites on their circuits.", []),
 3: ("Satellite tracks follow the magnetic declination formula used for the stars.",
     "Satellite tracks do not follow that formula.", []),
 4: ("For the same latitude and longitude, the dual-pole map gives the same distances and timings as the globe.",
     "For the same latitude and longitude, the dual-pole map does not give the same distances and timings as the globe.",
     ["A distance on the presenter's sheet between the same two coordinates equal to the measured distance (Tarawa to Nauru: 700.063 km measured).",
      "Measured satellite timings between two places that need the same speed on the sheet as on the globe."]),
}


SUMROWS = []


def claim(n, title, qs, test, verdict, why):
    ql = " ".join(f"“{q}” {yt(s)}" for s, q in qs)
    h1, h0, conds = HYP[n]
    SUMROWS.append((n, ql, h1, h0, verdict, why))
    hyp = f'<h3>Hypotheses</h3><p><b>H₁:</b> {h1}</p><p><b>H₀:</b> {h0}</p>'
    if conds:
        hyp += '<h3>Conditions for falsifiability of H₀</h3><p>H₀ is falsified if the measurements show:</p><ol>' + "".join(f"<li>{c}</li>" for c in conds) + "</ol>"
        out = (f'<p><b>Conditions for falsifiability checked:</b> 1 to {len(conds)}. None is met.</p>'
               f'<p><b>Failed to falsify H₀ · H₁ cannot be true.</b></p>')
    else:
        hyp += '<h3>Conditions for falsifiability of H₀</h3><p>The claim gives no measurable value, so no condition can be stated.</p>'
        out = '<p><b>No data given: no test of H₀ was possible.</b></p>'
    return (f'<section id=c{n}><h2>{n}. {title} <span class="b {BADGE[verdict]}">{LABEL[verdict]}</span></h2>'
            f'<div class=box><h3>Claim</h3><p>{ql}</p>{hyp}<h3>Test</h3>{test}<h3>Outcome</h3><p>{why}</p>{out}</div></section>')

c1 = claim(1, "Satellites and the ISS cannot pass 23.4° from the celestial equator", [Q[2], Q[1]],
 f"""<p><b>ISS, measured by Doppler only.</b> SatNOGS observation {iss['obs']}, {iss['date']}, station {iss['station']} at {iss['lat']}° N. The station logged a maximum elevation of {iss['maxel']:.0f}°. Doppler Kit, from the received frequency alone, gives a closest distance of {iss['d']} km and a speed of {iss['v']} km/s. A closest distance of 424 km from a station at 51.6° N with the ISS {iss['maxel']:.0f}° up means the ISS was almost straight over that station: far north of 23.4°.</p>
<p><b>Laser ranging, measured.</b> {n_pass:,} passes of {n_sat} satellites at {n_st} ILRS stations, 1 to 10 December 2026 (and Sentinel-6A from 23 November). Stations reach {north[0]:.1f}° N ({north[1]}). Satellites that passed 75° or more above the horizon at a northern station, by the telescope's own measured elevation:</p>
<table><tr><th>Satellite</th><th>Station</th><th>Latitude</th><th>Pass (UTC)</th><th>Highest elevation</th><th>Shortest range (km)</th></tr>{ov_rows}</table>
<p><b>DORIS, measured.</b> Sentinel-6A was timed at its closest approach to ground beacons from 77.9° S to 78.9° N on one day (claim-tests page, claim 1).</p>""",
 "FALSE", "Satellites and the ISS pass nearly overhead at 36° N and 51.6° N, and Sentinel-6A reaches beacons at 78.9° N and 77.9° S. None of them stays inside 23.4°.")

c2 = claim(2, "A charge on the satellite's skin (microfarads, amps) holds it on its circuit and bounces it back", [Q[3], Q[4], Q[6], Q[5]],
 """<p>No measurement, document or data is given for the charge, the capacitance or the current. The presenter states in the same answer that this is his belief and not a known fact.</p>
<p>What is measured: the laser ranges put every satellite in the set hundreds to tens of thousands of kilometres away (shortest 443 km, Swarm A; Etalon 19,280 km; Galileo 23,392 km), and each comes back over the same station after 93.5 to 116.4 minutes (claim-tests page, amendment A8).</p>""",
 "NO DATA GIVEN", "The mechanism is stated as a belief, with no measurement behind it. The measured distances and repeat times are listed above.")

c3 = claim(3, "Satellite tracks follow the magnetic declination formula used for the stars", [Q[7]],
 """<p>No formula, numbers or worked track are given for a satellite. The measured tracks above cross from the far south to the far north within one orbit (176 north-south laser pairs, e.g. Sentinel-6A at Wuhan, 30.5° N, then Yarragadee, 29.0° S, 11.9 minutes later; claim-tests page, A8).</p>""",
 "NO DATA GIVEN", "No satellite calculation is shown. The measured tracks run from the far south to the far north in minutes.")

c4 = claim(4, "Same latitude and longitude, so the dual-pole map gives the same distances and timings", [Q[8], Q[9]],
 """<p>The coordinates are the same; the distances between them are not. Tarawa to Nauru: 700.063 km by survey and by three independent GNSS methods; 39,853 km on the presenter's sheet between the same two coordinates (claim-tests page, claim 4). The same satellite timed at two places needs 5.76 km/s on the globe and 65.8 to 112.6 km/s on the sheet (DORIS), and 7.08 to 16.02 km/s against 5.83 to 7.12 km/s measured (laser, A8).</p>""",
 "FALSE", "Same coordinates give different distances on the presenter's sheet, and the measured timings fit the globe distances only.")

SHORT = {1: "Passes 75° or more above the horizon at 36.1° N and 51.6° N; DORIS beacons at 78.9° N and 77.9° S.",
         2: "No measured value is given for the charge.",
         3: "No satellite calculation is given.",
         4: "Tarawa to Nauru measures 700.063 km; the sheet gives 39,853 km between the same coordinates."}


def summary_grid():
    head = "".join(f"<th>{h}</th>" for h in ("#", "Presenter's words", "H₁", "H₀", "Outcome", "Reason"))
    body = "".join(f'<tr><td><a href=#c{n}>{n}</a></td><td>{w}</td><td>{h1}</td><td>{h0}</td><td><span class="b {BADGE[v]}">{LABEL[v]}</span></td><td>{SHORT[n]}</td></tr>'
                   for n, w, h1, h0, v, why in SUMROWS)
    return f"<table class=grid><tr>{head}</tr>{body}</table>"


html = f"""<!doctype html><html lang=en><head><meta charset=utf-8><title>Side analysis: E One on satellites and the ISS (New Perspective, 27 Oct 2026)</title>
<style>body{{background:#0d1117;color:#dfe5ee;font:16px/1.55 system-ui,sans-serif;max-width:1100px;margin:auto;padding:24px}}h1{{font-size:26px}}h2{{font-size:20px;margin-top:34px}}h3{{font-size:15px;color:#9fb3c8;margin:14px 0 4px;text-transform:uppercase;letter-spacing:.05em}}
a{{color:#7cc4ff}}a.ts{{font-family:monospace;font-size:13px;white-space:nowrap}}.box{{background:#151b24;border:1px solid #2a3442;border-radius:8px;padding:6px 18px 12px}}
table{{border-collapse:collapse;margin:8px 0}}td,th{{border:1px solid #2a3442;padding:5px 10px;text-align:left}}th{{background:#1b2330}}
.b{{font-size:13px;padding:2px 9px;border-radius:5px;margin-left:8px;vertical-align:middle}}.f{{background:#b3261e}}.t{{background:#1e7d3b}}.o{{background:#555}}li{{margin:6px 0}}.m{{color:#9fb3c8}}.grid{{font-size:.85em}}.grid th,.grid td{{border:1px solid #8b95a3;padding:.25em .45em;vertical-align:top}}.grid th{{background:#222b38}}.grid .b{{white-space:nowrap;margin-left:0}}</style></head><body>
<h1>Side analysis: E One on satellites and the ISS over a dual-pole map</h1>
<p class=m>Video: New Perspective (2026, October 27). <i>I talk with E One about satellites and the ISS transits over a dual pole FE</i> [Video, 10:33]. YouTube. https://www.youtube.com/watch?v={VID}. Transcript: YouTube captions. Aether Cosmology Research Group, 11 December 2026.</p>
<h2>What is said</h2><ul>{quotes}</ul>
<h2>Summary</h2>{summary_grid()}
<p>The one number given in the answer, the 23.4° limit, does not match the measured passes. The mechanism (charge, capacitance, current, magnetic declination) comes with no numbers, and the presenter says at {yt(289)} that it is his belief and not a known fact.</p>
{c1}{c2}{c3}{c4}
<h2>Sources</h2><ul>
<li>New Perspective. (2026, October 27). <i>I talk with E One about satellites and the ISS transits over a dual pole FE</i> [Video]. YouTube. https://www.youtube.com/watch?v={VID}</li>
<li>SatNOGS Network. (2026). <i>Observation 15106626</i> (ISS, NORAD 25544, station PE1RXU). Libre Space Foundation. https://network.satnogs.org/observations/15106626/ (accessed 11 December 2026)</li>
<li>Pearlman, M. R., Noll, C. E., Pavlis, E. C., et al. (2019). The ILRS: approaching 20 years and planning for the future. <i>Journal of Geodesy, 93</i>, 2161–2180. https://doi.org/10.1007/s00190-019-01241-1</li>
<li>EUROLAS Data Center. (2026). <i>SLR normal points, CRD v2</i>. DGFI-TUM. https://edc.dgfi.tum.de/ (accessed December 2026)</li>
<li>Aether Cosmology Research Group. (2026). <i>Dual-pole claim tests</i> (claims 1 and 4, amendment A8). <a href="../claim-tests/Dual_Pole_Claim_Tests.html">https://alanspaceaudits.github.io/dual-pole/claim-tests/Dual_Pole_Claim_Tests.html</a></li>
</ul></body></html>"""
out = os.path.join(H, "Side_Analysis_E_One_Satellites_ISS.html")
open(out, "w").write(html)
assert "—" not in html and "load-bearing" not in html.lower() and "honest" not in html.lower() and "/ho" + "me/" not in html
print(out, len(html))
