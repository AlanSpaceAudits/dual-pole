"""Four points on a sphere that are all the same distance from each other (the corners of a regular tetrahedron), their
spherical distances, and their straight-line distances on the presenter's sheet (doris_sim/scripts/presenter_proj.py).
Writes data/c6_four_points.json.
Run with: python3 -I scripts/c6_four_points.py"""
import itertools, json, math, pathlib, sys
HERE = pathlib.Path(__file__).resolve().parent.parent            # claim_tests/followup
DOSS = HERE.parent.parent                                        # dualpole_dossier
sys.path.insert(0, str(DOSS / "doris_sim" / "scripts"))
from presenter_proj import proj  # noqa: E402

R = 6371.0                                   # mean Earth radius, km
LAT = -math.degrees(math.asin(1 / 3))        # -19.4712°: the other three corners when one corner is at the North Pole
PTS = {"A": (90.0, 0.0), "B": (LAT, 0.0), "C": (LAT, 120.0), "D": (LAT, -120.0)}


def sph(a, b):
    (p1, l1), (p2, l2) = (map(math.radians, a)), (map(math.radians, b))
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(l2 - l1)
    return R * math.acos(max(-1.0, min(1.0, c)))


def sheet(a, b):
    (x1, y1), (x2, y2) = proj(*a), proj(*b)
    return math.hypot(x2 - x1, y2 - y1)


pairs = [dict(pair=f"{i}-{j}", sphere_km=round(sph(PTS[i], PTS[j]), 1), sheet_km=round(sheet(PTS[i], PTS[j]), 1))
         for i, j in itertools.combinations(PTS, 2)]
for p in pairs:
    p["ratio"] = round(p["sheet_km"] / p["sphere_km"], 3)
assert len({p["sphere_km"] for p in pairs}) == 1, pairs
out = dict(points={k: dict(lat=round(v[0], 4), lon=v[1]) for k, v in PTS.items()},
           angle_deg=round(math.degrees(math.acos(-1 / 3)), 4), radius_km=R, pairs=pairs,
           sheet_min_km=min(p["sheet_km"] for p in pairs), sheet_max_km=max(p["sheet_km"] for p in pairs),
           method="spherical law of cosines, R = 6371 km; sheet: straight line between presenter_proj points")
(HERE / "data" / "c6_four_points.json").write_text(json.dumps(out, indent=1))
print(json.dumps(out, indent=1))
