"""Claim panels for the sims: quotes with their video clips, H1, H0 and the outcome, taken from the master document's
section sources (sections/body_*.tex) and its page numbers (the .aux of the last build). Writes ../../../shared/claims_data.js.
Usage: python3 claims_data.py [path/to/Dual_Pole_Master.aux]"""
import json, pathlib, re, sys
M = pathlib.Path(__file__).resolve().parent.parent; P = M.parent; REPO = P.parent
AUX = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else M / "Dual_Pole_Master.aux"
PDF = "https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Tested.pdf"
PAGES = "https://alanspaceaudits.github.io/dual-pole/"
VID = {}
for f in (P / "review/sections/videos.tex", P / "followup/sections/videos.tex", M / "Dual_Pole_Master.tex"):
    for m in re.finditer(r"\\defvid\{([^}]*)\}\{([^}]*)\}\{((?:[^{}]|\{[^{}]*\})*)\}\{([^}]*)\}", f.read_text()):
        VID[m[1]] = {"id": m[2], "title": m[3].replace("\\&", "&"), "date": m[4]}
VIMEO = {"id": "399727902", "title": "Bi-Polar Flat Earth", "date": "Tree of Knowledge, Vimeo"}   # the video of the T sections (\\vm, \\vsrcT)
def vm_s(at): m, s = re.fullmatch(r"(\d+)m(\d+)s", at).groups(); return int(m) * 60 + int(s)
LAB = {}
if AUX.exists():
    for m in re.finditer(r"\\newlabel\{([^}]*)\}\{\{([^}]*)\}\{([^}]*)\}", AUX.read_text()):
        LAB[m[1]] = (m[2], m[3])

def arg(t, i):
    """balanced {...} starting at t[i] == '{' -> (content, index after)"""
    assert t[i] == "{", t[i:i + 30]
    d, j = 0, i
    while True:
        c = t[j]
        if c == "\\": j += 2; continue
        if c == "{": d += 1
        elif c == "}":
            d -= 1
            if d == 0: return t[i + 1:j], j + 1
        j += 1

UNITS = {"nT": "nT", "km": "km", "metre": "m", "meter": "m", "second": "s", "minute": "min", "hour": "h", "degree": "°", "kilo": "k", "per": "/", "percent": "%", "arcsecond": "″", "arcminute": "′", "mm": "mm", "ppm": "ppm"}
GREEK = {"varphi": "φ", "phi": "φ", "delta": "δ", "lambda": "λ", "kappa": "κ", "alpha": "α", "theta": "θ", "varepsilon": "ε", "pm": "±", "times": "×",
         "circ": "°", "div": " ÷ ", "cos": "cos ", "sin": "sin ", "tan": "tan ", "ln": "ln ", "arccos": "arccos ", "leq": "≤", "geq": "≥", "approx": "≈", "Delta": "Δ", "mu": "μ", "sigma": "σ", "infty": "∞", "cdot": "·", "rightarrow": "→", "to": "→"}

