"""The measured needles on the presenter's dual-pole sheet. Positions from doris_sim/scripts/presenter_proj.py (proj).
The horizontal part of each measured needle is drawn in the sheet's own local directions: a short step on the ground
along the measured horizontal field (declination D from geographic north) is put through proj, and the sheet vector
from the station to the end of that step gives the needle direction on the sheet.
Output: data/sheet.json (sheet km, x east, y north as proj gives them)."""
import json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CT = os.path.dirname(HERE); DOS = os.path.dirname(CT)
sys.path.insert(0, os.path.join(DOS, "doris_sim", "scripts"))
from presenter_proj import proj

CMP = json.load(open(os.path.join(CT, "data", "compass.json")))
STEP = 0.5  # degrees of arc on the ground


def sheet_dir(lat, lon, az):
    dla = STEP * math.cos(math.radians(az)); dlo = STEP * math.sin(math.radians(az)) / math.cos(math.radians(lat))
    a = np.array(proj(lat - dla / 2, lon - dlo / 2)); b = np.array(proj(lat + dla / 2, lon + dlo / 2))
    v = b - a; return v / np.linalg.norm(v)


MOD = json.load(open(os.path.join(HERE, "data", "model.json")))
CONJ = {c["code"]: c for c in MOD["conj"]}
NC = np.array(proj(90, 0)); SC = np.array(proj(-90, 0))
st = []
for o in CMP:
    p = np.array(proj(o["lat"], o["lon"]))
    nd = sheet_dir(o["lat"], o["lon"], o["D"]); gn = sheet_dir(o["lat"], o["lon"], 0.0)
    # angle of the needle's north end from the sheet's radial line: toward the north centre (north lobe),
    # away from the south centre (south lobe)
    rad = (NC - p) if o["lat"] > 0 else (p - SC); rad = rad / np.linalg.norm(rad)
    ang = math.degrees(math.atan2(rad[0] * nd[1] - rad[1] * nd[0], rad @ nd))
    row = dict(code=o["code"], x=float(p[0]), y=float(p[1]), nx=float(nd[0]), ny=float(nd[1]), gx=float(gn[0]), gy=float(gn[1]),
               ang_radial=ang, lobe="N" if o["lat"] > 0 else "S")
    c = CONJ[o["code"]]
    if c["found"]:  # straight sheet line from the observatory to its model conjugate point, against the needle end on that path
        q = np.array(proj(c["lat"], c["lon"])); v = q - p; ed = nd if o["I"] < 0 else -nd
        row.update(cx=float(q[0]), cy=float(q[1]), sheet_km=float(np.linalg.norm(v)),
                   dang_sheet=math.degrees(math.atan2(v[0] * ed[1] - v[1] * ed[0], v @ ed)))
    st.append(row)

LJ = open(os.path.join(DOS, "doris_sim", "data", "land.js")).read()
LAND = json.loads(LJ[LJ.index("=") + 1:].strip().rstrip(";"))
land = []
for ring in LAND:
    seg = []
    prev = None
    for lon, lat in ring:
        q = proj(lat, lon)
        if prev is not None and math.hypot(q[0] - prev[0], q[1] - prev[1]) > 1500:
            if len(seg) > 1: land.append(seg)
            seg = []
        seg.append([round(q[0]), round(q[1])]); prev = q
    if len(seg) > 1: land.append(seg)


def line(pts):
    out, seg, prev = [], [], None
    for la, lo in pts:
        q = proj(la, lo)
        if prev is not None and math.hypot(q[0] - prev[0], q[1] - prev[1]) > 1500:
            if len(seg) > 1: out.append(seg)
            seg = []
        seg.append([round(q[0]), round(q[1])]); prev = q
    if len(seg) > 1: out.append(seg)
    return out


grat = []
for la in list(range(-75, 0, 15)) + [-0.01, 0.0] + list(range(15, 90, 15)):
    grat += line([(la, lo) for lo in np.arange(-180, 180.01, 1.0)])
for lo in range(-180, 180, 15):
    grat += line([(la, lo) for la in np.arange(0, 90.01, 1.0)]) + line([(la, lo) for la in np.arange(-90, -0.009, 1.0)])

json.dump(dict(stations=st, land=land, grat=grat, nc=NC.tolist(), sc=SC.tolist()), open(os.path.join(HERE, "data", "sheet.json"), "w"))
for s in st:
    print(f"{s['code']:4} {s['lobe']} x {s['x']:8.0f} y {s['y']:8.0f}  needle from radial {s['ang_radial']:7.1f}  to conj on sheet {s.get('dang_sheet', float('nan')):7.1f}"
          f"  globe {CONJ[s['code']].get('dang_globe', float('nan')):7.1f}  sheet km {s.get('sheet_km', float('nan')):7.0f}")
