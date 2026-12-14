#!/usr/bin/env python3
"""Checks that every quote from a video speaker carries a link to its exact moment in the video.

Scans the HTML pages of this repository and the LaTeX of both papers (papers/review, papers/followup).
A quote is text in a <blockquote>, in an element with a quote class, between quotation marks (" ", “ ”, ``  '' in LaTeX),
or the first argument of the papers' \\q{quote}{speaker}{source} macro. A quote of three words or more counts as a speaker
quote unless it is in the allow-list below (papers, web pages, interface labels, model-summary screenshot text, framework
labels) or a page reference (p. N) follows it.
A speaker quote is linked when a YouTube link with a time (youtube.com/watch?v=ID&t=Ns or youtu.be/ID?t=N; \\yt{CODE}{N} in
the LaTeX) is in the same quote element or argument, or follows the quote before the next quote opens (within 300 characters).
Where a caption file of the video is saved (sources/transcripts/<date>_<ID>.en-orig.vtt), the time must be the start second of
the caption cue, or of a word, where the opening words of the quote are spoken (1 s tolerance).
Exit status 1 when a quote has no link or a time does not match its caption file. Paths are relative to this file."""
import glob, html, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "papers", "followup", "scripts"))
from vtt_words import words  # noqa: E402

SKIP_DIRS = ("apps/", "sources/", "papers/katex/", "papers/review/", "papers/followup/", ".git/")
MIN_WORDS = 3

# Quotes that are not from a video, with the reason. Matched on the start of the quote (case-sensitive, whitespace folded).
NON_VIDEO = {
    # from papers/review/check_quotes.py and papers/followup/check_quotes.py
    "orbiting Earth about every 90 minutes": "NASA web page",
    "Figure-8 Sun path between two fields": "model summary screenshot",
    "not in archive": "interface label",
    "takeoff (landing) not recorded": "interface label",
    "A compass works only level": "model summary screenshot",
    "A bent current-carrying wire": "model summary screenshot",
    "Two star discs that converge": "model summary screenshot",
    "variation": "INTERMAGNET data type",
    "Level": "term",
    "Ground point": "term (SDSS run table)",
    "falsifiable": "correction of a caption error",
    "Kiribati": "correction of a caption error",
    "Why $\\Delta r$ is not 699.7 km": "pair explorer interface label",
    "Why Δr is not 699.7 km": "pair explorer interface label",
    "Distance from the Doppler zero crossings alone": "pair explorer interface label",
    "The Path to Observation": "image title (NOIRLab, CC BY 4.0)",
    "The space warp occurs": "Nemiroff and Bonnell (2014), web page",
    "in parallel straight lines at a common constant rate": "Hickson and Richardson (1998), paper",
    "the images track in parallel straight lines": "Hickson and Richardson (1998), paper",
    "independent of the pointing direction": "Hickson and Richardson (1998), paper",
    "depends only on the declination": "Hickson and Richardson (1998), paper",
    "the line of sight to the star sweeps out a cone": "Hickson and Richardson (1998), paper",
    "As the Earth rotates, the line of sight": "Hickson and Richardson (1998), paper",
    "Conditions for falsifiability of": "test framework label",
    "\\HO{} falsified": "test framework label",
    "H₀ falsified": "test framework label",
    "Failed to falsify": "test framework label",
    "Model": "word in the stream title (video table)",
    "Speed around the world over both": "FAI record type (database)",
    "Clipper New Horizons": "aircraft name (published sources)",
    "54 hours": "Patterson (2018); Aussie Airliners (n.d.)",
    "actual flying time": "Aussie Airliners (n.d.)",
    "46 hours, 39 minutes": "One More Orbit (2019-2020)",
    "took 23 hours": "One More Orbit (2019-2020)",
    "12 hours, 12 minutes": "Pearlman (2019)",
    "over 8 hours, 41 minutes": "One More Orbit (2019-2020)",
    "21,691 nautical miles": "One More Orbit (2019-2020)",
    "between 120 and 180 degrees": "O'Connor (2019)",
    # pages
    "magnetic field line": "term used for the look of star-trail images (gallery prose)",
    "Presenter's map": "interface label (GNSS simulator)",
    "the presenter's map": "page label for the hand-drawn map",
    "drifting sky": "Star Trails app control name",
    "Roohif Claims A Rectilinear Lense": "video title",
    "Dual Pole Friday Night": "video title",
    "ambiguity-resolved": "term (VLBI analysis)",
    "Transmitter frequencies": "interface label",
    "Use by individual permission only": "camera terms of the AllSkyKamera network",
    "Speed over a recognised course": "FAI record type (database)",
    "Speed over a Commercial Airline Route": "FAI record type (database)",
    "Type of record": "FAI record page text",
    "Why Δr": "pair explorer interface label",
    "bad, without signal": "SatNOGS observation status (database)",
    "The circle represents the celestial sphere": "Hickson and Richardson (1998), paper",
    "Note that this curvature depends only": "Hickson and Richardson (1998), paper",
    "By offsetting and tilting the lenses": "Hickson and Richardson (1998), paper",
    "It can be seen from the table that the distortion": "Hickson and Richardson (1998), paper",
    "F: scalar data from independent instrument": "INTERMAGNET file header text",
    "F not independently reported": "INTERMAGNET file header text",
    "Sensor Orientation is the physical orientation": "INTERMAGNET technical manual",
    "Fluxgate variometers usually have": "observatory documentation",
    "CANMOS includes": "Natural Resources Canada documentation",
    "Source of Data": "INTERMAGNET file header field",
    "British Geological Survey": "INTERMAGNET file header text",
    "United States Geological Survey": "INTERMAGNET file header text",
    "GNS Science": "INTERMAGNET file header text",
    "Japan Meteorological Agency": "INTERMAGNET file header text",
    "DTU Space": "INTERMAGNET file header text",
    "Sloan Digital Sky Survey": "name",
    "idR files are the raw data": "SDSS data model web page",
    "have been altered from the fpC versions": "SDSS data model web page",
}

