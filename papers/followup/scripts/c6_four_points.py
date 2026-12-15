"""Four points on a sphere that are all the same distance from each other (the corners of a regular tetrahedron), their
spherical distances, and their straight-line distances on the presenter's sheet (doris_sim/scripts/presenter_proj.py).
Also searches all orientations of the four points (20,000 random rotations, seed 1, then 4,000 refinement steps each for two
measures) for the orientation that brings the six sheet distances closest together. Writes data/c6_four_points.json and
figs/c6_four_points.png (globe and sheet).
Run with: python3 -I scripts/c6_four_points.py"""
import itertools, json, math, pathlib, site, sys
sys.path.append(site.getusersitepackages())
HERE = pathlib.Path(__file__).resolve().parent.parent            # claim_tests/followup
DOSS = HERE.parent.parent                                        # dualpole_dossier
sys.path.insert(0, str(DOSS / "doris_sim" / "scripts"))
from presenter_proj import proj, G  # noqa: E402
import numpy as np  # noqa: E402
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.path import Path as MPath  # noqa: E402
from PIL import Image  # noqa: E402

R = 6371.0                                   # mean Earth radius, km
LAT = -math.degrees(math.asin(1 / 3))        # -19.4712°: the other three corners when one corner is at the North Pole
PTS = {"A": (90.0, 0.0), "B": (LAT, 0.0), "C": (LAT, 120.0), "D": (LAT, -120.0)}
D0 = R * math.acos(-1 / 3)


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

# ---- every orientation: rotate the four corners and measure the six sheet distances
UNIT = np.array([[math.cos(math.radians(la)) * math.cos(math.radians(lo)), math.cos(math.radians(la)) * math.sin(math.radians(lo)),
                  math.sin(math.radians(la))] for la, lo in PTS.values()])


def rot(q):
    a, b, c, d = q / np.linalg.norm(q)
    return np.array([[a*a+b*b-c*c-d*d, 2*(b*c-a*d), 2*(b*d+a*c)], [2*(b*c+a*d), a*a-b*b+c*c-d*d, 2*(c*d-a*b)],
                     [2*(b*d-a*c), 2*(c*d+a*b), a*a-b*b-c*c+d*d]])


def measure(q):
    P = UNIT @ rot(q).T
    ll = [(math.degrees(math.asin(max(-1.0, min(1.0, z)))), math.degrees(math.atan2(y, x))) for x, y, z in P]
    s = [sheet(ll[i], ll[j]) for i, j in itertools.combinations(range(4), 2)]
    return max(s) / min(s), max(abs(v / D0 - 1) for v in s), s, ll


rng = np.random.default_rng(1)
qs = rng.normal(size=(20000, 4)); M = [measure(q) for q in qs]
search = {}
for k, name in ((0, "spread"), (1, "worst_pair")):
    i = min(range(len(M)), key=lambda n: M[n][k]); q, v = qs[i], M[i][k]
    step = 0.05
    for it in range(4000):
        q2 = q + rng.normal(size=4) * step; m = measure(q2)
        if m[k] < v:
            q, v = q2, m[k]
        if it % 1000 == 999:
            step /= 2
    r, e, s, ll = measure(q)
    search[name] = dict(points=[dict(lat=round(a, 4), lon=round(b, 4)) for a, b in ll], sheet_km=[round(x, 1) for x in s],
                        spread_max_over_min=round(r, 3), worst_pair_error_pct=round(100 * e, 1))
rand_spread = [m[0] for m in M]; rand_err = [m[1] for m in M]

# angles of the four triangles: globe (between great circles) and sheet (between straight sides)
def ang_globe(p, q, r):
    P, Q, Rr = [np.array([math.cos(math.radians(a)) * math.cos(math.radians(b)), math.cos(math.radians(a)) * math.sin(math.radians(b)), math.sin(math.radians(a))]) for a, b in (p, q, r)]
    tq = Q - (P @ Q) * P; tr = Rr - (P @ Rr) * P
    return math.degrees(math.acos(np.clip(tq @ tr / np.linalg.norm(tq) / np.linalg.norm(tr), -1, 1)))


