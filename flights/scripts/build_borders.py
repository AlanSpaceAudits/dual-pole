"""Reads ne_10m_admin_0_boundary_lines_land.zip (Natural Earth 1:10m, version 5.1.0) and writes ../data/borders.json:
country boundary lines on land, simplified (Douglas-Peucker, 0.02 deg), coordinates in 1/1000 deg, delta-encoded
as in the land outlines (first point lon, lat; then differences).
Usage: python build_borders.py path/to/ne_10m_admin_0_boundary_lines_land.zip"""
import json, struct, sys, zipfile
from pathlib import Path

TOL = 0.02
z = zipfile.ZipFile(sys.argv[1])
shp = z.read("ne_10m_admin_0_boundary_lines_land.shp")


def dp(pts, tol):
    if len(pts) < 3:
        return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True; stack = [(0, len(pts) - 1)]
    while stack:
        a, b = stack.pop(); (x1, y1), (x2, y2) = pts[a], pts[b]; dx, dy = x2 - x1, y2 - y1; n = (dx * dx + dy * dy) ** .5
        best, bi = -1, -1
        for i in range(a + 1, b):
            x, y = pts[i]
            d = abs(dy * (x - x1) - dx * (y - y1)) / n if n else ((x - x1) ** 2 + (y - y1) ** 2) ** .5
            if d > best: best, bi = d, i
        if best > tol:
            keep[bi] = True; stack += [(a, bi), (bi, b)]
    return [p for p, k in zip(pts, keep) if k]


lines, pos, npts = [], 100, 0
while pos < len(shp):
    _, clen = struct.unpack(">ii", shp[pos:pos + 8]); rec = shp[pos + 8:pos + 8 + clen * 2]; pos += 8 + clen * 2
    st = struct.unpack("<i", rec[:4])[0]
    if st not in (3, 13, 23):
        continue
    nparts, n = struct.unpack("<ii", rec[36:44]); parts = list(struct.unpack(f"<{nparts}i", rec[44:44 + 4 * nparts])) + [n]
    off = 44 + 4 * nparts; xy = struct.unpack(f"<{2 * n}d", rec[off:off + 16 * n])
    P = [(xy[2 * i], xy[2 * i + 1]) for i in range(n)]
    for a, b in zip(parts[:-1], parts[1:]):
        s = dp(P[a:b], TOL)
        q = [(round(x * 1000), round(y * 1000)) for x, y in s]
        e = [q[0][0], q[0][1]]
        for (x0, y0), (x1, y1) in zip(q[:-1], q[1:]):
            e += [x1 - x0, y1 - y0]
        lines.append(e); npts += len(q)
out = Path(__file__).resolve().parent.parent / "data" / "borders.json"
json.dump(dict(credit="Made with Natural Earth. Free vector and raster map data @ naturalearthdata.com.",
               source="ne_10m_admin_0_boundary_lines_land 5.1.0", tolerance_deg=TOL, lines=lines), open(out, "w"), separators=(",", ":"))
print(out.name, len(lines), "lines", npts, "points", out.stat().st_size, "bytes")
