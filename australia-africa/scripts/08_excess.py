"""Test 5: Gauss's angle test on triangles across each continent, and Test 6 VLBI numbers.
Vertices: NGL IGS20 measured station positions (mean of the last year) and, for the VLBI triangle, the Paris Observatory IVS
solution opa2026c (last session of each antenna). At each vertex the two other vertices are seen in the local horizon (the
plane square to the plumb line, taken as the ellipsoid normal; the two differ by seconds of arc, the deflection of the
vertical). The horizontal angle between them is the angle a theodolite at the vertex would read. Angle sum - 180 deg = excess.
Gauss (1828) and Legendre: excess (radians) = area / R^2 for a triangle on a sphere of radius R; so R = sqrt(area / excess).
Area: WGS84 geodesic polygon area (pyproj). A flat sheet gives exactly 180 deg (shown with the triangle on the presenter's sheet).
Writes ../data/test5_excess.json, ../data/test6_vlbi.json, ../figs/t5_excess.png."""
import glob, tarfile
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from common import *
PUB = os.path.join(HERE, "data", "published")


def up(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])


def tri(V):
    """V: list of (name, xyz, lat, lon). Angles in the local horizon at each vertex."""
    ang = []
    for i in range(3):
        n, P, la, lo = V[i]; u = up(la, lo)
        hs = []
        for j in (1, 2):
            d = V[(i + j) % 3][1] - P; h = d - (d @ u) * u; hs.append(h / np.linalg.norm(h))
        ang.append(math.degrees(math.acos(np.clip(hs[0] @ hs[1], -1, 1))))
    lats = [v[2] for v in V] + [V[0][2]]; lons = [v[3] for v in V] + [V[0][3]]
    area = abs(GEOD.polygon_area_perimeter(lons, lats)[0]) / 1e6
    exc = sum(ang) - 180; R = math.sqrt(area / math.radians(exc))
    sides = [geo_km((V[i][2], V[i][3]), (V[(i + 1) % 3][2], V[(i + 1) % 3][3])) for i in range(3)]
    # the same triangle drawn on the presenter's sheet: straight lines between the projected vertices
    S = [sheet_xy(v[2], v[3]) for v in V]; sa = []
    for i in range(3):
        a_ = S[(i + 1) % 3] - S[i]; b_ = S[(i + 2) % 3] - S[i]; sa.append(math.degrees(math.acos(np.clip(a_ @ b_ / np.linalg.norm(a_) / np.linalg.norm(b_), -1, 1))))
    sheet_area = shoelace(np.array(S))
    return dict(vertices=[v[0] for v in V], angles=ang, sum=sum(ang), excess_deg=exc, excess_arcsec=exc * 3600, area_km2=area, R_km=R,
                excess_pred_6371_deg=math.degrees(area / 6371.0 ** 2), sides_km=sides, sheet_angles=sa, sheet_sum=sum(sa), sheet_area_km2=sheet_area,
                lat=[v[2] for v in V], lon=[v[3] for v in V])


def st_v(code):
    s = station(code); return (code, np.array([s["X"], s["Y"], s["Z"]]), s["lat"], s["lon"])


T = {"aus_gnss": tri([st_v("DARW"), st_v("PERT"), st_v("SYDN")]), "afr_gnss": tri([st_v("RABT"), st_v("DJIG"), st_v("SUTH")]),
     "aus_small": tri([st_v("ALIC"), st_v("CEDU"), st_v("YAR2")]), "afr_small": tri([st_v("NKLG"), st_v("ZAMB"), st_v("WIND")])}

# VLBI: OPAR opa2026c station series (last session) and baseline series
VT = "WORK/aa/opar"; os.makedirs(VT, exist_ok=True)
for f in ("opa2026c.lstr.tar.gz", "opa2026c.basr.tar.gz"):
    tarfile.open(os.path.join(PUB, f)).extractall(VT, filter="data")


