"""Claim 1 supplement: satellite laser ranging (ILRS CRD v2 normal points from the EUROLAS Data Center).
Range of each normal point = two-way time of flight x c / 2 (measured). Every pass also runs through Doppler Kit laser mode
(doppler-kit laser FILE --out DIR); its per-pass closest distance d and speed v are read back from the CSV it writes.
Station positions: ILRS site logs ("Approximate Position" block). Sheet distances: doris_sim/scripts/presenter_proj.py.
Element sets (CelesTrak) give period, inclination and height band: computed values, kept apart from the measured ones.
Writes ../data/slr.json, ../data/slr_passes.csv, ../figs/slr_min_range.png, ../figs/slr_map.png."""
import csv, datetime as dt, glob, json, math, os, re, subprocess, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DOS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(DOS, "doris_sim", "scripts")); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from presenter_proj import proj
import style
RAW = os.path.join(HERE, "data", "raw", "slr")
DK = "TOOLS/doppler-kit/target/release/doppler-kit"
TMP = "WORK/slr/dk"
C = 299792.458
EPOCH = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
W0, W1 = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc), dt.datetime(2026, 12, 11, tzinfo=dt.timezone.utc)
S6_NOV0 = dt.datetime(2026, 11, 23, tzinfo=dt.timezone.utc)  # Sentinel-6A core set (doris_sim corroboration files) starts here
NICE = {"ajisai": "Ajisai", "beidou3m3": "BeiDou-3 M3", "cryosat2": "CryoSat-2", "etalon1": "Etalon-1", "etalon2": "Etalon-2",
        "galileo210": "Galileo 210", "galileo214": "Galileo 214", "icesat2": "ICESat-2", "jason3": "Jason-3", "lageos1": "LAGEOS-1",
        "lageos2": "LAGEOS-2", "lares": "LARES", "lares2": "LARES-2", "sentinel3a": "Sentinel-3A", "sentinel3b": "Sentinel-3B",
        "sentinel6a": "Sentinel-6A", "starlette": "Starlette", "stella": "Stella", "swarma": "Swarm A", "swarmb": "Swarm B"}

# ---------------------------------------------------------------- stations from the ILRS site logs
ST = {}
for fn in sorted(glob.glob(os.path.join(RAW, "sites", "*.log"))):
    t = open(fn, errors="replace").read()
    code = os.path.basename(fn)[:4].upper()
    g = lambda k: re.search(k + r"[^:]*:\s*(.+)", t).group(1).strip()
    def deg(s):
        v, h = s.split()[:2]; v = float(v)
        return -v if h in ("S", "W") else v
    lat, lon = deg(g("Latitude")), deg(g("Longitude"))
    lon = (lon + 180) % 360 - 180
    city, country = g("City or Town"), g("Country")
    ST[code] = dict(code=code, lat=lat, lon=lon, X=float(g("X coordinate")) / 1e3, Y=float(g("Y coordinate")) / 1e3, Z=float(g("Z coordinate")) / 1e3,
                    city=city, country=re.sub(r"\s+", " ", country), log=os.path.basename(fn))
PLACE = {"AREL": "Arequipa, Peru", "BADL": "Badary, Russia", "BEIL": "Beijing, China", "CHAL": "Changchun, China", "GODL": "Greenbelt, USA",
         "GRSM": "Grasse, France", "GRZL": "Graz, Austria", "HA4T": "Haleakala, Hawaii", "HARL": "Hartebeesthoek, South Africa",
         "HERL": "Herstmonceux, UK", "IRKL": "Irkutsk, Russia", "IZ1L": "Izana, Tenerife", "JFNL": "Wuhan, China", "KTZL": "Katzively, Crimea",
         "MATM": "Matera, Italy", "MDVS": "Mendeleevo, Russia", "MONL": "Monument Peak, USA", "POT3": "Potsdam, Germany",
         "SFEL": "San Fernando, Spain", "SHA2": "Shanghai, China", "SISL": "Simosato, Japan", "SVEL": "Svetloe, Russia",
         "THTL": "Papeete, Tahiti", "TKBL": "Tsukuba, Japan", "WETL": "Wettzell, Germany", "YARL": "Yarragadee, Australia",
         "YEBL": "Yebes, Spain", "ZIML": "Zimmerwald, Switzerland"}
