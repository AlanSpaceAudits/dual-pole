"""Data-source registry and source images for the magnetic globe page.
(a) Web page screenshots: headless chromium, viewport 1280x1000, no browser chrome, stored as WebP.
(b) Raw-data images: header and data lines rendered from the raw files in monospace, lines used highlighted.
Output: data/sources.json, data/src_img/*.webp
Usage: python 04_sources.py [--shots]   (--shots re-takes the web screenshots; otherwise existing ones are kept)"""
import glob, io, json, os, re, shutil, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CT = os.path.dirname(HERE); DOS = os.path.dirname(CT)
RAW = os.path.join(CT, "data", "raw", "intermagnet")
IMG = os.path.join(HERE, "data", "src_img"); os.makedirs(IMG, exist_ok=True)
CMP = json.load(open(os.path.join(CT, "data", "compass.json")))
WEB_ACC = "13 December 2026"   # web pages viewed and screenshotted
DATA_ACC = "11 December 2026"  # raw files downloaded
GIN = ("https://imag-data.bgs.ac.uk/GIN_V1/GINServices?Request=GetData&format=IAGA2002&observatoryIagaCode={code}"
       "&samplesPerDay=minute&publicationState=adj-or-rep&dataStartDate={date}&dataDuration=1&orientation=XYZF")
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"

# ---------------------------------------------------------------- raw files
def read_file(code):
    L = open(os.path.join(RAW, code + ".txt")).read().splitlines()
    hd = {l[:24].strip(): l[24:69].strip() for l in L if l.endswith("|") and not l.startswith(" #")}
    i0 = next(k for k, l in enumerate(L) if l.startswith("DATE"))
    used, excl = [], []
    for k in range(i0 + 1, len(L)):
        v = [float(x) for x in L[k].split()[3:7]]
        (used if all(abs(x) < 90000 for x in v[:3]) else excl).append(k)
    return L, hd, i0, used, excl


FILES = {o["code"]: read_file(o["code"]) for o in CMP}

INST = {  # "Source of Data" as written in the files -> institute
    "GSC": ("Geological Survey of Canada, Natural Resources Canada", "gsc"),
    "British Geological Survey (BGS)": ("British Geological Survey", "bgs"),
    "United States Geological Survey (USGS)": ("U.S. Geological Survey", "usgs"),
    "GA": ("Geoscience Australia", "ga"),
    "GNS Science, New Zealand": ("GNS Science", "gns"),
    "ESNZ": ("Earth Sciences New Zealand", "esnz"),
    "SSS": ("South African National Space Agency (SANSA), Space Science", "sansa"),
    "IGP": ("Instituto Geofísico del Perú", "igp"),
    "Japan Meteorological Agency": ("Japan Meteorological Agency, Kakioka Magnetic Observatory", "jma"),
    "IPGP (France)": ("Institut de Physique du Globe de Paris", "ipgp"),
    "DTU Space, Technical University of Denmark": ("DTU Space, Technical University of Denmark", "dtu"),
}

