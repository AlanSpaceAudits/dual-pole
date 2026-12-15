"""Writes data/stars.js from the Yale Bright Star Catalogue copy in apps/star-trails/data/bsc5_v55.csv (stars to V 5.5):
[ra_deg, dec_deg, vmag, hr] per star, J2000 positions as in the file. Run with: python3 -I scripts/build_stars.py"""
import csv, json, pathlib
HERE = pathlib.Path(__file__).resolve().parent.parent
SRC = HERE.parent / "apps" / "star-trails" / "data" / "bsc5_v55.csv"
rows = [r for r in csv.reader(l for l in open(SRC) if not l.startswith("#"))]
out = [[round(float(r[1]), 3), round(float(r[2]), 3), float(r[5]), int(r[0])] for r in rows]
(HERE / "data" / "stars.js").write_text("// Yale Bright Star Catalogue, 5th rev. (Hoffleit & Warren 1991), CDS V/50, stars to V 5.5: [ra_deg, dec_deg, vmag, hr], J2000\nwindow.STARS=" + json.dumps(out, separators=(",", ":")) + ";\n")
print(len(out), "stars")