for k, v in ST.items():
    v["name"] = PLACE.get(k, f'{v["city"].title()}, {v["country"]}')


def sheet_km(a, b):
    return float(math.dist(proj(ST[a]["lat"], ST[a]["lon"]), proj(ST[b]["lat"], ST[b]["lon"])))


def chord_km(a, b):
    return math.dist([ST[a][k] for k in "XYZ"], [ST[b][k] for k in "XYZ"])


# ---------------------------------------------------------------- CRD reader (same rules as doppler-kit src/slr.rs read_crd)
def read_crd(fn):
    passes, st, sat, cur = [], "", "", None
    for line in open(fn, errors="replace"):
        w = line.split()
        if not w:
            continue
        h = w[0].lower()
        if h == "h2" and len(w) > 1:
            st = w[1]
        elif h == "h3" and len(w) > 1:
            sat = w[1]
        elif h == "h4" and len(w) > 4:
            cur = dict(station=st, sat=sat, day=dt.datetime(int(w[2]), int(w[3]), int(w[4]), tzinfo=dt.timezone.utc), t=[], r=[], ang=[])
            passes.append(cur)
        elif h == "11" and cur is not None and len(w) > 2:
            cur["t"].append(float(w[1])); cur["r"].append(float(w[2]) * C / 2)
        elif h == "30" and cur is not None and len(w) > 5 and w[5] == "3":  # angle origin 3: measured by the telescope encoders
            cur["ang"].append((float(w[1]), float(w[2]), float(w[3])))
    out = []
    for p in passes:
        if len(p["t"]) < 5:
            continue
        t0 = p["t"][0]
        roll = lambda x: x + 86400 if x < t0 - 43200 else x
        o = sorted(range(len(p["t"])), key=lambda i: roll(p["t"][i]))
        p["t"] = [roll(p["t"][i]) for i in o]; p["r"] = [p["r"][i] for i in o]
        p["ang"] = [(roll(a), az, el) for a, az, el in p["ang"]]
        out.append(p)
    return out


def dk_run(fn):
    stem = os.path.splitext(os.path.basename(fn))[0]
    csvp = os.path.join(TMP, f"{stem}_slr.csv")
    os.makedirs(TMP, exist_ok=True)
    subprocess.run(["nice", "-n", "19", DK, "laser", fn, "--out", TMP], check=True, capture_output=True)
    return list(csv.DictReader(open(csvp)))


ts = lambda d: d.isoformat()[:19].replace("+00:00", "")
FILES = sorted(glob.glob(os.path.join(RAW, "*_202612.np2"))) + sorted(glob.glob(os.path.join(RAW, "sentinel6a_nov", "*.np2")))
P, seen = [], set()
for fn in FILES:
    ps, dk = read_crd(fn), dk_run(fn)
    assert len(ps) == len(dk), (fn, len(ps), len(dk))
    for p, d in zip(ps, dk):
        assert p["station"] == d["station"] and p["sat"] == d["satellite"], (fn, p["station"], d)
        t = [p["day"] + dt.timedelta(seconds=x) for x in p["t"]]
        sat = p["sat"].lower()
        lo = S6_NOV0 if sat == "sentinel6a" else W0
        if not (lo <= t[0] < W1):
            continue
        key = (sat, p["station"], round(t[0].timestamp()))
        if key in seen:
            continue
        seen.add(key)
        r = np.array(p["r"]); k = int(r.argmin())
        tsec = np.array([(x - EPOCH).total_seconds() for x in t])
        els = []
        for ta, az, el in p["ang"]:  # range at the angle time from the normal points either side (within 60 s)
            tt = (p["day"] - EPOCH).total_seconds() + ta
            if tsec[0] - 1 <= tt <= tsec[-1] + 1:
                j = int(np.searchsorted(tsec, tt))
                if min(abs(tsec[max(j - 1, 0)] - tt), abs(tsec[min(j, len(tsec) - 1)] - tt)) <= 60:
                    rr = float(np.interp(tt, tsec, r)); els.append((el, rr, rr * math.sin(math.radians(el)), tt))
        hb = max(els, key=lambda e: e[2]) if els else None
        P.append(dict(sat=sat, name=NICE[sat], st=p["station"], t0=tsec[0], t1=tsec[-1], tmin=float(tsec[k]), n=len(r), rmin=float(r[k]), r0=float(r[0]), r1=float(r[-1]),
                      dur_min=(tsec[-1] - tsec[0]) / 60, dk_d=float(d["d_km"]), dk_v=float(d["v_km_s"]), dk_rms=float(d["fit_miss_m_rms"]), dk_closest=d["closest_utc"][:19],
                      file=os.path.relpath(fn, RAW), r_t=list(zip(tsec.tolist(), r.tolist())),
                      el_max=(max(e[0] for e in els) if els else None), h_flat=(hb[2] if hb else None), h_flat_el=(hb[0] if hb else None),
                      h_flat_r=(hb[1] if hb else None), h_flat_t=(hb[3] if hb else None), n_ang=len(els)))
