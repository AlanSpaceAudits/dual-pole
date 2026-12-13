"""Fails (exit 1) if a quote from a video speaker has no timestamp link.
Rule 1: a quote in the first argument of \\q{quote}{speaker}{source} is linked when the source argument holds a \\yt link, or the
        quote itself is followed by a \\yt link inside the argument.
Rule 2: any other quote ``...'' is linked when a \\yt link follows it before the next quote opens (within 260 characters).
Quotes that are not from a video (papers, web pages, the model summary screenshots, interface labels, single terms) are listed in
NON_VIDEO with the reason. Every \\yt link must also be a timestamp link that the claim-tests page or the SDSS Stripe 82 page carries."""
import glob, html, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
_UP = os.path.dirname(os.path.dirname(HERE))
PAGES = [os.path.join(os.path.dirname(HERE), "Dual_Pole_Claim_Tests.html"),
         os.path.join(_UP, "sdss_stripe82", "SDSS_Stripe82_Parallel_Trails_Test.html")]
if not os.path.exists(PAGES[0]):  # repository layout: papers/review/ next to claim-tests/ and sdss-stripe82/
    PAGES = [os.path.join(_UP, "claim-tests", "Dual_Pole_Claim_Tests.html"),
             os.path.join(_UP, "sdss-stripe82", "SDSS_Stripe82_Parallel_Trails_Test.html")]
NON_VIDEO = {
    "orbiting Earth about every 90 minutes": "NASA web page",
    "Figure-8 Sun path between two fields": "model summary screenshot",
    "A compass works only level": "model summary screenshot",
    "A bent current-carrying wire": "model summary screenshot",
    "Two star discs that converge": "model summary screenshot",
    "variation": "INTERMAGNET data type",
    "Level": "term",
    "Ground point": "term (SDSS run table)",
    "falsifiable": "correction of a caption error",
    "Kiribati": "correction of a caption error",
    "Why $\\Delta r$ is not 699.7 km": "pair explorer interface label",
    "Distance from the Doppler zero crossings alone": "pair explorer interface label",
    "The space warp occurs": "Nemiroff and Bonnell (2014), web page",
    "in parallel straight lines at a common constant rate": "Hickson and Richardson (1998), paper",
    "independent of the pointing direction": "Hickson and Richardson (1998), paper",
    "Conditions for falsifiability of \\HO{}": "test framework label",
    "\\HO{} falsified": "test framework label",
    "Failed to falsify \\HO{}": "test framework label",
}
PAPER_SOURCES = ("Hickson",)


def args(t, i, n):
    """Balanced-brace arguments after position i (at the first '{'); returns [(start, end)] of the argument bodies."""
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


bad, n_ok, n_nv = [], 0, 0
yts = []
files = [os.path.join(HERE, "Dual_Pole_Claims_Review.tex")] + sorted(glob.glob(os.path.join(HERE, "sections", "*.tex")))
for f in files:
    t = open(f).read()
    t = re.sub(r"(?m)(?<!\\)%.*$", lambda m: " " * len(m.group(0)), t)  # blank comments, keep offsets
    qblocks = [args(t, m.end() - 1, 3) for m in re.finditer(r"\\q\{", t)]
    yts += re.findall(r"\\yt\{(\w+)\}\{(\d+)\}", t)
    for m in re.finditer(r"``(.*?)''", t, re.S):
        q = " ".join(m.group(1).split())
        if any(q.startswith(k) for k in NON_VIDEO):
            n_nv += 1; continue
        blk = next((b for b in qblocks if b[0][0] <= m.start() < b[0][1]), None)
        if blk:
            src = t[blk[2][0]:blk[2][1]] + " " + t[blk[1][0]:blk[1][1]]
            if any(p in src for p in PAPER_SOURCES) or "dual-pole model summary" in src:
                n_nv += 1; continue
            nxt = t.find("``", m.end())
            inline = "\\yt{" in t[m.end():min(blk[0][1], nxt if nxt > 0 else blk[0][1])]
            if "\\yt{" in t[blk[2][0]:blk[2][1]] or inline:
                n_ok += 1; continue
        else:
            nxt = t.find("``", m.end())
            win = t[m.end():min(m.end() + 260, nxt if nxt > 0 else len(t))]
            if "\\yt{" in win:
                n_ok += 1; continue
        line = t.count("\n", 0, m.start()) + 1
        bad.append(f"{os.path.relpath(f, HERE)}:{line}: quote without a timestamp link: ``{q[:70]}''")

# every \yt must be a link the claim-tests page carries
if all(os.path.exists(p) for p in PAGES):
    vids = dict(re.findall(r"\\defvid\{(\w+)\}\{([\w-]+)\}", open(os.path.join(HERE, "sections", "videos.tex")).read()))
    links = set()
    for p in PAGES:
        links |= set(re.findall(r"https://www\.youtube\.com/watch\?v=([\w-]+)&t=(\d+)s", html.unescape(open(p).read())))
    # a link the pages do not carry must be a caption cue start in the saved transcript of that video
    TR = os.path.join(os.path.dirname(os.path.dirname(HERE)), "sources", "transcripts")
    if not os.path.isdir(TR):
        TR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(HERE))), "sources", "transcripts")
    def cue_starts(vid):
        out = set()
        for v in glob.glob(os.path.join(TR, f"*{vid}*.vtt")):
            for h, m_, s_ in re.findall(r"^(\d+):(\d\d):(\d\d)\.\d+ -->", open(v).read(), re.M):
                out.add(str(int(h) * 3600 + int(m_) * 60 + int(s_)))
        return out
    for code, s in set(yts):
        if (vids[code], s) not in links and s not in cue_starts(vids[code]):
            bad.append(f"\\yt{{{code}}}{{{s}}}: https://www.youtube.com/watch?v={vids[code]}&t={s}s is not a link on the claim-tests page or the SDSS Stripe 82 page, nor a caption cue start")
print(f"quotes with a timestamp link: {n_ok}; non-video quotes (listed): {n_nv}; distinct \\yt links: {len(set(yts))}")
if bad:
    print("\n".join(bad)); sys.exit(1)
