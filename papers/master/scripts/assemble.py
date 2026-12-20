"""Assemble the master PDF body from the Review, Follow-up and Draft section sources.
Each copied file gets: labels and references prefixed by source (R-, F-, D-), the 'Claim N.' prefix dropped from its
section title, sub-heading numbers tied to the master section number, amendments promoted to sections.
Writes ../sections/body_*.tex and ../sections/order.tex. Run from anywhere."""
import pathlib, re
M = pathlib.Path(__file__).resolve().parent.parent; P = M.parent
SRC = {"R": P / "review" / "sections", "F": P / "followup" / "sections", "D": P / "draft" / "sections", "T": P / "tmodel" / "sections"}
OUT = M / "sections"

def fix(t, pre):
    t = re.sub(r"\\label\{([^}]*)\}", lambda m: f"\\label{{{pre}-{m[1]}}}", t)
    t = re.sub(r"\\(ref|eqref|pageref|autoref|nameref)(\*?)\{([^}]*)\}", lambda m: f"\\{m[1]}{m[2]}{{" + ",".join(f"{pre}-{x.strip()}" for x in m[3].split(",")) + "}", t)
    t = re.sub(r"\\hyperref\[([^\]]*)\]", lambda m: f"\\hyperref[{pre}-{m[1]}]", t)
    # 'claim N' link text -> the master section number
    t = re.sub(r"\\hyperref\[([^\]]*sec:c[0-9a-z]+)\]\{[Cc]laims? ?[0-9A-Z]+[^}]*\}", lambda m: f"\\hyperref[{m[1]}]{{section~\\ref*{{{m[1]}}}}}", t)
    t = re.sub(r"\\section\{Claim [0-9A-Z]+\. ", r"\\section{", t)
    t = re.sub(r"\\ahead\{([0-9]+|[A-Z])\.([0-9a-z]+) ", r"\\ahead{\\thesection.\2 ", t)
    return t


def argfix(t, pre):
    """prefix the label argument of the box macros: \\begin{tbl}{cap}{L}, \\fig{f}{w}{cap}{L}, \\triple[o]{a}{b}{c}{cap}{L}, \\spherepair{s}{c}{L}, \\pair[o]{a}{b}{cap}{L}"""
    MAC = {"\\begin{tbl}": 2, "\\fig": 4, "\\triple": 5, "\\spherepair": 3, "\\pair": 4}
    out, i = [], 0
    while True:
        hits = [(t.find(m, i), m) for m in MAC if t.find(m, i) >= 0]
        hits = [h for h in hits if not t[h[0] + len(h[1]):h[0] + len(h[1]) + 1].isalpha()]
        if not hits: out.append(t[i:]); break
        p, m = min(hits); j = p + len(m)
        if t[j:j + 1] == "[": j = t.index("]", j) + 1
        args = []
        for _ in range(MAC[m]):
            while t[j] in " \n": j += 1
            if t[j] != "{": break
            d, k = 0, j
            while True:
                if t[k] == "\\": k += 2; continue
                if t[k] == "{": d += 1
                elif t[k] == "}":
                    d -= 1
                    if d == 0: break
                k += 1
            args.append((j, k)); j = k + 1
        if len(args) == MAC[m]:
            a, b = args[-1]; lab = t[a + 1:b]
            if lab and not lab.startswith(pre + "-"):
                out.append(t[i:a + 1] + pre + "-" + lab); i = b; continue
        out.append(t[i:j]); i = j
    return "".join(out)