# ---------------------------------------------------------------- web sources: id -> (url, author, year, title, what it gives)
WEB = {
    "intermagnet": ("https://intermagnet.org/", "INTERMAGNET", "n.d.", "International Real-time Magnetic Observatory Network",
                    "The observatory network that sets the data standards and distributes the observatory data."),
    "im_download": ("https://intermagnet.org/data_download.html", "INTERMAGNET", "n.d.", "Data downloads and plots",
                    "The INTERMAGNET data portal page that lists the data access services."),
    "bgs_gin": ("https://imag-data.bgs.ac.uk/GIN_V1/", "British Geological Survey", "n.d.", "INTERMAGNET web services (Geomagnetic Information Node GIN_V1)",
                "The web service from which the 22 one-minute files were downloaded."),
    "techman_fluxgate": ("https://tech-man.intermagnet.org/stable/chapters/processdata/defdatacalc.html", "INTERMAGNET", "2026",
                         "Technical reference manual (Version 6.0.0), Section 5.8: Definitive data calculation based on most common orientations",
                         "Describes the sensor layout of fluxgate variometers (quoted in the sensor note)."),
    "techman_iaga2002": ("https://tech-man.intermagnet.org/stable/appendices/dataformats.html#the-12-mandatory-file-header-records", "INTERMAGNET", "2026",
                         "Technical reference manual (Version 6.0.0), Appendix: Data formats, IAGA-2002",
                         "Defines the IAGA-2002 file header fields, including Sensor Orientation and Digital Sampling."),
    "gsc": ("https://geomag.nrcan.gc.ca/index-en.php", "Natural Resources Canada, Geological Survey of Canada", "n.d.", "Geomagnetism Canada", "Institute: RES."),
    "bgs": ("https://geomag.bgs.ac.uk/", "British Geological Survey", "n.d.", "BGS Geomagnetism", "Institute: ASC, ESK, LER, PST."),
    "usgs": ("https://www.usgs.gov/programs/geomagnetism", "U.S. Geological Survey", "n.d.", "Geomagnetism Program", "Institute: BRW, FRD, GUA, HON."),
    "ga": ("https://geomagnetism.ga.gov.au/", "Geoscience Australia", "n.d.", "Geomagnetism", "Institute: CNB, CTA, KDU, MAW, MCQ."),
    "gns": ("https://www.gns.cri.nz/", "GNS Science", "n.d.", "Earth Sciences New Zealand | GNS Science | Te Pū Ao", "Institute: API, SBA."),
    "esnz": ("https://www.earthsciences.nz/", "Earth Sciences New Zealand", "n.d.", "Insight in every layer", "Institute: EYR."),
    "sansa": ("https://www.sansa.org.za/products-and-services/space-science/", "South African National Space Agency", "n.d.", "Space science", "Institute: HER."),
    "igp": ("https://www.gob.pe/igp", "Instituto Geofísico del Perú", "n.d.", "Instituto Geofísico del Perú (IGP)", "Institute: HUA."),
    "jma": ("https://www.kakioka-jma.go.jp/en/index.html", "Japan Meteorological Agency", "n.d.", "Kakioka Magnetic Observatory", "Institute: KAK."),
    "ipgp": ("https://www.ipgp.fr/", "Institut de Physique du Globe de Paris", "n.d.", "Institut de Physique du Globe de Paris", "Institute: PPT."),
    "dtu": ("https://www.space.dtu.dk/english", "DTU Space, Technical University of Denmark", "n.d.", "DTU Space", "Institute: THL."),
    "ncei_igrf": ("https://www.ncei.noaa.gov/products/international-geomagnetic-reference-field", "NOAA National Centers for Environmental Information", "n.d.",
                  "International Geomagnetic Reference Field (IGRF)", "IGRF-14 release page with the coefficient files and the IGRF-14 citation."),
    "igrf_file": ("https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt", "IAGA Division V, Working Group V-MOD", "2024",
                  "IGRF-14 Schmidt semi-normalised spherical harmonic coefficients, degree 1 to 13 [Data file igrf14coeffs.txt]",
                  "The coefficient file used for every IGRF-14 value on this page."),
    "natearth": ("https://www.naturalearthdata.com/downloads/110m-physical-vectors/110m-land/", "Natural Earth", "n.d.", "Land, 1:110m physical vectors [Data set]",
                 "Coastlines drawn on the globe and the sheet."),
}
OBS_PAGE = {"RES": "https://geomag.nrcan.gc.ca/obs/res-en.php",
            "BRW": "https://www.usgs.gov/programs/geomagnetism/science/barrow-brw",
            "FRD": "https://www.usgs.gov/programs/geomagnetism/science/fredericksburg-frd",
            "GUA": "https://www.usgs.gov/programs/geomagnetism/science/guam-gua",
            "HON": "https://www.usgs.gov/programs/geomagnetism/science/honolulu-hon",
            "LER": "https://geomag.bgs.ac.uk/operations/lerwick.html", "ESK": "https://geomag.bgs.ac.uk/operations/eskdale.html",
            "ASC": "https://geomag.bgs.ac.uk/operations/ascension.html", "PST": "https://geomag.bgs.ac.uk/operations/falklands.html"}


