"""Land for the pair explorer: Natural Earth 1:10m admin-0 countries plus 1:10m minor islands (public domain, naturalearthdata.com).
Each outer ring gets a hover label "island, country": island from the Natural Earth geography region polygons (Island / Island group)
that contain the ring's centre, country from the admin-0 polygon (or the nearest one for minor islands).
Rings over 150 points are thinned (Douglas-Peucker, 0.01 deg; a closed ring is split at its farthest point from the start, so the two halves are thinned separately). Coordinates are stored as integer deltas of 0.001 deg.
Reads the Natural Earth GeoJSON files from the folder given as the first argument; writes ../data/land.json."""
import json, math, os, sys
NE = sys.argv[1]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "land.json")
ld = lambda n: json.load(open(f"{NE}/{n}.geojson"))["features"]


def outer_rings(geom):
    if geom["type"] == "Polygon":
        return [geom["coordinates"][0]]
    return [p[0] for p in geom["coordinates"]]


def dp(pts, tol):
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True; st = [(0, len(pts) - 1)]
    while st:
        a, b = st.pop(); (x1, y1), (x2, y2) = pts[a][:2], pts[b][:2]; L = math.hypot(x2 - x1, y2 - y1) or 1e-12; best, bi = -1, -1
        for i in range(a + 1, b):
            d = abs((x2 - x1) * (y1 - pts[i][1]) - (x1 - pts[i][0]) * (y2 - y1)) / L
            if d > best:
                best, bi = d, i
        if best > tol:
            keep[bi] = True; st += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


def inside(pt, ring):
    x, y = pt; c = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def centre(r):
    xs = [p[0] for p in r]; ys = [p[1] for p in r]
    return [(min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2]


def bbox(r):
    xs = [p[0] for p in r]; ys = [p[1] for p in r]
    return min(xs), min(ys), max(xs), max(ys)


isl = []
for f in ld("ne_10m_geography_regions_polys"):
    if f["properties"]["FEATURECLA"] in ("Island", "Island group") and not f["properties"]["NAME"].isupper():
        for r in outer_rings(f["geometry"]):
            r = [p[:2] for p in r]; isl.append((f["properties"]["NAME"], bbox(r), r, f["properties"]["FEATURECLA"]))
isl.sort(key=lambda q: q[3] == "Island group")  # a single island before its group
countries, rings = [], []
for f in ld("ne_10m_admin_0_countries"):
    p = f["properties"]; nm, sov = p["ADMIN"], p["SOVEREIGNT"]
    for r in outer_rings(f["geometry"]):
        rings.append([[q[0], q[1]] for q in r]); countries.append((nm, sov)); 
cent = [centre(r) for r in rings]
for f in ld("ne_10m_minor_islands"):
    for r in outer_rings(f["geometry"]):
        c = centre(r)
        j = min(range(len(cent)), key=lambda k: (cent[k][1] - c[1]) ** 2 + (((cent[k][0] - c[0] + 180) % 360 - 180) * math.cos(math.radians(c[1]))) ** 2)
        rings.append([[q[0], q[1]] for q in r]); countries.append(countries[j])
out = []
for r, (nm, sov) in zip(rings, countries):
    c = centre(r); name = None
    for n, (x0, y0, x1, y1), pr, _ in isl:
        if x0 <= c[0] <= x1 and y0 <= c[1] <= y1 and inside(c, pr):
            name = n; break
    country = sov if (name == nm or nm in ("Guam",)) and sov != nm else nm
    label = f"{name}, {country}" if name and name != country else (f"{nm}, {sov}" if nm != sov else nm)
    if len(r) > 150:
        x0, y0 = r[0]; k = max(range(len(r)), key=lambda i: (r[i][0] - x0) ** 2 + (r[i][1] - y0) ** 2)
        r = dp(r[:k + 1], 0.01)[:-1] + dp(r[k:], 0.01)
    q = [[round(x * 1000), round(y * 1000)] for x, y in r]
    enc = [q[0][0], q[0][1]]
    for a, b in zip(q, q[1:]):
        if a != b:
            enc += [b[0] - a[0], b[1] - a[1]]
    if len(enc) >= 6:
        out.append([label, enc])
names = sorted({l for l, _ in out})
json.dump(dict(credit="Made with Natural Earth. Free vector and raster map data @ naturalearthdata.com.", names=names,
               rings=[[names.index(l), e] for l, e in out]), open(OUT, "w"), separators=(",", ":"))
print(len(out), "rings", round(os.path.getsize(OUT) / 1e6, 2), "MB")
for l in names:
    if any(k in l for k in ("Guam", "Tarawa", "Nauru", "Funafuti", "Majuro", "Kiribati", "Tuvalu", "Marshall")):
        print(" ", l)
