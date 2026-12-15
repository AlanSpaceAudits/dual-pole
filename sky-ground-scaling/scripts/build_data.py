"""Build data/sky.js (stars, navigational stars, constellation lines) and data/eclipses.js (Besselian elements).

Usage: python3 build_data.py HIPPARCOS_TDAT_GZ STELLARIUM_MODERN_INDEX_JSON BSC5_CSV NASA_HTML_DIR
  HIPPARCOS_TDAT_GZ   heasarc_hipparcos.tdat.gz (HEASARC copy of the Hipparcos main catalogue, ESA 1997)
  STELLARIUM_MODERN_INDEX_JSON  skycultures/modern/index.json from Stellarium (CC BY-SA 4.0)
  BSC5_CSV            ../apps/star-trails/data/bsc5_v55.csv (Bayer names, used only to check the HIP numbers)
  NASA_HTML_DIR       saved NASA pages SE<date>T_bes.html and SE<date>T_path.html (Espenak, NASA GSFC)
"""
import gzip, html, json, math, re, sys, glob, os
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data"
hip_gz, stel_json, bsc_csv, nasa_dir = sys.argv[1:5]

# The 57 navigational stars of the Nautical Almanac, and Polaris
NAV = {13847: "Acamar", 7588: "Achernar", 60718: "Acrux", 33579: "Adhara", 21421: "Aldebaran", 62956: "Alioth",
       67301: "Alkaid", 109268: "Al Na'ir", 26311: "Alnilam", 46390: "Alphard", 76267: "Alphecca", 677: "Alpheratz",
       97649: "Altair", 2081: "Ankaa", 80763: "Antares", 69673: "Arcturus", 82273: "Atria", 41037: "Avior",
       25336: "Bellatrix", 27989: "Betelgeuse", 30438: "Canopus", 24608: "Capella", 102098: "Deneb", 57632: "Denebola",
       3419: "Diphda", 54061: "Dubhe", 25428: "Elnath", 87833: "Eltanin", 107315: "Enif", 113368: "Fomalhaut",
       61084: "Gacrux", 59803: "Gienah", 68702: "Hadar", 9884: "Hamal", 90185: "Kaus Australis", 72607: "Kochab",
       113963: "Markab", 14135: "Menkar", 68933: "Menkent", 45238: "Miaplacidus", 15863: "Mirfak", 92855: "Nunki",
       100751: "Peacock", 37826: "Pollux", 37279: "Procyon", 86032: "Rasalhague", 49669: "Regulus", 24436: "Rigel",
       71683: "Rigil Kentaurus", 84012: "Sabik", 3179: "Schedar", 85927: "Shaula", 32349: "Sirius", 65474: "Spica",
       44816: "Suhail", 91262: "Vega", 72622: "Zubenelgenubi", 11767: "Polaris"}
BAYER = {"Acamar": "The1 Eri", "Achernar": "Alp Eri", "Acrux": "Alp1Cru", "Adhara": "Eps CMa", "Aldebaran": "Alp Tau",
         "Alioth": "Eps UMa", "Alkaid": "Eta UMa", "Al Na'ir": "Alp Gru", "Alnilam": "Eps Ori", "Alphard": "Alp Hya",
         "Alphecca": "Alp CrB", "Alpheratz": "Alp And", "Altair": "Alp Aql", "Ankaa": "Alp Phe", "Antares": "Alp Sco",
         "Arcturus": "Alp Boo", "Atria": "Alp TrA", "Avior": "Eps Car", "Bellatrix": "Gam Ori", "Betelgeuse": "Alp Ori",
         "Canopus": "Alp Car", "Capella": "Alp Aur", "Deneb": "Alp Cyg", "Denebola": "Bet Leo", "Diphda": "Bet Cet",
         "Dubhe": "Alp UMa", "Elnath": "Bet Tau", "Eltanin": "Gam Dra", "Enif": "Eps Peg", "Fomalhaut": "Alp PsA",
         "Gacrux": "Gam Cru", "Gienah": "Gam Crv", "Hadar": "Bet Cen", "Hamal": "Alp Ari", "Kaus Australis": "Eps Sgr",
         "Kochab": "Bet UMi", "Markab": "Alp Peg", "Menkar": "Alp Cet", "Menkent": "The Cen", "Miaplacidus": "Bet Car",
         "Mirfak": "Alp Per", "Nunki": "Sig Sgr", "Peacock": "Alp Pav", "Pollux": "Bet Gem", "Procyon": "Alp CMi",
         "Rasalhague": "Alp Oph", "Regulus": "Alp Leo", "Rigel": "Bet Ori", "Rigil Kentaurus": "Alp1Cen", "Sabik": "Eta Oph",
         "Schedar": "Alp Cas", "Shaula": "Lam Sco", "Sirius": "Alp CMa", "Spica": "Alp Vir", "Suhail": "Lam Vel",
         "Vega": "Alp Lyr", "Zubenelgenubi": "Alp2 Lib", "Polaris": "Alp UMi"}