def html(t):
    """small LaTeX -> HTML for the text of the boxes (macros used in the sources)"""
    out, i = [], 0
    while i < len(t):
        c = t[i]
        if c == "\\":
            m = re.match(r"\\([A-Za-z@]+)\*?|\\(.)", t[i:])
            name = m[1] or m[2]; i += m.end()
            if m[2]:
                out.append({",": " ", "%": "%", "&": "&amp;", "_": "_", "#": "#", " ": " ", "$": "$", "{": "{", "}": "}"}.get(name, "")); continue
            if i < len(t) and t[i] == "[":
                i = t.index("]", i) + 1
            def take(n):
                nonlocal i
                a = []
                for _ in range(n):
                    while i < len(t) and t[i] == " ": i += 1
                    if i < len(t) and t[i] == "{":
                        s, i = arg(t, i); a.append(s)
                    else: a.append("")
                return a
            if name in ("emph", "textit"): out.append(f"<i>{html(take(1)[0])}</i>")
            elif name in ("textbf",): out.append(f"<b>{html(take(1)[0])}</b>")
            elif name in ("mbx", "cbx", "hbx", "me", "sh", "mo", "cmpc", "text", "mathrm", "mathit", "operatorname", "textsubscript", "mbox", "num", "ang"):
                s = html(take(1)[0]); out.append(s + ("°" if name == "ang" else ""))
            elif name in ("qty", "SI"):
                a, u = take(2); out.append(f"{html(a)} {html(u).replace('per', '/').replace('.', '')}")
            elif name == "qtyrange":
                a, b, u = take(3); out.append(f"{html(a)} to {html(b)} {html(u)}")
            elif name in ("pg", "gh"):
                u, s = take(2); base = PAGES if name == "pg" else "https://github.com/AlanSpaceAudits/dual-pole/tree/main/"
                out.append(f'<a href="{base}{u.replace(chr(92) + "#", "#")}" target="_blank">{html(s)}</a>')
            elif name == "href":
                u, s = take(2); out.append(f'<a href="{u.replace(chr(92) + "#", "#")}" target="_blank">{html(s)}</a>')
            elif name == "url": u, = take(1); out.append(f'<a href="{u}" target="_blank">{u}</a>')
            elif name == "yt":
                code, sec, lab = take(3); v = VID.get(code, {})
                out.append(f'<a class="cp-clip" data-v="{v.get("id", "")}" data-s="{sec}" href="https://www.youtube.com/watch?v={v.get("id", "")}&amp;t={sec}s" target="_blank">{html(lab)}</a>')
            elif name == "vm":
                at, lab = take(2); s = vm_s(at)
                out.append(f'<a class="cp-clip" data-p="vimeo" data-v="{VIMEO["id"]}" data-s="{s}" href="https://vimeo.com/{VIMEO["id"]}#t={at}" target="_blank">{html(lab)}</a>')
            elif name == "vsrcT": out.append(f"Speaker: the presenter. Video: <i>{VIMEO['title']}</i> ({VIMEO['date']})")
            elif name == "ref":
                lab, = take(1); out.append(LAB.get(lab, ("",))[0] if lab.startswith("T-") else "")
            elif name in ("eqref", "pageref", "label", "hyperref", "cite"): take(1); out.append("")
            elif name in ("vsrc",):
                code, = take(1); v = VID.get(code, {}); out.append(f"Video: <i>{html(v.get('title', code))}</i> ({v.get('date', '')})")
            elif name == "vtitle": code, = take(1); out.append(f"<i>{html(VID.get(code, {}).get('title', code))}</i>")
            elif name in ("HO",): out.append("H<sub>0</sub>")
            elif name in ("HI",): out.append("H<sub>1</sub>")
            elif name in ("FTF",): out.append('<span class="cp-badge">Failed to falsify H<sub>0</sub></span>')
            elif name in ("Hconc",): out.append(" <b>H<sub>1</sub> cannot be true.</b>")
            elif name == "ari": out.append("♈\ufe0e")
            elif name == "frac": a, b = take(2); out.append(f"({html(a)})/({html(b)})")
            elif name == "sqrt": a, = take(1); out.append(f"√({html(a)})")
            elif name in GREEK: out.append(GREEK[name])
            elif name in UNITS: out.append(UNITS[name])
            elif name in ("quad", "qquad", "noindent", "par", "smallskip", "medskip", "small", "footnotesize", "left", "right", "big", "Big", "lvert", "rvert", "displaystyle", "nobreak", "ignorespaces", "RaggedRight"): out.append(" " if name in ("quad", "qquad") else ("|" if name in ("lvert", "rvert") else ""))
            elif name == "\\": out.append("<br>")
            else: take(0)
            continue
        if c == "$": i += 1; continue
        if c == "~": out.append(" "); i += 1; continue
        if c in "{}": i += 1; continue
        if t.startswith("``", i): out.append("“"); i += 2; continue
        if t.startswith("''", i): out.append("″" if i and t[i - 1].isdigit() else "”"); i += 2; continue
        if t.startswith("---", i): out.append(", "); i += 3; continue
        if t.startswith("--", i): out.append("–"); i += 2; continue
        if c == "^": out.append(""); i += 1; continue
        if c == "_": i += 1; continue
        out.append(c.replace("<", "&lt;").replace(">", "&gt;")); i += 1
    return re.sub(r"\s+", " ", "".join(out))

def env(t, name):
    i = t.find("\\begin{" + name + "}")
    if i < 0: return ""
    i = t.index("}", i) + 1
    if t[i] == "{": _, i = arg(t, i)
    return t[i:t.index("\\end{" + name + "}", i)]

