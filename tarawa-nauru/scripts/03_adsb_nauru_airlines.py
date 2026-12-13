"""Stream an adsb.lol globe_history day (tar on stdin); keep traces flown by Nauru Airlines (callsign RON..., or operator
field naming Nauru) and any trace with a report within 600 km of Tarawa or Nauru."""
import sys, tarfile, gzip, json, os, time, math
day = sys.argv[1]; out = f"data/adsb/{day}"; os.makedirs(out, exist_ok=True)
SITES = {"TRW": (1.381, 173.147), "INU": (-0.547, 166.919)}
def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    return 6371 * math.acos(min(1, math.sin(la1) * math.sin(la2) + math.cos(la1) * math.cos(la2) * math.cos(lo1 - lo2)))
n = k = 0; t0 = time.time(); found = []
with tarfile.open(fileobj=sys.stdin.buffer, mode="r|") as tf:
    for m in tf:
        if not m.isfile() or "trace_full_" not in m.name:
            continue
        n += 1
        raw = tf.extractfile(m).read()
        try:
            d = json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)
        except Exception:
            continue
        tr = d.get("trace") or []
        cs = {(p[8] or {}).get("flight", "").strip() for p in tr if len(p) > 8 and isinstance(p[8], dict)}
        op = (d.get("ownOp") or "").upper()
        ron = any(c.startswith("RON") for c in cs) or "NAURU" in op
        near = min((km((p[1], p[2]), s) for p in tr if p[1] is not None for s in SITES.values()), default=1e9)
        if ron or near < 600:
            k += 1
            open(f"{out}/{os.path.basename(m.name)}", "wb").write(raw)
            found.append(dict(hex=d.get("icao"), reg=d.get("r"), type=d.get("t"), op=d.get("ownOp"), callsigns=sorted(cs)[:6], nearest_km_to_island=round(near)))
        if n % 50000 == 0:
            print(day, n, k, round(time.time() - t0), flush=True)
json.dump(dict(day=day, traces=n, kept=found), open(f"{out}/found.json", "w"), indent=1)
print("done", day, n, k, round(time.time() - t0), flush=True)
