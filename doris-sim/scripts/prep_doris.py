"""Full-day Sentinel-6A DORIS processing for the simulator.
Measured: L1 phase per beacon (RINEX DORIS 3.0, 1 Dec 2026). Range rate = lambda1 x dL1/dt (lambda1 = c / 2036.25 MHz).
TCA = zero crossing of the range rate (straight-line fit within +/-40 s). The element set (SGP4) is used for the sign and a
small constant of each pass's range rate, for the foot point at each measured TCA, and for the drawn track."""
import sys, json, math, datetime as dt, pathlib, csv
import numpy as np
from sgp4.api import Satrec, jday
from scipy.optimize import least_squares
from geographiclib.geodesic import Geodesic

HERE = pathlib.Path(__file__).resolve().parent
DOP = HERE.parent.parent / "measurements" / "doppler"
sys.path.insert(0, str(DOP / "scripts")); sys.path.insert(0, str(HERE))
import rinex_doris as R
import presenter_proj as PP

C = 299792458.0; F1 = 2036.25e6; LAM1 = C / F1; TAI_UTC = 37.0
A_WGS, F_WGS = 6378137.0, 1 / 298.257223563; E2 = F_WGS * (2 - F_WGS); RS = 6371.0
RAW = DOP / "raw" / "s6arx26335.001"; SNX = DOP / "raw" / "ids_master13.0.snx"; TLE = DOP / "raw" / "s6a_46984.tle"
DAY0 = dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc)


def llh2xyz(lon, lat, h):
    p, l = math.radians(lat), math.radians(lon); n = A_WGS / math.sqrt(1 - E2 * math.sin(p) ** 2)
    return np.array(((n + h) * math.cos(p) * math.cos(l), (n + h) * math.cos(p) * math.sin(l), (n * (1 - E2) + h) * math.sin(p)))


def xyz2llh(x, y, z):
    lon = math.atan2(y, x); p = math.hypot(x, y); lat = math.atan2(z, p * (1 - E2))
    for _ in range(6):
        n = A_WGS / math.sqrt(1 - E2 * math.sin(lat) ** 2); h = p / math.cos(lat) - n; lat = math.atan2(z, p * (1 - E2 * n / (n + h)))
    return math.degrees(lon), math.degrees(lat), h


def site_coords(path):
    out, on = {}, False
    for l in open(path, encoding="latin-1"):
        if l.startswith("+SITE/ID"): on = True; continue
        if l.startswith("-SITE/ID"): break
        if on and not l.startswith("*"):
            code = l[1:5]; name = l[21:43].strip()
            lon = int(l[44:47]) + int(l[48:50]) / 60 + float(l[51:55]) / 3600
            s = l[56:59]; lat = abs(int(s)) + int(l[60:62]) / 60 + float(l[63:67]) / 3600
            lat = -lat if s.strip().startswith("-") else lat
            out[code] = dict(name=name, lat=lat, lon=lon - 360 if lon > 180 else lon, h=float(l[68:75]), domes=l[9:18].strip())
    return out


SITES = site_coords(SNX)
# beacons missing from the site list (newer monuments): use the listed monument with the same DOMES number, else the same site
_hdr = {l[5:9]: l[40:49].strip() for l in open(RAW) if "STATION REFERENCE" in l}
for code, domes in _hdr.items():
    if code in SITES: continue
    same = [c for c, v in SITES.items() if v["domes"] == domes] or [c for c, v in SITES.items() if v["domes"][:5] == domes[:5]]
    if same:
        v = dict(SITES[same[-1]]); v["domes"] = domes; v["proxy"] = same[-1]; SITES[code] = v
L1, L2 = open(TLE).read().splitlines()[1:3]
SAT = Satrec.twoline2rv(L1, L2)


def sat_ecef(t):
    jd, fr = jday(t.year, t.month, t.day, t.hour, t.minute, t.second + t.microsecond / 1e6)
    e, r, v = SAT.sgp4(jd, fr)
    T = (jd + fr - 2451545.0) / 36525
    g = math.radians((280.46061837 + 360.98564736629 * (jd + fr - 2451545.0) + 0.000387933 * T * T) % 360)
    c, s = math.cos(g), math.sin(g); x, y, z = r
    return np.array([c * x + s * y, -s * x + c * y, z]) * 1000.0


