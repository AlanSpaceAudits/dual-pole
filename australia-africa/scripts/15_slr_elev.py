"""Lowest elevations in ILRS laser ranging normal points, December 2026 (EDC CRD v2 files in claim_tests/data/raw/slr).
CRD record 30: azimuth, elevation, direction flag, angle origin indicator (0 unknown, 1 computed, 2 commanded, 3 measured).
CRD record 20: surface pressure (hPa), temperature (K), humidity (%) at the station (measured).
Bennett (1982) refraction at the given elevation, scaled by (P/1010)(283/T), shows the optical bending size.
Writes data/test9_slr_elev.json."""
import glob, json, math, os
from collections import Counter, defaultdict

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = "DOSSIER/claim_tests/data/raw/slr"


def bennett_deg(h_app, P=1010.0, T=283.0):
    return (1 / math.tan(math.radians(h_app + 7.31 / (h_app + 4.4)))) / 60 * (P / 1010) * (283 / T)


S = defaultdict(lambda: dict(n=0, low=None, origin=Counter(), P=None, T=None, sat=None, t=None))
for f in sorted(glob.glob(os.path.join(RAW, "*_202612.np2"))):
    st = sat = None; met = (None, None); date = None
    for l in open(f):
        r = l.split()
        if not r:
            continue
        if r[0] == "H2":
            st = r[1]
        elif r[0] == "H3":
            sat = r[1]
        elif r[0] == "H4":
            date = "-".join(r[2:5])
        elif r[0] == "20":
            met = (float(r[2]), float(r[3]))
        elif r[0] == "30" and st:
            el = float(r[3]); s = S[st]; s["n"] += 1; s["origin"][r[5]] += 1
            if s["low"] is None or el < s["low"]:
                s.update(low=el, P=met[0], T=met[1], sat=sat, t=f"{date} sod {r[1]}")
out = {}
for st, s in sorted(S.items()):
    out[st] = dict(n_angle_records=s["n"], lowest_elev_deg=s["low"], satellite=s["sat"], when=s["t"], P_hPa=s["P"], T_K=s["T"],
                   angle_origin=dict(s["origin"]), bennett_at_lowest_deg=bennett_deg(s["low"], s["P"] or 1010, s["T"] or 283))
allo = Counter()
for s in S.values():
    allo.update(s["origin"])
summ = dict(n_stations=len(out), lowest_overall_deg=min(v["lowest_elev_deg"] for v in out.values()),
            lowest_station=min(out, key=lambda k: out[k]["lowest_elev_deg"]), angle_origin_all=dict(allo),
            bennett_at_0_deg=bennett_deg(0.0))
json.dump(dict(summary=summ, stations=out), open(os.path.join(H, "data/test9_slr_elev.json"), "w"), indent=1)
for k, v in out.items():
    print(k, v["n_angle_records"], round(v["lowest_elev_deg"], 2), v["satellite"], v["angle_origin"], round(v["bennett_at_lowest_deg"], 3))
print(summ)