LET = {"A": "sf", "B": "tz"}
def lab(pre, n): return f"{pre}-sec:{LET[n]}" if n in LET else f"{pre}-sec:c{n}"
def refs(t, pre):
    """claim numbers of the source PDFs -> master section references"""
    t = t.replace("(main review, ``Distances on the presenter's sheet'')", "(section~\\ref{M-sec:dist})")
    t = t.replace("point more than 90° away from it (section 3.2)", "point more than 90° away from it (\\thesection.2)")
    t = t.replace("(main review, equation of the sheet distance)", "(section~\\ref{M-sec:dist})")
    t = t.replace("(main review, Table 27)", "(Table~\\ref{R-tab:c4doris})").replace("(main review, Table 28)", "(Table~\\ref{R-tab:c4gps})")
    t = re.sub(r"[Mm]ain review, claims (\d) and (\d)", lambda m: f"sections~\\ref{{{lab('R', m[1])}}} and~\\ref{{{lab('R', m[2])}}}", t)
    t = re.sub(r"[Mm]ain review, claim (\d)", lambda m: f"section~\\ref{{{lab('R', m[1])}}}", t)
    t = re.sub(r"\b[Cc]laims (\d) and (\d)\b", lambda m: f"sections~\\ref{{{lab(pre, m[1])}}} and~\\ref{{{lab(pre, m[2])}}}", t)
    t = re.sub(r"(^|[^\w\[])Claim ([0-9AB]):", lambda m: f"{m[1]}Section~\\ref{{{lab(pre, m[2])}}}:", t)
    t = re.sub(r"(^|[^\w{\[\\])claim ([0-9AB])\b", lambda m: f"{m[1]}section~\\ref{{{lab(pre, m[2])}}}", t)
    t = t.replace("(A8)", "(section~\\ref{R-sec:a8})")
    t = re.sub(r"the\s+main\s+review's", "this document's", t); t = re.sub(r"the\s+main\s+review", "this document", t)
    for a, b in (("the main review's", "this document's"), ("the main review", "this document"), ("this review", "this document"), ("Main review", "This document")):
        t = t.replace(a, b)
    return t

def take(src, name):
    t = refs(argfix(fix((SRC[src] / f"{name}.tex").read_text(), src), src), src)
    if src == "T" and "\\section{" in t:   # the T sections carry no section label: add one at the end of the section line
        i = t.index("\\section{"); j = t.index("\n", i); t = t[:j] + f"\\label{{T-sec:{name}}}" + t[j:]
    return t

def amendments():
    t = take("R", "amendments")
    parts = re.split(r"(?=% -{20,} A[1-8]\n)", t)
    out = {}
    for p in parts[1:]:
        k = re.search(r"% -+ (A[1-8])", p)[1]
        p = re.sub(r"\\subsection\{A[1-8]\. ", r"\\clearpage\n\\section{", p, count=1)
        out[k] = p
    return out

SID = "\\pg{starid/Hawaii_Southern_Stars_Identification.html\\#starid-MaunaKea_Hawaii_N19p8_%s}{star identification page}"
def sidpair(k, anchor, title, credit, extra):
    return (f"\\pair{{starid_{k}_linked_photo.jpg}}{{starid_{k}_linked_stellarium.jpg}}{{{title}, identified. Left: the frame with the matched stars labelled (declination) and joined in numbered patterns. Right: Stellarium for the same site and solved sidereal time, the same stars and patterns. {extra} Credit for the photo: {credit}. Source: {SID % anchor}.}}{{M-fig:sid{k}}}\n"
            f"\\pair{{starid_{k}_photo_in_view.jpg}}{{starid_{k}_stellarium_trails.jpg}}{{{title}: the photo (left) and Stellarium's star trails over the same span (right).}}{{M-fig:sid{k}t}}\n")
