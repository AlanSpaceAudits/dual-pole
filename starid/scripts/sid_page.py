"""Standalone page Hawaii_Southern_Stars_Identification.html from starid.json (images embedded).
Also adds the time comparison (file clock time against the solved LST) to starid.json."""
import base64, datetime, html, json, math, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sid_core as C

OUT = os.path.normpath(os.path.join(HERE, ".."))
E = html.escape
VID = "https://www.youtube.com/watch?v=foIN7Sh8Lvc"
TITLE = "Hawaii star-trail footage: the southern stars identified in the frames and checked against Stellarium"
SHORT = {"MaunaKea_Hawaii_N19.8_Gemini_2006_fulldome": "Maunakea, Gemini North fulldome, 2006",
         "MaunaKea_Hawaii_N19.8_NOIRLab_2024": "Maunakea summit, NOIRLab \"The Path to Observation\", 2024",
         "MaunaKea_Hawaii_N19.8_Dunens_2013": "Maunakea summit, Dunens, 2013",
         "MaunaKea_Hawaii_N19.8_Gemini_2004_Leonid": "Maunakea, Gemini Leonid star trails",
         "MaunaKea_Hawaii_N19.8_NOIRLab_2016_Subaru": "Maunakea, NOIRLab Subaru observing run",
         "MaunaKea_Hawaii_N19.8_Gemini_2010_fisheye": "Gemini North fisheye, 2010",
         "MaunaKea_Hawaii_N19.8_Gemini_2016_PV": "Gemini North photovoltaic panels, 2016",
         "MaunaKea_Hawaii_N19.8_NOIRLab_2025": "Gemini North, NOIRLab 2025",
         "MaunaKea_Hawaii_N19.8_NOIRLab_2025_swirl": "Gemini North, NOIRLab 2025 swirl",
         "KaenaPoint_Oahu_Hawaii_N21.6_Nishioka_2012": "Kaena Point, Oahu, 2012",
         "Mokuleia_Oahu_Hawaii_N21.6_Nishioka_2013": "Mokuleia, Oahu, 2013"}
CSS = """body{font:16px/1.6 system-ui,-apple-system,"Segoe UI",sans-serif;background:#0d1016;color:#dde3ec;margin:0}
main{max-width:1240px;margin:auto;padding:1em 1.6em 4em}a{color:#7fb6ff}h1{font-size:2.0em;margin:.3em 0 .1em}
h2{border-bottom:1px solid #334;padding-bottom:.25em;margin-top:2.6em;font-size:1.55em}h3{margin-top:1.6em;font-size:1.2em;color:#f0f4fa}
figure{margin:1em 0}img{max-width:100%;border-radius:6px;display:block}figcaption{font-size:.87em;color:#9aa6b8;margin-top:.3em}
.m{color:#9aa6b8;font-size:.92em}.tw{overflow-x:auto;margin:.6em 0}table.sum{border-collapse:collapse;width:100%}
table.sum td,table.sum th{border:1px solid #2a3344;padding:.3em .5em;font-size:.86em;text-align:left;vertical-align:top}
table.sum th{background:#161c27;color:#c9d4e3}table.sum tr:target{background:#2a3a1e}blockquote{background:#1b2230;margin:.7em 0;padding:.55em 1em;border-left:3px solid #6a7890}
.key{background:#1b2230;border-left:4px solid #ffc428;padding:.6em 1.1em;margin:1em 0}.so{color:#ffb070}.no{color:#8fd0ff}
ul.refs li{margin:.35em 0;font-size:.92em}section{scroll-margin-top:1em}.toc{background:#141a24;border:1px solid #273042;border-radius:8px;padding:.6em 1.2em;margin:1.2em 0}"""


def img64(rel):
    p = os.path.join(OUT, rel)
    return "data:image/jpeg;base64," + base64.b64encode(open(p, "rb").read()).decode()


def ts(sec, label):
    return f'<a href="{VID}&amp;t={sec}s">{label}</a>'


