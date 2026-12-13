"""Reads a YouTube auto-caption file (WebVTT with word timings) and returns the spoken words with their start times.
Run as a script: writes the clean timestamped transcript next to the caption file (same stem, .txt)."""
import html, re, sys

TS = r"(\d+):(\d\d):(\d\d)\.(\d\d\d)"


def sec(h, m, s, ms):
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000


def words(path):
    """[(t_seconds, word, cue_start_seconds)] in spoken order, from the cues that carry word timings (the rolling second line)."""
    out = []
    blocks = open(path, encoding="utf-8").read().split("\n\n")
    for b in blocks:
        lines = b.strip("\n").split("\n")
        if not lines or "-->" not in lines[0]:
            continue
        m = re.match(TS, lines[0])
        t0 = sec(*m.groups())
        for ln in lines[1:]:
            if "<c>" not in ln and not re.search(r"<\d\d:", ln):
                continue
            # first word takes the cue start; each later word follows its own <hh:mm:ss.mmm> tag
            parts = re.split(r"<(\d+:\d\d:\d\d\.\d\d\d)>", ln)
            t = t0
            for i, p in enumerate(parts):
                if i % 2 == 1:
                    t = sec(*re.match(TS, p).groups()); continue
                txt = html.unescape(re.sub(r"</?c[^>]*>", "", p))
                for w in txt.split():
                    out.append((t, w, t0))
    # single-line cues with no word timing (short utterances) are dropped by the rule above; add them when their text is new
    return out


def hms(t):
    t = int(t)
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}"


if __name__ == "__main__":
    vtt, header = sys.argv[1], sys.argv[2:]
    W = words(vtt)
    paras, cur, start = [], [], None
    for t, w, _ in W:
        if start is None:
            start = t
        cur.append(w)
        if t - start >= 20 and w[-1:] in ".?!":
            paras.append((start, " ".join(cur))); cur, start = [], None
        elif t - start >= 30:
            paras.append((start, " ".join(cur))); cur, start = [], None
    if cur:
        paras.append((start, " ".join(cur)))
    out = vtt.replace(".en-orig.vtt", ".txt")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(header) + "\n\n")
        for t, p in paras:
            f.write(f"[{hms(t)}] {p}\n\n")
    print(out, len(W), "words", len(paras), "paragraphs")
