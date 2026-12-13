"""Claim 2: the Sun's daily declination change and the equinox crossing dates, from measured sunlight.
Data: NOAA GML SURFRAD 1-minute global irradiance, Fort Peck, Montana (48.31 N) and Bondville, Illinois (40.05 N).
Day length per day = last minus first minute with global irradiance >= T (T = 10 W/m2, held for 10 minutes).
The Sun's declination per day from the day length with the standard sunrise equation (Bowditch 2019, Meeus 1998 ch. 15):
  cos H0 = (sin h0 - sin(lat) sin(dec)) / (cos(lat) cos(dec)),  H0 = 7.5 deg per hour of day length.
h0 is the Sun's height at which the irradiance meets T. It is not assumed: per station and year it is solved, with the
solstice declination, from the measured June and December day lengths, on the one condition that the Sun's June and December
limits are equal and opposite (the presenter's own 23.45 N and S). Output: ../data/sun.json, ../figs/sun_*.png."""
import glob, json, math, os, datetime as dt
import numpy as np
from scipy.optimize import brentq, fsolve
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "raw", "surfrad")
import importlib.util as iu
sp = iu.spec_from_file_location("st", os.path.join(HERE, "scripts", "style.py")); ST = iu.module_from_spec(sp); sp.loader.exec_module(ST)
T = 10.0
STN = {"fpk": "Fort Peck, Montana", "bon": "Bondville, Illinois"}
R = math.radians


def daylen(f):
    try:
        L = open(f).read().splitlines(); lat = float(L[1].split()[0]); lon = float(L[1].split()[1])
        a = np.array([[float(x) for x in l.split()[:10]] for l in L[2:] if len(l.split()) == 48])
    except Exception:
        return None
    if len(a) < 1400:
        return None
    g = a[:, 8]; q = a[:, 9]; m = a[:, 4] * 60 + a[:, 5]
    up = (g >= T) & (q == 0)
    # local solar day runs across 00 UTC for these western stations: work in minutes from local midnight
    off = int(round(-lon / 15 * 60)); mm = (m - off) % 1440; o = np.argsort(mm); up, mm = up[o], mm[o]
    run = np.convolve(up.astype(int), np.ones(10, int), "valid") == 10
    idx = np.where(run)[0]
    if len(idx) < 30:
        return None
    rise = mm[idx[0]]; sset = mm[idx[-1] + 9]
    if not (180 < rise < 600 and 900 < sset < 1320):
        return None
    d = dt.date(int(a[0, 0]), 1, 1) + dt.timedelta(days=int(a[0, 1]) - 1)
    return dict(date=d.isoformat(), lat=lat, lon=lon, L_min=float(sset - rise + 1), x=(d - dt.date(2000, 1, 1)).days + 0.5 + lon / -360.0)


def H0(L):
    return L / 60 * 7.5


def dec_from(L, lat, h0):
    f = lambda dd: math.cos(R(H0(L))) - (math.sin(R(h0)) - math.sin(R(lat)) * math.sin(R(dd))) / (math.cos(R(lat)) * math.cos(R(dd)))
    try:
        return brentq(f, -30, 30)
    except ValueError:
        return None


days = {k: [r for r in (daylen(f) for f in sorted(glob.glob(f"{RAW}/{k}/*.dat"))) if r] for k in STN}


def robust_line(x, y, k=2.5):
    x, y = np.array(x), np.array(y); keep = np.ones(len(x), bool)
    for _ in range(4):
        p = np.polyfit(x[keep], y[keep], 1); r = y - np.polyval(p, x); s = r[keep].std()
        keep = np.abs(r) < max(k * s, 1e-6)
    return p, keep, r[keep].std()


