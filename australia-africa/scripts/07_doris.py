"""Test 4: one satellite (Sentinel-6A) timed at the west and the east (or north and south) of each continent.
Measured: DORIS closest-approach times (TCA, zero crossing of the measured Doppler) at the ground beacons on 1 December 2026
(pair_explorer/data/doris.json, made from the raw DORIS RINEX file). Laser: Sentinel-6A passes at Yarragadee (YARL) and
Hartebeesthoek (HARL), with Doppler Kit's closest distance and speed from the laser ranges (claim_tests/data/slr_passes.csv).
Computed: the satellite's sub-point at each TCA and along the track every 20 s (from the element set, as in the DORIS chain).
Per segment: time between the two TCAs (measured); distance between the sub-points on the globe (WGS84) and on the presenter's
sheet; the speed each needs; the same along the 20 s track (sum of the steps). Writes ../data/test4_doris.json, ../figs/t4_*.png."""
import csv
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from common import *
D = json.load(open(os.path.join(DOS, "pair_explorer", "data", "doris.json")))
B = D["beacons"]; P = [p for p in D["passes"] if p["status"] == "ok"]
TR = np.array(D["track"])  # [t_s, lat, lon, h_km]
SEG = [("YASB", "MSPB", "Australia"), ("MSPB", "YASB", "Australia"), ("LICB", "DJIB", "Africa"), ("DJIB", "LICB", "Africa"), ("HBMB", "DJIB", "Africa"), ("DJIB", "HBMB", "Africa"), ("LICB", "HBMB", "Africa"), ("HBMB", "LICB", "Africa")]


def track_len(t0, t1):
    m = (TR[:, 0] >= t0) & (TR[:, 0] <= t1); pts = TR[m]
    # end points from the track at the TCA times (linear in time between the 20 s samples)
    lat0, lon0 = np.interp(t0, TR[:, 0], TR[:, 1]), np.interp(t0, TR[:, 0], np.unwrap(np.radians(TR[:, 2])) * 180 / np.pi)
    lat1, lon1 = np.interp(t1, TR[:, 0], TR[:, 1]), np.interp(t1, TR[:, 0], np.unwrap(np.radians(TR[:, 2])) * 180 / np.pi)
    seq = [(lat0, lon0)] + [(a, b) for a, b in pts[:, 1:3]] + [(lat1, lon1)]
    g = sum(geo_km(a, b) for a, b in zip(seq, seq[1:])); s = sum(sheet_dist(a, b) for a, b in zip(seq, seq[1:]))
    return g, s, seq


rows = []
for a, b, cont in SEG:
    for pa in [p for p in P if p["code"] == a]:
        nb = [p for p in P if p["code"] == b and 0 < p["tca"] - pa["tca"] < 1200]
        if not nb:
            continue
        pb = nb[0]; dt_ = pb["tca"] - pa["tca"]
        fa, fb = tuple(pa["foot"]), tuple(pb["foot"])
        g = geo_km(fa, fb); s = sheet_dist(fa, fb); gt, st, seq = track_len(pa["tca"], pb["tca"])
        rows.append(dict(continent=cont, a=a, b=b, a_name=B[a]["name"], b_name=B[b]["name"], tca_a=pa["tca_iso"][11:23], tca_b=pb["tca_iso"][11:23],
                         sig_a=pa["sigma_s"], sig_b=pb["sigma_s"], dt_s=dt_, foot_a=fa, foot_b=fb, globe_km=g, sheet_km=s, globe_kms=g / dt_, sheet_kms=s / dt_,
                         track_globe_kms=gt / dt_, track_sheet_kms=st / dt_, tle_minus_meas_ms=[pa["tle_minus_meas_s"] * 1000, pb["tle_minus_meas_s"] * 1000],
                         beacon_km_globe=geo_km((B[a]["lat"], B[a]["lon"]), (B[b]["lat"], B[b]["lon"])),
                         beacon_km_sheet=sheet_dist((B[a]["lat"], B[a]["lon"]), (B[b]["lat"], B[b]["lon"])), seq=seq[::6]))
        print(cont, a, b, rows[-1]["tca_a"], rows[-1]["tca_b"], round(dt_, 3), round(g / dt_, 3), round(s / dt_, 3), round(gt / dt_, 3), round(st / dt_, 3))

# the whole day: track speed on the globe and on the sheet, per 20 s step, over each continent's box
def box_speeds(latr, lonr):
    out = []
    for p, q in zip(TR[:-1], TR[1:]):
        if latr[0] <= p[1] <= latr[1] and lonr[0] <= p[2] <= lonr[1] and latr[0] <= q[1] <= latr[1] and lonr[0] <= q[2] <= lonr[1]:
            dt_ = q[0] - p[0]; out.append((geo_km(p[1:3], q[1:3]) / dt_, sheet_dist(p[1:3], q[1:3]) / dt_))
    return np.array(out)


BX = {"Australia": ((-39, -11), (113, 154)), "Africa": ((-35, 37), (-17, 51))}
bs = {k: box_speeds(*v) for k, v in BX.items()}
bstat = {k: dict(n=len(v), globe_med=float(np.median(v[:, 0])), globe_min=float(v[:, 0].min()), globe_max=float(v[:, 0].max()),
                 sheet_med=float(np.median(v[:, 1])), sheet_min=float(v[:, 1].min()), sheet_max=float(v[:, 1].max())) for k, v in bs.items()}
print(bstat)
slr = [r for r in csv.DictReader(open(os.path.join(DOS, "claim_tests", "data", "slr_passes.csv"))) if r["satellite"] == "Sentinel-6A" and r["station"] in ("YARL", "HARL")]
sl = {st: dict(n=len(v), speed_min=min(float(r["dk_speed_km_s"]) for r in v), speed_max=max(float(r["dk_speed_km_s"]) for r in v),
               speed_med=float(np.median([float(r["dk_speed_km_s"]) for r in v])), first=min(r["shortest_range_utc"] for r in v)[:10], last=max(r["shortest_range_utc"] for r in v)[:10])
      for st in ("YARL", "HARL") for v in [[r for r in slr if r["station"] == st]]}
print(sl)
dump(dict(segments=rows, box=bstat, slr=sl, satellite=D["satellite"], date=D["date"], period_min=D["period"]["median_min"],
          slr_stations_au=["YARL"], note_stromlo="Mount Stromlo laser station (STL3, 7825) has no normal points in the December 2026 files"), "test4_doris.json")

C = style()
fig, ax = plt.subplots(figsize=(10.5, 4.8))
for i, (k, c) in enumerate((("Australia", C[0]), ("Africa", C[1]))):
    v = bs[k]
    ax.scatter(v[:, 0], np.full(len(v), i + 0.12) + np.random.default_rng(2).uniform(-.06, .06, len(v)), s=8, color="#9aa6b8", alpha=.7)
    ax.scatter(v[:, 1], np.full(len(v), i - 0.12) + np.random.default_rng(3).uniform(-.06, .06, len(v)), s=8, color=c, alpha=.8)
ax.set_yticks([0, 1]); ax.set_yticklabels(["over Australia", "over Africa"])
ax.set_xlabel("speed of the sub-point, km/s (grey: globe; colour: his sheet)")
ax.set_title("Sentinel-6A, 1 December 2026: one satellite, every 20 s step over each continent")
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t4_speeds.png"), dpi=110); plt.close(fig)
