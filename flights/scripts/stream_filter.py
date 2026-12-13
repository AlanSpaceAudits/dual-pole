"""Stream an adsb.lol globe_history day (tar on stdin) and keep traces with any point in the Pacific/Chile boxes."""
import sys, tarfile, gzip, json, os, time
day = sys.argv[1]; out = f"keep/{day}"; os.makedirs(out, exist_ok=True)
def inbox(lat, lon):
    return (-50 <= lat <= 35 and (lon >= 140 or lon <= -140)) or (-45 <= lat <= -20 and -80 <= lon <= -65)
n = k = 0; t0 = time.time()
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
        if any(p[1] is not None and p[2] is not None and inbox(p[1], p[2]) for p in tr):
            k += 1
            open(f"{out}/{os.path.basename(m.name)}", "wb").write(raw)
        if n % 20000 == 0:
            print(day, n, k, round(time.time() - t0), flush=True)
print("done", day, n, k, round(time.time() - t0), flush=True)
