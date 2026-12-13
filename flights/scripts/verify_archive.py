"""Stream one adsb.lol globe_history_2026 daily release (two tar parts, .aa and .ab) and, for the aircraft hex codes given,
record the tar member name, byte offset and size of each trace_full_<hex>.json record and its sha256. The sha256 of each
downloaded part is computed on the fly, for comparison with the digest that GitHub publishes for the release asset.
Nothing is written to disk except the result JSON.

Run with: python3 -I verify_archive.py <YYYY-MM-DD> <hexes.json> <out.json>
hexes.json: {"YYYY-MM-DD": ["hex", ...]}"""
import hashlib, json, sys, tarfile, time, urllib.request

day, hexfile, out = sys.argv[1], sys.argv[2], sys.argv[3]
want = {f"trace_full_{h}.json" for h in json.load(open(hexfile))[day]}
tag = f"v{day.replace('-', '.')}-planes-readsb-prod-0"
base = f"https://github.com/adsblol/globe_history_2026/releases/download/{tag}/{tag}.tar"
parts = [base + ".aa", base + ".ab"]


class Joined:
    """Read the parts one after the other as one stream; hash and count each part."""
    def __init__(self, urls):
        self.urls = list(urls); self.cur = None; self.stats = []
        self._next()

    def _next(self):
        if self.cur:
            self.stats[-1]["sha256"] = self.h.hexdigest(); self.stats[-1]["bytes"] = self.n
        if not self.urls:
            self.cur = None; return
        u = self.urls.pop(0)
        self.cur = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "archive-check"}))
        self.h = hashlib.sha256(); self.n = 0; self.stats.append(dict(url=u))

    def read(self, n=-1):
        buf = b""
        while self.cur and (n < 0 or len(buf) < n):
            b = self.cur.read(1 << 20 if n < 0 else n - len(buf))
            if not b:
                self._next(); continue
            self.h.update(b); self.n += len(b); buf += b
        return buf


src = Joined(parts)
found = {}
t0 = time.time()
with tarfile.open(fileobj=src, mode="r|") as tf:
    for m in tf:
        name = m.name.rsplit("/", 1)[-1]
        if m.isfile() and name in want:
            raw = tf.extractfile(m).read()
            found[name] = dict(member=m.name, offset_in_joined_tar=m.offset_data, size=m.size,
                               sha256=hashlib.sha256(raw).hexdigest())
while src.cur:  # hash the rest of the last part
    src.read(1 << 24)
json.dump(dict(day=day, tag=tag, parts=src.stats, members=found, missing=sorted(want - set(found)),
               seconds=round(time.time() - t0)), open(out, "w"), indent=1)
print(day, len(found), "of", len(want), round(time.time() - t0), "s")
