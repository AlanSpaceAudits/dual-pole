"""Sections added to the magnetic globe page: field strength on each axis (from the raw IAGA-2002 files), sensor note,
data sources with source images (data/sources.json, data/src_img/ from 04_sources.py), and the JSON data file."""
import base64, html, json, math, os
import numpy as np
E = html.escape
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CT = os.path.dirname(HERE)
RAW = os.path.join(CT, "data", "raw", "intermagnet")
SRC = json.load(open(os.path.join(HERE, "data", "sources.json")))
IMG = os.path.join(HERE, "data", "src_img")
JSON_NAME = "magnetic_field_globe_data.json"


def sg(v, d=1):
    if round(v, d) == 0:
        return f"{0:.{d}f}"
    return ("+" if v > 0 else "−") + f"{abs(v):,.{d}f}"


def raw_station(code):
    """Day mean of the valid one-minute lines of one file. Returns values and the raw lines used."""
    L = open(os.path.join(RAW, code + ".txt")).read().splitlines()
    i0 = next(k for k, l in enumerate(L) if l.startswith("DATE"))
    used, vals = [], []
    for k in range(i0 + 1, len(L)):
        v = [float(x) for x in L[k].split()[3:7]]
        if all(abs(x) < 90000 for x in v[:3]):
            used.append(k); vals.append(v)
    a = np.array(vals)
    X, Y, Z = (float(a[:, j].mean()) for j in range(3))
    fcol = a[:, 3][np.abs(a[:, 3]) < 80000]
    Ff = float(fcol.mean()) if len(fcol) == len(a) else None
    H = math.hypot(X, Y); F = math.sqrt(H * H + Z * Z)
    return dict(L=L, i0=i0, used=used, X=X, Y=Y, Z=Z, Ff=Ff, H=H, F=F, I=math.degrees(math.atan2(Z, H)),
                D=math.degrees(math.atan2(Y, X)), ratio=abs(Z) / H)


def rounded(r):
    """The values shown in the table and written to the JSON file (same rounding in both)."""
    out = dict(X=round(r["X"], 2), Y=round(r["Y"], 2), Z=round(r["Z"], 2), H=round(r["H"], 2), F=round(r["F"], 2),
               I=round(r["I"], 3), D=round(r["D"], 3), ratio=round(r["ratio"], 4))
    out["Ff"] = round(r["Ff"], 2) if r["Ff"] is not None else None
    out["dF"] = round(r["F"] - r["Ff"], 2) if r["Ff"] is not None else None
    return out


def img64(name):
    p = os.path.join(IMG, name)
    return "data:image/webp;base64," + base64.b64encode(open(p, "rb").read()).decode() if os.path.exists(p) else None


def apa_web(w, acc):
    return f"{E(w['author'])}. ({w['year']}). <i>{E(w['title'])}</i>. Retrieved {acc}, from <a href=\"{E(w['url'])}\">{E(w['url'])}</a>"


def apa_web_txt(w, acc):
    return f"{w['author']}. ({w['year']}). {w['title']}. Retrieved {acc}, from {w['url']}"