def quotes(t):
    out, i = [], 0
    while True:
        i = t.find("\\q{", i)
        if i < 0: break
        q, j = arg(t, i + 2)
        while t[j] in " \n": j += 1
        spk, j = arg(t, j)
        while t[j] in " \n": j += 1
        lnk, j = arg(t, j)
        yts = re.findall(r"\\yt\{([^}]*)\}\{(\d+)\}", lnk) or re.findall(r"\\yt\{([^}]*)\}\{(\d+)\}", q) or re.findall(r"\\yt\{([^}]*)\}\{(\d+)\}", spk)
        clip = None
        if yts:
            code, s = yts[0]; v = VID.get(code)
            if v:
                s = int(s); e = int(yts[-1][1]) + 15 if len(yts) > 1 and yts[-1][0] == code and 0 < int(yts[-1][1]) - s < 150 else s + max(15, min(60, len(q.split()) // 2 + 6))
                clip = {"v": v["id"], "start": max(0, s - 2), "end": e, "title": html(v["title"]), "date": v["date"]}
        vm = re.search(r"\\vm\{([^}]*)\}", lnk)
        if vm and not clip:
            s = vm_s(vm[1])
            clip = {"p": "vimeo", "v": VIMEO["id"], "start": max(0, s - 2), "end": s + max(15, min(60, len(q.split()) // 2 + 6)), "title": VIMEO["title"], "date": VIMEO["date"]}
        out.append({"q": html(q).strip(), "who": html(spk).strip(), "src": html(lnk).strip(), "clip": clip}); i = j
    return out

def section(fname, label, title=None):
    t = (M / "sections" / fname).read_text()
    st = t.index("\\section{"); head, _ = arg(t, st + 8)
    hyp = env(t, "hypbox"); conc = env(t, "conclbox")
    h1 = re.search(r"\\Hone\{", hyp); h0 = re.search(r"\\Hzero\{", hyp)
    reading = re.search(r"\\textbf\{Reading of the claim\.\}", t)
    rd = ""
    if reading:
        k = reading.end(); rd = t[k:t.index("\\par}", k)] if "\\par}" in t[k:k + 3000] else ""
    num, page = LAB.get(label, ("", ""))
    return {"title": html(title or head.replace("\\FTF", "")), "section": num, "page": page,
            "pdf": f"{PDF}#page={int(page) + 1}" if page else PDF, "quotes": quotes(env(t, "claimbox") or t[:4000]),
            "reading": html(rd).strip(), "h1": html(arg(hyp, h1.end() - 1)[0]).strip() if h1 else "", "h0": html(arg(hyp, h0.end() - 1)[0]).strip() if h0 else "",
            "outcome": html(re.split(r"\\begin\{tbl\}|\\par\\smallskip|\\begingroup", conc)[0]).strip()}

DATA = {
    "starfinder": [section("body_sf.tex", "D-sec:sf")],
    "gallery": [section("body_trails.tex", "R-sec:c5"), section("body_past90.tex", "F-sec:c1")],
    "sdss": [section("body_sdss.tex", "R-sec:c5sdss")],
    "hawaii": [section("body_hawaii.tex", "F-sec:c2")],
    "flights": [section("body_kitty.tex", "F-sec:c3"), section("body_torn.tex", "D-sec:tz"), section("flightsum.tex", "M-sec:flightsum")],
    "magnetic": [section("body_compass.tex", "R-sec:c3")],
    "skypaths": [section("body_tce.tex", "T-sec:ce"), section("body_tsun.tex", "T-sec:sunpaths"), section("body_tpairs.tex", "T-sec:pairs")],
}
(REPO / "shared").mkdir(exist_ok=True)
js = "// Claim panels: generated by papers/master/scripts/claims_data.py from the master document. Do not edit by hand.\nwindow.CLAIMS = " + json.dumps(DATA, ensure_ascii=False, indent=1) + ";\n"
(REPO / "shared" / "claims_data.js").write_text(js)
for k, v in DATA.items(): print(k, [(s["section"], s["page"], len(s["quotes"]), sum(1 for q in s["quotes"] if q["clip"])) for s in v])
