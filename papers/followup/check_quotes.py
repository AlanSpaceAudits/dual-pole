"""Fails (exit 1) if a quote from the stream has no timestamp link, or if a link does not match the captions.
Rule 1: a quote ``...'' inside the first argument of \\q{quote}{speaker}{source} is linked when a \\yt link follows it inside that
        argument, or the source argument holds a \\yt link (the first one is used).
Rule 2: any other quote ``...'' is linked when a \\yt link follows it before the next quote opens (within 260 characters).
Each link \\yt{FN}{t}{[h:mm:ss]} is checked against the caption file: the label must be t written as h:mm:ss, and the first
words of the quote (up to the first [...]) must start in the caption cue that starts at second t. Every later part of the
quote after a [...] must follow within 300 s. Quotes that are not from the stream are listed in NON_VIDEO with the reason."""
import glob, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "scripts"))
from vtt_words import words, hms
VTT = {"FN": os.path.join(HERE, "..", "..", "sources", "transcripts", "20261212_foIN7Sh8Lvc.en-orig.vtt"),
       "EA": os.path.join(HERE, "..", "..", "sources", "transcripts", "20260130_CTgxNmDjO60.en-orig.vtt")}
NON_VIDEO = {"Model": "word in the stream title (video table)",
             "Conditions for falsifiability of \\HO{}": "test framework label", "\\HO{} falsified": "test framework label", "Failed to falsify \\HO{}": "test framework label",
             "Speed around the world over both": "FAI record type (database)", "km": "unit as printed by the FAI",
             "Clipper New Horizons": "aircraft name (published sources)", "54 hours": "Patterson (2018); Aussie Airliners (n.d.)",
             "actual flying time": "Aussie Airliners (n.d.)", "46 hours, 39 minutes": "One More Orbit (2019-2020)",
             "took 23 hours": "One More Orbit (2019-2020)", "12 hours, 12 minutes": "Pearlman (2019)",
             "over 8 hours, 41 minutes": "One More Orbit (2019-2020)", "21,691 nautical miles": "One More Orbit (2019-2020)",
             "between 120 and 180 degrees": "O'Connor (2019)"}
norm = lambda w: re.sub(r"[^\w°]", "", w.lower())


def args(t, i, n):
    out = []
    for _ in range(n):
        while t[i] in " \n\t":
            i += 1
        assert t[i] == "{", t[i:i + 40]
        d, j = 0, i
        while True:
            c = t[j]
            if c == "\\":
                j += 2; continue
            if c == "{":
                d += 1
            elif c == "}":
                d -= 1
                if d == 0:
                    break
            j += 1
        out.append((i + 1, j)); i = j + 1
    return out


def tex_words(q):
    q = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", " ", q.replace("~", " "))
    return [norm(w) for w in q.replace("{", " ").replace("}", " ").split() if norm(w)]


W = {k: words(v) for k, v in VTT.items()}
WN = {k: [norm(w) for _, w, _ in v] for k, v in W.items()}
CUES = {k: {int(c) for _, _, c in v} for k, v in W.items()}


def match(code, q, t):
    """True if the quote's opening words start in the cue at second t and each later part follows within 300 s."""
    parts = [p for p in re.split(r"\[\s*(?:\.\.\.|\\ldots)\s*\]", q) if tex_words(p)]
    ws, Wd = WN[code], W[code]
    first = tex_words(parts[0])[:6]
    starts = [i for i in range(len(ws) - len(first) + 1) if ws[i:i + len(first)] == first and int(Wd[i][2]) == t]
    if not starts:
        return False, "opening words not found in the cue at t"
    i0 = starts[0]
    for p in parts[1:]:
        pw = tex_words(p)[:5]
        ok = any(ws[i:i + len(pw)] == pw for i in range(i0, len(ws) - len(pw) + 1) if Wd[i][0] - Wd[i0][0] <= 300)
        if not ok:
            return False, f"later part not found within 300 s: {' '.join(pw)}"
    return True, ""


bad, n_ok, n_nv, links = [], 0, 0, set()
files = [os.path.join(HERE, "Dual_Pole_Claims_Followup.tex")] + sorted(glob.glob(os.path.join(HERE, "sections", "*.tex")))
for f in files:
    t = open(f).read()
    t = re.sub(r"(?m)(?<!\\)%.*$", lambda m: " " * len(m.group(0)), t)
    for m in re.finditer(r"\\yt\{(\w+)\}\{(\d+)\}\{([^}]*)\}", t):
        code, s, lab = m.group(1), int(m.group(2)), m.group(3)
        links.add((code, s))
        if lab.strip("[]") != hms(s) and not lab.endswith(hms(s)):
            bad.append(f"{os.path.relpath(f, HERE)}: link label {lab} is not {hms(s)} for t={s}")
        if s not in CUES[code]:
            bad.append(f"{os.path.relpath(f, HERE)}: t={s} ({hms(s)}) is not the start of a caption cue")
    qblocks = [args(t, m.end() - 1, 3) for m in re.finditer(r"\\q\{", t)]
    for m in re.finditer(r"``(.*?)''", t, re.S):
        q = " ".join(m.group(1).split())
        if any(q.startswith(k) for k in NON_VIDEO):
            n_nv += 1; continue
        blk = next((b for b in qblocks if b[0][0] <= m.start() < b[0][1]), None)
        nxt = t.find("``", m.end())
        if blk:
            end = min(blk[0][1], nxt if 0 < nxt < blk[0][1] else blk[0][1])
            lm = re.search(r"\\yt\{(\w+)\}\{(\d+)\}", t[m.end():end]) or re.search(r"\\yt\{(\w+)\}\{(\d+)\}", t[blk[2][0]:blk[2][1]])
        else:
            lm = re.search(r"\\yt\{(\w+)\}\{(\d+)\}", t[m.end():min(m.end() + 260, nxt if nxt > 0 else len(t))])
        line = t.count("\n", 0, m.start()) + 1
        if not lm:
            bad.append(f"{os.path.relpath(f, HERE)}:{line}: quote without a timestamp link: ``{q[:70]}''"); continue
        ok, why = match(lm.group(1), q, int(lm.group(2)))
        if not ok:
            bad.append(f"{os.path.relpath(f, HERE)}:{line}: ``{q[:60]}'' vs t={lm.group(2)}: {why}"); continue
        n_ok += 1
print(f"quotes matched to their caption cue: {n_ok}; non-video quotes (listed): {n_nv}; distinct links: {len(links)}")
if bad:
    print("\n".join(bad)); sys.exit(1)
