"""Claim 1 (satellites): measured GPS pseudoranges and Doppler at KIRI and NAUR, measured closest approaches at 21 Pacific
GNSS stations, Sentinel-6A DORIS closest approaches at 57 beacons, laser ranges. Values from the orbit are kept apart.
Reads ../../pair_explorer/data, ../../measurements, ../../tarawa_nauru/data. Writes ../data/sat.json and ../figs/sat_*.png."""
import csv, json, math, os, re, statistics as stt, datetime as dt
from collections import Counter, defaultdict
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DOS = os.path.dirname(HERE)
import importlib.util as iu
sp = iu.spec_from_file_location("st", os.path.join(HERE, "scripts", "style.py")); ST = iu.module_from_spec(sp); sp.loader.exec_module(ST)
J = lambda p: json.load(open(os.path.join(DOS, p)))
G = J("pair_explorer/data/gnss.json"); D = J("pair_explorer/data/doris.json"); RC = J("pair_explorer/data/rangechange.json")
C = 299792458.0; OM = 7.2921151467e-5  # WGS 84 rotation rate of the Earth-fixed frame (standard value), for the orbit period only
out = {}


def elev(S, x):
    S, x = np.array(S, float), np.array(x, float); d = S - x
    return math.degrees(math.asin(np.dot(d / np.linalg.norm(d), x / np.linalg.norm(x))))


# A. pseudoranges (measured C1C) at KIRI and NAUR, every 5 min, with elevation from the orbit
ps = {}
for stn in ("KIRI", "NAUR"):
    rows = []
    for k, ep in enumerate(G["spp"][stn]):
        if not ep:
            continue
        for s in ep["s"]:
            sv, c1, c2, pif, cdts, rho, res, sx, sy, sz = s
            rng = pif + cdts - ep["clk"]  # measured range with the satellite and receiver clock terms applied
            rows.append(dict(k=k, sv=sv, c1=c1, rng=rng, el=elev((sx, sy, sz), ep["x"]), clk=ep["clk"]))
    mn = min(rows, key=lambda r: r["c1"]); mx = max(rows, key=lambda r: r["c1"])
    hi = [r for r in rows if r["el"] > 85]
    ps[stn] = dict(n=len(rows), epochs=sum(1 for e in G["spp"][stn] if e), sats=len({r["sv"] for r in rows}),
                   min_c1_km=mn["c1"] / 1e3, min_sv=mn["sv"], min_el=mn["el"], min_time=f"{mn['k'] * 300 // 3600:02d}:{mn['k'] * 300 % 3600 // 60:02d}",
                   min_rng_km=min(r["rng"] for r in rows) / 1e3, max_c1_km=mx["c1"] / 1e3, max_el=mx["el"],
                   above85_km=[min(r["c1"] for r in hi) / 1e3, max(r["c1"] for r in hi) / 1e3] if hi else None,
                   clk_m=[min(r["clk"] for r in rows), max(r["clk"] for r in rows)])
    ps[stn]["_rows"] = rows
out["pseudo"] = {k: {kk: vv for kk, vv in v.items() if kk != "_rows"} for k, v in ps.items()}

# raw RINEX: satellites of each system tracked over the day
for stn in ("KIRI", "NAUR"):
    seen = set(); hdr = True
    for line in open(os.path.join(DOS, f"tarawa_nauru/data/rinex/{stn}_2026305.rnx")):
        if hdr:
            hdr = "END OF HEADER" not in line; continue
        if line[0] in "GERCJS" and line[1:3].strip().isdigit():
            seen.add(line[:3])
    out["pseudo"][stn]["systems"] = dict(Counter(s[0] for s in seen))

# B. G29 range change from Doppler alone (explorer rangechange.json)
out["g29"] = {stn: {k: RC[f"{stn}_G29_1"][k] / 1e3 for k in ("shrank", "grew", "p_shrank", "p_grew", "p_tca")} for stn in ("KIRI", "NAUR")}

# C. GPS orbit (computed from the broadcast orbit): height, latitude reach, period
orb = {}
for sv, arr in G["sats"].items():
    P = np.array(arr, float).reshape(-1, 3) * 1e3
    r = np.linalg.norm(P, axis=1); lat = np.degrees(np.arcsin(P[:, 2] / r))
    V = np.gradient(P, 60.0, axis=0) + np.cross([0, 0, OM], P)
    w = np.linalg.norm(np.cross(P, V), axis=1) / r ** 2
    orb[sv] = dict(r_km=float(r.mean() / 1e3), h_km=float(r.mean() / 1e3 - 6371.0), lat_max=float(lat.max()), lat_min=float(lat.min()),
                   period_min=float(2 * math.pi / w.mean() / 60))