# ---- Hipparcos: HIP, RA/Dec (ICRS, epoch J1991.25), proper motions (mas/yr, pmRA includes cos dec), V
rows = {}
with gzip.open(hip_gz, "rt", encoding="latin-1") as f:
    names = None
    for line in f:
        if line.startswith("line[1]"): names = line.split("=", 1)[1].split()
        if line.startswith("<DATA>"): break
    ix = {n: names.index(n) for n in ("hip_number", "ra_deg", "dec_deg", "pm_ra", "pm_dec", "vmag")}
    for line in f:
        if line.startswith("<END>"): break
        p = line.rstrip("\n").split("|")
        try:
            hip = int(p[ix["hip_number"]]); ra = float(p[ix["ra_deg"]]); de = float(p[ix["dec_deg"]]); v = float(p[ix["vmag"]])
        except ValueError:
            continue
        pmr = float(p[ix["pm_ra"]] or 0); pmd = float(p[ix["pm_dec"]] or 0)
        rows[hip] = (ra, de, pmr, pmd, v)

stel = json.load(open(stel_json))
line_hips = set()
lines = []
for c in stel["constellations"]:
    for poly in c["lines"]:
        pts = [h for h in poly if isinstance(h, int)]
        line_hips.update(pts)
        lines += [(a, b) for a, b in zip(pts, pts[1:])]

keep = sorted(h for h, r in rows.items() if r[4] <= 5.5 or h in line_hips or h in NAV)
missing = [h for h in line_hips | set(NAV) if h not in rows]
assert not [h for h in NAV if h not in rows], "nav star missing"
idx = {h: i for i, h in enumerate(keep)}
segs = [(idx[a], idx[b]) for a, b in lines if a in idx and b in idx]

# ---- check every navigational HIP against the Bright Star Catalogue name at the same place (within 0.05 deg at J2000)
bsc = [l.strip().split(",") for l in open(bsc_csv) if l[0].isdigit()]
def j2000(h):
    ra, de, pmr, pmd, _ = rows[h]; dt = 2000.0 - 1991.25
    return ra + pmr / 3.6e6 * dt / math.cos(math.radians(de)), de + pmd / 3.6e6 * dt
bad = []
for h, nm in NAV.items():
    ra, de = j2000(h)
    best = min(bsc, key=lambda b: (float(b[1]) - ra) ** 2 * math.cos(math.radians(de)) ** 2 + (float(b[2]) - de) ** 2)
    sep = math.hypot((float(best[1]) - ra) * math.cos(math.radians(de)), float(best[2]) - de)
    if sep > 0.05 or re.sub(r"[\d ]", "", best[6]) != re.sub(r"[\d ]", "", BAYER[nm]):   # components of close pairs (Alp1/Alp2) ignored
        bad.append((nm, h, best[6], round(sep, 4)))
print("nav stars checked against BSC5 Bayer names:", len(NAV), "mismatches:", bad)
assert not bad