def shoot(url, out_webp, prof):
    """Screenshot of the rendered page (viewport only, no browser chrome). Returns True on success."""
    png = out_webp[:-5] + ".png"
    if "#" in url:  # headless --screenshot does not scroll to a fragment; load the page in a full-size frame that does
        wrap = os.path.join(prof, "frame.html")
        open(wrap, "w").write(f'<html><body style="margin:0"><iframe src="{url}" style="border:0;width:1280px;height:1000px"></iframe></body></html>')
        url = "fi" + "le://" + wrap
    try:
        subprocess.run(["nice", "-n", "19", "chromium", "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        f"--user-data-dir={prof}", "--window-size=1280,1000", "--virtual-time-budget=12000", f"--user-agent={UA}",
                        f"--screenshot={png}", url], capture_output=True, timeout=120)
    except subprocess.TimeoutExpired:
        return False
    if not os.path.exists(png) or os.path.getsize(png) < 5000:
        return False
    im = Image.open(png).convert("RGB"); os.remove(png)
    if len(im.resize((64, 50)).getcolors(4096) or range(4096)) < 4:  # blank page
        return False
    im.save(out_webp, "WEBP", quality=62, method=6)
    return True


# ---------------------------------------------------------------- raw-data image renderer
FONT = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSansMono.ttf", 13)
FONTB = ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf", 13)
BG = {"used": (212, 244, 222), "hdr": (219, 234, 252), "excl": (252, 226, 222), "plain": None, "skip": None, "title": None}
FG = {"skip": (110, 110, 110), "title": (20, 20, 20), "excl": (150, 30, 20)}


def render(rows, out, title):
    """rows: (line number or None, text, style). Writes WebP."""
    lh, cw = 17, FONT.getbbox("M")[2]
    allrows = [(None, t, "title") for t in title] + [(None, "", "plain")] + rows
    ncol = max(len(t) + (7 if n is not None or s in ("used", "hdr", "excl", "plain") else 0) for n, t, s in allrows)
    w, h = 16 + cw * (ncol + 1), 12 + lh * len(allrows)
    im = Image.new("RGB", (w, h), (251, 251, 247)); d = ImageDraw.Draw(im)
    y = 6
    for n, t, s in allrows:
        if BG.get(s):
            d.rectangle([6, y - 1, w - 6, y + lh - 2], fill=BG[s])
        x = 10
        if s not in ("title", "skip"):
            d.text((x, y), f"{n:>5} " if n is not None else "      ", font=FONT, fill=(140, 140, 140)); x += cw * 7
        d.text((x, y), t, font=FONTB if s == "title" else FONT, fill=FG.get(s, (25, 25, 25)))
        y += lh
    im.save(out, "WEBP", quality=80, method=6)


HDR_USED = ("Source of Data", "Station Name", "IAGA Code", "Geodetic Latitude", "Geodetic Longitude", "Elevation", "Reported",
            "Sensor Orientation", "Digital Sampling", "Data Interval Type", "Data Type", "Publication Date")


def obs_rows(code):
    L, hd, i0, used, excl = FILES[code]
    rows = []
    for k in range(i0 + 1):
        lab = L[k][:24].strip()
        rows.append((k + 1, L[k], "hdr" if (lab in HDR_USED or k == i0) else "plain"))
    show = set(used[:6] + used[-6:])
    ex = set(excl)
    runs = []
    for k in excl:
        if runs and k == runs[-1][1] + 1: runs[-1][1] = k
        else: runs.append([k, k])
    for a, b in runs:
        show |= {a, b, a - 1, b + 1}
    show = sorted(k for k in show if i0 < k < len(L))
    prev = i0
    for k in show:
        gap = k - prev - 1
        if gap > 0:
            nu = sum(1 for q in range(prev + 1, k) if q not in ex); ne = gap - nu
            msg = f"   ... {gap} line{'s' if gap > 1 else ''} not shown (" + (f"line {k}" if gap == 1 else f"lines {prev + 2} to {k}") + "): " + (f"{nu} used" if nu else "") + (", " if nu and ne else "") + (f"{ne} not used (99999.00 = missing)" if ne else "")
            rows.append((None, msg, "skip"))
        rows.append((k + 1, L[k], "excl" if k in ex else "used")); prev = k
    return rows, used, excl


