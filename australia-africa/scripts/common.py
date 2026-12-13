"""Shared helpers: paths, the presenter's sheet projection (read only, from doris_sim), NGL station reading, figure style."""
import json, math, os, sys
import numpy as np
from pyproj import Geod, Transformer
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DOS = os.path.dirname(HERE)
RAW = os.path.join(HERE, "data", "raw"); DATA = os.path.join(HERE, "data"); FIGS = os.path.join(HERE, "figs")
sys.path.insert(0, os.path.join(DOS, "doris_sim", "scripts"))
from presenter_proj import proj, G as GRID  # noqa: E402
GEOD = Geod(ellps="WGS84"); ECEF2LLH = Transformer.from_crs("EPSG:4978", "EPSG:4979", always_xy=True)
LLH2ECEF = Transformer.from_crs("EPSG:4979", "EPSG:4978", always_xy=True)
NAMES = {"DARW": "Darwin", "KAT1": "Katherine", "KARR": "Karratha", "NNOR": "New Norcia", "PERT": "Perth", "YAR2": "Yarragadee",
         "CEDU": "Ceduna", "ALIC": "Alice Springs", "HOB2": "Hobart", "STR1": "Mount Stromlo", "SYDN": "Sydney", "MCHL": "Mitchell",
         "TOW2": "Townsville", "RABT": "Rabat", "DAKR": "Dakar", "YKRO": "Yamoussoukro", "ULAG": "Lagos", "NKLG": "Libreville",
         "WIND": "Windhoek", "SUTH": "Sutherland", "HRAO": "Hartebeesthoek", "HARB": "Hartebeesthoek", "RBAY": "Richards Bay",
         "ZAMB": "Lusaka", "MAL2": "Malindi", "MBAR": "Mbarara", "ADIS": "Addis Ababa", "DJIG": "Djibouti", "ALX2": "Alexandria",
         "TAMP": "Tamanrasset", "SUTM": "Sutherland"}


def J(name):
    return json.load(open(os.path.join(DATA, name)))


def dump(obj, name):
    json.dump(obj, open(os.path.join(DATA, name), "w"), indent=1)


def read_txyz2(code):
    """NGL IGS20 daily positions: {date: (decimal year, X, Y, Z)} in metres."""
    out = {}
    for ln in open(os.path.join(RAW, "ngl", f"{code}.txyz2")):
        f = ln.split()
        if len(f) >= 6:
            out[f[1]] = (float(f[2]), float(f[3]), float(f[4]), float(f[5]))
    return out


def station(code, years=1.0):
    """Mean measured position over the station's last `years` of daily solutions."""
    d = read_txyz2(code); v = np.array(list(d.values())); t1 = v[:, 0].max(); s = v[v[:, 0] > t1 - years]
    X, Y, Z = s[:, 1:4].mean(0); lon, lat, h = ECEF2LLH.transform(X, Y, Z)
    return dict(code=code, name=NAMES.get(code, code), lat=float(lat), lon=float(lon), h=float(h), X=float(X), Y=float(Y), Z=float(Z),
                days=int(len(s)), first=float(s[0, 0]), last=float(t1))


def sheet_xy(lat, lon):
    return np.array(proj(lat, lon))


def sheet_dist(a, b):
    return float(np.hypot(*(sheet_xy(*a) - sheet_xy(*b))))


def geo_km(a, b):
    return GEOD.inv(a[1], a[0], b[1], b[0])[2] / 1000


def shoelace(xy):
    x, y = np.asarray(xy).T
    return 0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1)))


def style():
    import importlib.util as iu
    sp = iu.spec_from_file_location("st", os.path.join(DOS, "claim_tests", "scripts", "style.py")); m = iu.module_from_spec(sp); sp.loader.exec_module(m)
    m.apply(); return m.C
