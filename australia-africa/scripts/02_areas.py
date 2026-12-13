"""Test 1: areas and distance multiples on the presenter's sheet.
Outlines: Natural Earth 1:10m admin-0 countries. Australia = mainland + Tasmania polygons of 'Australia'.
Africa = union of the countries with CONTINENT 'Africa', largest polygon (the continent; islands dropped), Sinai cut off along
the Suez Canal and the Gulf of Suez. Areas on the ellipsoid: pyproj Geod (WGS84). Sheet: doris_sim presenter_proj.proj,
edges densified to 0.05 deg; Africa is split at the equator and each half drawn on its own lobe of the sheet.
Stations: NGL IGS20 daily positions, mean of each station's last year. Writes ../data/test1_areas.json, ../figs/t1_*.png."""
import io, itertools, zipfile
import numpy as np, shapefile
from shapely.geometry import shape, Polygon, MultiPolygon, box, LineString
from shapely.ops import unary_union
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from common import *

z = zipfile.ZipFile(os.path.join(RAW, "ne", "ne_10m_admin_0_countries.zip"))
nm = [n for n in z.namelist() if n.endswith(".shp")][0][:-4]
r = shapefile.Reader(shp=io.BytesIO(z.read(nm + ".shp")), dbf=io.BytesIO(z.read(nm + ".dbf")), shx=io.BytesIO(z.read(nm + ".shx")))
flds = [f[0] for f in r.fields[1:]]
recs = [(dict(zip(flds, sr.record)), shape(sr.shape.__geo_interface__)) for sr in r.iterShapeRecords()]


def parts(g):
    return list(g.geoms) if isinstance(g, MultiPolygon) else [g]


aus = next(g for a, g in recs if a["ADMIN"] == "Australia")
ap = sorted(parts(aus), key=lambda p: -p.area)
aus_main = Polygon(ap[0].exterior); tas = Polygon(next(p for p in ap if p.contains(shape({"type": "Point", "coordinates": (146.5, -42.0)}))).exterior)
afr_all = unary_union([g.buffer(0) for a, g in recs if a["CONTINENT"] == "Africa"])
afr_main = Polygon(sorted(parts(afr_all), key=lambda p: -p.area)[0].exterior)
SINAI_CUT = Polygon([(32.30, 31.8), (32.30, 31.27), (32.56, 29.95), (32.75, 29.50), (33.30, 28.60), (33.90, 27.90), (34.30, 27.60), (36.5, 27.6), (36.5, 31.8)])
afr = afr_main.difference(SINAI_CUT); afr = sorted(parts(afr), key=lambda p: -p.area)[0]
sinai = afr_main.intersection(SINAI_CUT)


def garea(p):
    return abs(GEOD.geometry_area_perimeter(p)[0]) / 1e6


A = dict(aus_main=garea(aus_main), tas=garea(tas), afr=garea(afr), sinai_cut=garea(sinai), afr_with_islands=sum(garea(p) for p in parts(afr_all)))
A["aus"] = A["aus_main"] + A["tas"]; A["ratio"] = A["afr"] / A["aus"]


def dens(coords, step=0.05):
    out = []
    for (x0, y0), (x1, y1) in zip(coords[:-1], coords[1:]):
        n = max(1, int(math.ceil(max(abs(x1 - x0), abs(y1 - y0)) / step)))
        for k in range(n):
            out.append((x0 + (x1 - x0) * k / n, y0 + (y1 - y0) * k / n))
    out.append(coords[-1]); return out


def to_sheet(poly, south=False):
    pts = dens(list(poly.exterior.coords))
    return np.array([proj(min(lat, -1e-7) if south else lat, lon) for lon, lat in pts]), np.array(pts)


def sheet_area(poly):
    """Area on the sheet; a polygon that crosses the equator is cut there and each half drawn on its own lobe."""
    out, halves = 0.0, []
    for south, clip in ((False, box(-180, 0, 180, 90)), (True, box(-180, -90, 180, 0))):
        for p in parts(poly.intersection(clip)):
            if p.area == 0:
                continue
            xy, ll = to_sheet(p, south); sp = Polygon(xy)
            halves.append(dict(xy=xy, ll=ll, south=south, valid=bool(sp.is_valid), area=shoelace(xy), globe=garea(p)))
            out += shoelace(xy)
    return out, halves