def hawaii(t):
    gem = sidpair("gem", "Gemini_2006_fulldome", "Gemini North fulldome, Maunakea, 2006", "International Gemini Observatory/NOIRLab/NSF/AURA (CC BY 4.0)", "115 stars matched, 102 of them south of the celestial equator, down to Rho Pavonis ($-61.53°$).")
    i = t.index("\\fig{c2_MaunaKea_Hawaii_N19p8_Gemini_2006_fulldome_segments.png}"); j = t.index("\n", i) + 1
    t = t[:j] + gem + t[j:]
    rest = sidpair("noir", "NOIRLab_2024", "The Path to Observation, Maunakea summit, 2024", "International Gemini Observatory/NOIRLab/NSF/AURA (CC BY 4.0)", "41 stars matched, 34 southern, down to Zeta Lupi ($-52.10°$).") + \
           sidpair("dun", "Dunens_2013", "Star Trails (Subaru and Keck), Maunakea summit, 2013", "Ed Dunens, Flickr (CC BY 2.0)", "")
    for fig, k, anc, title, credit, extra in (
        ("c2_MaunaKea_Hawaii_N19p8_Gemini_2004_Leonid_segments.png", "leo", "Gemini_2004_Leonid", "Leonid star trails, Maunakea", "International Gemini Observatory/NOIRLab/NSF/AURA (CC BY 4.0)", "68 trail ends matched (RMS 3.04 px); the frame faces north, so its stars are all north of the celestial equator; the southern trails are the segments counted above."),
        ("c2_blind14_segments.png", "atlas", "N19p5_ATLAS_2026_blind14", "ATLAS all-sky frame, Mauna Loa Observatory, 27 November 2026 (UTC)", "ATLAS project, University of Hawaii (used for non-commercial scientific review)", "245 of 250 star images matched (RMS 0.33 px) with the frame's own clock time; 61 of them south of the celestial equator, among them Achernar and Fomalhaut, down to Alpha Tucanae ($-60.26°$).")):
        i = t.index("\\fig{" + fig); j = t.index("\n", i) + 1
        t = t[:j] + sidpair(k, anc, title, credit, extra).replace("MaunaKea_Hawaii_N19p8_N19p5", "MaunaLoa_Hawaii_N19p5") + t[j:]
    rest += sidpair("fish", "Gemini_2010_fisheye", "Laser and star trails, fisheye, Maunakea", "International Gemini Observatory/NOIRLab/NSF/AURA (CC BY 4.0)", "14 trail ends and 60 whole trails matched (RMS 2.10 px); the frame faces north.")
    i = t.index("\\ahead{\\thesection.4 The southern stars identified one by one}"); j = t.index("\\end{anabox}", i)
    return t[:j] + rest + t[j:]

A = amendments()
order = [
    ("sf", take("D", "starfinder")),
    ("part2", r"\part{The turning sky}"),
    ("trails", take("R", "claim5")), ("sdss", take("R", "claim5_sdss").replace("\\subsection{Drift scans", "\\clearpage\n\\section{Drift scans", 1)),
    ("tworot", take("F", "tworotations")), ("past90", take("F", "claim1")), ("hawaii", hawaii(take("F", "claim2"))), ("orion", (OUT / "orion.tex").read_text()), ("resolute", (OUT / "resolute.tex").read_text()), ("relay", (OUT / "relay.tex").read_text()),
    ("part3", r"\part{The Sun}"),
    ("sun", take("R", "claim2")), ("a2", A["A2"]),
    ("part4", r"\part{The compass}"),
    ("compass", take("R", "claim3")),
    ("part5", r"\part{Distances and the torn zone at the 180° line}"),
    ("four", take("F", "fourpoints")), ("named", take("R", "claim4")), ("torn", take("D", "tornzone")),
    ("kitty", take("F", "claim3")), ("a3", A["A3"]), ("flightsum", (OUT / "flightsum.tex").read_text()),
    ("poles", take("F", "claim4")), ("a4", A["A4"]), ("a5", A["A5"]), ("a6", A["A6"]), ("a1", A["A1"]),
    ("part6", r"\part{Satellites and GPS}"),
    ("sats", take("R", "claim1")), ("a7", A["A7"]), ("a8", A["A8"]), ("iss", (OUT / "iss.tex").read_text()), ("gps", take("F", "claim5")),
    ("partB", "\\clearpage\n\\part*{Back matter}\\addcontentsline{toc}{part}{Back matter}"),
    ("partT", "\\clearpage\n\\part{Bi-Polar Flat Earth: three sky claims}\n\\noindent The video \\emph{Bi-Polar Flat Earth} (Tree of Knowledge, Vimeo 399727902) proposes a second two-pole model. Its three claims about the sky are tested here; every quote links to its time in the video."),
    ("tce", take("T", "ce")), ("tpairs", take("T", "pairs")), ("tsun", take("T", "sunpaths")),
    ("context", take("F", "context")),
]
lines = []
for k, t in order:
    if k.startswith("part"): lines.append(t); continue
    (OUT / f"body_{k}.tex").write_text(t); lines.append(f"\\input{{sections/body_{k}}}")
