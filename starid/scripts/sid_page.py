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
         "MaunaLoa_Hawaii_N19.5_ATLAS_2026_blind14": "Mauna Loa Observatory, ATLAS all-sky camera, 27 November 2026",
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
ul.refs li{margin:.35em 0;font-size:.92em}section{scroll-margin-top:1em}
.g2{display:grid;grid-template-columns:1fr 1fr;gap:.8em;align-items:start}@media(max-width:900px){.g2{grid-template-columns:1fr}}
img.z{cursor:zoom-in}#lb{display:none;position:fixed;inset:0;background:rgba(0,0,0,.93);z-index:99;overflow:hidden;cursor:grab}
#lb img{position:absolute;left:0;top:0;transform-origin:0 0;max-width:none;border-radius:0;user-select:none}
#lbh{position:fixed;right:1em;top:.6em;color:#ccc;font-size:.85em;z-index:100;display:none}
.cmpbox{position:relative;overflow:hidden;border-radius:6px}.cmpbox img{display:block;width:100%}.cmpbox img.cb{position:absolute;left:0;top:0;clip-path:inset(0 0 0 50%)}
.cmpctl{margin:.4em 0}.cmpctl input{width:50%;vertical-align:middle}.cmpctl button{background:#1b2230;color:#dde3ec;border:1px solid #33405a;border-radius:4px;padding:.15em .8em}.toc{background:#141a24;border:1px solid #273042;border-radius:8px;padding:.6em 1.2em;margin:1.2em 0}"""


LB = r"""<div id=lb><img id=lbi alt=""></div><div id=lbh>wheel: zoom, drag: pan, Esc or click outside: close</div>
<script>
(function(){
document.querySelectorAll('img[data-from]').forEach(function(i){i.src=document.getElementById(i.dataset.from).src;});
var lb=document.getElementById('lb'),im=document.getElementById('lbi'),h=document.getElementById('lbh'),s=1,tx=0,ty=0,drag=null,moved=false;
function ap(){im.style.transform='translate('+tx+'px,'+ty+'px) scale('+s+')';}
function open(src){im.onload=function(){s=Math.min(innerWidth/im.naturalWidth,innerHeight/im.naturalHeight);tx=(innerWidth-im.naturalWidth*s)/2;ty=(innerHeight-im.naturalHeight*s)/2;ap();};
 im.src=src;lb.style.display='block';h.style.display='block';}
function close(){lb.style.display='none';h.style.display='none';}
document.querySelectorAll('img.z').forEach(function(i){i.addEventListener('click',function(){open(i.src);});});
lb.addEventListener('wheel',function(e){e.preventDefault();var k=Math.exp(-e.deltaY*0.0015),ns=Math.max(0.05,Math.min(40,s*k));
 tx=e.clientX-(e.clientX-tx)*ns/s;ty=e.clientY-(e.clientY-ty)*ns/s;s=ns;ap();},{passive:false});
lb.addEventListener('mousedown',function(e){e.preventDefault();drag=[e.clientX-tx,e.clientY-ty];moved=false;lb.style.cursor='grabbing';});
addEventListener('mousemove',function(e){if(!drag)return;tx=e.clientX-drag[0];ty=e.clientY-drag[1];moved=true;ap();});
addEventListener('mouseup',function(e){if(!drag)return;drag=null;lb.style.cursor='grab';
 if(!moved){var r=im.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)close();}});
addEventListener('keydown',function(e){if(e.key==='Escape')close();});
document.querySelectorAll('.cmp').forEach(function(c){var a=c.querySelector('.ca'),b=c.querySelector('.cb'),r=c.querySelector('input'),bt=c.querySelector('button'),bl=null;
 a.src=document.getElementById(c.dataset.a).src;b.src=document.getElementById(c.dataset.b).src;
 r.addEventListener('input',function(){b.style.clipPath='inset(0 0 0 '+r.value+'%)';});
 bt.addEventListener('click',function(){if(bl){clearInterval(bl);bl=null;b.style.clipPath='inset(0 0 0 '+r.value+'%)';return;}
  var on=false;bl=setInterval(function(){on=!on;b.style.clipPath=on?'inset(0 0 0 0)':'inset(0 0 0 100%)';},700);});});
})();
</script>"""


IMGS = {}


def img64(rel):
    p = os.path.join(OUT, rel)
    mime = "image/webp" if rel.endswith(".webp") else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(open(p, "rb").read()).decode()


def zimg(rel, alt):
    """An embedded, zoomable image; the data is embedded once per file and reused by id."""
    if rel in IMGS:
        return f'<img class=z data-from="{IMGS[rel]}" alt="{E(alt)}">'
    iid = "im" + str(len(IMGS)); IMGS[rel] = iid
    return f'<img class=z id="{iid}" src="{img64(rel)}" alt="{E(alt)}">'


def views_html(fr):
    st = fr["stellarium"]; v = fr["views"]; im = v["images"]; card = fr["card"]
    o = []
    o.append("<h3>The frame and Stellarium, with the same stars labelled</h3>")
    dn = f" Display: {E(fr['display_note'])}." if fr.get("display_note") else ""
    o.append(f'<div class=g2><figure>{zimg(fr["annotated_image"], "Annotated frame")}<figcaption>The original frame at full resolution with the matched '
             f'catalogue stars (circle: computed place; cross: measured place; orange: Dec &lt; 0, blue: Dec ≥ 0), the computed celestial equator (amber) '
             f'and horizon (green, dashed).{dn}</figcaption></figure>'
             f'<figure>{zimg(im["stellarium_labelled"], "Stellarium render with the same labels")}<figcaption>Stellarium 26.2, {E(v["utc"])} UTC '
             f'({E(st["date_note"])}); view altitude {f2(v["view_alt_deg"], 2)}°, azimuth {f2(v["view_az_deg"], 2)}°, vertical field '
             f'{f2(v["fov_vertical_deg"], 1)}°, {E(st["projection"])}; atmosphere, landscape and Stellarium\'s own labels off. The labels are drawn by '
             f'Stellarium (LabelMgr) on its own star objects, with the same text as on the photo.</figcaption></figure></div>')
    # linked stars
    o.append("<h3>Linked stars</h3><p>The labelled stars joined in groups of two or three nearest neighbours: on the photo at the measured places, on the "
             "render at Stellarium's own places (the rendered star found next to Stellarium's apparent altitude and azimuth). Group colours and numbers "
             f"are the same on both sides. Grouping rule: {E(v['group_rule'])}.</p>")
    o.append(f'<div class=g2><figure>{zimg(im["linked_photo"], "Linked stars on the photo")}<figcaption>Photo: measured places.</figcaption></figure>'
             f'<figure>{zimg(im["linked_stellarium"], "Linked stars in Stellarium")}<figcaption>Stellarium: rendered star places.</figcaption></figure></div>')
    rows = []
    for g in v["group_separations"]:
        sd = f2(g["stellarium_deg"], 3) if g["stellarium_deg"] is not None else "n/a"
        sdd = f2(g["stellarium_minus_catalogue_deg"], 3) if g["stellarium_minus_catalogue_deg"] is not None else "n/a"
        rows.append(f'<tr><td style="color:{g["colour"]}"><b>{g["group"]}</b></td><td>{E(g["star_a"])} to {E(g["star_b"])}</td><td>{f2(g["photo_deg"], 3)}</td>'
                    f'<td>{sd}</td><td>{f2(g["catalogue_deg"], 3)}</td><td>{f2(g["photo_minus_catalogue_deg"], 3)}</td><td>{sdd}</td></tr>')
    o.append('<div class=tw><table class=sum><tr><th>Group</th><th>Stars</th><th>Separation on the photo (°, measured places through the solution)</th>'
             '<th>Stellarium (°, apparent alt/az)</th><th>Catalogue (°, J2000 RA/Dec)</th><th>Photo minus catalogue (°)</th><th>Stellarium minus catalogue (°)</th></tr>'
             + "".join(rows) + "</table></div>")
    # trails
    t = v["trails"]
    if t.get("photo_frames"):
        o.append(f"<h3>Star trails: the photo and Stellarium over the same span</h3><p>Stellarium frames at the UTC times of {t['frames']} frames of "
                 f"the video, {E(t['utc_first'])} to {E(t['utc_last'])} UTC ({f2(t['span_minutes'], 1)} minutes), same site, view, field and "
                 f"projection, atmosphere and landscape off, stacked as the per-pixel maximum. Frames: {E(t['span_source'])}.</p>")
    else:
        o.append(f"<h3>Star trails: the photo and Stellarium over the same span</h3><p>Stellarium frames every {t['step_s']:.0f} s over "
                 f"{f2(t['span_minutes'], 1)} minutes ({t['frames']} frames, {E(t['utc_first'])} to {E(t['utc_last'])} UTC), same site, view, field and "
                 f"projection, atmosphere and landscape off, stacked as the per-pixel maximum. Span: {E(t['span_source'])}. The photo is shown resampled "
                 f"into the same view (each render pixel's direction through the fitted camera).</p>")
    a, b = zimg(im["photo_in_view"], "Photo in the Stellarium view"), zimg(im["stellarium_trails"], "Stellarium trails")
    pcap = (f"The {t['frames']} photo frames, each resampled into the Stellarium view, stacked." if t.get("photo_frames")
            else "Photo, resampled into the Stellarium view.")
    o.append(f'<div class=g2><figure>{a}<figcaption>{pcap}</figcaption></figure><figure>{b}'
             f'<figcaption>Stellarium frames stacked.</figcaption></figure></div>')
    ida, idb = IMGS[im["photo_in_view"]], IMGS[im["stellarium_trails"]]
    o.append(f'<div class=cmp data-a="{ida}" data-b="{idb}"><div class=cmpbox><img class=ca alt="photo"><img class=cb alt="Stellarium trails"></div>'
             f'<div class=cmpctl><label>photo <input type=range min=0 max=100 value=50> Stellarium trails</label> <button type=button>blink</button></div>'
             f'<p class=m>Overlay: the slider moves the edge between the photo (left) and the Stellarium trails (right); blink switches between them.</p></div>')
    # field
    fv = v["field"]; sp = fv["spec"]
    o.append("<h3>Camera field</h3>")
    o.append(f'<figure>{zimg(im["field"], "Camera field on a wide Stellarium view")}<figcaption>Wide Stellarium view ({E(fv["wide_view"]["projection"])}, '
             f'vertical field {f2(fv["wide_view"]["fov_vertical_deg"], 0)}°), same site and time. Green: the frame border through the fitted camera. '
             + ("Red: the Oculars plugin sensor frame from the recorded camera and lens, rotation " + f2(fv["oculars"]["rotation_deg"], 2) + "°."
                if fv.get("oculars") else "The camera body and sensor size are not recorded: the field from the solution only.")
             + "</figcaption></figure>")
    if fv.get("spec_width_deg") is not None:
        o.append(f'<div class=tw><table class=sum><tr><th></th><th>Width (°)</th><th>Height (°)</th><th>Focal length</th></tr>'
                 f'<tr><td>Recorded camera and lens ({E(sp["body"])}, {E(sp["lens"])}; sensor {sp["sensor_mm"][0]} × {sp["sensor_mm"][1]} mm)</td>'
                 f'<td>{f2(fv["spec_width_deg"])}</td><td>{f2(fv["spec_height_deg"])}</td><td>{f2(sp["focal_mm"], 1)} mm</td></tr>'
                 f'<tr><td>Solution (through the frame centre)</td><td>{f2(fv["solved_width_deg"])}</td><td>{f2(fv["solved_height_deg"])}</td>'
                 f'<td>{f2(fv["solved_focal_mm"], 2)} mm (focal length in px × sensor width / px across)</td></tr>'
                 f'<tr><td>Solution minus recorded</td><td>{f2(fv["diff_width_deg"])}</td><td>{f2(fv["diff_height_deg"])}</td><td>{f2(fv["solved_focal_mm"] - sp["focal_mm"], 2)} mm</td></tr></table></div>'
                 f'<p class=m>Spec source: {E(sp["source"])}.</p>')
    else:
        o.append(f'<p>Field from the solution through the frame centre: {f2(fv["solved_width_deg"])}° × {f2(fv["solved_height_deg"])}°. '
                 f'Recorded: {E(sp.get("lens") or "nothing")}; {E(sp.get("source", "camera and lens not recorded"))}.</p>')
    return "\n".join(o)


def compass(az):
    n = ["north", "north-northeast", "northeast", "east-northeast", "east", "east-southeast", "southeast", "south-southeast", "south",
         "south-southwest", "southwest", "west-southwest", "west", "west-northwest", "northwest", "north-northwest"]
    return n[int(((az % 360) + 11.25) // 22.5) % 16]


def ts(sec, label):
    return f'<a href="{VID}&amp;t={sec}s">{label}</a>'


def f2(x, n=2):
    return f"{x:.{n}f}"


def time_block(fr):
    """Compares the file clock time (read as HST, UTC-10) with the solved LST."""
    if fr.get("time_known"):  # frame time in UTC: the LST is fixed from it
        fr["time"] = dict(file_clock=None, lst_solved_deg=fr["lst_deg"], frame_time_utc=fr["stellarium"]["utc"])
        return fr["time"]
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
    # how
    hr = "".join(f'<tr><td><a href="#{fr["anchor"]}">{E(SHORT[fr["card"]])}</a></td><td>{E(fr["measured_feature"])}</td><td>{fr["detections"]}</td>'
                 f'<td>{fr["triangle_hypothesis_matches"]}</td><td>{fr["fit"]["matched"]}</td><td>{f2(fr["fit"]["rms_px"])} px / {f2(fr["fit"]["rms_deg"], 3)}°</td>'
                 f'<td>{f2(fr["fit"]["median_px"])} px</td><td>{f2(fr["lst_deg"] / 15, 3)} h</td>'
                 f'<td>{f2(fr["stellarium"]["max_stellarium_minus_computed_deg"], 4)}°</td></tr>' for fr in frames)
    H.append(f"""<section id="how"><h2>How the stars were identified</h2><ol>
<li>Find the star images in the frame: the centre of each short streak, or the end of each long trail.</li>
<li>Turn each pixel into a direction on the sky with a lens rule (rectilinear or fisheye) and a focal length.</li>
<li>Match star patterns: triangles of the brightest star images are compared with triangles of stars in the Yale Bright Star Catalogue. Each match gives a trial camera direction, scored by how many other star images land on catalogue stars.</li>
<li>Fit the best trial: view direction, field (focal length, lens centre, one distortion term) and local sidereal time, with all matched stars.</li>
<li>Check the residuals: the distance between each measured place and the place computed from the catalogue.</li>
<li>Check independently with Stellarium: the same site, sidereal time, view and field, and the altitude and azimuth that Stellarium gives for each star.</li></ol>
<div class=tw><table class=sum><tr><th>Frame</th><th>Measured feature</th><th>Star images found</th><th>Best triangle trial: stars on catalogue stars</th>
<th>Stars matched after the fit</th><th>RMS residual</th><th>Median residual</th><th>LST (fitted)</th><th>Stellarium minus computed, largest</th></tr>{hr}</table></div></section>""")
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
<li><b>Frames with a clock time.</b> The ATLAS all-sky frame (Mauna Loa) has its UTC time burned into the frame and in the file metadata: the LST is fixed from that time and the camera roll is fitted. The frame minus the per-pixel median of 77 frames of the same night (fixed hot pixels) is used for the detection only; the figures show the frame itself with a linear display gain.</li>
<li><b>Dense concentric trails</b> (Gemini North fisheye, 2010). The trail centre (celestial pole pixel) is the point nearest to the normal lines of the trail pixels near it. Trails are followed one by one from the brightest. A start solution near the pole (polar distance and position angle about the pole pixel) pairs bright trails with catalogue stars of the same polar distance whose arcs contain them; the camera is then fitted to the identified trails (every trail point on its star's declination circle, uncut trail ends at the star's place at the end LST), more trails are joined at smaller gates, and the final fit uses the uncut trail ends as star places, as for the other frames (script sid_dense.py). Chance level: the same steps with the right ascensions of the catalogue stars shuffled among them.</li>
<li><b>Pole pixel of the Gemini Leonid frame.</b> The centre of curvature of the trails within 600 px (as above) replaces the pole pixel of the Star Trails app layout, which lay 54 px from it.</li>
<li><b>Stellarium check.</b> Stellarium 26.2 headless: site (latitude and longitude of the card, 4200 m), the UTC time with the solved LST, view centre = direction of the frame centre pixel through the fitted camera, projection = the fitted lens rule, vertical field from the frame height and the fitted focal length, no atmosphere glow and no landscape. The apparent altitude and azimuth of each star (core.getObjectInfo, looked up by HR number, kept when Stellarium's J2000 place agrees with the catalogue within 0.1°) are listed next to the computed and the measured values.</li></ol>
<p class=m>Scripts: sid_core.py (catalogue, apparent places, lens rules, triangle matching), sid_solve.py (detection), sid_fit.py (fit in the horizon frame), sid_run.py and sid_cards.py (per-frame settings), sid_annotate.py (frames and records), sid_stellarium.py (renders), sid_compose.py, sid_page.py. Data: starid.json.</p></section>""")
    # per footage
    for fr in frames:
        src = fr["source"]; cam = fr["camera"]; t = fr["time"]; st = fr["stellarium"]
        H.append(f'<section id="{fr["anchor"]}"><h2>{E(SHORT[fr["card"]])}</h2>')
        H.append(f'<p class=m>{E(src["title"])}. Credit: {E(src["author_credit"])}, licence {E(src["licence"])}. <a href="{E(src["url"])}">Source page</a>. '
                 f'Site from the {E(src.get("site_source", "gallery card"))}: {f2(fr["site"]["lat_deg"], 4)}° N, {f2(-fr["site"]["lon_deg"], 4)}° W. Frame {fr["image_size"][0]} × {fr["image_size"][1]} px.</p>')
        tm = f"Fitted LST {f2(fr['lst_deg'], 2)}° ({f2(fr['lst_deg'] / 15, 3)} h), at the {E(fr['measured_feature'])}."
        if fr.get("other_end"):
            o = fr["other_end"]
            tm += (f" The other trail end (end {o['end']}, {o['matched']} stars, camera held) gives LST {f2(o['lst_deg'], 2)}°: the trails span "
                   f"{f2(o['span_deg'], 2)}° of the sky's turn, {f2(o['span_minutes_clock'], 1)} minutes of clock time.")
        if t.get("frame_time_utc"):
            tm = (f"LST {f2(fr['lst_deg'], 2)}° ({f2(fr['lst_deg'] / 15, 3)} h), from the frame time {E(t['frame_time_utc'])} UTC "
                  f"(burned into the frame and in the file metadata); the camera roll is fitted. Check from the sky: the fitted lens axis "
                  f"is {f2(90 - cam['axis_altitude_deg'], 2)}° from the zenith.")
        elif t.get("file_clock"):
            tm += (f" File clock time {t['file_clock']} (no time zone in the file). Read as HST it gives LST {f2(t['lst_if_file_clock_is_hst_deg'], 2)}°; "
                   f"the fitted LST is {f2(t['solved_minus_file_deg'], 2)}° from it ({f2(t['solved_minus_file_minutes'], 1)} minutes).")
            if abs(t["solved_minus_file_deg"]) > 30:
                tm += " The file clock time does not fit the stars as HST or UTC; it is not the capture time and is not used."
        else:
            tm += " The capture date and time are not recorded with the frame; only the LST is used."
        H.append(f"<p>Camera (computed): lens axis azimuth {f2(cam['axis_azimuth_deg'], 2)}°, altitude {f2(cam['axis_altitude_deg'], 2)}°, "
                 f"{E(fr['lens_rule'])} lens rule, focal length {f2(cam['focal_px'], 0)} px. Fit: {fr['fit']['matched']} catalogue stars matched, "
                 f"RMS residual {f2(fr['fit']['rms_px'])} px ({f2(fr['fit']['rms_deg'], 3)}°), median {f2(fr['fit']['median_px'])} px, largest {f2(fr['fit']['max_px'])} px. {tm}</p>")
        cc = fr.get("chance_check")
        if cc:
            ct = (f"Chance level: with the fitted camera held and the sky turned about the pole by {cc['trials']} wrong LSTs, "
                  f"{f2(cc['wrong_lst_mean'], 1)} of the {cc['detections']} measured places match a catalogue star on average and at most "
                  f"{cc['wrong_lst_max']}, against {cc['matched']} at the fitted LST.")
            pn = cc.get("pipeline_null")
            if pn:
                ct += (f" The whole search run again from the start with the right ascensions of the catalogue stars shuffled among them "
                       f"({len(pn['end_pairs'])} runs): at most {max(pn['trails_joined'])} trails joined to catalogue stars ({pn['real_trails_joined']} "
                       f"here) and at most {max(pn['end_pairs'])} trail ends matched ({pn['real_end_pairs']} here).")
            H.append(f"<p>{ct}</p>")
        H.append(views_html(fr))
        so = [s for s in fr["stars"] if s["southern"]]
        if so:
            H.append(f"<h3>Matched stars with Dec &lt; 0 ({len(so)})</h3>" + star_rows(fr, sorted(so, key=lambda s: s["vmag"])))
        else:
            no = sorted(fr["stars"], key=lambda s: s["vmag"])[:10]
            H.append(f"<h3>Matched stars</h3><p>No matched star in this frame has a declination below 0°: the frame looks {compass(cam['axis_azimuth_deg'])}, "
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
<li>Page size: PAGESIZE MB, with every image embedded at full resolution (WebP).</li>
<li>Stellarium draws the sky without lens distortion and centres the view on the frame centre direction; the renders are for visual comparison, and the agreement is given in altitude and azimuth.</li></ul></section>""")
    H.append("""<section id="sources"><h2>Sources</h2><ul class=refs>
<li>Hoffleit, D., &amp; Warren, W. H. (1991). <i>The Bright Star Catalogue</i> (5th rev. ed.). NASA Astronomical Data Center, catalogue V/50, CDS Strasbourg.</li>
<li>Stellarium contributors. (2026). <i>Stellarium</i> (Version 26.2) [Computer software]. https://stellarium.org</li>
<li>International Astronomical Union SOFA Board. (2023). <i>Standards of Fundamental Astronomy</i> (via PyERFA, ERFA library) [Computer software]. https://www.iausofa.org</li>
<li>Saemundsson, T. (1986). Astronomical refraction. <i>Sky and Telescope</i>, 72, 70.</li>
<li>International Gemini Observatory/NOIRLab/NSF/AURA. (2006). <i>Star trail and LGS from Gemini North</i> (geminiann06026i) [Photograph]. CC BY 4.0. https://commons.wikimedia.org/wiki/File%3AStar_trail_and_LGS_from_Gemini_North_%28geminiann06026i%29.jpg</li>
<li>International Gemini Observatory/NOIRLab/NSF/AURA. (2024). <i>The Path to Observation</i> (iotw2448a) [Photograph]. CC BY 4.0. https://commons.wikimedia.org/wiki/File%3AThe_Path_to_Observation_%28iotw2448a%29.jpg</li>
<li>Dunens, E. (2013). <i>Star Trails (Subaru and Keck)</i> [Photograph]. Flickr. CC BY 2.0. https://www.flickr.com/photos/40883175@N06/10549839483/</li>
<li>International Gemini Observatory/NOIRLab/NSF/AURA. <i>Leonid Meteor Shower over Maunakea</i> (gemini-20080212-startrailleonid1) [Photograph]. CC BY 4.0. https://commons.wikimedia.org/wiki/File%3ALeonid_Meteor_Shower_over_Maunakea_%28gemini-20080212-startrailleonid1%29.jpg</li>
<li>International Gemini Observatory/NOIRLab/NSF/AURA. <i>Laser and Star Trails over Gemini North</i> (gemini1101c) [Photograph]. CC BY 4.0. https://commons.wikimedia.org/wiki/File%3ALaser_and_Star_Trails_over_Gemini_North_%28gemini1101c%29.jpg</li>
<li>ATLAS. (2026). <i>ATLAS MLO all-sky colour frames, night 61371</i> [Image sequence]. ATLAS project, University of Hawaii. https://fallingstar.com/weather/mlo/nn.html?nn=61371 (used for non-commercial scientific review)</li>
<li>Not solved, listed under Limits: International Gemini Observatory/NOIRLab/NSF/AURA (NOIRLab 2025), International Gemini Observatory/Joy Pollard (2016), NOIRLab/AURA/NSF (2016 Subaru; 2025 swirl), all CC BY 4.0, Wikimedia Commons; Nishioka, K. (2012, 2013), CC BY 2.0, Flickr. Source pages are linked in starid.json.</li>
</ul></section></main>"""+LB+"""</body></html>""")
    page = "\n".join(H)
    size = len(page.encode()) / 1e6
    page = page.replace("PAGESIZE", f"{size:.1f}")
    page = page.replace("</body>", '<script src="../shared/claims_data.js"></script><script src="../shared/claim_panel.js" data-key="hawaii"></script>' + "</body>", 1)  # Claim and test panel (shared/)
    open(os.path.join(OUT, "Hawaii_Southern_Stars_Identification.html"), "w").write(page)
    print("ok")


if __name__ == "__main__":
    main()