# one pass per satellite, station and time: some passes come twice (two releases or two detectors); keep the one with more points
P.sort(key=lambda p: (p["sat"], p["st"], p["tmin"]))
DUP = 0
for i in range(len(P) - 1, 0, -1):
    a, b = P[i - 1], P[i]
    if a["sat"] == b["sat"] and a["st"] == b["st"] and abs(a["tmin"] - b["tmin"]) < 600:
        DUP += 1
        P.pop(i if a["n"] >= b["n"] else i - 1)
P.sort(key=lambda p: p["t0"])
iso = lambda s: dt.datetime.fromtimestamp(s, dt.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
print(len(P), "passes", len({p["st"] for p in P}), "stations", len({p["sat"] for p in P}), "satellites")

# ---------------------------------------------------------------- element sets (computed)
MU, RS = 398600.4418, 6371.0
EL = {}
for fn in glob.glob(os.path.join(RAW, "elsets", "*.tle")):
    L = [l.rstrip() for l in open(fn) if l.strip()]
    l1, l2 = L[1], L[2]
    sat = os.path.basename(fn).rsplit("_", 1)[0]
    inc, ecc, n = float(l2[8:16]), float("0." + l2[26:33]), float(l2[52:63])
    T = 1440 / n; a = (MU * (T * 60 / (2 * math.pi)) ** 2) ** (1 / 3)
    yy, doy = int(l1[18:20]), float(l1[20:32])
    ep = dt.datetime(2000 + yy, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(days=doy - 1)
    EL[sat] = dict(norad=int(l1[2:7]), period_min=T, incl=inc, h_lo=a * (1 - ecc) - RS, h_hi=a * (1 + ecc) - RS, lat_reach=min(inc, 180 - inc), epoch=ep.strftime("%Y-%m-%d %H:%M"))

# ---------------------------------------------------------------- per satellite (measured)
SOUTH, NORTH = -15.0, 15.0
FAR_S, FAR_N = -25.0, 45.0


def eq_cross_lon(a, b):
    """Longitude where the great circle from station a to station b crosses the equator (stations on opposite sides)."""
    v = lambda k: np.array([math.cos(math.radians(ST[k]["lat"])) * math.cos(math.radians(ST[k]["lon"])),
                            math.cos(math.radians(ST[k]["lat"])) * math.sin(math.radians(ST[k]["lon"])), math.sin(math.radians(ST[k]["lat"]))])
    A, B = v(a), v(b); x = np.cross(np.cross(A, B), [0, 0, 1.0]); x /= np.linalg.norm(x)
    if np.dot(x, A + B) < 0:
        x = -x
    return math.degrees(math.atan2(x[1], x[0]))


def bound_speed(pa, pb, dist):
    """Lowest straight-line speed that links every normal point of pass A to every normal point of pass B when the stations
    are `dist` km apart: |S_A - S_B| >= dist - r_A - r_B (triangle inequality), over the time between the two points."""
    best = 0.0
    for ta, ra in pa["r_t"]:
        for tb, rb in pb["r_t"]:
            if tb != ta:
                best = max(best, (dist - ra - rb) / abs(tb - ta))
    return best


sats = {}
for p in P:
    sats.setdefault(p["sat"], []).append(p)
SAT, NS, CIRC = [], [], []
for s, ps in sats.items():
    per_st = {}
    for p in ps:
        per_st.setdefault(p["st"], []).append(p)
    st_min = {k: min(v, key=lambda p: p["rmin"]) for k, v in per_st.items()}
    m = min(ps, key=lambda p: p["rmin"])
    rep = []
    for k, v in per_st.items():
        v = sorted(v, key=lambda p: p["tmin"])
        rep += [(b["tmin"] - a["tmin"]) / 60 for a, b in zip(v, v[1:]) if b["t0"] - a["t1"] > 30 * 60]  # separate passes: 30 min or more apart
    hf = [p for p in ps if p["h_flat"]]
    hfm = max(hf, key=lambda p: p["h_flat"]) if hf else None
    # north-south pairs: one station 15 deg S or more, one 15 deg N or more, shortest-range moments within one element-set period
    per = EL[s]["period_min"]
    low = m["rmin"] < 3000  # Doppler Kit's straight-path fit (+-3 min) holds only for near passes; for the high satellites its v is not used
    pairs = []
    for a in ps:
        for b in ps:
            if not (ST[a["st"]]["lat"] <= SOUTH and ST[b["st"]]["lat"] >= NORTH):
                continue
            gap = abs(b["tmin"] - a["tmin"]) / 60
            if gap <= min(60.0, per / 2):
                first, second = (a, b) if a["tmin"] < b["tmin"] else (b, a)
                dirn = "north" if first is a else "south"
                sk, ck = sheet_km(a["st"], b["st"]), chord_km(a["st"], b["st"])
                xl = eq_cross_lon(a["st"], b["st"]); zone = abs(xl) >= 140
                pairs.append(dict(sat=s, name=NICE[s], s_st=a["st"], n_st=b["st"], first=first["st"], second=second["st"], dirn=dirn, gap_min=gap,
                                  t_first=iso(first["tmin"]), t_second=iso(second["tmin"]), r_first=first["rmin"], r_second=second["rmin"],
                                  globe_chord_km=ck, sheet_km=sk, v_globe_bound=bound_speed(first, second, ck), v_sheet_bound=bound_speed(first, second, sk),
                                  v_sheet_simple=sk / (gap * 60), v_dk=([first["dk_v"], second["dk_v"]] if low else None), zone=zone, cross_lon=xl))
    pairs.sort(key=lambda q: q["gap_min"])
    NS += pairs
    circ = []
    for a in ps:
        for b in ps:
            if ST[a["st"]]["lat"] <= FAR_S and ST[b["st"]]["lat"] >= FAR_N:
                gap = abs(b["tmin"] - a["tmin"]) / 60
                if gap <= per:
                    circ.append(dict(sat=s, name=NICE[s], s_st=a["st"], n_st=b["st"], gap_min=gap, first=(a if a["tmin"] < b["tmin"] else b)["st"],
                                     t_s=iso(a["tmin"]), t_n=iso(b["tmin"]), r_s=a["rmin"], r_n=b["rmin"]))
    circ.sort(key=lambda q: q["gap_min"])
    CIRC += circ[:3]
    lats = [ST[k]["lat"] for k in per_st]
    SAT.append(dict(sat=s, name=NICE[s], passes=len(ps), stations=len(per_st), st_south=min(lats), st_north=max(lats),
                    t_first=iso(min(p["t0"] for p in ps)), t_last=iso(max(p["t1"] for p in ps)),
                    rmin=m["rmin"], rmin_st=m["st"], rmin_t=iso(m["tmin"]),
                    st_min_lo=min(v["rmin"] for v in st_min.values()), st_min_hi=max(v["rmin"] for v in st_min.values()),
                    rmax=max(max(r for _, r in p["r_t"]) for p in ps),
                    rep_min=(min(rep) if rep else None), rep_med=(float(np.median(rep)) if rep else None), rep_n=len(rep),
                    h_flat=(hfm["h_flat"] if hfm else None), h_flat_st=(hfm["st"] if hfm else None), h_flat_el=(hfm["h_flat_el"] if hfm else None),
                    h_flat_r=(hfm["h_flat_r"] if hfm else None), h_flat_t=(iso(hfm["h_flat_t"]) if hfm else None), passes_with_angles=len(hf),
                    ns_pairs=len(pairs), ns_north=sum(q["dirn"] == "north" for q in pairs), ns_south=sum(q["dirn"] == "south" for q in pairs),
                    circ=len(circ), ratio_100=m["rmin"] / 100.0, el=EL[s]))
SAT.sort(key=lambda r: r["rmin"])

# best pair per (satellite, station pair) for the page table
best = {}
for q in NS:
    k = (q["sat"], q["s_st"], q["n_st"])
    if k not in best or q["gap_min"] < best[k]["gap_min"]:
        best[k] = q
NSB = sorted(best.values(), key=lambda q: q["gap_min"])
ZONE = [q for q in NSB if q["zone"]]
IMP = [q for q in NSB if q["v_dk"] and q["v_sheet_bound"] > max(q["v_dk"])]
GLOBE_OK = sum(1 for q in NSB if q["v_dk"] and q["v_globe_bound"] <= min(q["v_dk"]))
out = dict(duplicates_dropped=DUP, ns_near=sum(1 for q in NSB if q["v_dk"]), globe_ok=GLOBE_OK, window="1 to 10 December 2026 (Sentinel-6A: 23 November to 10 December 2026)", passes=len(P), stations=len({p["st"] for p in P}), satellites=len(SAT),
           points=sum(p["n"] for p in P), sat=SAT, ns_pairs_all=len(NS), ns=NSB, zone=ZONE, impossible=IMP, circ=CIRC,
           stations_used={k: dict(name=ST[k]["name"], lat=ST[k]["lat"], lon=ST[k]["lon"], log=ST[k]["log"], passes=sum(p["st"] == k for p in P))
                          for k in sorted({p["st"] for p in P})},
           min_all=min(P, key=lambda p: p["rmin"])["rmin"], el_epochs=sorted({v["epoch"][:10] for v in EL.values()}))
for p in P:
    p.pop("r_t")
json.dump(out, open(os.path.join(HERE, "data", "slr.json"), "w"), indent=1)
with open(os.path.join(HERE, "data", "slr_passes.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["satellite", "station", "station_lat", "station_lon", "start_utc", "end_utc", "duration_min", "normal_points", "shortest_range_km", "shortest_range_utc",
                "range_at_start_km", "range_at_end_km", "dk_closest_d_km", "dk_speed_km_s", "dk_fit_miss_m_rms", "max_measured_elevation_deg", "flat_plane_height_km", "file"])
    for p in P:
        w.writerow([p["name"], p["st"], ST[p["st"]]["lat"], ST[p["st"]]["lon"], iso(p["t0"]), iso(p["t1"]), f'{p["dur_min"]:.1f}', p["n"], f'{p["rmin"]:.3f}', iso(p["tmin"]),
                    f'{p["r0"]:.3f}', f'{p["r1"]:.3f}', p["dk_d"], p["dk_v"], p["dk_rms"], "" if p["el_max"] is None else f'{p["el_max"]:.2f}',
                    "" if p["h_flat"] is None else f'{p["h_flat"]:.1f}', p["file"]])
for r in SAT:
    print(f'{r["name"]:12s} {r["passes"]:4d} passes {r["stations"]:2d} st  min {r["rmin"]:9.1f} km  st-min {r["st_min_lo"]:8.0f}-{r["st_min_hi"]:8.0f}  flat h {r["h_flat"] or 0:8.0f}  NS {r["ns_pairs"]} circ {r["circ"]}  T {r["el"]["period_min"]:.1f}')
print("NS best pairs", len(NSB), "zone", len(ZONE), "sheet-impossible", len(IMP))
for q in NSB[:12]:
    print(q["name"], q["first"], "->", q["second"], f'{q["gap_min"]:.1f} min', f'r {q["r_first"]:.0f}/{q["r_second"]:.0f}', f'sheet {q["sheet_km"]:.0f} km bound {q["v_sheet_bound"]:.2f} km/s globe {q["v_globe_bound"]:.2f} dk {q["v_dk"]}')
for q in ZONE[:8]:
    print("ZONE", q["name"], q["first"], "->", q["second"], f'{q["gap_min"]:.1f} min sheet {q["sheet_km"]:.0f} bound {q["v_sheet_bound"]:.2f} globe {q["v_globe_bound"]:.2f}')

# ---------------------------------------------------------------- figures
style.apply()
fig, ax = plt.subplots(figsize=(11, 6.6))
y = np.arange(len(SAT))
for i, r in enumerate(SAT):
    ax.plot([r["st_min_lo"], r["st_min_hi"]], [i, i], color=style.C[1], lw=5, alpha=.55, solid_capstyle="butt")
    ax.plot(r["rmin"], i, "o", color=style.C[2], ms=7)
    ax.text(r["st_min_hi"] * 1.08, i, f'{r["rmin"]:,.0f} km  ({r["stations"]} stations, {r["passes"]} passes)', va="center", fontsize=9, color="#dde3ec")
ax.axvline(100, color=style.C[3], lw=2); ax.text(108, 1.5, "100 km\n(62 miles,\nthe claim)", color=style.C[3], fontsize=9, va="center")
ax.set_xscale("log"); ax.set_xlim(60, 2.2e5); ax.set_yticks(y); ax.set_yticklabels([r["name"] for r in SAT]); ax.invert_yaxis()
ax.set_xlabel("measured laser range, km (log scale)")
ax.set_title("Shortest measured laser range per satellite (green dot) and the spread of each station's shortest range (blue bar)")
ax.plot([], [], "o", color=style.C[2], label="shortest range of all stations"); ax.plot([], [], color=style.C[1], lw=5, alpha=.55, label="shortest range at each station: lowest to highest")
ax.legend(loc="upper right", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "slr_min_range.png"), dpi=130); plt.close(fig)

land = json.load(open(os.path.join(RAW, "ne_110m_land.geojson")))
fig, ax = plt.subplots(figsize=(13, 6.8))
for f in land["features"]:
    g = f["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for poly in polys:
        xy = np.array(poly[0]); [ax.fill(xy[:, 0] + sh, xy[:, 1], color="#1e2838", lw=0) for sh in (0, 360)]
ax.axhline(0, color="#ffc428", lw=.8, ls="--")
for q in NSB:
    va, vb = (np.array([math.cos(math.radians(ST[k]["lat"])) * math.cos(math.radians(ST[k]["lon"])), math.cos(math.radians(ST[k]["lat"])) * math.sin(math.radians(ST[k]["lon"])),
                        math.sin(math.radians(ST[k]["lat"]))]) for k in (q["s_st"], q["n_st"]))
    om = math.acos(float(np.clip(va @ vb, -1, 1))); f = np.linspace(0, 1, 120)
    pts = np.array([(math.sin((1 - x) * om) * va + math.sin(x * om) * vb) / math.sin(om) for x in f])
    glat = np.degrees(np.arcsin(pts[:, 2])); glon = np.unwrap(np.radians(np.degrees(np.arctan2(pts[:, 1], pts[:, 0])))); glon = np.degrees(glon)
    for sh in (-360, 0, 360):  # great-circle arc between the two stations, drawn wherever it falls in the frame
        ax.plot(glon + sh, glat, color=(style.C[3] if q["zone"] else style.C[4]), lw=(2.2 if q["zone"] else 1.0), alpha=.75)
for k, v in out["stations_used"].items():
    for sh in ((0, 360) if v["lon"] < -140 else (0,)):
        ax.plot(v["lon"] + sh, v["lat"], "o", color=style.C[0], ms=6, zorder=5)
        ax.text(v["lon"] + sh + 1.5, v["lat"] + 1.2, k, fontsize=7.5, color="#dde3ec", zorder=6)
ax.plot([], [], color=style.C[4], label="same satellite at a southern and a northern station, under 60 min apart (great circle between the stations)")
ax.plot([], [], color=style.C[3], lw=2.2, label="the same, the station-to-station line crosses the equator within 40° of the 180° line")
ax.plot([], [], "o", color=style.C[0], label="laser station (ILRS site log)")
ax.set_xlim(-180, 220); ax.set_ylim(-60, 75); ax.set_xlabel("longitude (°)"); ax.set_ylabel("latitude (°)"); ax.legend(loc="lower left", fontsize=9)
ax.set_title(f'{out["stations"]} laser stations and the north-south pairs they measured, {out["window"]}')
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "slr_map.png"), dpi=130); plt.close(fig)