def f2(x, n=2):
    return f"{x:.{n}f}"


def time_block(fr):
    """Compares the file clock time (read as HST, UTC-10) with the solved LST."""
    meta = fr["source"]["file_metadata"] or ""
    m = re.search(r"date (\d{4}):(\d\d):(\d\d) (\d\d):(\d\d):(\d\d)", meta)
    lon = fr["site"]["lon_deg"]
    t = dict(file_clock=None, lst_solved_deg=fr["lst_deg"])
    if m:
        y, mo, d, hh, mi, ss = map(int, m.groups())
        dt = datetime.datetime(y, mo, d, hh, mi, ss) + datetime.timedelta(hours=10)
        jd = C.jd_of(dt.year, dt.month, dt.day, dt.hour, dt.minute, dt.second)
        l = (C.gast_deg(jd) + lon) % 360
        diff = (fr["lst_deg"] - l + 180) % 360 - 180
        t.update(file_clock=f"{y:04d}-{mo:02d}-{d:02d} {hh:02d}:{mi:02d}:{ss:02d}", lst_if_file_clock_is_hst_deg=l,
                 solved_minus_file_deg=diff, solved_minus_file_minutes=diff / 15 * 60 * 0.99727)
    fr["time"] = t
    return t


def star_rows(fr, rows):
    out = []
    for s in rows:
        stel = (f"{f2(s['stellarium_alt_deg'], 3)} / {f2(s['stellarium_az_deg'], 3)}" if "stellarium_alt_deg" in s else "lookup failed")
        dsc = f2(s["stellarium_minus_computed_deg"], 4) if "stellarium_minus_computed_deg" in s else "n/a"
        dsm = f2(s["stellarium_minus_measured_deg"], 3) if "stellarium_minus_measured_deg" in s else "n/a"
        cls = "so" if s["southern"] else "no"
        out.append(f'<tr id="{s["anchor"]}"><td class={cls}><b>{E(s["name"])}</b><br><span class=m>HR {s["hr"]}, {E(s["bsc_name"])}</span></td>'
                   f'<td>{f2(s["vmag"])}</td><td>{f2(s["ra_j2000_deg"], 3)}<br>{f2(s["dec_j2000_deg"], 3)}</td>'
                   f'<td>{f2(s["measured_px"][0], 1)}, {f2(s["measured_px"][1], 1)}</td><td>{f2(s["predicted_px"][0], 1)}, {f2(s["predicted_px"][1], 1)}</td>'
                   f'<td>{f2(s["residual_px"])} px<br>{f2(s["residual_deg"], 3)}°</td>'
                   f'<td>{f2(s["alt_measured_deg"], 3)} / {f2(s["az_measured_deg"], 3)}</td><td>{f2(s["alt_computed_deg"], 3)} / {f2(s["az_computed_deg"], 3)}</td>'
                   f'<td>{stel}</td><td>{dsc}°</td><td>{dsm}°</td></tr>')
    head = ("<tr><th>Star</th><th>V</th><th>RA / Dec J2000 (°, catalogue)</th><th>Measured pixel (x, y)</th><th>Computed pixel (x, y)</th>"
            "<th>Residual (measured to computed)</th><th>Alt / Az measured (°)</th><th>Alt / Az computed (°)</th><th>Alt / Az Stellarium (°)</th>"
            "<th>Stellarium to computed</th><th>Stellarium to measured</th></tr>")
    return '<div class=tw><table class=sum>' + head + "".join(out) + "</table></div>"


