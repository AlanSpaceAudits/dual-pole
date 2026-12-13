"""Test 3: longitude differences from the Sun's timing, then east-west widths.
Measured: BSRN 1-minute global irradiance (SWD), July to December 2018, at Cocos Island (COC), Darwin (DWN), Alice Springs (ASP),
Tamanrasset (TAM) and De Aar (DAA). On a clear day the curve is symmetric about local apparent noon: noon = the t0 that makes
SWD(t0 + tau) and SWD(t0 - tau) agree best over tau = 30 to 240 min (1-minute steps, t0 searched every 0.1 min, then refined
parabolically). Clear day: peak above 600 W/m2, mean minute-to-minute jump under 4 W/m2 over the central 8 h, symmetry RMS under
15 W/m2. For two stations on the same UTC day, noon_west - noon_east = their longitude difference at 15 deg per hour (the Sun's
period: 360 deg in 24 h). No almanac and no model of the Earth enter. The Sun's equation of time drifts by at most about 30 s a
day, so between two noons a few hours apart it adds at most a few seconds; it is reported as a bound.
Widths: Delta-longitude x a measured length of one degree of longitude (Cook-Deakin, 95.6 km at 30.7 S; arcs of parallel at
39 N, 43.5 N, 45.7 N and 52 N), from the Theorema Egregium project's source pages. Writes ../data/test3_sun.json, ../figs/t3_*.png."""
import glob, re
import datetime as dt
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from common import *
B = os.path.join(RAW, "bsrn")
JUMP_MAX, SYM_MAX = 4.0, 15.0


def meta(code):
    t = open(glob.glob(os.path.join(B, f"{code}_*.tab"))[0]).read(4000)
    m = re.search(r"Event\(s\):\t(\w+) \(([^)]+)\) \* LATITUDE: ([-\d.]+) \* LONGITUDE: ([-\d.]+)", t)
    return dict(code=m.group(1), name=m.group(2), lat=float(m.group(3)), lon=float(m.group(4)))


def load(code, col="SWD"):
    d = {}
    for f in sorted(glob.glob(os.path.join(B, f"{code}_*.tab"))):
        body = False; k = None
        for ln in open(f):
            if ln.startswith("*/"):
                body = True; continue
            if not body:
                continue
            p = ln.rstrip("\n").split("\t")
            if ln.startswith("Date"):
                k = next((i for i, h in enumerate(p) if h.startswith(col + " [")), None); continue
            if k is None or len(p) <= k or not p[k]:
                continue
            t = dt.datetime.fromisoformat(p[0]); d[t] = float(p[k])
    return d


def noons(code, lon, col="SWD"):
    S = load(code, col); out = {}
    if not S:
        return out
    t0 = min(S); t1 = max(S)
    approx = round((12 - lon / 15) * 60) / 60  # UTC hours of local noon to the whole minute, for the search window only
    day = dt.datetime(t0.year, t0.month, t0.day)
    while day <= t1:
        c = day + dt.timedelta(hours=approx)
        ts = [c + dt.timedelta(minutes=m) for m in range(-300, 301)]
        v = np.array([S.get(t, np.nan) for t in ts])
        mins = np.arange(-300, 301, dtype=float)
        if np.isnan(v).sum() < 10 and np.nanmax(v) > 600:
            ok = ~np.isnan(v); v = np.interp(mins, mins[ok], v[ok])
            cen = np.abs(mins) <= 240; jump = np.mean(np.abs(np.diff(v[cen])))
            tau = np.arange(30, 241, 1.0)
            cand = np.arange(-60, 60.01, 0.1)
            err = np.array([np.sqrt(np.mean((np.interp(x + tau, mins, v) - np.interp(x - tau, mins, v)) ** 2)) for x in cand])
            k = int(err.argmin())
            if 0 < k < len(cand) - 1:
                a, b_, c_ = err[k - 1], err[k], err[k + 1]; off = 0.5 * (a - c_) / (a - 2 * b_ + c_) * 0.1
            else:
                off = 0.0
            x = cand[k] + off
            if jump < JUMP_MAX and err[k] < SYM_MAX:
                out[day.date().isoformat()] = dict(noon_utc_h=approx + x / 60, sym_rms=float(err[k]), jump=float(jump))
        day += dt.timedelta(days=1)
    return out


ST = {c: meta(c) for c in ("COC", "DAR", "ASP", "TAM", "DAA")}
N = {c: noons(c, ST[c]["lon"]) for c in ST}
for c in N:
    print(c, ST[c]["name"], len(N[c]), "clear days")

