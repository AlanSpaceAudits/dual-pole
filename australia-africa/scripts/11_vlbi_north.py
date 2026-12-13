"""Northern VLBI triangle at about the same latitudes as Katherine-Yarragadee-Hobart: St Croix, Fort Davis, Hancock (VLBA).
Positions and baseline lengths from the Paris Observatory IVS solution opa2026c (data/published). Adds it to vlbi_stations.kml."""
import glob, json, math, os, shutil, tarfile
import numpy as np
from pyproj import Geod, Transformer
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VT = "WORK/opa"
for f in ("opa2026c.lstr.tar.gz", "opa2026c.basr.tar.gz"):
    tarfile.open(os.path.join(H, "data/published", f)).extractall(VT, filter="data")
T = Transformer.from_crs("EPSG:4978", "EPSG:4979", always_xy=True); G = Geod(ellps="WGS84")
NAMES = {"SC-VLBA": "St Croix, US Virgin Islands (VLBA 25 m)", "FD-VLBA": "Fort Davis, Texas (VLBA 25 m)", "HN-VLBA": "Hancock, New Hampshire (VLBA 25 m)"}


def pos(n):
    rows = [l.split() for l in open(glob.glob(f"{VT}/stations/{n}*.txt")[0]) if l[:1] != "%" and l.strip()]
    r = max(rows, key=lambda x: float(x[0])); X = np.array([float(r[i]) / 1e6 for i in (1, 3, 5)])
    lo, la, _ = T.transform(*(X * 1000)); return X, la, lo


def base(a, b):
    f = (glob.glob(f"{VT}/baselines/{a}*-{b}*.txt") + glob.glob(f"{VT}/baselines/{b}*-{a}*.txt"))[0]
    rows = [l.split() for l in open(f) if l[:1] != "%" and l.strip()]
    L = np.array([float(r[1]) for r in rows]) / 1e6; t = [float(r[0]) for r in rows]
    return dict(a=a, b=b, n=len(rows), median_km=float(np.median(L)), first=min(t), last=max(t))


V = ["SC-VLBA", "FD-VLBA", "HN-VLBA"]; P = {n: pos(n) for n in V}
ang = []
for i, n in enumerate(V):
    X, la, lo = P[n]; up = X / np.linalg.norm(X)
    d = [P[V[(i + k) % 3]][0] - X for k in (1, 2)]
    d = [v - np.dot(v, up) * up for v in d]
    ang.append(math.degrees(math.acos(np.dot(d[0], d[1]) / np.linalg.norm(d[0]) / np.linalg.norm(d[1]))))
area = abs(G.polygon_area_perimeter([P[n][2] for n in V], [P[n][1] for n in V])[0]) / 1e6
exc = sum(ang) - 180; R = math.sqrt(area / math.radians(exc))
B = [base(V[i], V[(i + 1) % 3]) for i in range(3)]
out = dict(vertices=V, lat=[P[n][1] for n in V], lon=[P[n][2] for n in V], angles=ang, sum=sum(ang), excess_deg=exc, area_km2=area, R_km=R, baselines=B)
json.dump(out, open(os.path.join(H, "data/test6b_vlbi_north.json"), "w"), indent=1)
print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in out.items() if k != "baselines"}); print([(b["a"], b["b"], round(b["median_km"], 3), b["n"]) for b in B])