out["gps_orbit"] = dict(n=len(orb), h_km=[min(o["h_km"] for o in orb.values()), max(o["h_km"] for o in orb.values())],
                        lat_reach=[min(o["lat_min"] for o in orb.values()), max(o["lat_max"] for o in orb.values())],
                        period_min=[min(o["period_min"] for o in orb.values()), max(o["period_min"] for o in orb.values())],
                        period_median=stt.median(o["period_min"] for o in orb.values()))

# D. measured closest approaches across the 21 stations: direction of travel from station latitude against time
st = G["stations"]; tsec = lambda s: int(s[:2]) * 3600 + int(s[3:5]) * 60 + float(s[6:])
by = defaultdict(list)
for q in G["tca"]:
    by[q["sv"]].append((tsec(q["t"]), q["st"], st[q["st"]]["lat"]))
passes = []
for sv, L in by.items():
    L.sort(); grp = [[L[0]]]
    for x in L[1:]:
        (grp[-1].append(x) if x[0] - grp[-1][-1][0] < 2 * 3600 and x[1] not in {y[1] for y in grp[-1]} else grp.append([x]))
    for g in grp:
        lats = [x[2] for x in g]
        if len(g) >= 4 and max(lats) - min(lats) >= 20 and abs(np.corrcoef([x[0] for x in g], lats)[0, 1]) >= 0.8:
            t = np.array([x[0] for x in g]) / 3600; y = np.array(lats); p = np.polyfit(t, y, 1)
            r = np.corrcoef(t, y)[0, 1]
            passes.append(dict(sv=sv, n=len(g), t0=g[0][0], t1=g[-1][0], lat0=g[0][2], lat1=g[-1][2], st0=g[0][1], st1=g[-1][1], rate=float(p[0]),
                               r=float(r), dirn="north" if p[0] > 0 else "south", stations=[x[1] for x in g], span=max(lats) - min(lats)))
out["gps_dir"] = dict(passes=len(passes), north=sum(p["dirn"] == "north" for p in passes), south=sum(p["dirn"] == "south" for p in passes),
                      sats=len({p["sv"] for p in passes}), both=sorted({p["sv"] for p in passes if p["dirn"] == "north"} & {p["sv"] for p in passes if p["dirn"] == "south"}),
                      span_max=max(p["span"] for p in passes), tcas=len(G["tca"]), stations=len(st),
                      examples=sorted(passes, key=lambda p: -p["span"])[:8])

# E. DORIS: all measured closest approaches of 1 December 2026
B = D["beacons"]
ok = sorted([p for p in D["passes"] if p.get("status") == "ok" and p.get("tca")], key=lambda p: p["tca"])
heights = [p["sat_h_km"] for p in ok if p.get("sat_h_km")]
legs = []
for a, b in zip(ok, ok[1:]):
    if 0 < b["tca"] - a["tca"] < 900 and a["code"] != b["code"]:
        legs.append(np.sign(B[b["code"]]["lat"] - B[a["code"]]["lat"]))
rep = defaultdict(list)
for p in ok:
    rep[p["code"]].append(p["tca"])
one_orbit = [y - x for L in rep.values() for x, y in zip(L, L[1:]) if 100 * 60 < y - x < 125 * 60]
out["doris"] = dict(beacons=len(B), beacons_with_pass=len(rep), passes_ok=len(ok), lat_min=min(B[c]["lat"] for c in rep), lat_max=max(B[c]["lat"] for c in rep),
                    south_name=B[min(rep, key=lambda c: B[c]["lat"])]["name"], north_name=B[max(rep, key=lambda c: B[c]["lat"])]["name"],
                    sat_h=[min(heights), max(heights)], legs_north=int(sum(1 for x in legs if x > 0)), legs_south=int(sum(1 for x in legs if x < 0)),
                    one_orbit_n=len(one_orbit), one_orbit_med_min=stt.median(one_orbit) / 60 if one_orbit else None,
                    one_orbit_range_min=[min(one_orbit) / 60, max(one_orbit) / 60] if one_orbit else None,
                    period=D["period"], sigma_med_s=stt.median(p["sigma_s"] for p in ok), tle_minus_meas_med_s=stt.median(abs(p["tle_minus_meas_s"]) for p in ok))
# equator crossing longitudes (computed from the element set's track)
tr = np.array(D["track"], float); asc = []
for a, b in zip(tr, tr[1:]):
    if a[1] < 0 <= b[1]:
        f = -a[1] / (b[1] - a[1]); lon = a[2] + f * (((b[2] - a[2] + 180) % 360) - 180)
        asc.append((a[0] + f * (b[0] - a[0]), ((lon + 180) % 360) - 180))