def ang_sheet(p, q, r):
    (x0, y0), (x1, y1), (x2, y2) = proj(*p), proj(*q), proj(*r)
    a = np.array([x1 - x0, y1 - y0]); b = np.array([x2 - x0, y2 - y0])
    return math.degrees(math.acos(np.clip(a @ b / np.linalg.norm(a) / np.linalg.norm(b), -1, 1)))


triangles = []
for tri in ("ABC", "ABD", "ACD", "BCD"):
    pts = [PTS[k] for k in tri]; rot3 = [(0, 1, 2), (1, 2, 0), (2, 0, 1)]
    ga = [round(ang_globe(pts[i], pts[j], pts[k]), 2) for i, j, k in rot3]; sa = [round(ang_sheet(pts[i], pts[j], pts[k]), 2) for i, j, k in rot3]
    triangles.append(dict(triangle=tri, globe_angles_deg=ga, globe_sum_deg=round(sum(ga), 2), sheet_angles_deg=sa, sheet_sum_deg=round(sum(sa), 2)))

out = dict(points={k: dict(lat=round(v[0], 4), lon=v[1]) for k, v in PTS.items()},
           angle_deg=round(math.degrees(math.acos(-1 / 3)), 4), radius_km=R, pairs=pairs, triangles=triangles,
           sheet_min_km=min(p["sheet_km"] for p in pairs), sheet_max_km=max(p["sheet_km"] for p in pairs),
           orientation_search=dict(
               method="20,000 random rotations of the four corners (uniform random unit quaternions, numpy seed 1), then 4,000 random-step refinements from the best one for each measure",
               random_spread_min=round(min(rand_spread), 3), random_spread_median=round(float(np.median(rand_spread)), 3),
               random_worst_pair_error_pct_min=round(100 * min(rand_err), 1),
               best_spread=search["spread"], best_worst_pair=search["worst_pair"]),
           method="spherical law of cosines, R = 6371 km; sheet: straight line between presenter_proj points")
(HERE / "data" / "c6_four_points.json").write_text(json.dumps(out, indent=1))

# ---- figure: globe (left) and the presenter's sheet (right)
LANDP = json.loads(open(DOSS / "doris_sim" / "data" / "land.js").read().split("=", 1)[1].strip().rstrip(";"))
c_la, c_lo = -LAT, 60.0                      # view from the point opposite corner D: A, B, C in front, D behind the centre
p0, l0 = math.radians(c_la), math.radians(c_lo)


def ortho(la, lo):
    la, lo = np.radians(la), np.radians(lo)
    c = np.sin(p0) * np.sin(la) + np.cos(p0) * np.cos(la) * np.cos(lo - l0)
    return np.cos(la) * np.sin(lo - l0), np.cos(p0) * np.sin(la) - np.sin(p0) * np.cos(la) * np.cos(lo - l0), c


def arc(a, b, n=300):
    u, v = [np.array([math.cos(math.radians(p[0])) * math.cos(math.radians(p[1])), math.cos(math.radians(p[0])) * math.sin(math.radians(p[1])),
                      math.sin(math.radians(p[0]))]) for p in (a, b)]
    w = math.acos(np.clip(u @ v, -1, 1)); t = np.linspace(0, 1, n)[:, None]
    P = (np.sin((1 - t) * w) * u + np.sin(t * w) * v) / math.sin(w)
    return np.degrees(np.arcsin(P[:, 2])), np.degrees(np.arctan2(P[:, 1], P[:, 0]))


fig, (ax, bx) = plt.subplots(1, 2, figsize=(15, 7.6), gridspec_kw=dict(width_ratios=[1, 1.25]))
ax.set_aspect("equal"); ax.axis("off")
N_ = 600; gx, gy = np.meshgrid(np.linspace(-1, 1, N_), np.linspace(1, -1, N_)); rho = np.hypot(gx, gy); vis = rho < 1
cz = np.sqrt(np.clip(1 - rho ** 2, 0, 1))
la_g = np.degrees(np.arcsin(cz * np.sin(p0) + gy * np.cos(p0)))
lo_g = (np.degrees(l0 + np.arctan2(gx, cz * np.cos(p0) - gy * np.sin(p0))) + 180) % 360 - 180
pts = np.column_stack([lo_g[vis], la_g[vis]]); land = np.zeros(len(pts), bool)
for poly in LANDP:
    land |= MPath(np.array(poly)).contains_points(pts)