SRC = {"web": {}, "obs": {}, "inst": {}}
for o in CMP:
    c = o["code"]; L, hd, i0, used, excl = FILES[c]
    rows, used, excl = obs_rows(c)
    t = [f"{c}.txt  (IAGA-2002, one-minute values, {hd['Data Type']})",
         f"Used: {len(used)} data lines, file lines {used[0] + 1} to {used[-1] + 1}, {L[used[0]][:16]} to {L[used[-1]][11:16]} UTC; the page uses their day mean."
         + (f" Not used: {len(excl)} lines with 99999.00 (missing)." if excl else ""),
         "Green: data lines used.  Blue: header lines read.  Red: lines not used.  Grey: lines not shown (all lines are in the JSON file)."]
    render(rows, os.path.join(IMG, f"raw_obs_{c}.webp"), t)
    SRC["obs"][c] = dict(file=f"{c}.txt", url=GIN.format(code=c, date=o["date"]), page=OBS_PAGE.get(c), first_line=used[0] + 1, last_line=used[-1] + 1,
                         n_used=len(used), excluded_lines=[k + 1 for k in excl], header={k: hd[k] for k in HDR_USED if k in hd},
                         comments=[l[2:69].rstrip() for l in L[:i0] if l.startswith(" #") and l[2:69].strip()])

# institute rows: the "Source of Data" and "Station Name" header lines of their files
for src, (name, key) in INST.items():
    rows = []
    for o in CMP:
        L, hd, i0, _, _ = FILES[o["code"]]
        if hd["Source of Data"] == src:
            for k in range(i0):
                if L[k][:24].strip() in ("Source of Data", "Station Name", "IAGA Code"):
                    rows.append((k + 1, f"{o['code']}.txt  {L[k]}", "hdr"))
    render(rows, os.path.join(IMG, f"raw_inst_{key}.webp"), [f"Header lines naming {name} as the source of data", "Blue: header lines read."])
    SRC["inst"][key] = dict(source_of_data=src, name=name, codes=[o["code"] for o in CMP if FILES[o["code"]][1]["Source of Data"] == src])

# network: lines naming INTERMAGNET; GIN: first data line of each file; manual: sensor header lines
rows = []
for o in CMP:
    L, hd, i0, _, _ = FILES[o["code"]]
    rows.append((1, f"{o['code']}.txt  {L[0]}", "hdr"))
    for k in range(i0):
        if "INTERMAGNET" in L[k] or "intermagnet" in L[k]:
            rows.append((k + 1, f"{o['code']}.txt  {L[k]}", "hdr")); break
render(rows, os.path.join(IMG, "raw_intermagnet.webp"), ["Format line and the first line naming INTERMAGNET in each of the 22 files", "Blue: header lines read."])
rows = []
for o in CMP:
    L, hd, i0, used, _ = FILES[o["code"]]
    rows.append((i0 + 1, f"{o['code']}.txt  {L[i0]}", "hdr")); rows.append((used[0] + 1, f"{o['code']}.txt  {L[used[0]]}", "used"))
render(rows, os.path.join(IMG, "raw_gin.webp"), ["Column header and first data line of each file served by the GIN", "Blue: header lines read.  Green: data lines used."])
for key, labs in (("techman", ("Reported", "Sensor Orientation", "Digital Sampling", "Data Interval Type")),):
    rows = []
    for o in CMP:
        L, hd, i0, _, _ = FILES[o["code"]]
        for k in range(i0):
            if L[k][:24].strip() in labs:
                rows.append((k + 1, f"{o['code']}.txt  {L[k]}", "hdr"))
    render(rows, os.path.join(IMG, f"raw_{key}.webp"), ["Reported, Sensor Orientation, Digital Sampling and Data Interval Type in each of the 22 files",
                                                        "These are all the sensor fields in the files. No field gives the sensor type or the spacing of the sensing elements."])