PAIRS = [("COC", "ASP"), ("DAR", "ASP"), ("COC", "DAR"), ("TAM", "DAA")]
res = {}
for w, e in PAIRS:
    days = sorted(set(N[w]) & set(N[e])); dts = np.array([(N[w][d]["noon_utc_h"] - N[e][d]["noon_utc_h"]) for d in days])
    dl = dts * 15  # degrees: the Sun's period, 15 deg per hour
    med = float(np.median(dl)); mad = float(1.4826 * np.median(np.abs(dl - med))); keep = np.abs(dl - med) < 4 * mad + 0.05
    dl_k = dl[keep]; dts_k = dts[keep]
    cat = ST[e]["lon"] - ST[w]["lon"]
    res[f"{w}-{e}"] = dict(west=w, east=e, days=len(days), used=int(keep.sum()), dt_h_mean=float(dts_k.mean()), dlon_mean=float(dl_k.mean()),
                          dlon_sem=float(dl_k.std(ddof=1) / math.sqrt(len(dl_k))), dlon_std=float(dl_k.std(ddof=1)), dlon_catalogue=cat,
                          diff_arcmin=float((dl_k.mean() - cat) * 60), eot_bound_arcmin=float(abs(dts_k.mean()) * 30 / 24 * 15 / 60),
                          per_day=[(d, round(float(x), 4)) for d, x, k_ in zip(days, dl, keep) if k_])
    print(w, e, res[f"{w}-{e}"]["used"], round(res[f"{w}-{e}"]["dlon_mean"], 4), "catalogue", round(cat, 4))

# ---------------------------------------------------------------- widths from measured longitudes and measured degree lengths
T1 = J("test1_areas.json"); W = T1["widths"]
DEG = dict(cook_deakin=dict(lat=-30.7, km=95.6, src="Cook to Deakin: 86 3/4 miles of track (139.6 km, 138.6 km east-west) over 1 deg 27 min of longitude"),
           us39=dict(lat=39.0, km=86.622, src="Schott (1900), p. 853"), eu52=dict(lat=52.0, km=68.671, src="Helmert (1895), computed from the printed table"))
# Darwin to Sydney, telegraph longitudes (Baracchi 1913, p. 53), east of Greenwich
LD = dict(darwin=(8, 43, 22.316), sydney=(10, 4, 49.366), darwin_w=(8, 43, 22.237), sydney_w=(10, 4, 49.287))
h = lambda x: x[0] + x[1] / 60 + x[2] / 3600
dar_syd_deg = (h(LD["sydney"]) - h(LD["darwin"])) * 15
widths = {}
for k in ("aus", "afr"):
    dlon = W[k]["e"][1] - W[k]["w"][1]
    widths[k] = dict(dlon=dlon, lat_w=W[k]["w"][0], lat_e=W[k]["e"][0], cook_deakin_km=dlon * DEG["cook_deakin"]["km"], globe_km=W[k]["globe_km"], sheet_km=W[k]["sheet_km"])
out = dict(stations=ST, noons={c: len(v) for c, v in N.items()}, pairs=res, deg=DEG, darwin_sydney=dict(dlon_deg=dar_syd_deg, dt_s=(h(LD["sydney"]) - h(LD["darwin"])) * 3600,
           closure_s=0.079, src="Baracchi (1913), p. 53"), widths=widths,
           sheet_deg_at_cook=dict(km=sheet_dist((-30.62, 130.42), (-30.77, 128.97)) / (130 + 25 / 60 - (128 + 58 / 60))))
# Darwin-Sydney east-west on his sheet and on the globe
dar, syd = (-12.4634, 130.8456), (-33.8568, 151.2153)
out["darwin_sydney"].update(sheet_km=sheet_dist(dar, syd), globe_km=geo_km(dar, syd))
dump(out, "test3_sun.json"); print(json.dumps({k: v for k, v in out.items() if k not in ("pairs",)}, indent=0, default=str)[:1500])

C = style()
fig, ax = plt.subplots(figsize=(11, 5))
for i, (k, c) in enumerate(zip([k for k in res if res[k]['used']], C)):
    r = res[k]; dd = [dt.date.fromisoformat(d) for d, _ in r["per_day"]]; v = np.array([x for _, x in r["per_day"]])
    ax.plot(dd, v - r["dlon_catalogue"], "o", ms=4, color=c, label=f"{ST[r['west']]['name']} to {ST[r['east']]['name']}: {r['dlon_mean']:.3f}° (sun) vs {r['dlon_catalogue']:.3f}° (station list), {r['used']} days")
ax.axhline(0, color="#888", lw=1); ax.set_ylabel("sun longitude difference minus station list (deg)")
ax.set_title("Longitude differences from the measured time of local noon (15° per hour)"); ax.legend(fontsize=8.5, loc="lower left")
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t3_sun.png"), dpi=110); plt.close(fig)

fig, ax = plt.subplots(figsize=(10, 4.6))
lab = ["Australia\nwidth", "Africa\nwidth"]
gl = [widths["aus"]["globe_km"], widths["afr"]["globe_km"]]; cd = [widths["aus"]["cook_deakin_km"], widths["afr"]["cook_deakin_km"]]; sh = [widths["aus"]["sheet_km"], widths["afr"]["sheet_km"]]
x = np.arange(2); w_ = 0.26
ax.bar(x - w_, cd, w_, color=C[2], label="longitude span × 95.6 km (measured degree, Cook to Deakin)")
ax.bar(x, gl, w_, color=C[1], label="ellipsoid distance between the coastal end points")
ax.bar(x + w_, sh, w_, color=C[3], label="his sheet")
for xi, vals in zip(x, zip(cd, gl, sh)):
    for o, v in zip((-w_, 0, w_), vals):
        ax.text(xi + o, v, f"{v:,.0f}", ha="center", va="bottom", fontsize=9)
ax.set_xticks(x); ax.set_xticklabels(lab); ax.set_ylabel("km"); ax.legend(fontsize=8.5); ax.set_title("East-west widths at the widest line")
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t3_widths.png"), dpi=110); plt.close(fig)
