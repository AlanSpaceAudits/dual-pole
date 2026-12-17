"""Adds the broadcast track angle (deg true) as a 5th value to each kept report of the flown flights in data/public.js,
from the same raw adsb.lol traces prep_public.py reads. Matching: same time (within 0.6 s) and position. Usage: add_flown_track.py FLIGHTS_FLOWN_DIR"""
import gzip, json, sys, datetime as dt, pathlib
FF = pathlib.Path(sys.argv[1]); P = pathlib.Path(__file__).resolve().parent.parent / "data" / "public.js"
s = P.read_text(); pre, body = s[:s.index("{")], s[s.index("{"):].rstrip().rstrip(";"); D = json.loads(body)
miss = tot = 0
for x in D["flown"]["items"]:
    f = x["raw"]["file"].replace("flights_flown/south/", "raw_south/").replace("flights_flown/", "raw/")
    tr = json.loads(gzip.open(FF / f).read()); ts0 = tr["timestamp"]; u1 = dt.datetime.fromisoformat(x["r"]["first_report_utc"]).timestamp()
    idx = {}
    for row in tr["trace"]:
        if row[1] is None: continue
        idx.setdefault(int(round(ts0 + row[0] - u1)), []).append(row)
    for p in x["pts"]:
        cand = [r for dt_ in (-1, 0, 1) for r in idx.get(p[3] + dt_, []) if abs(r[1] - p[0]) < 6e-5 and abs(r[2] - p[1]) < 6e-5]
        trk = cand[0][5] if cand and len(cand[0]) > 5 and isinstance(cand[0][5], (int, float)) else None
        p[4:] = [round(trk, 1) if trk is not None else None]; tot += 1; miss += trk is None
P.write_text(pre + json.dumps(D, separators=(",", ":"), ensure_ascii=False) + ";\n" if s.rstrip().endswith(";") else pre + json.dumps(D, separators=(",", ":"), ensure_ascii=False) + "\n")
print(f"reports {tot}, with a track {tot - miss}, without {miss}")
