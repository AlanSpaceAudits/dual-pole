"""Nauru local solar noon from the clear-sky envelope of a month of BSRN 1-minute global irradiance (June 2003,
PANGAEA.806845): the 95th percentile of each UTC minute across the month keeps the cloud-free minutes. The envelope is
symmetric about the month's mean local apparent noon. Longitude = 15 deg/h x (mean time of the Sun on the Greenwich
meridian - envelope noon), with the Greenwich times from astropy for each day of the month."""
import json, numpy as np, datetime as dt, warnings
warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from astropy.time import Time
from astropy.coordinates import get_sun
import astropy.units as u
minute = {}
for ln in open("data/bsrn_NAU_2003-06_PANGAEA.806845.txt"):
    if ln[:2] != "20":
        continue
    f = ln.rstrip("\n").split("\t")
    try:
        t = dt.datetime.fromisoformat(f[0]); v = float(f[2])
    except (ValueError, IndexError):
        continue
    m = t.hour * 60 + t.minute
    m = m - 1440 if m >= 18 * 60 else m  # put the evening before (18 to 24 UTC) ahead of the morning
    minute.setdefault(m, []).append(v)
ms = np.array(sorted(minute)); env = np.array([np.percentile(minute[m], 95) for m in ms])
best = None
for t0 in np.arange(20, 90, 0.05):
    tau = np.arange(20, 300, 1.0)
    e = np.mean((np.interp(t0 + tau, ms, env) - np.interp(t0 - tau, ms, env)) ** 2)
    if best is None or e < best[1]:
        best = (t0, e)
noon = best[0]
# mean time the true Sun crosses the Greenwich meridian (hour angle 0) over the month, minutes after 12:00 UTC
gws = []
for d in range(1, 31):
    base = Time(f"2003-06-{d:02d}T11:30:00")
    ts = base + np.linspace(0, 60, 3601) * u.min
    ha = ((ts.sidereal_time("apparent", longitude=0).deg - get_sun(ts).ra.deg + 180) % 360) - 180
    gws.append((ts[np.argmin(np.abs(ha))] - Time(f"2003-06-{d:02d}T12:00:00")).to(u.min).value)
gw = float(np.mean(gws))  # Greenwich solar noon = 12:00 + gw minutes UTC
lon = 15.0 * ((12 * 60 + gw) - noon) / 60.0
res = dict(envelope_noon_utc_min=round(noon, 2), envelope_noon_utc=f"{int(noon//60):02d}:{noon%60:05.2f}", symmetry_rms_wm2=round(float(np.sqrt(best[1])), 1),
           greenwich_solar_noon_mean_min_after_1200=round(gw, 2), longitude_from_sun_deg=round(lon, 3), gnss_longitude_deg=166.925538,
           diff_deg=round(lon - 166.925538, 3), diff_km=round((lon - 166.925538) * 111.195, 1), days_in_month=30,
           source="BSRN station NAU (Nauru Island), June 2003, 1-minute global irradiance; Long (2013), PANGAEA.806845")
json.dump(res, open("data/nauru_solar_noon_envelope.json", "w"), indent=1); print(res)
plt.style.use("dark_background"); f, ax = plt.subplots(figsize=(11, 4.6), dpi=130)
for m0, vs in list(minute.items())[::7]:
    ax.plot([m0 / 60] * len(vs), vs, ",", color="#445066")
ax.plot(ms / 60, env, color="#ffc428", lw=2, label="clear-sky envelope (95th percentile of each minute, 30 days)")
ax.axvline(noon / 60, color="#7fb6ff", lw=2, label=f"local solar noon {res['envelope_noon_utc']} UTC")
ax.set_xlabel("hours from 00:00 UTC (negative: the evening before)"); ax.set_ylabel("global irradiance, W/m²"); ax.grid(alpha=.25)
ax.set_xlim(-5.5, 7); ax.legend(loc="upper left", fontsize=9)
ax.set_title(f"Nauru, June 2003: the Sun puts the station at {lon:.2f}° E (survey station: 166.93° E)")
f.tight_layout(); f.savefig("figs/nauru_solar_noon.png")