def main():
    d = json.load(open(os.path.join(OUT, "starid.json")))
    frames = d["frames"]
    for fr in frames:
        time_block(fr)
    json.dump(d, open(os.path.join(OUT, "starid.json"), "w"), indent=1)
    built = datetime.date.today().strftime("%-d %B %Y")
    H = [f"<!DOCTYPE html><html lang=en><head><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
         f"<title>{E(TITLE)}</title><style>{CSS}</style></head><body><main>",
         f"<h1>{E(TITLE)}</h1>",
         f"<p class=m>Aether Cosmology Research Group. Built {built}. Every number on this page comes from the scripts and data "
         f"listed under Method; measured values are read from the frames, computed values come from the catalogue, the site and the fitted camera.</p>"]
    H.append(f'<section id="claim"><h2>The claim</h2><blockquote>"In Hawaii, in Hawaii, you would only see the northern stars in Hawaii. '
             f'You wouldn\'t see any southern stars. What are you even talking about?" ({ts(9199, "2:33:19")})<br>'
             f'"You wouldn\'t see any southern stars in Hawaii. So, I don\'t know what your point is." ({ts(9315, "2:35:15")})</blockquote>'
             f'<p>The test: the stars in the published Hawaii star-trail photographs are identified one by one against the Yale Bright Star '
             f'Catalogue, each identification is placed on the original frame, and the same sky is drawn by Stellarium for the same site, '
             f'sidereal time and view. A star with a declination below 0° is a southern star.</p></section>')
    # summary
    rows = []
    for fr in frames:
        so = [s for s in fr["stars"] if s["southern"]]
        named = sorted(so, key=lambda s: s["dec_j2000_deg"])[:4]
        t7 = [t for t in fr["table7"] if t["in_frame"]]
        t7s = ", ".join(f'<a href="#{t["anchor"]}">{E(t["name"])}</a>' + ("" if t["matched"] else " (measured next to the computed place)") for t in t7) or "none in the frame"
        st = fr["stellarium"]
        sn = ", ".join(f'<a href="#{s["anchor"]}">{E(s["name"])}</a> ({f2(s["dec_j2000_deg"], 1)}°)' for s in named) or "none"
        rows.append(f'<tr><td><a href="#{fr["anchor"]}">{E(SHORT[fr["card"]])}</a></td><td>{f2(fr["camera"]["axis_azimuth_deg"], 1)}° / {f2(fr["camera"]["axis_altitude_deg"], 1)}°</td>'
                    f'<td>{fr["fit"]["matched"]}; {f2(fr["fit"]["rms_px"])} px ({f2(fr["fit"]["rms_deg"], 3)}°)</td><td>{len(so)}</td>'
                    f'<td>{sn}</td>'
                    f'<td>{t7s}</td><td>{st["stars_compared"]} stars; at most {f2(st["max_stellarium_minus_computed_deg"], 4)}° from computed; RMS {f2(st["rms_stellarium_minus_measured_deg"], 3)}° from measured</td></tr>')
    H.append('<section id="summary"><h2>Summary</h2><div class=tw><table class=sum><tr><th>Footage</th><th>Lens axis az / alt (computed)</th>'
             '<th>Catalogue stars matched; RMS residual</th><th>Matched stars with Dec &lt; 0</th><th>Southernmost matched</th>'
             '<th>Table 7 stars in the frame</th><th>Stellarium check</th></tr>' + "".join(rows) + '</table></div>')
    H.append(f'<p>{len(frames)} of {len(frames) + len(d["not_solved"])} Hawaii frames were solved. The others are listed under <a href="#limits">Limits</a>.</p></section>')
    # method
    H.append("""<section id="method"><h2>Method</h2><ol>
<li><b>Frames.</b> The original source images of the gallery cards (full resolution, as published), not the processed layouts.</li>
<li><b>Star places in the frame (measured).</b> The frame minus a median-filtered background. Short streaks (one exposure of 178 s, or a stack of about 15 minutes): the mid point of each streak. Long trails: each trail is followed pixel by pixel to both ends; the ends of all trails at one side are the star places at one moment (the start or the end of the stack).</li>
<li><b>Catalogue.</b> Yale Bright Star Catalogue, 5th revised edition, stars to V 5.5, with proper motion, precession-nutation (IAU 2006/2000A) and annual aberration applied for the date; refraction for 615 hPa and 0 °C (Maunakea summit).</li>
<li><b>Solution.</b> Triangles of the brightest measured places are matched to catalogue triangles with the same side ratios; each match gives a camera rotation, which is scored by the count of measured places within 0.25° to 0.5° of a catalogue star. The best rotation is refined by least squares in the horizon frame of the site: lens axis azimuth and altitude, local sidereal time (LST), focal length, lens centre and one radial term, with the matches redone at gates of 30, 15, 8, 5 and 3.5 px (on the frame at half size for the larger frames). Lens rules: rectilinear r = f tan θ, equisolid r = 2f sin(θ/2).</li>
<li><b>Time.</b> A frame without a reliable clock time fixes the sky only up to a turn about the vertical; the camera roll is held at 0 (image horizon level) and the LST is fitted. Where the file holds a clock time, the LST of that time (read as Hawaii Standard Time, UTC-10) is shown next to the fitted LST.</li>
<li><b>Stars outside the automatic set.</b> A Table 7 star whose computed place lies in the frame but whose streak was not in the automatic set (its end at the edge of the sky region used for detection) is measured next to its computed place: the brightest streak within 60 px; shown separately and not used in the fit.</li>
<li><b>Stellarium check.</b> Stellarium 26.2 headless: site (latitude and longitude of the card, 4200 m), the UTC time with the solved LST, view centre = direction of the frame centre pixel through the fitted camera, projection = the fitted lens rule, vertical field from the frame height and the fitted focal length, no atmosphere glow and no landscape. The apparent altitude and azimuth of each star (core.getObjectInfo, looked up by HR number, kept when Stellarium's J2000 place agrees with the catalogue within 0.1°) are listed next to the computed and the measured values.</li></ol>
<p class=m>Scripts: sid_core.py (catalogue, apparent places, lens rules, triangle matching), sid_solve.py (detection), sid_fit.py (fit in the horizon frame), sid_run.py and sid_cards.py (per-frame settings), sid_annotate.py (frames and records), sid_stellarium.py (renders), sid_compose.py, sid_page.py. Data: starid.json.</p></section>""")
    # per footage
    for fr in frames:
        src = fr["source"]; cam = fr["camera"]; t = fr["time"]; st = fr["stellarium"]
        H.append(f'<section id="{fr["anchor"]}"><h2>{E(SHORT[fr["card"]])}</h2>')
        H.append(f'<p class=m>{E(src["title"])}. Credit: {E(src["author_credit"])}, licence {E(src["licence"])}. <a href="{E(src["url"])}">Source page</a>. '
                 f'Site from the gallery card: {f2(fr["site"]["lat_deg"], 4)}° N, {f2(-fr["site"]["lon_deg"], 4)}° W. Frame {fr["image_size"][0]} × {fr["image_size"][1]} px.</p>')
        tm = f"Fitted LST {f2(fr['lst_deg'], 2)}° ({f2(fr['lst_deg'] / 15, 3)} h), at the {E(fr['measured_feature'])}."
        if fr.get("other_end"):
            o = fr["other_end"]
            tm += (f" The other trail end (end {o['end']}, {o['matched']} stars, camera held) gives LST {f2(o['lst_deg'], 2)}°: the trails span "
                   f"{f2(o['span_deg'], 2)}° of the sky's turn, {f2(o['span_minutes_clock'], 1)} minutes of clock time.")
        if t.get("file_clock"):
            tm += (f" File clock time {t['file_clock']} (no time zone in the file). Read as HST it gives LST {f2(t['lst_if_file_clock_is_hst_deg'], 2)}°; "
                   f"the fitted LST is {f2(t['solved_minus_file_deg'], 2)}° from it ({f2(t['solved_minus_file_minutes'], 1)} minutes).")
            if abs(t["solved_minus_file_deg"]) > 30:
                tm += " The file clock time does not fit the stars as HST or UTC; it is not the capture time and is not used."
        else:
            tm += " The capture date and time are not recorded with the frame; only the LST is used."
        H.append(f"<p>Camera (computed): lens axis azimuth {f2(cam['axis_azimuth_deg'], 2)}°, altitude {f2(cam['axis_altitude_deg'], 2)}°, "
                 f"{E(fr['lens_rule'])} lens rule, focal length {f2(cam['focal_px'], 0)} px. Fit: {fr['fit']['matched']} catalogue stars matched, "
                 f"RMS residual {f2(fr['fit']['rms_px'])} px ({f2(fr['fit']['rms_deg'], 3)}°), median {f2(fr['fit']['median_px'])} px, largest {f2(fr['fit']['max_px'])} px. {tm}</p>")
        H.append(f'<figure><img src="{img64(fr["compare_image"])}" alt="Annotated frame and Stellarium render"><figcaption>Left: the original frame with the '
                 f'matched catalogue stars (circle: computed place; cross: measured place; orange: Dec &lt; 0, blue: Dec ≥ 0), the computed celestial equator '
                 f'(amber) and horizon (green, dashed). Right: Stellarium, {E(st["utc"])} UTC ({E(st["date_note"])}), view altitude {f2(st["view_alt_deg"], 2)}°, '
                 f'azimuth {f2(st["view_az_deg"], 2)}°, vertical field {f2(st["fov_vertical_deg"], 1)}°, {E(st["projection"])}.</figcaption></figure>')
        H.append(f'<figure><img src="{img64(fr["annotated_image"])}" alt="Annotated frame, full width"><figcaption>The annotated frame at full page width.</figcaption></figure>')
        so = [s for s in fr["stars"] if s["southern"]]
        if so:
            H.append(f"<h3>Matched stars with Dec &lt; 0 ({len(so)})</h3>" + star_rows(fr, sorted(so, key=lambda s: s["vmag"])))
        else:
            no = sorted(fr["stars"], key=lambda s: s["vmag"])[:10]
            H.append("<h3>Matched stars</h3><p>No matched star in this frame has a declination below 0°: the frame looks west-northwest, "
                     f"from azimuth {f2(min(s['az_computed_deg'] for s in fr['stars']), 0)}° to {f2(max(s['az_computed_deg'] for s in fr['stars']), 0)}° for the matched stars. "
                     "The ten brightest matched stars:</p>" + star_rows(fr, no))
        t7 = [t for t in fr["table7"] if t["in_frame"]]
        if t7:
            rr = []
            for t in t7:
                if t["matched"]:
                    s = next(s for s in fr["stars"] if s["hr"] == t["hr"])
                    res = f"matched in the fit: residual {f2(s['residual_px'])} px ({f2(s['residual_deg'], 3)}°)"
                elif t.get("targeted"):
                    g = t["targeted"]
                    res = (f"measured next to the computed place: pixel {f2(g['measured_px'][0], 1)}, {f2(g['measured_px'][1], 1)}; residual {f2(g['residual_px'])} px "
                           f"({f2(g['residual_deg'], 3)}°); alt / az measured {f2(g['alt_measured_deg'], 3)} / {f2(g['az_measured_deg'], 3)}")
                else:
                    res = "computed place in the frame; no streak found"
                stel = f"{f2(t['stellarium_alt_deg'], 3)} / {f2(t['stellarium_az_deg'], 3)}" if "stellarium_alt_deg" in t else "n/a"
                rid = "" if t["matched"] else f' id="{t["anchor"]}"'
                link = f'<a href="#{t["anchor"]}">{E(t["name"])}</a>' if t["matched"] else f"<b>{E(t['name'])}</b>"
                rr.append(f"<tr{rid}><td class=so>{link}</td><td>{f2(t['dec_j2000_deg'], 2)}</td><td>{f2(t['alt_computed_deg'], 3)} / {f2(t['az_computed_deg'], 3)}</td><td>{stel}</td><td>{res}</td></tr>")
            H.append("<h3>Table 7 stars in this frame</h3><div class=tw><table class=sum><tr><th>Star</th><th>Dec J2000 (°)</th><th>Alt / Az computed (°)</th>"
                     "<th>Alt / Az Stellarium (°)</th><th>In the frame</th></tr>" + "".join(rr) + "</table></div>")
        out = [t["name"] for t in fr["table7"] if not t["in_frame"]]
        H.append(f'<p class=m>Table 7 stars outside this frame or below the horizon at its LST: {E(", ".join(dict.fromkeys(out)))}.</p></section>')
    # limits
    li = "".join(f'<li id="{n["anchor"]}"><b>{E(SHORT[n["card"]])}</b> ({E(n["source"]["author_credit"])}, {E(n["source"]["licence"])}): {E(n["reason"])}.</li>' for n in d["not_solved"])
    H.append(f"""<section id="limits"><h2>Limits</h2><ul>
<li>Frames not solved ({len(d['not_solved'])}):<ul>{li}</ul></li>
<li>The NOIRLab Gemini North west webcam video of 27 November 2026 (frames with clock times) was tried on two frames (21:00:26 and 19:30:11 HST): its frames hold several hundred faint star images in which the catalogue stars do not stand out by brightness, and no solution above the chance level was found.</li>
<li>Where the clock time is not used, the LST rests on the image horizon being level (camera roll 0). A roll of r degrees moves the fitted LST by up to about r degrees; the star identifications and the residuals do not depend on it, since the fitted rotation is the same.</li>
<li>Trail mid points and trail ends are read from stacked images: a stack with gaps between exposures, or a trail that fades into twilight, moves the measured place along the trail. The residuals in the tables include this.</li>
<li>Stellarium draws the sky without lens distortion and centres the view on the frame centre direction; the renders are for visual comparison, and the agreement is given in altitude and azimuth.</li></ul></section>""")
    H.append("""<section id="sources"><h2>Sources</h2><ul class=refs>
<li>Hoffleit, D., &amp; Warren, W. H. (1991). <i>The Bright Star Catalogue</i> (5th rev. ed.). NASA Astronomical Data Center, catalogue V/50, CDS Strasbourg.</li>
<li>Stellarium contributors. (2026). <i>Stellarium</i> (Version 26.2) [Computer software]. https://stellarium.org</li>
<li>International Astronomical Union SOFA Board. (2023). <i>Standards of Fundamental Astronomy</i> (via PyERFA, ERFA library) [Computer software]. https://www.iausofa.org</li>
<li>Saemundsson, T. (1986). Astronomical refraction. <i>Sky and Telescope</i>, 72, 70.</li>
<li>International Gemini Observatory/NOIRLab/NSF/AURA. (2006). <i>Star trail and LGS from Gemini North</i> (geminiann06026i) [Photograph]. CC BY 4.0. https://commons.wikimedia.org/wiki/File%3AStar_trail_and_LGS_from_Gemini_North_%28geminiann06026i%29.jpg</li>
<li>International Gemini Observatory/NOIRLab/NSF/AURA. (2024). <i>The Path to Observation</i> (iotw2448a) [Photograph]. CC BY 4.0. https://commons.wikimedia.org/wiki/File%3AThe_Path_to_Observation_%28iotw2448a%29.jpg</li>
<li>Dunens, E. (2013). <i>Star Trails (Subaru and Keck)</i> [Photograph]. Flickr. CC BY 2.0. https://www.flickr.com/photos/40883175@N06/10549839483/</li>
<li>Not solved, listed under Limits: International Gemini Observatory/NOIRLab/NSF/AURA (Gemini Leonid star trails; Gemini North fisheye 2010; NOIRLab 2025), International Gemini Observatory/Joy Pollard (2016), NOIRLab/AURA/NSF (2016 Subaru; 2025 swirl), all CC BY 4.0, Wikimedia Commons; Nishioka, K. (2012, 2013), CC BY 2.0, Flickr. Source pages are linked in starid.json.</li>
</ul></section></main></body></html>""")
    open(os.path.join(OUT, "Hawaii_Southern_Stars_Identification.html"), "w").write("\n".join(H))
    print("ok")


if __name__ == "__main__":
    main()