res = {k: {} for k in STN}
for k, rows in days.items():
    lat = rows[0]["lat"]
    for y in sorted({r["date"][:4] for r in rows}):
        jun = [r["L_min"] for r in rows if f"{y}-06-17" <= r["date"] <= f"{y}-06-25"]
        dec = [r["L_min"] for r in rows if f"{y}-12-17" <= r["date"] <= f"{y}-12-25"]
        if len(jun) < 3 or len(dec) < 3:
            continue
        # the longest days are the clear ones: clouds only shorten a measured day
        LJ, LD = float(np.percentile(jun, 80)), float(np.percentile(dec, 80))
        sol = fsolve(lambda v: [math.cos(R(H0(LJ))) - (math.sin(R(v[1])) - math.sin(R(lat)) * math.sin(R(v[0]))) / (math.cos(R(lat)) * math.cos(R(v[0]))),
                                math.cos(R(H0(LD))) - (math.sin(R(v[1])) + math.sin(R(lat)) * math.sin(R(v[0]))) / (math.cos(R(lat)) * math.cos(R(v[0])))], [23.0, 0.0])
        ds, h0 = float(sol[0]), float(sol[1])
        e = dict(lat=lat, L_june=LJ, L_dec=LD, solstice_dec=ds, h0=h0, n_june=len(jun), n_dec=len(dec))
        for key, w0, w1 in (("march", f"{y}-03-01", f"{y}-04-10"), ("september", f"{y}-09-01", f"{y}-10-12")):
            W = [r for r in rows if w0 <= r["date"] <= w1]
            for r in W:
                r["dec"] = dec_from(r["L_min"], lat, h0)
            W = [r for r in W if r["dec"] is not None]
            if len(W) < 15:
                continue
            x = [r["x"] for r in W]; yy = [r["dec"] for r in W]; xm = float(np.mean(x))
            p, keep, rms = robust_line([v - xm for v in x], yy)
            xc = xm - p[1] / p[0]
            n = int(keep.sum()); xs = np.array(x)[keep] - xm
            se_b = rms / math.sqrt(n); se_a = rms / math.sqrt(((xs - xs.mean()) ** 2).sum())
            sig_days = math.hypot(se_b / abs(p[0]), (p[1] / p[0] ** 2) * se_a)
            tc = dt.datetime(2000, 1, 1) + dt.timedelta(days=float(xc))
            e[key] = dict(n=n, of=len(W), rate=float(p[0]), rate_se=float(se_a), rms=float(rms), utc=tc.strftime("%Y-%m-%d %H:%M"),
                          date=f"{tc:%B} {tc.day}", sigma_h=float(sig_days * 24),
                          rows=[dict(date=r["date"], L=r["L_min"], dec=r["dec"], kept=bool(kk)) for r, kk in zip(W, keep)])
        for key, w0, w1 in (("june", f"{y}-06-12", f"{y}-06-30"), ("december", f"{y}-12-12", f"{y}-12-30")):
            W = [r for r in rows if w0 <= r["date"] <= w1]
            for r in W:
                r["dec"] = dec_from(r["L_min"], lat, h0)
            W = [r for r in W if r["dec"] is not None]
            if len(W) >= 6:
                Lmax = [r for r in W if r["L_min"] >= np.percentile([q["L_min"] for q in W], 50)] if key == "june" else W
                p, keep, rms = robust_line([r["x"] for r in W], [r["dec"] for r in W])
                e[key] = dict(n=int(keep.sum()), rate=float(p[0]), rows=[dict(date=r["date"], L=r["L_min"], dec=r["dec"], kept=bool(kk)) for r, kk in zip(W, keep)])
        res[k][y] = e

out = dict(threshold_w_m2=T, stations={k: dict(name=STN[k], lat=days[k][0]["lat"], lon=days[k][0]["lon"], days=len(days[k]),
                                              files=len(glob.glob(f"{RAW}/{k}/*.dat"))) for k in STN}, years=res)
json.dump(out, open(os.path.join(HERE, "data", "sun.json"), "w"), indent=1)

ST.apply()
fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.8), sharey=True)
for ax, key in zip(axs, ("march", "september")):
    i = 0
    for k in STN:
        for y, e in sorted(res[k].items()):
            if key not in e:
                continue
            x0 = dt.datetime.strptime(e[key]["utc"], "%Y-%m-%d %H:%M")
            xs = [(dt.datetime.fromisoformat(r["date"]) + dt.timedelta(hours=12) - x0).total_seconds() / 86400 for r in e[key]["rows"] if r["kept"]]
            ax.plot(xs, [r["dec"] for r in e[key]["rows"] if r["kept"]], "o" if k == "fpk" else "s", ms=3, color=ST.C[i % 8],
                    label=f"{k.upper()} {y}: {e[key]['date']}")
            i += 1
    ax.axhline(0, color="#888", lw=.8); ax.axvline(0, color="#888", lw=.8, ls=":")
    ax.set_xlabel("Days from the measured crossing"); ax.set_title(f"{key.title()}: declination from measured day length")
    ax.legend(fontsize=7.5, ncol=2)
axs[0].set_ylabel("Sun's declination (°)")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "sun_crossings.png"), dpi=110); plt.close(fig)

fig, ax = plt.subplots(figsize=(12.5, 4.6))
k = "fpk"
for key, col in (("march", ST.C[0]), ("june", ST.C[1]), ("september", ST.C[2]), ("december", ST.C[3])):
    for y, e in sorted(res[k].items()):
        if key in e:
            rr = [r for r in e[key]["rows"] if r.get("kept", True)]
            ax.plot([dt.date.fromisoformat(r["date"]).replace(year=2024) for r in rr], [r["dec"] for r in rr], ".", color=col, ms=4)
ax.axhline(0, color="#888", lw=.8)
ax.set_ylabel("Declination (°)"); ax.set_title("Fort Peck, all years 2021 to 2025 on one calendar: steep near the crossings, flat near the solstices")
import matplotlib.dates as mdates; ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "sun_year.png"), dpi=110); plt.close(fig)
for k in STN:
    for y, e in sorted(res[k].items()):
        print(k, y, f"h0={e['h0']:.2f} dsol={e['solstice_dec']:.2f}", *[f"{kk}:{e[kk]['date']} {e[kk]['utc'][11:]} ±{e[kk]['sigma_h']:.0f}h rate {e[kk]['rate']:.3f} rms {e[kk]['rms']:.2f} n {e[kk]['n']}/{e[kk]['of']}" for kk in ("march", "september") if kk in e],
              *[f"{kk} rate {e[kk]['rate']:.3f}" for kk in ("june", "december") if kk in e])
