"""Computed (not measured): March and September equinox times 2016 to 2030 (astropy, Sun's apparent ecliptic longitude
0 and 180 deg, true equinox of date), and the computed daily change of declination at the equinoxes and solstices of 2025.
Writes ../data/equinox_computed.json."""
import json, os, warnings
warnings.filterwarnings("ignore")
import numpy as np
from astropy.time import Time
from astropy.coordinates import get_body, GeocentricTrueEcliptic
import astropy.units as u
from scipy.optimize import brentq
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def lam(jd):
    s = get_body("sun", Time(jd, format="jd", scale="utc")).transform_to(GeocentricTrueEcliptic(equinox=Time(jd, format="jd", scale="utc")))
    return s.lon.deg


def dec(jd):
    return get_body("sun", Time(jd, format="jd", scale="utc")).dec.deg


out = []
for y in range(2016, 2031):
    row = {"year": y}
    for key, m, d, target in (("march", 3, 18, 0.0), ("september", 9, 20, 180.0)):
        j0 = Time(f"{y}-{m:02d}-{d:02d}").jd
        f = lambda j: ((lam(j) - target + 180) % 360) - 180
        jc = brentq(f, j0, j0 + 6, xtol=1e-6)
        row[key] = Time(jc, format="jd", scale="utc").iso[:16]
    out.append(row)
rates = {}
for key, day in (("march_equinox_2025", "2025-03-20"), ("june_solstice_2025", "2025-06-21"), ("september_equinox_2025", "2025-09-22"), ("december_solstice_2025", "2025-12-21"), ("april_1_2025", "2025-04-01"), ("may_1_2025", "2025-05-01")):
    j = Time(day + " 12:00").jd
    rates[key] = dict(dec=dec(j), per_day=dec(j + 0.5) - dec(j - 0.5))
json.dump(dict(equinoxes=out, rates=rates, note="computed with astropy; not measured"), open(os.path.join(HERE, "data", "equinox_computed.json"), "w"), indent=1)
print(json.dumps(out), json.dumps(rates, indent=0))
