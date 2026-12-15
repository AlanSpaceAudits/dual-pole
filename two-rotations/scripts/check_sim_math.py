"""Checks the sim's star directions against astropy. For each test (latitude, time), the sim's formula is evaluated with
the local sidereal angle from astropy and the catalogue J2000 positions, and compared with astropy's AltAz of the same star
(full model: precession, nutation, aberration; refraction off). Prints the largest difference in degrees.
Run with: python3 -I scripts/check_sim_math.py"""
import json, math, pathlib, re, site, sys
sys.path.append(site.getusersitepackages())
import numpy as np
from astropy.time import Time
from astropy.coordinates import SkyCoord, EarthLocation, AltAz, FK5
import astropy.units as u
HERE = pathlib.Path(__file__).resolve().parent.parent
S = np.array(json.loads(re.search(r"window\.STARS=(\[.*\]);", (HERE / "data" / "stars.js").read_text()).group(1)))
ra, dec = np.radians(S[:, 0]), np.radians(S[:, 1])


def sim(theta, phi):   # the sim's enu(): hour angle H = theta - ra, east-north-up direction of each star
    H = theta - ra
    e = -np.cos(dec) * np.sin(H); n = np.sin(dec) * np.cos(phi) - np.cos(dec) * np.cos(H) * np.sin(phi)
    up = np.sin(dec) * np.sin(phi) + np.cos(dec) * np.cos(H) * np.cos(phi)
    return np.degrees(np.arcsin(up)), np.degrees(np.arctan2(e, n)) % 360


worst = 0
for lat in (90, 45, 0, -45, -89.9):
    for t in ("2000-01-01T12:00:00", "2026-12-14T03:00:00"):
        T = Time(t); loc = EarthLocation(lat=lat * u.deg, lon=0 * u.deg)
        theta = T.sidereal_time("mean", longitude=0 * u.deg).rad
        # at J2000 the catalogue frame and the frame of date agree; in 2026 precession moves the frame by about 0.36°
        aa = SkyCoord(ra=S[:, 0] * u.deg, dec=S[:, 1] * u.deg, frame=FK5(equinox="J2000")).transform_to(AltAz(obstime=T, location=loc, pressure=0))
        alt, az = sim(theta, math.radians(lat))
        d = np.degrees(np.arccos(np.clip(np.sin(np.radians(alt)) * np.sin(aa.alt.rad) + np.cos(np.radians(alt)) * np.cos(aa.alt.rad) * np.cos(np.radians(az) - aa.az.rad), -1, 1)))
        print(f"lat {lat:6.1f}  {t}  largest difference {d.max():.3f}°  median {np.median(d):.3f}°")
        worst = max(worst, d.max())
print("largest over all tests:", round(worst, 3), "degrees")
