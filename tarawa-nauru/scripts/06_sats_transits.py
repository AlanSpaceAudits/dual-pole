"""Computed items (labelled computed in the page): satellite ground tracks passing both islands in one pass (Sentinel-6A
and ISS element sets, SGP4), the presenter-sheet distance from the simulator's digitised grid, and the meridian transits
of the Sun and Sirius at Tarawa and Nauru for 1 December 2026 (astropy)."""
import json, math, sys, warnings, datetime as dt
warnings.filterwarnings("ignore")
import numpy as np
from sgp4.api import Satrec, jday
sys.path.insert(0, "../doris_sim/scripts"); import presenter_proj as PP
import json as _j
md = _j.load(open("../measurements/map_dateline.json"))
sys.path.insert(0, ".."); import dossier_2026_12 as D
g = json.load(open("data/gnss_baseline_stats.json"))
KIRI = (g["kiri_last"]["lat"], g["kiri_last"]["lon"]); NAUR = (g["naur_last"]["lat"], g["naur_last"]["lon"])


def gkm(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    return 6371 * math.acos(min(1, math.sin(la1) * math.sin(la2) + math.cos(la1) * math.cos(la2) * math.cos(lo1 - lo2)))


pk, pn = PP.proj(*KIRI), PP.proj(*NAUR)
sheet = dict(presenter_grid_straight_km=math.dist(pk, pn), presenter_vertical_gap_km=D._map_km(KIRI, NAUR, md),
             kiri_sheet_km=pk, naur_sheet_km=pn, sphere_km=gkm(KIRI, NAUR))


def track(tle, day):
    l1, l2 = [l for l in open(tle).read().splitlines() if l.startswith(("1 ", "2 "))][:2]
    s = Satrec.twoline2rv(l1, l2); out = []
    for k in range(0, 86400, 10):
        t = day + dt.timedelta(seconds=k); jd, fr = jday(t.year, t.month, t.day, t.hour, t.minute, t.second)
        e, r, v = s.sgp4(jd, fr)
        if e:
            continue
        gst = (280.46061837 + 360.98564736629 * (jd + fr - 2451545.0)) % 360
        lon = (math.degrees(math.atan2(r[1], r[0])) - gst + 540) % 360 - 180
        lat = math.degrees(math.atan2(r[2], math.hypot(r[0], r[1])))
        out.append((t, lat, lon))
    return out


passes = []
for name, tle in (("Sentinel-6A", "../measurements/doppler/raw/s6a_46984.tle"), ("ISS", "../e1_call_prep/supplements/data/iss_25544.tle")):
    tr = track(tle, dt.datetime(2026, 12, 1))
    dk = np.array([gkm((la, lo), KIRI) for _, la, lo in tr]); dn = np.array([gkm((la, lo), NAUR) for _, la, lo in tr])
    for i in range(1, len(tr) - 1):
        if dk[i] < dk[i - 1] and dk[i] <= dk[i + 1] and dk[i] < 1500:
            j0, j1 = max(0, i - 120), min(len(tr) - 1, i + 120)
            j = j0 + int(np.argmin(dn[j0:j1]))
            if dn[j] < 1500 and (0 < j < len(tr) - 1):
                a, b = tr[i], tr[j]
                along = sum(gkm(tr[q][1:], tr[q + 1][1:]) for q in range(min(i, j), max(i, j)))
                pa, pb = PP.proj(a[1], a[2]), PP.proj(b[1], b[2])
                dts = abs((b[0] - a[0]).total_seconds())
                passes.append(dict(satellite=name, near_tarawa_utc=a[0].isoformat(), tarawa_miss_km=round(float(dk[i])), near_nauru_utc=b[0].isoformat(),
                                   nauru_miss_km=round(float(dn[j])), dt_s=dts, globe_along_km=round(along, 1), globe_kms=round(along / dts, 3),
                                   presenter_straight_km=round(math.dist(pa, pb), 1), presenter_kms=round(math.dist(pa, pb) / dts, 2)))
# transits
from astropy.time import Time
from astropy.coordinates import EarthLocation, get_sun, SkyCoord, AltAz, FK5
import astropy.units as u
sirius = SkyCoord("06h45m08.917s -16d42m58.02s")
tr_out = {}
for nm, (la, lo) in (("Tarawa", KIRI), ("Nauru", NAUR)):
    loc = EarthLocation(lat=la * u.deg, lon=lo * u.deg)
    ts = Time("2026-11-30T12:00:00") + np.linspace(0, 24, 86401) * u.hour
    lst = ts.sidereal_time("apparent", longitude=lo * u.deg).deg
    res = {}
    for body, ra, dec in (("Sun", None, None), ("Sirius", sirius.ra.deg, sirius.dec.deg)):
        if body == "Sun":
            s = get_sun(ts[::60]); ra_all = np.interp(np.arange(len(ts)), np.arange(0, len(ts), 60)[:len(s)], s.ra.deg)
            ha = ((lst - ra_all + 180) % 360) - 180; i = int(np.argmin(np.abs(ha))); d = get_sun(ts[i]).dec.deg
        else:
            ha = ((lst - ra + 180) % 360) - 180; i = int(np.argmin(np.abs(ha))); d = dec
        res[body] = dict(transit_utc=ts[i].iso[:19], meridian_altitude_deg=round(90 - abs(la - d), 3), declination_deg=round(d, 3))
    tr_out[nm] = res
dtsun = (Time(tr_out["Nauru"]["Sun"]["transit_utc"]) - Time(tr_out["Tarawa"]["Sun"]["transit_utc"])).to(u.min).value
out = dict(sheet=sheet, passes=passes, transits=tr_out, sun_transit_difference_min=round(dtsun, 2),
           longitude_difference_deg=round(KIRI[1] - NAUR[1], 4), latitude_difference_deg=round(KIRI[0] - NAUR[0], 4),
           polaris_altitude_deg=dict(Tarawa=round(KIRI[0] + 0.63, 2), Nauru=round(NAUR[0] + 0.63, 2)))
json.dump(out, open("data/computed_sats_transits.json", "w"), indent=1, default=str); print(json.dumps(out, indent=1, default=str)[:3500])