YT_HTML = re.compile(r"(?:youtube(?:-nocookie)?\.com/watch\?v=([\w-]{11})[^\"'\s<>]*?[&?](?:amp;)?t=(\d+)s?|youtu\.be/([\w-]{11})\?t=(\d+))")
VTT = {}
for p in glob.glob(os.path.join(ROOT, "sources", "transcripts", "*.vtt")):
    m = re.match(r"\d{8}_(.{11})\.", os.path.basename(p))
    if m:
        VTT[m.group(1)] = p
_W = {}
norm = lambda w: re.sub(r"[^\w°]", "", w.lower())


def vwords(vid):
    if vid not in _W:
        _W[vid] = words(VTT[vid])
    return _W[vid]


def quote_words(q):
    q = re.sub(r"\\[A-Za-z]+\*?(\{[^{}]*\})?", " ", q)  # LaTeX commands
    q = re.sub(r"\[[^\]]*\]|\.\.\.|…", " ", q)  # editorial insertions and elisions
    return [w for w in (norm(x) for x in q.split()) if w]


def check_time(vid, t, q):
    """(ok, note): the quote's opening words are spoken in the cue (or at the word) that starts at second t."""
    if vid not in VTT:
        return True, "no caption file"
    seg = re.split(r"\[\.\.\.\]|\[…\]|\.\.\.|…", q)[0]
    ws = quote_words(seg)
    if not ws:
        return True, "no words"
    W = vwords(vid)
    seq = [norm(w) for _, w, _ in W]
    if len(ws) < 3:  # a short opening segment (for example "Yes.") must be spoken at t
        k = len(ws)
        hits = [i for i in range(len(seq) - k + 1) if seq[i:i + k] == ws]
        if any(min(abs(int(W[i][2]) - t), abs(int(W[i][0]) - t)) <= 1 for i in hits):
            return True, ""
        if hits:
            near = min(hits, key=lambda i: abs(W[i][0] - t))
            return False, f"opening words at cue {int(W[near][2])} s (word {int(W[near][0])} s), link says {t} s"
        return True, "opening words not in the caption file (not checked)"
    best = None
    for skip in (0, 1):
        for k in (4, 3):
            first = ws[skip:skip + k]
            if len(first) < k:
                continue
            hits = [i for i in range(len(seq) - k + 1) if seq[i:i + k] == first]
            if not hits:
                continue
            for i in hits:
                j = max(0, i - skip)
                if min(abs(int(W[j][2]) - t), abs(int(W[j][0]) - t), abs(int(W[i][2]) - t)) <= 1:
                    return True, ""
            if best is None:
                near = min(hits, key=lambda i: abs(W[i][2] - t))
                best = (int(W[max(0, near - skip)][2]), int(W[max(0, near - skip)][0]))
    if best:
        return False, f"opening words at cue {best[0]} s (word {best[1]} s), link says {t} s"
    return True, "opening words not in the caption file (not checked)"