with open(OUT / "sky.js", "w") as f:
    f.write("// Stars: Hipparcos main catalogue (ESA, 1997; HEASARC copy), V <= 5.5 plus every constellation-line star.\n")
    f.write("// Each star: [HIP, RA deg, Dec deg (ICRS, epoch J1991.25), pmRA*cos(Dec) mas/yr, pmDec mas/yr, V mag].\n")
    f.write("// Constellation lines: Stellarium 'modern' sky culture (CC BY-SA 4.0), as pairs of indices into STARS.\n")
    f.write("// NAV: the 57 navigational stars of the Nautical Almanac and Polaris, HIP -> name.\n")
    f.write("window.STARS=" + json.dumps([[h, round(rows[h][0], 6), round(rows[h][1], 6), rows[h][2], rows[h][3], rows[h][4]] for h in keep], separators=(",", ":")) + ";\n")
    f.write("window.CLINES=" + json.dumps(segs, separators=(",", ":")) + ";\n")
    f.write("window.NAV=" + json.dumps({str(h): n for h, n in sorted(NAV.items(), key=lambda kv: kv[1])}, separators=(",", ":")) + ";\n")
print("stars", len(keep), "line segments", len(segs), "line stars missing from Hipparcos", len(missing))

# ---- Besselian elements and path tables (NASA GSFC, Espenak)
def txt(p): return html.unescape(re.sub(r"<[^>]*>", "", open(p, encoding="latin-1").read()))
ecl, paths = {}, {}
for p in sorted(glob.glob(os.path.join(nasa_dir, "SE*T_bes.html"))):
    t = txt(p)
    hd = re.search(r"Polynomial Besselian Elements for:\s+(\d{4} \w{3} \d\d)\s+([\d:.]+) TDT", t)
    body = t[t.index("Polynomial Besselian"):]
    r = {n: [float(v) for v in re.search(rf"^\s+{n}\s+(.*)$", body, re.M).group(1).split()] for n in range(4)}
    hh, mm, ss = hd.group(2).split(":")
    key = hd.group(1)
    ecl[key] = dict(key=key, t0=int(hh) + int(mm) / 60 + float(ss) / 3600,
                    x=[r[n][0] for n in range(4)], y=[r[n][1] for n in range(4)],
                    d=[r[n][2] for n in range(3)], l1=[r[n][3] for n in range(3)], l2=[r[n][4] for n in range(3)],
                    mu=[r[0][5], r[1][5]] + ([r[2][5]] if len(r[2]) > 5 else []),
                    tanf1=float(re.search(r"Tan \S+1 = ([\d.]+)", t).group(1)),
                    tanf2=float(re.search(r"Tan \S+2 = ([\d.]+)", t).group(1)),
                    dT=float(re.search(r"T =\s+([\d.]+) s", t).group(1)),
                    greatest=re.search(r"Greatest Eclipse:\s+\(=([\d:.]+) UT\)", t).group(1))
    # path table: central line every minute (UT), latitude, longitude (deg, east +), path width km, central duration s
    pt = txt(p.replace("_bes.html", "_path.html"))
    rowsp = []
    dm = lambda d, m, h: (int(d) + float(m) / 60) * (1 if h in "NE" else -1)
    for m in re.finditer(r"^\s(\d\d):(\d\d)\s+\d\d \d\d\.\d[NS] \d{3} \d\d\.\d[EW]\s+\d\d \d\d\.\d[NS] \d{3} \d\d\.\d[EW]\s+(\d\d) (\d\d\.\d)([NS]) (\d{3}) (\d\d\.\d)([EW])\s+[\d.]+\s+\d+\s+[-\d]+\s+(\d+)\s+(\d\d)m(\d\d\.\d)s", pt, re.M):
        g = m.groups()
        rowsp.append([int(g[0]) + int(g[1]) / 60, round(dm(g[2], g[3], g[4]), 4), round(dm(g[5], g[6], g[7]), 4), int(g[8]), int(g[9]) * 60 + float(g[10])])
    paths[key] = rowsp
    print(key, "t0", ecl[key]["t0"], "dT", ecl[key]["dT"], "path rows", len(rowsp))

with open(OUT / "eclipses.js", "w") as f:
    f.write("// Besselian elements: Espenak, F., NASA GSFC eclipse web site (SEbeselm pages). t0 in TDT hours; x, y, l1, l2 in Earth radii; d, mu in degrees.\n")
    f.write("window.BESSEL=" + json.dumps(ecl, separators=(",", ":")) + ";\n")
json.dump(paths, open(OUT / "nasa_path_tables.json", "w"), separators=(",", ":"))