S = {}
for k, p in (("aus_main", aus_main), ("tas", tas), ("afr", afr)):
    S[k], S[k + "_halves"] = sheet_area(p)
S["aus"] = S["aus_main"] + S["tas"]; S["ratio"] = S["afr"] / S["aus"]
for k in ("aus_main", "tas", "afr"):
    for h in S[k + "_halves"]:
        print(k, "south" if h["south"] else "north", "sheet", round(h["area"]), "globe", round(h["globe"]), "valid", h["valid"])

# the equator tear on the coast of Africa (where the outline crosses 0 deg)
tear = []
for lon in (9.3, 42.5):
    n = np.array(proj(1e-6, lon)); s = np.array(proj(-1e-6, lon)); tear.append(dict(lon=lon, km=float(np.hypot(*(n - s)))))

# grid coverage: every outline point inside the digitised grid (lat -90..90, all lon) and inside the scanned sheet
W, H = 4608, 3456; KP = GRID["km_per_px"]; CX, CY = GRID["centre_px"] if any(GRID["centre_px"]) else (2258.0, 1649.0)
xr = ((0 - 2258.0) * KP, (W - 2258.0) * KP); yr = ((1649.0 - H) * KP, 1649.0 * KP)
cov = {}
for k in ("aus_main", "tas", "afr"):
    allxy = np.vstack([h["xy"] for h in S[k + "_halves"]]); allll = np.vstack([h["ll"] for h in S[k + "_halves"]])
    out = (allxy[:, 0] < xr[0]) | (allxy[:, 0] > xr[1]) | (allxy[:, 1] < yr[0]) | (allxy[:, 1] > yr[1])
    cov[k] = dict(points=int(len(allxy)), outside_scan=int(out.sum()),
                  outside_lonlat=[[float(a), float(b)] for a, b in allll[out][:: max(1, int(out.sum() // 20) or 1)]],
                  sheet_x=[float(allxy[:, 0].min()), float(allxy[:, 0].max())], sheet_y=[float(allxy[:, 1].min()), float(allxy[:, 1].max())])
print("coverage", {k: (v["points"], v["outside_scan"]) for k, v in cov.items()}, "scan x", xr, "y", yr)

# widths: westmost and eastmost points of each outline (computed from Natural Earth)
def extremes(p):
    c = np.array(p.exterior.coords); w = c[c[:, 0].argmin()]; e = c[c[:, 0].argmax()]
    return dict(w=[float(w[1]), float(w[0])], e=[float(e[1]), float(e[0])])


WID = {}
for k, p in (("aus", aus_main), ("afr", afr)):
    x = extremes(p); x["globe_km"] = geo_km(x["w"], x["e"]); x["sheet_km"] = sheet_dist(x["w"], x["e"]); x["k"] = x["sheet_km"] / x["globe_km"]; WID[k] = x
print("widths", WID)

# station baselines and station polygons (NGL measured positions)
AU_POLY = ["DARW", "TOW2", "SYDN", "HOB2", "CEDU", "PERT", "KARR"]
AF_POLY = ["ALX2", "DJIG", "MAL2", "RBAY", "SUTH", "WIND", "NKLG", "YKRO", "DAKR", "RABT"]
AU = ["DARW", "KAT1", "KARR", "NNOR", "PERT", "YAR2", "CEDU", "ALIC", "HOB2", "STR1", "SYDN", "MCHL", "TOW2"]
AF = ["RABT", "DAKR", "YKRO", "NKLG", "WIND", "SUTH", "HRAO", "RBAY", "ZAMB", "MAL2", "MBAR", "ADIS", "DJIG", "ALX2"]
STN = {c: station(c) for c in AU + AF}


def pairs(codes):
    out = []
    for a, b in itertools.combinations(codes, 2):
        A_, B_ = STN[a], STN[b]; g = geo_km((A_["lat"], A_["lon"]), (B_["lat"], B_["lon"]))
        s = sheet_dist((A_["lat"], A_["lon"]), (B_["lat"], B_["lon"]))
        crosses = (A_["lat"] > 0) != (B_["lat"] > 0)
        out.append(dict(a=a, b=b, globe_km=g, sheet_km=s, k=s / g, crosses_equator=crosses))
    return out


PA, PF = pairs(AU), pairs(AF)
kstat = lambda P: dict(n=len(P), min=min(p["k"] for p in P), max=max(p["k"] for p in P), median=float(np.median([p["k"] for p in P])))
K = dict(aus=kstat(PA), afr=kstat(PF), afr_same_side=kstat([p for p in PF if not p["crosses_equator"]]))
print("k", K)


def poly_areas(codes, south_split=False):
    ll = [(STN[c]["lat"], STN[c]["lon"]) for c in codes]
    lons = [p[1] for p in ll] + [ll[0][1]]; lats = [p[0] for p in ll] + [ll[0][0]]
    ga = abs(GEOD.polygon_area_perimeter(lons, lats)[0]) / 1e6
    # sheet: the same polygon (geodesic edges densified) drawn on the sheet, split at the equator like the outline
    pts = []
    for (la0, lo0), (la1, lo1) in zip(ll, ll[1:] + ll[:1]):
        n = max(2, int(geo_km((la0, lo0), (la1, lo1)) / 20))
        mid = GEOD.npts(lo0, la0, lo1, la1, n)
        pts += [(lo0, la0)] + [(a, b) for a, b in mid]
    poly = Polygon(pts)
    sa, halves = sheet_area(poly)
    # straight lines on the sheet between the projected stations (as a ruler on his map would draw them)
    xy = np.array([proj(la, lo) for la, lo in ll])
    return dict(codes=codes, globe_km2=ga, sheet_km2=sa, sheet_straight_km2=shoelace(xy), ratio=sa / ga, ratio_straight=shoelace(xy) / ga)


PAU, PAF = poly_areas(AU_POLY), poly_areas(AF_POLY)
print("station polygons", PAU, PAF)

BOUNDS = {k: dict(zip(("lon_min", "lat_min", "lon_max", "lat_max"), map(float, p.bounds))) for k, p in (("aus_main", aus_main), ("tas", tas), ("afr", afr))}
out = dict(bounds=BOUNDS, globe=A, sheet={k: v for k, v in S.items() if not k.endswith("_halves")}, halves={k[:-7]: [dict(south=h["south"], area=h["area"], globe=h["globe"], valid=h["valid"]) for h in v] for k, v in S.items() if k.endswith("_halves")},
           tear=tear, coverage=cov, scan_extent_km=dict(x=xr, y=yr), widths=WID, k=K, pairs_aus=PA, pairs_afr=PF,
           stations={c: v for c, v in STN.items()}, poly_aus=PAU, poly_afr=PAF,
           ne_file="ne_10m_admin_0_countries.zip", ne_version=next((a.get("NE_VERSION") for a, g in recs if a.get("NE_VERSION")), None))
dump(out, "test1_areas.json")

# ---------------------------------------------------------------- figures
C = style()
fig, axs = plt.subplots(1, 2, figsize=(14, 6.6))
ax = axs[0]
for k, p, c in (("aus", aus_main, C[0]), ("tas", tas, C[0]), ("afr", afr, C[1])):
    # globe: equal-area view, km from a common sinusoidal projection so both continents share one scale
    x, y = np.array(dens(list(p.exterior.coords), 0.2)).T
    X = np.radians(x) * np.cos(np.radians(y)) * 6371; Y = np.radians(y) * 6371
    ax.fill(X / 1000, Y / 1000, color=c, alpha=.55, lw=1)
ax.set_aspect("equal"); ax.set_title(f"Globe (equal-area view): Africa {A['afr']/1e6:.2f} M km², Australia {A['aus']/1e6:.2f} M km²")
ax.set_xlabel("thousand km"); ax.set_ylabel("thousand km")
ax = axs[1]
for k, c in (("aus_main", C[0]), ("tas", C[0]), ("afr", C[1])):
    for h in S[k + "_halves"]:
        ax.fill(h["xy"][:, 0] / 1000, h["xy"][:, 1] / 1000, color=c, alpha=.55, lw=1)
ax.set_aspect("equal"); ax.set_title(f"Presenter's sheet: Africa {S['afr']/1e6:.2f} M km², Australia {S['aus']/1e6:.2f} M km²")
ax.set_xlabel("thousand km (sheet x)"); ax.set_ylabel("thousand km (sheet y)")
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t1_continents.png"), dpi=110); plt.close(fig)

# same scale side by side, each continent re-centred (sheet vs globe)
fig, axs = plt.subplots(1, 4, figsize=(16, 5.2), sharex=True, sharey=True)
def cen(X, Y):
    return X - (X.max() + X.min()) / 2, Y - (Y.max() + Y.min()) / 2
for i, (lab, key, p, c) in enumerate((("Australia, globe", "aus_main", aus_main, C[0]), ("Australia, his sheet", "aus_main", None, C[0]),
                                       ("Africa, globe", "afr", afr, C[1]), ("Africa, his sheet", "afr", None, C[1]))):
    ax = axs[i]
    if p is not None:
        x, y = np.array(dens(list(p.exterior.coords), 0.2)).T; lat0 = np.radians(np.mean(y))
        X, Y = np.radians(x - x.mean()) * np.cos(np.radians(y)) * 6371, np.radians(y) * 6371
        X, Y = cen(X, Y); ax.fill(X / 1000, Y / 1000, color=c, alpha=.6)
    else:
        allxy = np.vstack([h["xy"] for h in S[key + "_halves"]]); ox = (allxy[:, 0].max() + allxy[:, 0].min()) / 2; oy = (allxy[:, 1].max() + allxy[:, 1].min()) / 2
        for h in S[key + "_halves"]:
            ax.fill((h["xy"][:, 0] - ox) / 1000, (h["xy"][:, 1] - oy) / 1000, color=c, alpha=.6)
    ax.set_title(lab); ax.set_aspect("equal")
axs[0].set_ylabel("thousand km (same scale in all four)")
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t1_same_scale.png"), dpi=110, bbox_inches="tight"); plt.close(fig)

# area bars
fig, ax = plt.subplots(figsize=(9, 4.6))
lab = ["Australia\n(globe)", "Africa\n(globe)", "Australia\n(his sheet)", "Africa\n(his sheet)"]
val = [A["aus"], A["afr"], S["aus"], S["afr"]]
ax.bar(lab, np.array(val) / 1e6, color=[C[0], C[1], C[0], C[1]], alpha=.85)
for i, v in enumerate(val):
    ax.text(i, v / 1e6, f"{v/1e6:.2f}", ha="center", va="bottom")
ax.set_ylabel("million km²"); ax.set_title(f"Area ratio Africa ÷ Australia: globe {A['ratio']:.2f}, his sheet {S['ratio']:.2f}")
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t1_area_bars.png"), dpi=110); plt.close(fig)

# k spread
fig, ax = plt.subplots(figsize=(10, 4.8))
for i, (P, lab, c) in enumerate(((PA, "Australia, station pairs", C[0]), ([p for p in PF if not p["crosses_equator"]], "Africa, pairs on one side of the equator", C[1]),
                                 ([p for p in PF if p["crosses_equator"]], "Africa, pairs across the equator", C[3]))):
    ks = [p["k"] for p in P]
    ax.scatter(ks, np.full(len(ks), i) + np.random.default_rng(1).uniform(-.15, .15, len(ks)), s=14, color=c, alpha=.8)
ax.set_yticks([0, 1, 2]); ax.set_yticklabels(["Australia", "Africa, one side", "Africa, across 0°"])
ax.axvline(1, color="#888", lw=1, ls="--"); ax.set_xlabel("k = sheet distance ÷ measured distance")
ax.set_title("One fixed multiple? k for every pair of measured GNSS stations")
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t1_k_spread.png"), dpi=110); plt.close(fig)
print("areas", A, "sheet", {k: v for k, v in S.items() if not k.endswith("_halves")})