# IGRF-14 coefficient file
IL = open(os.path.join(HERE, "data", "raw", "igrf14coeffs.txt")).read().splitlines()
ig = [k for k, l in enumerate(IL) if l[:2] in ("g ", "h ")]
hk = next(k for k, l in enumerate(IL) if l.startswith("g/h"))


def crop(l):
    t = l.split()
    return " ".join(f"{x:>4}" for x in t[:3]) + "   ...   " + " ".join(f"{x:>10}" for x in t[-3:]) if len(t) > 8 else l


rows = [(k + 1, (IL[k][:118] + " ...") if len(IL[k]) > 118 else IL[k], "plain") for k in range(hk - 1)]
rows += [(hk, crop(IL[hk - 1]), "hdr"), (hk + 1, crop(IL[hk]), "hdr")]
for k in ig[:12]:
    rows.append((k + 1, crop(IL[k]), "used"))
rows.append((None, f"   ... {len(ig) - 15} lines not shown (lines {ig[12] + 1} to {ig[-4] + 1}): all used", "skip"))
for k in ig[-3:]:
    rows.append((k + 1, crop(IL[k]), "used"))
cols = IL[hk].split()
render(rows, os.path.join(IMG, "raw_igrf.webp"),
       ["igrf14coeffs.txt (NOAA NCEI)", f"Used: all {len(ig)} g/h rows (degree 1 to 13). Columns shown: c/s, deg, ord and the last three columns ({', '.join(cols[-3:])}).",
        "Dates before 2025.0 interpolate between 2020.0 and 2025.0; dates from 2025.0 add the SV column. Columns 1900.0 to 2015.0 are not shown.",
        "Green: rows used.  Blue: column headers."])
SRC["igrf"] = dict(file="igrf14coeffs.txt", rows=len(ig), first_line=ig[0] + 1, last_line=ig[-1] + 1, columns=cols)

# Natural Earth land rings as stored for the page
LJ = open(os.path.join(DOS, "doris_sim", "data", "land.js")).read()
LAND = json.loads(LJ[LJ.index("=") + 1:].strip().rstrip(";"))
txt = LJ[:1400]
rows = [(None, txt[i:i + 100], "used") for i in range(0, len(txt), 100)]
rows.append((None, f"   ... {len(LJ) - 1400:,} more characters: {len(LAND)} rings, {sum(len(r) for r in LAND):,} points, all used", "skip"))
render(rows, os.path.join(IMG, "raw_natearth.webp"), ["Natural Earth 1:110m land rings as stored for this page ([longitude, latitude] pairs in degrees)",
                                                      "Green: data used for the coastlines."])
SRC["natearth"] = dict(rings=len(LAND), points=sum(len(r) for r in LAND))

# ---------------------------------------------------------------- web screenshots
retake = "--shots" in sys.argv
prof = tempfile.mkdtemp(prefix="chr_")
targets = {k: v[0] for k, v in WEB.items()} | {f"obs_{c}": u for c, u in OBS_PAGE.items()}
for k, url in targets.items():
    out = os.path.join(IMG, f"web_{k}.webp")
    if retake or not os.path.exists(out):
        ok = shoot(url, out, prof)
        print("shot", k, "ok" if ok else "FAILED")
shutil.rmtree(prof, ignore_errors=True)
for k, (url, au, yr, ti, what) in WEB.items():
    SRC["web"][k] = dict(url=url, author=au, year=yr, title=ti, what=what, shot=os.path.exists(os.path.join(IMG, f"web_{k}.webp")))
SRC["obs_page_shot"] = {c: os.path.exists(os.path.join(IMG, f"web_obs_{c}.webp")) for c in OBS_PAGE}
SRC["web_acc"] = WEB_ACC; SRC["data_acc"] = DATA_ACC; SRC["inst_map"] = INST
json.dump(SRC, open(os.path.join(HERE, "data", "sources.json"), "w"), indent=1, ensure_ascii=False)
tot = sum(os.path.getsize(f) for f in glob.glob(os.path.join(IMG, "*.webp")))
print(len(glob.glob(os.path.join(IMG, "*.webp"))), "images,", round(tot / 1e6, 2), "MB")