def vlbi_xyz(name):
    f = glob.glob(os.path.join(VT, "**", name + "*.txt"), recursive=True)[0]
    rows = [l.split() for l in open(f) if l[:1] != "%" and l.strip()]
    r = max(rows, key=lambda x: float(x[0])); X, Y, Z = float(r[1]) / 1000, float(r[3]) / 1000, float(r[5]) / 1000
    lo, la, h = ECEF2LLH.transform(X, Y, Z)
    return (name, np.array([X, Y, Z]), la, lo), float(r[0])


VV = {n: vlbi_xyz(n) for n in ("HOBART12", "KATH12M", "YARRA12M", "HART15M")}
T["aus_vlbi"] = tri([VV["KATH12M"][0], VV["YARRA12M"][0], VV["HOBART12"][0]]); T["aus_vlbi"]["epochs"] = {k: v[1] for k, v in VV.items()}
for k, v in T.items():
    print(k, v["vertices"], [round(a, 4) for a in v["angles"]], "sum", round(v["sum"], 4), "exc", round(v["excess_deg"], 4), "R", round(v["R_km"], 1), "sheet sum", round(v["sheet_sum"], 6))
dump(T, "test5_excess.json")

BL = {}
for f in sorted(glob.glob(os.path.join(VT, "**", "*.txt"), recursive=True)):
    b = os.path.basename(f)[:-4]
    if "-" not in b or not any(s in b for s in ("HOBART12", "KATH12M", "YARRA12M", "HART15M")):
        continue
    names = [x.strip("_") for x in b.split("-")]
    if not all(n in ("HOBART12", "KATH12M", "YARRA12M", "HART15M", "PARKES", "HOBART26") for n in names):
        continue
    rows = sorted([l.split() for l in open(f) if l[:1] != "%" and l.strip()], key=lambda x: float(x[0]))
    L = np.array([float(r[1]) for r in rows]) / 1e6; t = np.array([float(r[0]) for r in rows])
    BL[b] = dict(a=names[0], b=names[1], n=len(rows), first=float(t[0]), last=float(t[-1]), last_km=float(L[-1]), last_sig_mm=float(rows[-1][2]),
                 median_km=float(np.median(L)), spread_mm=float((np.percentile(L, 84) - np.percentile(L, 16)) / 2 * 1e6))
VS = {k: dict(lat=v[0][2], lon=v[0][3]) for k, v in VV.items()}
for k, v in BL.items():
    if v["a"] in VS and v["b"] in VS:
        a, b = (VS[v["a"]]["lat"], VS[v["a"]]["lon"]), (VS[v["b"]]["lat"], VS[v["b"]]["lon"])
        v.update(sheet_km=sheet_dist(a, b), geod_km=geo_km(a, b))
dump(dict(baselines=BL, stations=VS), "test6_vlbi.json"); print({k: (v["n"], round(v["last_km"], 6), v.get("sheet_km")) for k, v in BL.items()})

C = style()
fig, axs = plt.subplots(1, 2, figsize=(13, 5))
for ax, k, lab in zip(axs, ("aus_gnss", "afr_gnss"), ("Australia: Darwin, Perth, Sydney", "Africa: Rabat, Djibouti, Sutherland")):
    v = T[k]
    ax.bar(["angle sum,\nmeasured vectors", "flat sheet\n(his map)"], [v["sum"] - 180, v["sheet_sum"] - 180], color=[C[2], C[3]])
    ax.text(0, v["sum"] - 180, f"{v['sum']:.3f}°", ha="center", va="bottom"); ax.text(1, 0, f"{v['sheet_sum']:.3f}°", ha="center", va="bottom")
    ax.set_ylabel("angle sum minus 180° (degrees)"); ax.set_title(f"{lab}\nexcess {v['excess_deg']:.3f}°, area {v['area_km2']/1e6:.2f} M km², R = {v['R_km']:,.0f} km")
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t5_excess.png"), dpi=110); plt.close(fig)
