"""KML of the stations, the angle-excess triangles and the VLBI baselines used on the Australia-Africa page."""
import json, math, os, shutil
from xml.sax.saxutils import escape
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EX = json.load(open(os.path.join(H, "data/test5_excess.json")))
VL = json.load(open(os.path.join(H, "data/test6_vlbi.json")))
NAMES = {"aus_gnss": "Australia, GNSS: Darwin, Perth, Sydney", "afr_gnss": "Africa, GNSS: Rabat, Djibouti, Sutherland",
         "aus_small": "Australia, GNSS (small): Alice Springs, Ceduna, Yarragadee", "afr_small": "Africa, GNSS (small): Libreville, Lusaka, Windhoek",
         "aus_vlbi": "Australia, VLBI: Katherine, Yarragadee, Hobart"}
COL = {"aus_gnss": "ff28c4ff", "afr_gnss": "ff5fb0ff", "aus_small": "ff80e0ff", "afr_small": "ff9fd0ff", "aus_vlbi": "ff5ae08a"}


def gc_points(a, b, n=64):
    """Points along the great circle from a to b (lat, lon in degrees)."""
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    v1 = (math.cos(la1) * math.cos(lo1), math.cos(la1) * math.sin(lo1), math.sin(la1))
    v2 = (math.cos(la2) * math.cos(lo2), math.cos(la2) * math.sin(lo2), math.sin(la2))
    d = math.acos(max(-1, min(1, sum(p * q for p, q in zip(v1, v2)))))
    out = []
    for i in range(n + 1):
        t = i / n
        s1, s2 = (math.sin((1 - t) * d) / math.sin(d), math.sin(t * d) / math.sin(d)) if d else (1, 0)
        x, y, z = (s1 * p + s2 * q for p, q in zip(v1, v2))
        out.append((math.degrees(math.atan2(y, x)), math.degrees(math.atan2(z, math.hypot(x, y)))))
    return out


def coords(pts):
    return " ".join(f"{lo:.6f},{la:.6f},0" for lo, la in pts)


pm = []
seen = {}
for k, t in EX.items():
    for n, la, lo in zip(t["vertices"], t["lat"], t["lon"]):
        seen[n] = (la, lo)
for n, s in VL["stations"].items():
    seen[n] = (s["lat"], s["lon"])
for n, (la, lo) in sorted(seen.items()):
    kind = "VLBI antenna" if n in VL["stations"] else "GNSS station"
    pm.append(f"<Placemark><name>{n}</name><description>{kind}, {la:.4f}, {lo:.4f}</description><styleUrl>#st</styleUrl>"
              f"<Point><coordinates>{lo:.6f},{la:.6f},0</coordinates></Point></Placemark>")
tri = []
for k, t in EX.items():
    v = list(zip(t["lat"], t["lon"]))
    ring = []
    for i in range(3):
        ring += gc_points(v[i], v[(i + 1) % 3])[:-1]
    ring.append(ring[0])
    desc = (f"Angles {', '.join(f'{a:.3f}°' for a in t['angles'])}; sum {t['sum']:.3f}° (flat sheet: 180°); "
            f"excess {t['excess_deg']:.3f}°; area {t['area_km2']:,.0f} km²; R from excess {t['R_km']:,.0f} km. "
            f"Sides {', '.join(f'{s:,.1f} km' for s in t.get('sides_km', []))}.")
    tri.append(f"<Placemark><name>{escape(NAMES.get(k, k))}</name><description>{escape(desc)}</description>"
               f"<Style><LineStyle><color>{COL.get(k, 'ffffffff')}</color><width>3</width></LineStyle><PolyStyle><color>33{COL.get(k, 'ffffff')[2:]}</color></PolyStyle></Style>"
               f"<Polygon><tessellate>1</tessellate><outerBoundaryIs><LinearRing><coordinates>{coords(ring)}</coordinates></LinearRing></outerBoundaryIs></Polygon></Placemark>")
bl = []
for k, b in VL["baselines"].items():
    if b["a"] not in VL["stations"] or b["b"] not in VL["stations"] or b.get("median_km", 0) < 1:
        continue
    A, B = VL["stations"][b["a"]], VL["stations"][b["b"]]
    desc = (f"VLBI baseline (straight-line chord), median {b['median_km']:,.3f} km over {b['n']} sessions {b['first']:.1f}-{b['last']:.1f}"
            + (f"; presenter's sheet {b['sheet_km']:,.0f} km" if "sheet_km" in b else ""))
    bl.append(f"<Placemark><name>{b['a']}–{b['b']}</name><description>{escape(desc)}</description><styleUrl>#bl</styleUrl>"
              f"<LineString><tessellate>1</tessellate><coordinates>{coords(gc_points((A['lat'], A['lon']), (B['lat'], B['lon'])))}</coordinates></LineString></Placemark>")
kml = f"""<?xml version="1.0" encoding="UTF-8"?>
<kml xmlns="http://www.opengis.net/kml/2.2"><Document><name>Australia and Africa: stations, angle-excess triangles, VLBI baselines</name>
<Style id="st"><IconStyle><scale>0.9</scale><Icon><href>http://maps.google.com/mapfiles/kml/shapes/placemark_circle.png</href></Icon></IconStyle></Style>
<Style id="bl"><LineStyle><color>ffff7ad9</color><width>2</width></LineStyle></Style>
<Folder><name>Stations</name>{''.join(pm)}</Folder>
<Folder><name>Angle-excess triangles</name>{''.join(tri)}</Folder>
<Folder><name>VLBI baselines</name>{''.join(bl)}</Folder>
</Document></kml>"""
out = os.path.join(H, "australia_africa_stations_triangles.kml")
open(out, "w").write(kml)
dl = os.path.expanduser("~/Downloads/kml/dual_pole")
os.makedirs(dl, exist_ok=True)
shutil.copy(out, dl)
print(out, len(pm), "stations,", len(tri), "triangles,", len(bl), "baselines")