def allowed(q):
    qq = " ".join(q.split())
    for k, why in NON_VIDEO.items():
        if qq.startswith(k) or qq.lower().startswith(k.lower()):
            return why
    return None


# ------------------------------------------------------------------ HTML
TAG = re.compile(r"<(/?)([a-zA-Z][\w-]*)([^>]*)>|([^<]+)", re.S)


def html_stream(raw):
    """Visible text of a page with YouTube links as markers. Returns (text, raw offsets, block spans)."""
    raw = re.sub(r"<(script|style|template|svg)\b.*?</\1>", lambda m: " " * len(m.group(0)), raw, flags=re.S | re.I)
    raw = re.sub(r"<!--.*?-->", lambda m: " " * len(m.group(0)), raw, flags=re.S)
    out, pos, blocks, stack = [], [], [], []
    for m in TAG.finditer(raw):
        if m.group(4) is not None:
            s = html.unescape(m.group(4))
            out.append(s); pos.extend([m.start()] * len(s)); continue
        close, name, attrs = m.group(1), m.group(2).lower(), m.group(3)
        cur = sum(len(x) for x in out)
        if name == "a" and not close:
            y = YT_HTML.search(attrs)
            if y:
                mk = f"\x01{y.group(1) or y.group(3)}:{y.group(2) or y.group(4)}\x02"
                out.append(mk); pos.extend([m.start()] * len(mk))
        quote_el = name in ("blockquote", "q") or re.search(r"class\s*=\s*[\"']?[^\"'>]*\b(q|quote|qt|qbox)\b", attrs or "")
        if quote_el and not close:
            stack.append((name, cur))
        elif close and stack and stack[-1][0] == name:
            blocks.append((stack.pop()[1], cur))
        if name in ("p", "li", "tr", "br", "div", "h1", "h2", "h3", "h4", "td", "th", "figcaption", "blockquote"):
            out.append("\n"); pos.append(m.start())
    return "".join(out), pos, blocks


QMARK = re.compile(r"“([^”]{2,1200})”|\"([^\"\n]{2,1200})\"")


def scan_html(path, rel, bad, stats):
    raw = open(path, encoding="utf-8", errors="ignore").read()
    raw = re.sub(r"data:[\w/+.-]+;base64,[A-Za-z0-9+/=]+", "", raw)
    text, pos, blocks = html_stream(raw)
    found = []
    for m in QMARK.finditer(text):
        found.append((m.start(), m.end(), m.group(1) or m.group(2)))
    # block quotes with no quotation marks inside them are quotes too
    for a, b in blocks:
        if not any(a <= s < b for s, _, _ in found):
            body = re.sub(r"\x01[^\x02]*\x02", "", text[a:b]).strip()
            if body:
                found.append((a, b, body))
    found.sort()
    for i, (s, e, q) in enumerate(found):
        q = re.sub(r"\x01[^\x02]*\x02", "", q)
        if len(q.split()) < MIN_WORDS:
            continue
        stats["checked"] += 1
        why = allowed(q)
        if why or re.match(r"\s*\((?:p|pp)\.\s*\d", text[e:e + 40]):
            stats["allowed"] += 1; continue
        enc = [(a, b) for a, b in blocks if a <= s < b]
        blk = max(enc, key=lambda x: x[1] - x[0]) if enc else None
        nxt = next((f[0] for f in found[i + 1:] if len(re.sub(r"\x01[^\x02]*\x02", "", f[2]).split()) >= MIN_WORDS), len(text))
        window = text[s:max(e, min(e + 300, nxt))]
        if blk:
            window += text[blk[0]:blk[1]]
        lm = re.search(r"\x01([\w-]{11}):(\d+)\x02", window)
        line = raw.count("\n", 0, pos[s] if s < len(pos) else 0) + 1
        if not lm:
            bad.append(f"{rel}:{line}: no timestamp link: \"{' '.join(q.split())[:80]}\""); continue
        ok, note = check_time(lm.group(1), int(lm.group(2)), q)
        if not ok:
            bad.append(f"{rel}:{line}: time does not match the captions ({note}): \"{' '.join(q.split())[:60]}\""); continue
        stats["linked"] += 1