(OUT / "order.tex").write_text("\n".join(lines) + "\n")
# methods from the two fronts, data availability and references from the backs
rf, ff = take("R", "front"), take("F", "front")
meth = rf[rf.index(r"\section{Methods and data}"):rf.index(r"\subsection{Distances on the presenter's sheet}")]
meth += rf[rf.index(r"\subsection{Equations}"):]
fs = ff[ff.index(r"\subsection{The stream}"):ff.index(r"\subsection{Distances on the presenter's sheet}")]
(OUT / "body_methods.tex").write_text(meth.rstrip() + "\n\n" + fs.replace(r"\subsection{The stream}", r"\subsection{The follow-up stream}").replace(r"\subsection{Data and tools}", r"\subsection{Data and tools (follow-up)}"))
rb, fb, db = take("R", "back"), take("F", "back"), take("D", "back")
da = rb[rb.index(r"\section{Data availability}"):rb.index(r"\section*{References}")] + "\n" + fb[fb.index(r"\section{Data availability}") + len(r"\section{Data availability}"):fb.index(r"\section*{References}")].replace(r"\label{F-sec:data}", "")
def entries(t, a, b):
    s = t[t.index(a) + len(a): t.index(b) if b else len(t)]
    s = s.replace(r"\endgroup", "")
    return [e.strip() for e in re.split(r"\n\s*\n", s) if e.strip() and not e.strip().startswith("\\subsection")]
data = entries(rb, r"\subsection*{Data, papers and software}", r"\subsection*{Videos and statements tested}") + entries(fb, r"\subsection*{Data, papers, records and software}", r"\subsection*{Videos}")
data += [re.sub(r"^\\item\s*", "", l.strip()) for l in db.splitlines() if l.strip().startswith(r"\item")]
tb = take("T", "back")
for l in tb.splitlines():
    l = l.strip()
    if l.startswith(r"\item"): (data if "[Video]" not in l else []).append(re.sub(r"^\\item\s*", "", l))
vids = [re.sub(r"^\\item\s*", "", l.strip()) for l in tb.splitlines() if l.strip().startswith(r"\item") and "[Video]" in l]
vids += ["New Perspective. (2025, December 25). \\emph{\\vtitle{XM}} [Video]. YouTube. Used: \\yt{XM}{5889}{1:38:09}, \\yt{XM}{6726}{1:52:06}. \\url{https://www.youtube.com/watch?v=FFIblm_mOyk}"]
vids += ["IAC Astrofísica. (2022, July 11). \\emph{Timelapse del paso de la ISS junto a Júpiter el 9 de diciembre de 2021} [Video]. YouTube. D. López / IAC. \\url{https://www.youtube.com/watch?v=olRBeAxRku8}"]
data += ["CelesTrak. (2021). \\emph{Active satellites, two-line element sets} (active.txt) [Data set]. Archived 7 December 2021 by the Internet Archive. \\url{https://web.archive.org/web/20211207140727/https://celestrak.com/NORAD/elements/active.txt}"]
vids += ["Schwarz, R. (2019). \\emph{24h fisheye footage} [Video]. Vimeo. \\url{https://vimeo.com/347774393}"]
vids += entries(rb, r"\subsection*{Videos and statements tested}", None) + entries(fb, r"\subsection*{Videos}", None)
key = lambda e: re.sub(r"[^a-z0-9]", "", re.sub(r"\\[a-zA-Z]+", "", e.lower()))[:70]
def dedup(L):
    seen, out = set(), []
    for e in L:
        if "[Review, 1" in e: continue
        k = key(e)
        if k in seen: continue
        seen.add(k); out.append(e)
    return sorted(out, key=key)
ref = da + "\n\\section*{References}\\addcontentsline{toc}{section}{References}\n\\begingroup\\small\n\\setlength{\\parindent}{-1.6em}\\setlength{\\leftskip}{1.6em}\\setlength{\\parskip}{3pt}\\RaggedRight\n"
ref += "\\subsection*{Data, papers, records and software}\n\n" + "\n\n".join(dedup(data)) + "\n\n\\subsection*{Videos and statements tested}\n\n" + "\n\n".join(dedup(vids)) + "\n\\endgroup\n"
(OUT / "body_back.tex").write_text(ref)
print(len(order), "blocks;", len(dedup(data)), "data refs;", len(dedup(vids)), "video refs")