def build(obs, CMP, CK, CJ, SST, VREF, BUILT, BUILD_ISO):
    S = SRC; WEB = S["web"]; WACC = S["web_acc"]; DACC = S["data_acc"]
    INST = {k: v for k, v in S["inst_map"].items()}
    BY = {o["code"]: o for o in obs}
    R, RR = {}, {}
    for o in CMP:
        r = raw_station(o["code"])
        for k in ("X", "Y", "Z", "H", "F", "I", "D"):
            assert abs(r[k] - o[k]) < 1e-6, (o["code"], k, r[k], o[k])
        assert len(r["used"]) == o["n"]
        R[o["code"]] = r; RR[o["code"]] = rounded(r)
    codes = [o["code"] for o in obs]
    hdr = {c: S["obs"][c]["header"] for c in codes}

    # ---------------------------------------------------------------- worked example (first minute at Barrow)
    wc = "BRW"; wr = R[wc]; k0 = wr["used"][0]; line = wr["L"][k0]
    t = line.split(); x0, y0, z0, f0 = (float(v) for v in t[3:7])
    h0 = math.hypot(x0, y0); F0 = math.sqrt(h0 * h0 + z0 * z0); I0 = math.degrees(math.atan2(z0, h0)); D0 = math.degrees(math.atan2(y0, x0))
    worked = f"""<div class=cmpbox style="border-color:#5fe08a;background:#0f1a13"><h3 class=gr>Worked example: {E(BY[wc]['nameT'])} ({wc}), file line {k0 + 1}</h3>
<pre class=raw>{E(wr['L'][wr['i0']])}
{E(line)}</pre>
<p class=m>X = {x0:,.2f} nT, Y = {y0:,.2f} nT, Z = {z0:,.2f} nT, file F = {f0:,.2f} nT (minute {t[1][:5]} UTC, {t[0]}).</p>
<ul class=calc>
<li>H = √(X² + Y²) = √({x0:.2f}² + {y0:.2f}²) = <b>{h0:,.2f} nT</b></li>
<li>F = √(H² + Z²) = √({h0:.2f}² + {z0:.2f}²) = <b>{F0:,.2f} nT</b>. The file gives {f0:,.2f} nT. Difference {sg(F0 - f0, 2)} nT.</li>
<li>I = atan(Z / H) = atan({z0:.2f} / {h0:.2f}) = <b>{sg(I0, 3)}°</b>. Z is positive, so the field points into the ground and the north end of a free needle points down.</li>
<li>D = atan2(Y, X) = atan2({y0:.2f}, {x0:.2f}) = <b>{sg(D0, 3)}°</b> (east of geographic north)</li>
<li>|Z| / H = {abs(z0):.2f} / {h0:.2f} = <b>{abs(z0) / h0:.4f}</b>. The down part is {abs(z0) / h0:.2f} times the level part.</li>
</ul>
<p class=m>The table uses the day mean of all {len(wr['used'])} minutes of this file, not this one minute: X = {RR[wc]['X']:,.2f}, Y = {RR[wc]['Y']:,.2f}, Z = {RR[wc]['Z']:,.2f} nT, I = {sg(RR[wc]['I'], 3)}°.</p></div>"""

    # ---------------------------------------------------------------- table
    rows = []
    for c in codes:
        o = BY[c]; v = RR[c]; h = hdr[c]; r = R[c]
        L = r["L"]; first, last = L[r["used"][0]][11:16], L[r["used"][-1]][11:16]
        tot = len(L) - r["i0"] - 1
        rows.append(f"<tr data-code={c}><td><b>{c}</b></td><td>{E(o['nameT'])}</td><td>{o['date']}, {first} to {last}</td><td class=n>{len(r['used'])} of {tot}</td>"
                    f"<td>{E(h['Reported'])} / {E(h['Sensor Orientation'])}</td>"
                    + "".join(f"<td class='n gr'>{sg(v[k], 2)}</td>" for k in ("X", "Y", "Z", "H", "F"))
                    + (f"<td class='n gr'>{v['Ff']:,.2f}</td><td class='n go'>{sg(v['dF'], 2)}</td>" if v["Ff"] is not None else "<td>not in file</td><td></td>")
                    + f"<td class='n gr'>{sg(v['I'], 3)}°</td><td class='n gr'>{sg(v['D'], 3)}°</td><td class='n gr'>{v['ratio']:.4f}</td></tr>")
    table = ("<div class=tw><table class='ck ax' id=axtable><thead><tr><th>Code</th><th>Observatory</th><th>Day and minutes (UTC)</th><th>Minutes used</th>"
             "<th>Reported / Sensor orientation</th><th class=gr>X north (nT)</th><th class=gr>Y east (nT)</th><th class=gr>Z down (nT)</th>"
             "<th class=gr>H = √(X²+Y²)</th><th class=gr>F = √(H²+Z²)</th><th class=gr>F in file, day mean</th><th class=go>F − F in file</th>"
             "<th class=gr>I = atan(Z/H)</th><th class=gr>D = atan2(Y, X)</th><th class=gr>|Z| / H</th></tr></thead><tbody>"
             + "".join(rows) + "</tbody></table></div>")

    # ---------------------------------------------------------------- Z against H figure
    w, hgt, ml, mb, mt, mr = 640, 520, 70, 50, 16, 20
    hmax = 45000; zmin, zmax = -70000, 70000
    Xs = lambda v: ml + v / hmax * (w - ml - mr); Ys = lambda v: mt + (zmax - v) / (zmax - zmin) * (hgt - mt - mb)
    s = [f'<svg viewBox="0 0 {w} {hgt}" class=sc role=img aria-label="Measured Z against measured H at each observatory">']
    for t_ in range(0, hmax + 1, 10000):
        s.append(f'<line x1={Xs(t_):.1f} y1={Ys(zmax):.1f} x2={Xs(t_):.1f} y2={Ys(zmin):.1f} class=gl /><text x={Xs(t_):.1f} y={Ys(zmin) + 16:.1f} text-anchor=middle>{t_:,}</text>')
    for t_ in range(zmin, zmax + 1, 20000):
        s.append(f'<line x1={Xs(0):.1f} y1={Ys(t_):.1f} x2={Xs(hmax):.1f} y2={Ys(t_):.1f} class=gl /><text x={Xs(0) - 6:.1f} y={Ys(t_) + 4:.1f} text-anchor=end>{sg(t_, 0) if t_ else "0"}</text>')
    s.append(f'<line x1={Xs(0)} y1={Ys(0)} x2={Xs(hmax)} y2={Ys(0)} stroke="#6a7890" stroke-width=1.2 />')
    for sgn in (1, -1):
        s.append(f'<line x1={Xs(0)} y1={Ys(0)} x2={Xs(hmax):.1f} y2={Ys(sgn * hmax):.1f} stroke="#9aa6b8" stroke-width=1.2 stroke-dasharray="5 4" />')
    s.append(f'<text x={Xs(hmax) - 4:.1f} y={Ys(hmax) - 6:.1f} text-anchor=end fill="#9aa6b8">|Z| = H, I = +45°</text>')
    s.append(f'<text x={Xs(hmax) - 4:.1f} y={Ys(-hmax) + 16:.1f} text-anchor=end fill="#9aa6b8">|Z| = H, I = −45°</text>')
    placed = []
    for c in sorted(codes, key=lambda c: RR[c]["H"]):
        v = RR[c]; x, y = Xs(v["H"]), Ys(v["Z"])
        left = any(abs(x - px) < 40 and abs(y - py) < 12 for px, py in placed); placed.append((x, y))
        s.append(f'<circle cx={x:.1f} cy={y:.1f} r=4.5 fill="#5fe08a"><title>{c} {E(BY[c]["nameT"])}: H {v["H"]:,.2f} nT, Z {sg(v["Z"], 2)} nT, I {sg(v["I"], 3)}°</title></circle>'
                 + (f'<text x={x - 4:.1f} y={y - 8:.1f} class=lab style="font-size:11px">{c}</text>' if c in ("RES", "SBA") else
                    f'<text x={x + 2:.1f} y={y + 17:.1f} class=lab style="font-size:11px">{c}</text>' if left else
                    f'<text x={x + 7:.1f} y={y + 4:.1f} class=lab style="font-size:11px">{c}</text>'))
    s.append(f'<text x={(Xs(0) + Xs(hmax)) / 2:.1f} y={hgt - 8} text-anchor=middle class=ax fill="#5fe08a">Measured H, level part (nT)</text>')
    s.append(f'<text transform="translate(16 {(Ys(zmax) + Ys(zmin)) / 2:.1f}) rotate(-90)" text-anchor=middle class=ax fill="#5fe08a">Measured Z, down part (nT): + into the ground</text>')
    s.append("</svg>")
    fig = "".join(s)

    nbig = sum(RR[c]["ratio"] > 1 for c in codes)
    zpos = sum(RR[c]["Z"] > 0 for c in codes)
    mn = min(codes, key=lambda c: RR[c]["ratio"]); mx = max(codes, key=lambda c: RR[c]["ratio"])
    fonly = [c for c in codes if RR[c]["Ff"] is not None]
    dfa = [abs(RR[c]["dF"]) for c in fonly]
    axes = f"""
<section id="axes"><h2>Field strength on each axis</h2>
<div class=g2><div>
<p>Each observatory file gives the field as three numbers for every minute. All three are in nanotesla (nT).</p>
<ul>
<li><b class=gr>X</b> is the part of the field along geographic north.</li>
<li><b class=gr>Y</b> is the part along geographic east.</li>
<li><b class=gr>Z</b> is the part straight down. A positive Z means the field points into the ground. A negative Z means it points up out of the ground.</li>
</ul>
<p>From these three numbers: the level part is <b>H = √(X² + Y²)</b>, the full strength is <b>F = √(H² + Z²)</b>, the dip is <b>I = atan(Z / H)</b>, and the declination is <b>D = atan2(Y, X)</b> (the angle of the level part from geographic north, east positive; atan2 keeps the quadrant, for example D = {sg(RR['SBA']['D'], 1)}° at Scott Base).</p>
<p><b>How a free needle follows Z against H.</b> A needle that is free to turn in all directions lines up with the full field. Its tilt below level is I, and tan I = Z / H. When |Z| is equal to H, the tilt is 45°. When |Z| is larger than H, the tilt is more than 45°. When Z is near 0, the needle is near level. A level compass needle uses only H. Here |Z| is larger than H at {nbig} of {len(codes)} observatories. Z is positive at {zpos} and negative at {len(codes) - zpos}. The ratio |Z| / H goes from {RR[mn]['ratio']:.4f} at {E(BY[mn]['nameT'])} to {RR[mx]['ratio']:.4f} at {E(BY[mx]['nameT'])}.</p>
<p><b>Which sample.</b> Every value in the table is the day mean of the one-minute values in the file, from the first to the last minute of the day shown (UTC). This is the same sample the globe and the check panel use. Minutes with 99999.00 (the IAGA-2002 missing-value mark) are left out; the "Minutes used" column gives the count.</p>
<p><b>Reported components.</b> All {len(codes)} files report XYZF (header field "Reported"), so X and Y come straight from the files. No file reports H and D, so the conversion X = H cos D, Y = H sin D is not used. The sensor orientation in the header (for example HDZF) is the layout of the instrument, not the layout of the reported numbers.</p>
<p><b>F in the file.</b> Each file also gives F for every minute. The table shows F from the day-mean X, Y, Z next to the day mean of the file's F column, and the difference. Across the {len(fonly)} files the difference is {min(dfa):.2f} to {max(dfa):.2f} nT in size. Some headers say how F was made: CTA and MAW "F: scalar data from independent instrument"; THL "F not independently reported". The other headers do not say.</p>
</div><div>{worked}
<figure>{fig}<figcaption><span class=gr>Measured</span> Z against measured H, day means, {len(codes)} observatories. Above the zero line the field points into the ground; below it the field points out of the ground. Outside the two dashed lines |Z| is larger than H and a free needle tilts more than 45°. Hover a point for its numbers.</figcaption></figure>
</div></div>
{table}
</section>"""

    # ---------------------------------------------------------------- sensor note
    srows = "".join(f"<tr><td><b>{c}</b></td><td>{E(hdr[c]['Source of Data'])}</td><td>{E(hdr[c]['Reported'])}</td><td>{E(hdr[c]['Sensor Orientation'])}</td>"
                    f"<td>{E(hdr[c]['Digital Sampling'])}</td><td>{E(hdr[c].get('Data Interval Type', ''))}</td></tr>" for c in codes)
    tm, tf = WEB["techman_iaga2002"], WEB["techman_fluxgate"]
    sensor = f"""
<section id="sensor"><h2>Sensor note</h2>
<p><b>What the files give.</b> Each IAGA-2002 file header has four fields about the measurement: Reported (the elements in the data lines), Sensor Orientation, Digital Sampling and Data Interval Type. These are all the sensor fields in the files.</p>
<div class=tw><table class=ck><thead><tr><th>Code</th><th>Source of Data</th><th>Reported</th><th>Sensor Orientation</th><th>Digital Sampling</th><th>Data Interval Type</th></tr></thead><tbody>{srows}</tbody></table></div>
<p><b>What the files do not give.</b> No file names the sensor type or the instrument model. No file gives the distance between the three sensing elements. This page has no number for that distance.</p>
<p><b>What the documentation says.</b> The INTERMAGNET Technical Reference Manual defines the header fields:</p>
<blockquote>"Sensor Orientation is the physical orientation of the observing instruments, i.e. XYZF, HDZ. Digital Sampling is the rate (in seconds) of the data sampling of the magnetic field sensor (instrument) or the digitizing interval for analogue data."<div class=qs>{apa_web(tm, WACC)}</div></blockquote>
<p>It describes the usual vector sensor:</p>
<blockquote>"Fluxgate variometers usually have 3 orthogonal fluxgate sensors. These sensors can be oriented in various ways. Most variometers are designed such that two sensors are horizontal and a third sensor is vertical. If the two horizontal sensors are oriented towards geographic north and east, respectively, then the orientation is often referred to as XYZ. If they are approximately oriented towards magnetic north (i.e. approximately along the local H component) and magnetic east, then the orientation is called HDZ."<div class=qs>{apa_web(tf, WACC)}</div></blockquote>
<p>For one observatory of the 22, the observatory's own page names the sensor. Resolute Bay (RES):</p>
<blockquote>"CANMOS includes: a commercial tri-axial ringcore fluxgate magnetometer, mounted on a tilt-correcting suspension (of NRCan design)"<div class=qs>Natural Resources Canada. (n.d.). <i>Resolute (RES) Magnetic Observatory</i>. Retrieved {WACC}, from <a href="{E(S['obs']['RES']['page'])}">{E(S['obs']['RES']['page'])}</a></div></blockquote>
<p>The manual gives the usual layout of the three sensors (at right angles, two level and one vertical). It does not give the distance between them. The text of the other observatory pages in the Data sources section does not name the vector sensor.</p>
</section>"""

    # ---------------------------------------------------------------- data sources + lightbox data
    VIEW = {}; IMGS = {}

    def addimg(name):
        if name not in IMGS:
            d = img64(name)
            if d: IMGS[name] = d
        return name if name in IMGS else None

    def view(key, title, a_img, a_note, a_cap, b_img, b_cap):
        VIEW[key] = dict(t=title, a=addimg(a_img) if a_img else None, an=a_note, ac=a_cap, b=addimg(b_img) if b_img else None, bc=b_cap)
        return f'<button class=vbtn data-v="{key}">View</button>'

    def webview(key, raw_img, raw_cap):
        w_ = WEB[key]
        note = None if w_["shot"] else f"The page could not be rendered in headless Chromium on {WACC} (the page load timed out with a blank page). No screenshot."
        cap = f"(a) Web page, rendered in headless Chromium on {WACC}: {w_['url']}" if w_["shot"] else f"(a) Web page: {w_['url']}"
        return view(key, w_["title"], f"web_{key}.webp" if w_["shot"] else None, note, cap, raw_img, raw_cap)

    gen = [("intermagnet", "raw_intermagnet.webp", "(b) Format line and first line naming INTERMAGNET in each raw file"),
           ("im_download", "raw_intermagnet.webp", "(b) Format line and first line naming INTERMAGNET in each raw file"),
           ("bgs_gin", "raw_gin.webp", "(b) Column header and first data line of each file served by the GIN"),
           ("techman_iaga2002", "raw_techman.webp", "(b) The sensor header fields of the 22 raw files"),
           ("techman_fluxgate", "raw_techman.webp", "(b) The sensor header fields of the 22 raw files"),
           ("ncei_igrf", "raw_igrf.webp", "(b) igrf14coeffs.txt: header and the coefficient rows used"),
           ("igrf_file", "raw_igrf.webp", "(b) igrf14coeffs.txt: header and the coefficient rows used"),
           ("natearth", "raw_natearth.webp", "(b) Natural Earth land rings as stored for this page")]
    li = []
    for key, rimg, rcap in gen:
        li.append(f"<tr><td>{apa_web(WEB[key], WACC)}</td><td>{E(WEB[key]['what'])}</td><td>{webview(key, rimg, rcap)}</td></tr>")
    igrf_paper = ("Beggan, C. D., Kloss, C., Amblard, P., et al. (2026). International Geomagnetic Reference Field: the fourteenth generation. "
                  "<i>Earth, Planets and Space, 78</i>, 127. <a href=\"https://doi.org/10.1186/s40623-025-02360-0\">https://doi.org/10.1186/s40623-025-02360-0</a>")
    li.append(f"<tr><td>{igrf_paper}</td><td>IGRF-14 release paper, as cited on the NOAA NCEI IGRF page.</td><td>{view('igrf_paper', 'IGRF-14 release paper', 'web_ncei_igrf.webp', 'The paper is cited from the NOAA NCEI IGRF page (citation shown there under Citation). The paper page itself was not screenshotted.', f'(a) NOAA NCEI IGRF page, rendered on {WACC}', 'raw_igrf.webp', '(b) igrf14coeffs.txt: header and the coefficient rows used')}</td></tr>")
    gen_tbl = "<div class=tw><table class='ck refs'><thead><tr><th>Reference</th><th>What it gives</th><th></th></tr></thead><tbody>" + "".join(li) + "</tbody></table></div>"

    ins = []
    for src, (name, key) in INST.items():
        cs = S["inst"][key]["codes"]
        ins.append(f"<tr><td>{apa_web(WEB[key], WACC)}</td><td>\"{E(src)}\"</td><td>{', '.join(cs)}</td>"
                   f"<td>{webview(key, f'raw_inst_{key}.webp', f'(b) Header lines that name this institute in the raw files')}</td></tr>")
    ins_tbl = ("<div class=tw><table class='ck refs'><thead><tr><th>Institute (reference)</th><th>Source of Data as written in the files</th><th>Observatories</th><th></th></tr></thead><tbody>"
               + "".join(ins) + "</tbody></table></div>")

    def obs_ref_txt(c):
        h = hdr[c]; inst = INST[h["Source of Data"]][0]; o = BY[c]
        return (f"{inst}. ({h['Publication Date'][:4]}). {o['nameT']} ({c}) one-minute geomagnetic data, {o['date']}, {h['Data Type']}, XYZF "
                f"[Data set, IAGA-2002]. INTERMAGNET, distributed by the British Geological Survey GIN. Retrieved {DACC}, from {S['obs'][c]['url']}")

    ob = []
    for c in codes:
        h = hdr[c]; inst = INST[h["Source of Data"]][0]; o = BY[c]; so = S["obs"][c]; u = so["url"]
        if so["page"] and S["obs_page_shot"].get(c):
            a_img, a_note, a_cap = f"web_obs_{c}.webp", None, f"(a) Observatory web page, rendered in headless Chromium on {WACC}: {so['page']}"
        else:
            a_img, a_note, a_cap = None, (f"The download URL returns the file as an attachment (Content-Disposition: attachment), so it does not render as a web page. "
                                          f"No observatory page was found for {c}; the institute page is under Institutes."), ""
        b_cap = f"(b) {c}.txt: header and data lines. Green lines are the {so['n_used']} lines in the day mean (file lines {so['first_line']} to {so['last_line']})."
        ob.append(f"<tr><td><b>{c}</b></td><td>{E(o['nameT'])}</td><td>{E(inst)}</td><td>{E(h['Data Type'])}</td><td>{E(h['Publication Date'])}</td>"
                  f"<td class=url><a href=\"{E(u)}\">{E(u)}</a></td><td>{view('obs_' + c, f'{o['nameT']} ({c})', a_img, a_note, a_cap, f'raw_obs_{c}.webp', b_cap)}</td></tr>")
    ob_tbl = ("<div class=tw><table class='ck refs'><thead><tr><th>IAGA code</th><th>Observatory</th><th>Institute</th><th>Data type</th><th>Publication date</th>"
              "<th>Download URL (retrieved " + DACC + ")</th><th></th></tr></thead><tbody>" + "".join(ob) + "</tbody></table></div>")
    obs_refs = "".join(f"<li>{E(obs_ref_txt(c))}</li>" for c in codes)

    sources = f"""
<section id="sources"><h2>Data sources</h2>
<p>Each <b>View</b> button opens (a) a screenshot of the source web page and (b) an image of the raw data made from the file itself, with the lines used highlighted. <button id=dlbtn class=dlbtn>Download data (JSON)</button> <span class=m>{JSON_NAME}: every observatory with its raw lines, derived values, IGRF-14 values and sheet values, with a description of every field.</span></p>
<h3>Networks, formats, model and map data</h3>{gen_tbl}
<h3>Institutes named in the files ("Source of Data")</h3>{ins_tbl}
<h3>Observatory files</h3>{ob_tbl}
<details><summary>Full references for the 22 observatory files</summary><ul class=refs>{obs_refs}</ul></details>
<h3>Other references</h3><ul class=refs>
{VREF[0]}
{VREF[1]}
</ul></section>"""

    lightbox = """<div id=lb hidden><div class=lbin><button id=lbx>Close ✕</button><h3 id=lbt></h3><div id=lbb></div></div></div>"""
    xjs = ("const SIMG=" + json.dumps(IMGS, separators=(",", ":")) + ";\nconst SVIEW=" + json.dumps(VIEW, separators=(",", ":")) + ";\n" + r"""
(function(){
const lb=document.getElementById("lb"),lbb=document.getElementById("lbb"),lbt=document.getElementById("lbt");
function fig(img,note,cap){if(!img&&!note)return"";let h="<figure class=lbf>";if(img)h+='<img src="'+SIMG[img]+'" alt="">';if(note)h+='<p class=lbn>'+note+'</p>';if(cap)h+="<figcaption>"+cap+"</figcaption>";return h+"</figure>";}
function esc(s){return (s||"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));}
document.querySelectorAll(".vbtn").forEach(b=>b.addEventListener("click",()=>{const v=SVIEW[b.dataset.v];lbt.textContent=v.t;
 lbb.innerHTML=fig(v.a,esc(v.an),esc(v.ac))+fig(v.b,"",esc(v.bc));lb.hidden=false;lb.scrollTop=0;}));
function close(){lb.hidden=true;lbb.innerHTML="";}
document.getElementById("lbx").addEventListener("click",close);
lb.addEventListener("click",e=>{if(e.target===lb)close();});
document.addEventListener("keydown",e=>{if(e.key==="Escape"&&!lb.hidden)close();});
document.getElementById("dlbtn").addEventListener("click",()=>{const t=document.getElementById("dljson").textContent;
 const u=URL.createObjectURL(new Blob([t],{type:"application/json"}));const a=document.createElement("a");a.href=u;a.download="magnetic_field_globe_data.json";
 document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(u),2000);});
})();""")
    css = """
#axes h3,#sources h3{font-size:1.05em;color:#c9d4e3;margin:1.2em 0 .3em}pre.raw{background:#f7f7f2;color:#1a1a1a;padding:.4em .6em;border-radius:5px;font-size:.78em;overflow-x:auto;margin:.4em 0}
ul.calc li{margin:.25em 0;font-size:.92em}table.ck.refs td{white-space:normal;vertical-align:top}table.ck.refs td.url{word-break:break-all;font-size:.85em;min-width:260px}
.vbtn,.dlbtn{background:#1b2230;color:#c9d4e3;border:1px solid #5fb4ff;border-radius:5px;padding:.2em .7em;cursor:pointer;font:inherit}.vbtn:hover,.dlbtn:hover{background:#27406a}
.dlbtn{border-color:#5fe08a;font-weight:600}details{margin:.6em 0}details summary{cursor:pointer;color:#7fb6ff}
#lb{position:fixed;inset:0;background:rgba(5,8,12,.88);z-index:50;overflow-y:auto;padding:2.5vh 2vw}#lb[hidden]{display:none}
.lbin{max-width:1320px;margin:0 auto;background:#121823;border:1px solid #33405a;border-radius:10px;padding:.8em 1.1em 1.2em}
#lbx{float:right;background:#1b2230;color:#fff;border:1px solid #6a7890;border-radius:5px;padding:.25em .8em;cursor:pointer;font:inherit}
.lbf{margin:.8em 0}.lbf img{display:block;max-width:100%;border:1px solid #33405a;border-radius:4px;background:#fff}.lbn{background:#1b2230;padding:.6em .8em;border-left:3px solid #ffc428}
table.ck.ax td{font-size:.95em}"""

    # ---------------------------------------------------------------- JSON
    def igrf_block(c):
        k = CK[c]
        return dict(decimal_year=k["t"], elevation_m=k["elev_m"], X_nT=round(k["X_igrf"], 2), Y_nT=round(k["Y_igrf"], 2), Z_nT=round(k["Z_igrf"], 2),
                    H_nT=round(k["H_igrf"], 2), F_nT=round(k["F_igrf"], 2), I_deg=round(k["I_igrf"], 3), D_deg=round(k["D_igrf"], 3))

    def diff_block(c):
        k = CK[c]; r = R[c]
        return dict(X_nT=round(r["X"] - k["X_igrf"], 2), Y_nT=round(r["Y"] - k["Y_igrf"], 2), Z_nT=round(r["Z"] - k["Z_igrf"], 2),
                    H_nT=round(r["H"] - k["H_igrf"], 2), F_nT=round(k["dF_igrf"], 2), I_deg=round(k["dI_igrf"], 3), D_deg=round(k["dD_igrf"], 3))

    ostr = []
    for c in codes:
        o = BY[c]; h = hdr[c]; r = R[c]; v = RR[c]; so = S["obs"][c]; L = r["L"]; sst = SST[c]; cj = CJ[c]
        sheet = dict(x_km=round(sst["x"], 1), y_km=round(sst["y"], 1), needle_dir_x=round(sst["nx"], 4), needle_dir_y=round(sst["ny"], 4),
                     north_dir_x=round(sst["gx"], 4), north_dir_y=round(sst["gy"], 4), needle_angle_from_radial_deg=round(sst["ang_radial"], 2), lobe=sst["lobe"])
        if "cx" in sst:
            sheet.update(conjugate_x_km=round(sst["cx"], 1), conjugate_y_km=round(sst["cy"], 1), conjugate_distance_km=round(sst["sheet_km"], 1),
                         needle_end_angle_to_conjugate_deg=round(sst["dang_sheet"], 2))
        conj = dict(found=cj["found"], max_radius_earth_radii=round(cj["rmax"], 3))
        if cj["found"]:
            conj.update(latitude_deg=round(cj["lat"], 3), longitude_deg=round(cj["lon"], 3), azimuth_from_observatory_deg=round(cj["az_globe"], 2),
                        needle_end_angle_to_azimuth_deg=round(cj["dang_globe"], 2))
        ostr.append(dict(
            code=c, name=o["nameT"], institute=INST[h["Source of Data"]][0], source_of_data=h["Source of Data"],
            latitude_deg=float(h["Geodetic Latitude"]), longitude_deg_east=float(h["Geodetic Longitude"]), elevation_m=float(h["Elevation"]),
            reported=h["Reported"], sensor_orientation=h["Sensor Orientation"], digital_sampling=h["Digital Sampling"],
            data_interval_type=h.get("Data Interval Type"), data_type=h["Data Type"], publication_date=h["Publication Date"],
            header_comments=so["comments"], file=so["file"], download_url=so["url"], citation=obs_ref_txt(c),
            sample=dict(date=o["date"], first_minute_utc=L[r["used"][0]][11:16], last_minute_utc=L[r["used"][-1]][11:16],
                        minutes_in_file=len(L) - r["i0"] - 1, minutes_used=len(r["used"]), excluded_file_lines=so["excluded_lines"],
                        statistic="arithmetic mean of the one-minute values"),
            raw_lines_used=dict(file=so["file"], column_header_line=r["i0"] + 1, column_header=L[r["i0"]], first_line=r["used"][0] + 1,
                                last_line=r["used"][-1] + 1, lines=[[k + 1, L[k]] for k in r["used"]]),
            measured=dict(X_nT=v["X"], Y_nT=v["Y"], Z_nT=v["Z"], F_file_mean_nT=v["Ff"]),
            derived=dict(H_nT=v["H"], F_nT=v["F"], F_minus_F_file_nT=v["dF"], I_deg=v["I"], D_deg=v["D"], abs_Z_over_H=v["ratio"]),
            igrf14=igrf_block(c), measured_minus_igrf14=diff_block(c),
            dipole_formula=dict(geomagnetic_latitude_deg=round(CK[c]["lam_m"], 3), I_deg=round(CK[c]["I_dip"], 3), measured_minus_I_deg=round(CK[c]["dI_dip"], 3)),
            conjugate_point_igrf14_2026=conj, sheet_view=sheet))

    F_ = {}
    def fd(path, meaning, unit=None, sign=None, formula=None, source=None):
        F_[path] = {k: v for k, v in dict(meaning=meaning, unit=unit, sign_convention=sign, formula=formula, source=source).items() if v is not None}

    RAWS = "INTERMAGNET observatory file (IAGA-2002), see download_url"
    AX = "X geographic north, Y geographic east, Z vertically down (local geodetic frame)"
    fd("code", "IAGA three-letter observatory code", source=RAWS + ", header field IAGA Code")
    fd("name", "Observatory name (header field Station Name, capitalisation adjusted)", source=RAWS)
    fd("institute", "Full name of the institute in the header field Source of Data")
    fd("source_of_data", "Header field Source of Data, as written in the file", source=RAWS)
    fd("latitude_deg", "Geodetic latitude, WGS-84", "degree", "positive north", source=RAWS)
    fd("longitude_deg_east", "Geodetic longitude, WGS-84, 0 to 360", "degree", "positive east", source=RAWS)
    fd("elevation_m", "Elevation above mean sea level", "metre", source=RAWS)
    for k, m in (("reported", "Header field Reported: the field elements in the data lines, in order"),
                 ("sensor_orientation", "Header field Sensor Orientation. IAGA-2002 definition: the physical orientation of the observing instruments"),
                 ("digital_sampling", "Header field Digital Sampling. IAGA-2002 definition: the rate (in seconds) of the data sampling of the magnetic field sensor"),
                 ("data_interval_type", "Header field Data Interval Type"), ("data_type", "Header field Data Type (provisional, quasi-definitive or definitive)"),
                 ("publication_date", "Header field Publication Date"), ("header_comments", "Comment header lines of the file (lines starting with #), text only")):
        fd(k, m, source=RAWS)
    fd("file", "Name of the raw file as stored for this page"); fd("download_url", "URL used to download the file (BGS Geomagnetic Information Node web service)")
    fd("citation", "APA reference for the file")
    fd("sample", "The minutes that the values are computed from")
    fd("sample.statistic", "How the one-minute values are combined")
    fd("sample.excluded_file_lines", "File line numbers not used because X, Y or Z is 99999.00 (IAGA-2002 missing-value mark)")
    fd("raw_lines_used", "Every data line used, as [file line number, exact line text]. Columns: DATE, TIME (UTC), DOY, X, Y, Z, F in nT")
    fd("measured.X_nT", "Day mean of the X column", "nT", "positive toward geographic north", "mean of X over the lines in raw_lines_used", RAWS)
    fd("measured.Y_nT", "Day mean of the Y column", "nT", "positive toward geographic east", "mean of Y over the lines in raw_lines_used", RAWS)
    fd("measured.Z_nT", "Day mean of the Z column", "nT", "positive vertically down: a positive Z means the field points into the ground",
       "mean of Z over the lines in raw_lines_used", RAWS)
    fd("measured.F_file_mean_nT", "Day mean of the F column of the file (total field as reported per minute by the observatory)", "nT",
       formula="mean of F over the lines in raw_lines_used", source=RAWS)
    fd("derived.H_nT", "Horizontal (level) part of the field", "nT", "always positive", "H = sqrt(X^2 + Y^2) from the day means")
    fd("derived.F_nT", "Total field from the day-mean components", "nT", "always positive", "F = sqrt(H^2 + Z^2)")
    fd("derived.F_minus_F_file_nT", "derived.F_nT minus measured.F_file_mean_nT", "nT", "positive when the computed F is larger")
    fd("derived.I_deg", "Inclination (dip): angle of the field below the horizontal", "degree", "positive when the field points below the horizontal (Z > 0)", "I = atan(Z / H)")
    fd("derived.D_deg", "Declination: angle of the horizontal part from geographic north", "degree", "positive toward east", "D = atan2(Y, X)")
    fd("derived.abs_Z_over_H", "Ratio of the size of the vertical part to the horizontal part; equals |tan I|", "dimensionless", formula="|Z| / H")
    fd("igrf14", "IGRF-14 model field at the observatory latitude, longitude and elevation at the decimal year of the sample date. " + AX,
       source="IGRF-14 coefficients, igrf14coeffs.txt (NOAA NCEI); computed by 01_model_data.py")
    fd("igrf14.decimal_year", "Sample date as a decimal year (date at 00:00 UTC)", "year")
    for k, u in (("X_nT", "nT"), ("Y_nT", "nT"), ("Z_nT", "nT"), ("H_nT", "nT"), ("F_nT", "nT"), ("I_deg", "degree"), ("D_deg", "degree")):
        fd(f"igrf14.{k}", f"IGRF-14 value of {k.split('_')[0]}, same definition and sign convention as the measured value", u)
        fd(f"measured_minus_igrf14.{k}", f"Measured (day mean) {k.split('_')[0]} minus IGRF-14 {k.split('_')[0]}", u,
           formula="D difference wrapped to -180..180 degrees" if k == "D_deg" else None)
    fd("dipole_formula", "Dipole formula tan I = 2 tan(lambda_m), with lambda_m the geomagnetic latitude from the IGRF-14 degree-1 coefficients g10, g11, h11 at the sample date; computed by 01_model_data.py")
    fd("dipole_formula.geomagnetic_latitude_deg", "lambda_m: geocentric angle from the dipole equator", "degree", "positive toward the northern geomagnetic pole")
    fd("dipole_formula.I_deg", "Inclination from the dipole formula", "degree", "positive below the horizontal", "I = atan(2 tan(lambda_m))")
    fd("dipole_formula.measured_minus_I_deg", "derived.I_deg minus dipole_formula.I_deg", "degree")
    fd("conjugate_point_igrf14_2026", "End point on the ground, in the other hemisphere, of the IGRF-14 (2026.0) field line through the observatory, traced with a 4th-order Runge-Kutta step; computed by 01_model_data.py. found is false when the line passes 25 Earth radii")
    fd("conjugate_point_igrf14_2026.azimuth_from_observatory_deg", "Initial great-circle azimuth from the observatory to the conjugate point", "degree", "clockwise from geographic north")
    fd("conjugate_point_igrf14_2026.needle_end_angle_to_azimuth_deg", "Angle from the azimuth to the conjugate point to the horizontal direction of the needle end that points along the traced path (north end when I < 0, south end when I > 0)", "degree", "-180 to 180")
    fd("sheet_view", "Values computed from the presenter's digitised dual-pole sheet grid (bilinear lookup in latitude and longitude), by 02_sheet_data.py. Sheet coordinates in sheet km, x to the right, y up")
    fd("sheet_view.x_km", "Sheet x of the observatory", "sheet km"); fd("sheet_view.y_km", "Sheet y of the observatory", "sheet km")
    fd("sheet_view.needle_dir_x", "Unit vector on the sheet of a 0.5 degree ground step along the measured declination D (x part)", "dimensionless")
    fd("sheet_view.needle_dir_y", "Same unit vector, y part", "dimensionless")
    fd("sheet_view.north_dir_x", "Unit vector on the sheet of a 0.5 degree ground step toward geographic north (x part)", "dimensionless")
    fd("sheet_view.north_dir_y", "Same unit vector, y part", "dimensionless")
    fd("sheet_view.needle_angle_from_radial_deg", "Angle of the needle direction from the sheet radial line (toward the north centre for the north lobe, away from the south centre for the south lobe)", "degree", "counter-clockwise positive")
    fd("sheet_view.lobe", "Sheet lobe of the observatory: N or S")
    fd("sheet_view.conjugate_x_km", "Sheet x of the IGRF-14 conjugate point", "sheet km"); fd("sheet_view.conjugate_y_km", "Sheet y of the IGRF-14 conjugate point", "sheet km")
    fd("sheet_view.conjugate_distance_km", "Straight sheet distance from the observatory to the conjugate point", "sheet km")
    fd("sheet_view.needle_end_angle_to_conjugate_deg", "Angle from the straight sheet line to the conjugate point to the sheet direction of the needle end that points along the traced path", "degree", "-180 to 180")

    srcs = [dict(id=k, citation=apa_web_txt(WEB[k], WACC), url=WEB[k]["url"], used_for=WEB[k]["what"]) for k, _, _ in gen]
    srcs.append(dict(id="igrf_paper", citation="Beggan, C. D., Kloss, C., Amblard, P., et al. (2026). International Geomagnetic Reference Field: the fourteenth generation. Earth, Planets and Space, 78, 127. https://doi.org/10.1186/s40623-025-02360-0",
                     url="https://doi.org/10.1186/s40623-025-02360-0", used_for="IGRF-14 release paper, as cited on the NOAA NCEI IGRF page"))
    for src, (name, key) in INST.items():
        srcs.append(dict(id=key, citation=apa_web_txt(WEB[key], WACC), url=WEB[key]["url"], used_for=f"Institute named in the files as \"{src}\": " + ", ".join(S["inst"][key]["codes"])))
    srcs.append(dict(id="res_page", citation=f"Natural Resources Canada. (n.d.). Resolute (RES) Magnetic Observatory. Retrieved {WACC}, from {S['obs']['RES']['page']}",
                     url=S["obs"]["RES"]["page"], used_for="Sensor description for RES"))
    for c in codes:
        srcs.append(dict(id="file_" + c, citation=obs_ref_txt(c), url=S["obs"][c]["url"], used_for=f"Raw one-minute data for {c}"))

    doc = {"_about": dict(
        title="Measured geomagnetic field at 22 INTERMAGNET observatories, with IGRF-14 model values",
        contents="One object per observatory: header fields and the exact raw data lines used, day means of X, Y, Z and the file F, derived H, F, I, D and |Z|/H, IGRF-14 model values at the same place and date, measured minus model differences, dipole-formula inclination, the IGRF-14 conjugate point, and the dual-pole sheet placement values.",
        axes="X geographic north, Y geographic east, Z vertically down. Positive Z means the field points into the ground. Units nT and degrees.",
        method="Raw IAGA-2002 one-minute files were read; lines with 99999.00 in X, Y or Z were left out; X, Y, Z and F were averaged over the remaining minutes of the day. H, F, I, D and |Z|/H were computed from the day means with the formulas in _fields. IGRF-14 values were computed from the NOAA NCEI coefficient file (Schmidt semi-normalised, degree 13, reference radius 6371.2 km, WGS-84 geodetic to geocentric conversion, linear interpolation between 5-year models, secular variation after 2025.0).",
        rounding="nT values to 0.01; angles and coordinates to 0.001 degree, except azimuths and needle-end angles (0.01 degree); sheet km to 0.1; ratios and unit vectors to 0.0001; differences computed from unrounded values.",
        scripts=["claim_tests/scripts/03_compass.py (day means)", "magnetic_globe/scripts/01_model_data.py (IGRF-14, dipole formula, conjugate points)",
                 "magnetic_globe/scripts/02_sheet_data.py (sheet placement)", "magnetic_globe/scripts/04_sources.py (sources, images)",
                 "magnetic_globe/scripts/03_build_page.py with page_extra.py (this file and the page)"],
        build_date=BUILD_ISO, data_retrieved=DACC, page="Magnetic_Field_Globe.html"),
        "_fields": F_, "_sources": srcs, "observatories": ostr}
    jtxt = json.dumps(doc, indent=1, ensure_ascii=False)
    assert "</" not in jtxt
    return dict(axes=axes, sensor=sensor, sources=sources, lightbox=lightbox, js=xjs, css=css, json=jtxt, RR=RR, codes=codes)
