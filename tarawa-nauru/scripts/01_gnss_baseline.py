"""KIRI (Tarawa) to NAUR (Nauru) baseline for every common day of the NGL IGS20 daily solutions."""
import json, math, numpy as np, datetime as dt
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from pyproj import Transformer, Geod
T = Transformer.from_crs("EPSG:4978", "EPSG:4979", always_xy=True)
geod = Geod(ellps="WGS84")


def read(p):
    out = {}
    for ln in open(p):
        f = ln.split()
        if len(f) < 6:
            continue
        out[f[1]] = (float(f[2]), float(f[3]), float(f[4]), float(f[5]), float(f[6]), float(f[7]), float(f[8]))
    return out


K, N = read("data/KIRI.txyz2"), read("data/NAUR.txyz2")
days = sorted(set(K) & set(N), key=lambda d: K[d][0])
rows = []
for d in days:
    k, n = K[d], N[d]
    chord = math.dist(k[1:4], n[1:4])
    lo1, la1, h1 = T.transform(*k[1:4]); lo2, la2, h2 = T.transform(*n[1:4])
    _, _, g = geod.inv(lo1, la1, lo2, la2)
    sig = math.sqrt(k[4] ** 2 + k[5] ** 2 + k[6] ** 2 + n[4] ** 2 + n[5] ** 2 + n[6] ** 2)
    rows.append((d, k[0], chord, g, la1, lo1, la2, lo2, sig))
t = np.array([r[1] for r in rows]); c = np.array([r[2] for r in rows]); g = np.array([r[3] for r in rows])
p = np.polyfit(t - 2015, g, 1)
res = g - np.polyval(p, t - 2015)
stats = dict(days=len(rows), first=rows[0][0], last=rows[-1][0], first_year=float(t[0]), last_year=float(t[-1]),
             geodesic_mean_m=float(g.mean()), geodesic_min_m=float(g.min()), geodesic_max_m=float(g.max()),
             geodesic_std_m=float(g.std()), trend_mm_per_year=float(p[0] * 1000), resid_std_mm=float(res.std() * 1000),
             chord_mean_m=float(c.mean()), last_geodesic_m=float(g[-1]), last_chord_m=float(c[-1]),
             kiri_last=dict(lat=rows[-1][4], lon=rows[-1][5]), naur_last=dict(lat=rows[-1][6], lon=rows[-1][7]))
json.dump(stats, open("data/gnss_baseline_stats.json", "w"), indent=1)
with open("data/gnss_baseline.csv", "w") as fh:
    fh.write("date,decimal_year,chord_m,geodesic_wgs84_m,kiri_lat,kiri_lon,naur_lat,naur_lon,sigma_xyz_m\n")
    for r in rows:
        fh.write(",".join(str(x) for x in r) + "\n")
plt.style.use("dark_background")
f, ax = plt.subplots(figsize=(12, 5.2), dpi=130)
ax.plot(t, (g - g.mean()) * 100, ".", ms=2, color="#7fb6ff", label="each day (NGL IGS20 daily solutions)")
ax.plot(t, np.polyval(p, t - 2015) * 100 - g.mean() * 100, color="#ffc428", lw=2, label=f"trend {p[0]*1000:+.1f} mm per year")
ax.set_ylim(-8, 8); ax.set_xlabel("year"); ax.set_ylabel("length minus mean (cm)")
ax.set_title(f"Tarawa (KIRI) to Nauru (NAUR): {len(rows):,} days, mean {g.mean()/1000:,.4f} km (WGS84 ellipsoid)")
ax.grid(alpha=.25); ax.legend(loc="upper left")
f.tight_layout(); f.savefig("figs/gnss_baseline.png"); print(json.dumps(stats, indent=1))