# ------------------------------------------------------------------ LaTeX
def tex_args(t, i, n):
    out = []
    for _ in range(n):
        while t[i] in " \n\t":
            i += 1
        if t[i] != "{":
            return out
        d, j = 0, i
        while True:
            c = t[j]
            if c == "\\":
                j += 2; continue
            d += c == "{"
            d -= c == "}"
            if d == 0:
                break
            j += 1
        out.append((i + 1, j)); i = j + 1
    return out


def scan_tex(d, bad, stats):
    vids = {}
    vt = os.path.join(d, "sections", "videos.tex")
    if os.path.exists(vt):
        for m in re.finditer(r"\\defvid\{(\w+)\}\{([\w-]{11})\}", open(vt).read()):
            vids[m.group(1)] = m.group(2)
    files = sorted(glob.glob(os.path.join(d, "*.tex"))) + sorted(glob.glob(os.path.join(d, "sections", "*.tex")))
    for f in files:
        rel = os.path.relpath(f, ROOT)
        t = open(f, encoding="utf-8").read()
        t = re.sub(r"(?m)(?<!\\)%.*$", lambda m: " " * len(m.group(0)), t)
        if "\\newcommand{\\yt}" in t:
            t = t[:t.index("\\begin{document}")] if "\\begin{document}" in t else t
            t = re.sub(r"\\newcommand.*", lambda m: " " * len(m.group(0)), t)
        qb = [tex_args(t, m.end() - 1, 3) for m in re.finditer(r"\\q\{", t)]
        qs = [(m.start(), m.end(), m.group(1)) for m in re.finditer(r"``(.*?)''", t, re.S)]
        # \q first arguments without `` '' are quotes too
        for b in qb:
            if b and not any(b[0][0] <= s < b[0][1] for s, _, _ in qs):
                qs.append((b[0][0], b[0][1], t[b[0][0]:b[0][1]]))
        qs.sort()
        for i, (s, e, q) in enumerate(qs):
            qn = " ".join(q.split())
            if len(qn.split()) < MIN_WORDS:
                continue
            stats["checked"] += 1
            blk = next((b for b in qb if len(b) == 3 and b[0][0] <= s < b[0][1]), None)
            src = (t[blk[1][0]:blk[1][1]] + " " + t[blk[2][0]:blk[2][1]]) if blk else ""
            if allowed(qn) or "Hickson" in src or "dual-pole model summary" in src or re.match(r"\s*\((?:p|pp)\.~?\s*\d", t[e:e + 40]):
                stats["allowed"] += 1; continue
            nxt = next((x[0] for x in qs[i + 1:] if len(x[2].split()) >= MIN_WORDS), len(t))
            if blk:
                end = min(blk[0][1], nxt if s < nxt < blk[0][1] else blk[0][1])
                win = t[e:end] + " " + t[blk[2][0]:blk[2][1]]
            else:
                win = t[e:min(e + 300, nxt)]
            lm = re.search(r"\\yt\{(\w+)\}\{(\d+)\}", win) or re.search(r"youtube\.com/watch\?v=([\w-]{11})\\?&t=(\d+)", win)
            line = t.count("\n", 0, s) + 1
            if not lm:
                bad.append(f"{rel}:{line}: no timestamp link: ``{qn[:80]}''"); continue
            vid = vids.get(lm.group(1), lm.group(1))
            ok, note = check_time(vid, int(lm.group(2)), q)
            if not ok:
                bad.append(f"{rel}:{line}: time does not match the captions ({note}): ``{qn[:60]}''"); continue
            stats["linked"] += 1


def main():
    bad, stats = [], {"checked": 0, "linked": 0, "allowed": 0}
    for p in sorted(glob.glob(os.path.join(ROOT, "**", "*.html"), recursive=True)):
        rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
        if rel.startswith(SKIP_DIRS):
            continue
        scan_html(p, rel, bad, stats)
    for d in ("review", "followup"):
        scan_tex(os.path.join(ROOT, "papers", d), bad, stats)
    print(f"quotes checked: {stats['checked']}; linked: {stats['linked']}; allow-listed: {stats['allowed']}; failures: {len(bad)}")
    for b in bad:
        print("  " + b)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
