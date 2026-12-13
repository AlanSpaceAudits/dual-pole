"""Local solar noon at Nauru measured from BSRN 1-minute global irradiance (PANGAEA.806845, June 2003): on clear days the
curve is symmetric about local apparent noon. Noon in UTC gives the longitude: lon = 15 deg/h x (time of the Sun's
meridian at Greenwich - measured noon). The Greenwich meridian time of the Sun comes from astropy (equation of time)."""
import json, numpy as np, datetime as dt, warnings
warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from astropy.time import Time
from astropy.coordinates import get_sun, EarthLocation, AltAz
import astropy.units as u
rows = []
for ln in open("data/bsrn_NAU_2003-06_PANGAEA.806845.txt"):
    if ln[:2] != "20":
        continue
    f = ln.rstrip("\n").split("\t")
    try:
        rows.append((dt.datetime.fromisoformat(f[0]), float(f[2])))
    except (ValueError, IndexError):
        pass
days = {}
for t, s in rows:
    days.setdefault(t.date(), []).append((t, s))
GNSS_LON, GNSS_LAT = 166.925538, -0.551725
out = []
for day, v in sorted(days.items()):
    # Nauru local noon is near 00:53 UTC; the day's light runs from about 18:50 UTC the day before. Use the UTC day's
    # morning (00:00 to 06:00) together with the previous UTC day's evening (18:00 to 24:00).
    prev = days.get(day - dt.timedelta(days=1), [])
    seg = [x for x in prev if x[0].hour >= 18] + [x for x in v if x[0].hour < 7]
    if len(seg) < 700:
        continue
    t = np.array([(x[0] - dt.datetime.combine(day, dt.time(0))).total_seconds() / 60 for x in seg]); s = np.array([x[1] for x in seg])
    # clear-sky test: few minute-to-minute jumps over the central 6 h
    mid = (t > -180) & (t < 240)
    if s[mid].max() < 800:
        continue
    best = None
    for t0 in np.arange(20, 90, 0.2):
        tau = np.arange(30, 240, 1.0)
        a = np.interp(t0 + tau, t, s); b = np.interp(t0 - tau, t, s)
        err = np.mean((a - b) ** 2)
        if best is None or err < best[1]:
            best = (t0, err)
    noon_min = best[0]
    # time the true Sun crosses the Greenwich meridian that day (hour angle 0): search with astropy
    gw = EarthLocation(lat=0 * u.deg, lon=0 * u.deg)
    base = Time(dt.datetime.combine(day, dt.time(0)) - dt.timedelta(hours=12))
    ts = base + np.linspace(0, 24, 2881) * u.hour
    ha = (gw.lon.deg - (get_sun(ts).ra.deg - ts.sidereal_time("apparent", longitude=0).deg)) % 360
    ha = ((ts.sidereal_time("apparent", longitude=0).deg - get_sun(ts).ra.deg + 180) % 360) - 180
    i = np.argmin(np.abs(ha)); gw_noon = ts[i]
    noon_utc = Time(dt.datetime.combine(day, dt.time(0))) + noon_min * u.min
    lon = 15.0 * ((gw_noon - noon_utc).to(u.hour).value % 24)
    out.append(dict(day=str(day), measured_noon_utc=noon_utc.iso[11:19], rms_wm2=round(float(np.sqrt(best[1])), 1),
                    longitude_from_noon_deg=round(lon, 3), gnss_longitude_deg=GNSS_LON, diff_deg=round(lon - GNSS_LON, 3),
                    diff_km=round((lon - GNSS_LON) * 111.195 * np.cos(np.radians(GNSS_LAT)), 1)))
    pass
out.sort(key=lambda o: o["rms_wm2"]); allrms = [o["rms_wm2"] for o in out]
out = [o for o in out if o["rms_wm2"] <= 60][:10]  # the cleanest days: a symmetric curve, clouds in only a few minutes
lons = np.array([o["longitude_from_noon_deg"] for o in out])
summ = dict(rms_of_all_days=allrms, clear_days=len(out), mean_lon=float(lons.mean()) if len(lons) else None, sd_deg=float(lons.std()) if len(lons) else None,
            gnss_lon=GNSS_LON, source="BSRN station NAU, PANGAEA.806845 (Long, 2013), June 2003, 1-minute global irradiance")
json.dump(dict(days=out, summary=summ), open("data/nauru_solar_noon.json", "w"), indent=1); print(summ)
if out:
    d0 = out[0]["day"]; day = dt.date.fromisoformat(d0); v = days[day]; prev = days.get(day - dt.timedelta(days=1), [])
    seg = [x for x in prev if x[0].hour >= 18] + [x for x in v if x[0].hour < 7]
    t = [(x[0] - dt.datetime.combine(day, dt.time(0))).total_seconds() / 60 for x in seg]; s = [x[1] for x in seg]
    plt.style.use("dark_background"); f, ax = plt.subplots(figsize=(11, 4.6), dpi=130)
    ax.plot(np.array(t) / 60, s, color="#ffc428", lw=1.4, label="global irradiance, 1-minute (BSRN NAU)")
    n0 = sum(int(x) * k for x, k in zip(out[0]["measured_noon_utc"].split(":"), (60, 1, 1 / 60)))
    ax.axvline(n0 / 60, color="#7fb6ff", lw=2, label=f"measured local noon {out[0]['measured_noon_utc']} UTC")
    ax.set_xlabel(f"hours from 00:00 UTC, {d0}"); ax.set_ylabel("W/m²"); ax.grid(alpha=.25); ax.legend(loc="upper right")
    ax.set_title("Nauru: the Sun's own clock. Local noon from the symmetry of a clear-day curve")
    f.tight_layout(); f.savefig("figs/nauru_solar_noon.png")