rgb = np.ones((N_, N_, 4)); rgb[..., 3] = 0
rgb[vis] = np.where(land[:, None], (0.85, 0.79, 0.60, 1), (0.12, 0.44, 0.65, 1))
ax.imshow(rgb, extent=(-1, 1, -1, 1), zorder=1)
for la in range(-75, 90, 15):
    lo = np.linspace(-180, 180, 361); x, y, c = ortho(np.full_like(lo, la), lo); ax.plot(np.where(c > 0, x, np.nan), y, color="w", lw=0.4, alpha=0.45)
for lo in range(-180, 180, 30):
    la = np.linspace(-90, 90, 181); x, y, c = ortho(la, np.full_like(la, lo)); ax.plot(np.where(c > 0, x, np.nan), y, color="w", lw=0.4, alpha=0.45)
RED = "#e8402a"
for i, j in itertools.combinations(PTS, 2):
    la, lo = arc(PTS[i], PTS[j]); x, y, c = ortho(la, lo)
    ax.plot(np.where(c > 0, x, np.nan), np.where(c > 0, y, np.nan), color=RED, lw=2.6, zorder=3)
    ax.plot(np.where(c <= 0, x, np.nan), np.where(c <= 0, y, np.nan), color=RED, lw=1.4, ls=(0, (3, 3)), alpha=0.6, zorder=2)
for k, (la, lo) in PTS.items():
    x, y, c = ortho(la, lo)
    ax.plot(x, y, "o", ms=13 if c > 0 else 10, mfc="#ffd700" if c > 0 else "none", mec="k", mew=1.8, zorder=4)
    ax.text(x + 0.05, y + 0.04, k + ("" if c > 0 else " (far side)"), fontsize=13, weight="bold", color="k" if c > 0 else "#333",
            zorder=5, bbox=dict(fc="w", ec="none", alpha=0.75, pad=1))
ax.set_xlim(-1.08, 1.08); ax.set_ylim(-1.08, 1.12)
ax.set_title(f"Globe: all six distances {D0:,.1f} km\n(solid: near side; dashed: far side; D is behind the centre)", fontsize=12)

img = Image.open(DOSS / "sources" / "website" / "assets" / "normal_68f2fe07a5751.jpg").convert("RGB")
K = G["km_per_px"]; CX, CY = G["centre_px"]
XY = {k: proj(*v) for k, v in PTS.items()}
PX = {k: (CX + x / K, CY - y / K) for k, (x, y) in XY.items()}
bx.imshow(img); bx.axis("off")
xs = [p[0] for p in PX.values()]; ys = [p[1] for p in PX.values()]; m = 250
bx.set_xlim(max(0, min(xs) - m), min(img.width, max(xs) + m)); bx.set_ylim(min(img.height, max(ys) + m), max(0, min(ys) - m))
for i, j in itertools.combinations(PTS, 2):
    (x1, y1), (x2, y2) = PX[i], PX[j]
    bx.plot([x1, x2], [y1, y2], color=RED, lw=2.6, zorder=3)
    s = sheet(PTS[i], PTS[j])
    bx.text((x1 + x2) / 2, (y1 + y2) / 2, f"{s:,.0f} km", fontsize=11, weight="bold", color=RED, ha="center", va="center",
            zorder=5, bbox=dict(fc="w", ec=RED, lw=1, alpha=0.9, pad=2))
for k, (x, y) in PX.items():
    bx.plot(x, y, "o", ms=13, mfc="#ffd700", mec="k", mew=1.8, zorder=4)
    bx.text(x + 40, y - 40, k, fontsize=13, weight="bold", zorder=5, bbox=dict(fc="w", ec="none", alpha=0.8, pad=1))
bx.set_title(f"Presenter's sheet: the same four places, {out['sheet_min_km']:,.0f} to {out['sheet_max_km']:,.0f} km", fontsize=12)
fig.tight_layout()
fig.savefig(HERE / "figs" / "c6_four_points.png", dpi=150, bbox_inches="tight")
print(json.dumps({k: v for k, v in out.items() if k != "pairs"}, indent=1))
