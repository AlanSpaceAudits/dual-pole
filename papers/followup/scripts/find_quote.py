"""Finds a phrase in the caption word stream. Prints the cue start (seconds, h:mm:ss) of the cue that holds the first word,
and the words around it. Matching ignores case and punctuation."""
import re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vtt_words import words, hms
VTT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "sources", "transcripts", "20261212_foIN7Sh8Lvc.en-orig.vtt")
norm = lambda w: re.sub(r"[^\w°]", "", w.lower())


def find(phrase, W=None):
    W = W or words(VTT)
    ws = [norm(w) for _, w, _ in W]
    q = [norm(w) for w in phrase.split() if norm(w)]
    hits = []
    for i in range(len(ws) - len(q) + 1):
        if ws[i:i + len(q)] == q:
            hits.append((int(W[i][2]), W[i][0], i))
    return hits


if __name__ == "__main__":
    W = words(VTT)
    for ph in sys.argv[1:]:
        for cue, t, i in find(ph, W):
            print(f"{cue} [{hms(cue)}] word {t:.2f}: ...{' '.join(w for _, w, _ in W[max(0, i - 8):i + 40])}...")
        print("--")
