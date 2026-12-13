"""Stream one adsb.lol globe_history day (tar on stdin) and keep aircraft traces with any position in the central and south
Pacific island box (lat 30 S to 30 N, lon 160 E eastward to 140 W). Usage: c3_stream_islands.py OUT_DIR"""
import sys, tarfile, gzip, json, os, time
out = sys.argv[1]; os.makedirs(out, exist_ok=True)


def inbox(lat, lon):
    return -30 <= lat <= 30 and (lon >= 160 or lon <= -140)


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
        if any(p[1] is not None and p[2] is not None and inbox(p[1], p[2]) for p in d.get("trace") or []):
            k += 1
            open(os.path.join(out, os.path.basename(m.name)), "wb").write(raw)
print("done", out, n, k, round(time.time() - t0), flush=True)