sh = [((y[1] - x[1] + 180) % 360) - 180 for x, y in zip(asc, asc[1:])]
out["doris"]["asc_shift_deg"] = [min(sh), max(sh), stt.median(sh)]; out["doris"]["asc_n"] = len(asc)
out["doris"]["incl_deg"] = float(D["tle"][1].split()[2])
out["doris"]["track_lat_reach"] = [float(tr[:, 1].min()), float(tr[:, 1].max())]
# chains A and B (measured TCAs; foot points and heights from the element set)
out["chains"] = list(csv.DictReader(open(os.path.join(DOS, "measurements/doppler/chain.csv"))))

# F. laser ranging (ILRS normal points): measured two-way time of flight
slr = list(csv.DictReader(open(os.path.join(DOS, "measurements/slr/slr_min_ranges.csv"))))
withel = [r for r in slr if r["measured_elevation_deg"]]
mn = min(slr, key=lambda r: float(r["min_range_km"]))
yar = min([r for r in slr if r["station"] == "YARL"], key=lambda r: float(r["min_range_km"]))
out["slr"] = dict(passes=len(slr), stations=len({r["station"] for r in slr}), min=dict(st=mn["station"], name=mn["name"], km=float(mn["min_range_km"]), t=mn["time_utc"]),
                  yarragadee=dict(km=float(yar["min_range_km"]), t=yar["time_utc"]),
                  with_elev=[dict(st=r["station"], t=r["time_utc"], km=float(r["min_range_km"]), el=float(r["measured_elevation_deg"]),
                                  h_globe=float(r["height_globe_km"]), h_flat=float(r["height_flat_plane_km"])) for r in withel])
json.dump(out, open(os.path.join(HERE, "data", "sat.json"), "w"), indent=1, default=float)

# ---------------- figures
ST.apply()
fig, ax = plt.subplots(figsize=(12, 5))
for i, stn in enumerate(("KIRI", "NAUR")):
    R = ps[stn]["_rows"]
    ax.plot([r["el"] for r in R], [r["c1"] / 1e3 for r in R], ".", ms=2.5, color=ST.C[i + 1], alpha=.6, label=f"{stn}: measured C1C pseudorange, every 5 min ({len(R):,} values)")
ax.axhline(100, color=ST.C[3], lw=2); ax.text(60, 900, "62 miles (100 km): the presenter's height", color=ST.C[3], ha="center")
ax.set_ylim(0, 27000); ax.set_xlim(8, 90)
ax.set_xlabel("Elevation of the satellite at the station (°, from the broadcast orbit)"); ax.set_ylabel("Measured range (km)")
ax.set_title("GPS ranges measured at Tarawa (KIRI) and Nauru (NAUR), 1 November 2026"); ax.legend(loc="center left")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "sat_pseudoranges.png"), dpi=110); plt.close(fig)

fig, ax = plt.subplots(figsize=(12, 5.2))
ax.plot([p["tca"] / 3600 for p in ok], [B[p["code"]]["lat"] for p in ok], "o", ms=4, color=ST.C[0], label=f"Measured closest approach at a beacon ({len(ok)})")
for ch, col in (("A", ST.C[1]), ("B", ST.C[2])):
    rr = [r for r in out["chains"] if r["chain"] == ch]
    t = [tsec(r["tca_utc"][11:23]) / 3600 for r in rr]
    ax.plot(t, [float(r["beacon_lat"]) for r in rr], "-o", color=col, lw=2, ms=6, label=f"Chain {ch}: " + " → ".join(r["beacon"] for r in rr))
ax.axhline(0, color="#888", lw=.8)
ax.set_xlabel("Time, 1 December 2026 (h UTC)"); ax.set_ylabel("Beacon latitude (°, surveyed)"); ax.set_xlim(0, 24)
ax.set_title("Sentinel-6A: where and when it passed closest to each DORIS beacon (measured Doppler zero crossings)")
ax.legend(loc="lower right", fontsize=9); fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "sat_doris_day.png"), dpi=110); plt.close(fig)

fig, ax = plt.subplots(figsize=(12, 5))
ex = sorted(passes, key=lambda p: -p["span"])[:10]
for i, p in enumerate(ex):
    L = sorted(x for x in by[p["sv"]] if p["t0"] <= x[0] <= p["t1"])
    ax.plot([x[0] / 3600 for x in L], [x[2] for x in L], "-o", ms=4, color=ST.C[i % len(ST.C)], label=f"{p['sv']} ({p['dirn']}bound, {p['n']} stations)")
ax.axhline(0, color="#888", lw=.8); ax.set_xlabel("Measured time of closest approach, 1 November 2026 (h, GPS time)"); ax.set_ylabel("Station latitude (°, surveyed)")
ax.set_title("GPS satellites: the order in which the stations saw each closest approach"); ax.legend(fontsize=8, ncol=2)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "sat_gps_direction.png"), dpi=110); plt.close(fig)
print(json.dumps({k: v for k, v in out.items() if k not in ("chains",)}, indent=1, default=float)[:6000])