def sub(t):
    x, y, z = sat_ecef(t); lon, lat, h = xyz2llh(x, y, z); return lat, lon, h / 1000


st, types, recs = R.read(str(RAW))
offs = {}
for l in open(RAW):
    if l.startswith(">"):
        p = l[1:].split(); y, mo, d, h, mi = map(int, p[:5]); s = float(p[5])
        offs[dt.datetime(y, mo, d, h, mi, tzinfo=dt.timezone.utc) + dt.timedelta(seconds=s)] = float(p[8])
utc = lambda t: t + dt.timedelta(seconds=offs[t] - TAI_UTC)
sod = lambda t: (t - DAY0).total_seconds()

by = {}
for t, code, o in recs:
    by.setdefault(code, []).append((utc(t), o))
beacons, passes = {}, []
for code, ser in sorted(by.items()):
    S = SITES.get(code)
    if S is None:
        print("no coordinates for", code); continue
    src = "IDS ids_master13.0.snx SITE/ID" + (f" (not listed; position of {S['proxy']} at the same site)" if S.get("proxy") else "")
    beacons[code] = dict(code=code, name=S["name"].title(), lat=S["lat"], lon=S["lon"], h=S["h"], domes=S["domes"], source=src)
    ser.sort(key=lambda a: a[0])
    win, cur = [], [ser[0]]
    for a in ser[1:]:
        if (a[0] - cur[-1][0]).total_seconds() < 300: cur.append(a)
        else: win.append(cur); cur = [a]
    win.append(cur)
    bx = llh2xyz(S["lon"], S["lat"], S["h"])
    for w in win:
        ser2 = [(t, o["L1"]) for t, o in w if "L1" in o]
        P = dict(code=code, start=sod(w[0][0]), end=sod(w[-1][0]), n=len(w))
        if len(ser2) < 20:
            P.update(status="too few points"); passes.append(P); continue
        t = np.array([(a - ser2[0][0]).total_seconds() for a, _ in ser2]); L = np.array([b for _, b in ser2])
        dtt = np.diff(t); ok0 = dtt > 0
        tm = 0.5 * (t[1:] + t[:-1])[ok0]; rr = (LAM1 * np.diff(L) / np.where(dtt > 0, dtt, 1))[ok0]
        ok = np.isfinite(rr) & (np.abs(rr) < 9000); tm, rr = tm[ok], rr[ok]
        ts = [ser2[0][0] + dt.timedelta(seconds=float(x)) for x in tm]
        def mrr(tt):
            return np.linalg.norm(sat_ecef(tt + dt.timedelta(seconds=0.5)) - bx) - np.linalg.norm(sat_ecef(tt - dt.timedelta(seconds=0.5)) - bx)
        model = np.array([mrr(x) for x in ts])
        # sign and constant (beacon frequency offset) by median against the element-set model; no time shift.
        # Points more than 20 m/s from the model after that are phase jumps (cycle slips) and are left out of the TCA fit.
        best = None
        for sg in (1, -1):
            b0 = float(np.median(sg * rr - model)); mad = float(np.median(np.abs(sg * rr - b0 - model)))
            if best is None or mad < best[0]: best = (mad, sg, b0)
        mad, sg, b = best
        yv = sg * rr - b
        good = np.abs(yv - model) <= 20.0
        P["n_slips"] = int((~good).sum())
        if good.sum() < 10 or mad > 5:
            P.update(status="phase not usable (jumps or no fit)", sign=int(sg), const_ms=float(b), t=[round(sod(x), 2) for x in ts], rr=np.round(yv, 2).tolist(), model=np.round(model, 2).tolist())
            passes.append(P); continue
        tm, yv, model, ts = tm[good], yv[good], model[good], [x for x, g in zip(ts, good) if g]
        idx = np.where(np.diff(np.sign(yv)) != 0)[0]
        P.update(sign=int(sg), const_ms=float(b), t=[round(sod(x), 2) for x in ts], rr=np.round(yv, 2).tolist(), model=np.round(model, 2).tolist())
        if len(idx) == 0:
            P.update(status="no zero crossing (beacon not passed abeam within the pass)"); passes.append(P); continue
        i = idx[np.argmin(np.abs(tm[idx] - tm[len(tm) // 2]))]
        wv = np.abs(tm - tm[i]) <= 40
        if wv.sum() < 4:
            P.update(status="gap at the crossing"); passes.append(P); continue
        k1, k0 = np.polyfit(tm[wv], yv[wv], 1); tca_s = -k0 / k1
        resid = yv[wv] - (k1 * tm[wv] + k0)
        tca = ser2[0][0] + dt.timedelta(seconds=float(tca_s))
        lat, lon, hk = sub(tca)
        m1, m0 = np.polyfit(tm[wv], model[wv], 1)
        gaps = np.diff(tm[wv])
        P.update(status="ok", tca=round(sod(tca), 3), tca_iso=tca.isoformat(timespec="milliseconds"), slope=float(k1),
                 sigma_s=float(np.std(resid) / abs(k1) / math.sqrt(wv.sum())), gap_s=float(gaps.max()) if len(gaps) else None,
                 tle_minus_meas_s=float((-m0 / m1) - tca_s), foot=[lat, lon], sat_h_km=hk, fit=[float(k1), float(k0 + k1 * 0)], t0=round(sod(ser2[0][0]), 3))
        passes.append(P)
ok = [p for p in passes if p.get("status") == "ok"]
print("beacons", len(beacons), "passes", len(passes), "with TCA", len(ok))

# track every 20 s (element set)
track = []
for s in range(0, 86401, 20):
    la, lo, hk = sub(DAY0 + dt.timedelta(seconds=s)); track.append([s, round(la, 4), round(lo, 4), round(hk, 2)])
# orbits from ascending equator crossings of the track
asc = []
for a, b in zip(track, track[1:]):
    if a[1] < 0 <= b[1]:
        f = -a[1] / (b[1] - a[1]); asc.append(a[0] + f * (b[0] - a[0]))


def orbit_of(s):
    return sum(1 for x in asc if x <= s)


# projections (km)
def proj_all(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    rho = RS * (math.pi / 2 - la)
    disc = (rho * math.sin(lo), -rho * math.cos(lo))
    c = math.acos(max(-1, min(1, math.cos(la) * math.cos(lo)))); k = c / math.sin(c) if c > 1e-9 else 1.0
    dp = (RS * k * math.cos(la) * math.sin(lo), RS * k * math.sin(la))
    pr = PP.proj(lat, lon)
    return dict(disc=disc, dualpole=dp, presenter=pr)


def dist_all(a, b):
    g = Geodesic.WGS84.Inverse(a[0], a[1], b[0], b[1])["s12"] / 1000
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    cc = math.sin(la1) * math.sin(la2) + math.cos(la1) * math.cos(la2) * math.cos(lo2 - lo1)
    c = math.acos(max(-1, min(1, cc)))
    pa, pb = proj_all(*a), proj_all(*b)
    out = dict(central_angle_deg=math.degrees(c), globe_km=RS * c, wgs84_km=g, nmi=math.degrees(c) * 60)
    for k in pa:
        out[k + "_km"] = math.hypot(pa[k][0] - pb[k][0], pa[k][1] - pb[k][1])
    return out


ok.sort(key=lambda p: p["tca"])
segs = []
for a, b in zip(ok, ok[1:]):
    if orbit_of(a["tca"]) != orbit_of(b["tca"]):
        continue
    dT = b["tca"] - a["tca"]
    if dT < 20:
        continue
    d = dist_all(a["foot"], b["foot"])
    seg = dict(a=a["code"], b=b["code"], ta=a["tca"], tb=b["tca"], orbit=orbit_of(a["tca"]), dt=dT, **{k: round(v, 3) for k, v in d.items()})
    for k in ("globe", "wgs84", "disc", "dualpole", "presenter"):
        seg[k + "_kms"] = round(d[k + "_km"] / dT, 4)
    segs.append(seg)
# measured ascending crossings: interpolate the foot-point latitude between consecutive measured TCAs
masc = []
for a, b in zip(ok, ok[1:]):
    if a["foot"][0] < 0 <= b["foot"][0] and b["tca"] - a["tca"] < 1200:
        f = -a["foot"][0] / (b["foot"][0] - a["foot"][0]); masc.append(a["tca"] + f * (b["tca"] - a["tca"]))
per = np.diff(masc) / 60 if len(masc) > 1 else []
period = dict(measured_crossings_s=masc, periods_min=[round(x, 3) for x in per], median_min=float(np.median(per)) if len(per) else None,
              element_set_min=1440.0 / (SAT.no_kozai * 1440 / (2 * math.pi)), track_crossings_s=asc)
print("period median (measured-TCA crossings) min", period["median_min"], "element set", period["element_set_min"])

# which beacons have data: windows per beacon (s of day)
track_win = {}
for code, ser in by.items():
    ts = sorted(sod(t) for t, _ in ser); w = [[ts[0], ts[0]]]
    for x in ts[1:]:
        if x - w[-1][1] < 25: w[-1][1] = x
        else: w.append([x, x])
    track_win[code] = [[round(a, 1), round(b, 1)] for a, b in w]
# D-number to code for the raw viewer
dmap = {}
for l in open(RAW):
    if "STATION REFERENCE" in l: dmap[l[0:3]] = l[5:9]
    if "END OF HEADER" in l: break

# other layers
gn = list(csv.DictReader(open(HERE.parent.parent / "measurements" / "gnss" / "stations.csv")))
gnss = [dict(code=g["code"], name=g["name"], lat=float(g["lat"]), lon=float(g["lon"]), h=float(g["height_m"]), epoch=g["epoch"], source=g["source_url"]) for g in gn]
air = {}
for f in csv.DictReader(open(HERE.parent.parent / "measurements" / "flights.csv")):
    air[f["from_iata"]] = dict(code=f["from_iata"], name=f["from_name"], lat=float(f["from_lat"]), lon=float(f["from_lon"]))
    air[f["to_iata"]] = dict(code=f["to_iata"], name=f["to_name"], lat=float(f["to_lat"]), lon=float(f["to_lon"]))
data = dict(satellite="Sentinel-6A", norad=46984, cospar="2020-086A", date="2026-12-01", f1_hz=F1, f2_hz=401.25e6, lambda1_m=LAM1,
            tai_utc_s=TAI_UTC, tle=[L1, L2], beacons=beacons, passes=passes, segments=segs, period=period, track=track,
            track_windows=track_win, dmap=dmap, gnss=gnss, airports=list(air.values()), rinex_header=open(RAW).read().split("END OF HEADER")[0] + "END OF HEADER")
out = HERE.parent / "data" / "doris_data.js"
out.write_text("window.DORIS = " + json.dumps(data, separators=(",", ":")) + ";\n")
json.dump({k: data[k] for k in ("beacons", "segments", "period")}, open(HERE.parent / "data" / "doris_summary.json", "w"), indent=1)
print("wrote", out, round(out.stat().st_size / 1e6, 1), "MB; segments", len(segs))


# ---------------- DORIS + laser: matched windows (1 December 2026) ----------------
# Laser normal points: CRD v2 file (EUROLAS Data Center), "11" records (time of day UTC, two-way time of flight), with the
# "20" (meteorology) and "30" (angles) records of the same time. Predicted range and difference: data/corroboration.json.
NP2 = HERE.parent / "data" / "corroboration_raw" / "slr" / "sentinel6a_20261201.np2"
COR = json.load(open(HERE.parent / "data" / "corroboration.json"))
corx = {}
for e in COR:
    if e.get("type") == "laser range" and e["time_utc"].startswith("2026-12-01"):
        t = dt.datetime.fromisoformat(e["time_utc"]); corx[(e["station"].split(" ")[0], round(sod(t), 3))] = e
pts, stn, lines = [], None, open(NP2).read().splitlines()
for i, l in enumerate(lines):
    if l[:2] in ("H2", "h2"):
        stn = l.split()[1]
    elif l.startswith("11 "):
        f = l.split(); s = float(f[1]); tof = float(f[2])
        raw = [l] + [m for m in lines[i + 1:i + 4] if m[:2] in ("20", "30") and abs(float(m.split()[1]) - s) < 1e-6]
        e = corx.get((stn, round(s, 3)))
        if e is None:
            e = min((v for (k, tt), v in corx.items() if k == stn), key=lambda v: abs(sod(dt.datetime.fromisoformat(v["time_utc"])) - s), default=None)
        pts.append(dict(station=stn, name=e["station"] if e else stn, lat=e["lat"] if e else None, lon=e["lon"] if e else None, t=round(s, 6), tof=tof,
                        range_km=C * tof / 2 / 1000, pred_km=e["tle_range_km"] if e else None, diff_km=e["diff_km"] if e else None, raw=raw,
                        elev=float(raw[-1].split()[3]) if raw[-1].startswith("30") else None))
# DORIS epochs (UTC, s of day) per beacon
dep = {code: np.array(sorted(sod(t) for t, _ in ser)) for code, ser in by.items()}
for p in pts:
    p["beacons"] = sorted(c for c, ts in dep.items() if len(ts) and np.min(np.abs(ts - p["t"])) <= 10.0)
mp = [p for p in pts if p["beacons"]]
wins = []
for p in sorted(mp, key=lambda p: p["t"]):
    if wins and p["t"] - wins[-1]["end"] <= 60:
        w = wins[-1]; w["end"] = p["t"]; w["points"].append(p)
    else:
        wins.append(dict(start=p["t"], end=p["t"], points=[p]))
passes_ok = {}
for P in passes:
    if "t" in P: passes_ok.setdefault(P["code"], []).append(P)
for w in wins:
    w["stations"] = sorted({p["station"] for p in w["points"]}); w["beacons"] = sorted({b for p in w["points"] for b in p["beacons"]})
    w["n_laser"] = len(w["points"])
    w["n_doris_epochs"] = int(sum(((dep[b] >= w["start"] - 10) & (dep[b] <= w["end"] + 10)).sum() for b in w["beacons"]))
    rows = []
    for p in w["points"]:
        for b in p["beacons"]:
            best = None
            for P in passes_ok.get(b, []):
                ta = np.array(P["t"]); k = int(np.argmin(np.abs(ta - p["t"])))
                if abs(ta[k] - p["t"]) <= 10 and (best is None or abs(ta[k] - p["t"]) < best[0]):
                    best = (abs(ta[k] - p["t"]), P["t"][k], P["rr"][k], P["model"][k])
            if best:
                rows.append(dict(laser_t=p["t"], beacon=b, t=best[1], rr_ms=best[2], model_ms=best[3], diff_ms=best[2] - best[3]))
    w["doris"] = rows
    w["max_abs_laser_diff_km"] = max((abs(p["diff_km"]) for p in w["points"] if p["diff_km"] is not None), default=None)
    w["max_abs_rr_diff_ms"] = max((abs(r["diff_ms"]) for r in rows), default=None)
lat_lon = {p["station"]: (p["name"], p["lat"], p["lon"]) for p in pts if p["lat"] is not None}
slrmin = json.load(open(HERE.parent.parent / "measurements" / "slr" / "slr_min_ranges.json"))
M = dict(windows=wins, laser_points_day=len(pts), laser_stations=lat_lon, np2=str(NP2.relative_to(HERE.parent)), np2_header=lines[:12], slr_min=slrmin,
         c=C)
(HERE.parent / "data" / "matched.js").write_text("window.MATCHED = " + json.dumps(M, separators=(",", ":")) + ";\n")
print("laser points 1 Dec", len(pts), "with a DORIS epoch within 10 s", len(mp), "windows", len(wins))
for w in wins:
    print(f"  {hms_s(w['start']) if 'hms_s' in dir() else round(w['start'])}-{round(w['end'])} laser {w['stations']} doris {w['beacons']} n={w['n_laser']} epochs={w['n_doris_epochs']} max dL={w['max_abs_laser_diff_km']} max drr={w['max_abs_rr_diff_ms']}")
