"""Datasets and embedded primary files for the public single-file simulator.
Writes data/public_data.json (datasets) and data/rawfiles.json (every primary file, gzip + base64, with source URL and access date).
Privacy: saved web pages are scrubbed of the requesting machine's address and location fields; local ping scans are left out."""
import base64, csv, gzip, io, json, math, pathlib, re
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
SIM = HERE.parent
M = SIM.parent / "measurements"
OUT = SIM / "data"


def gc_cross(a, b):
    """Longitudes where the great circle segment a-b crosses the equator, and latitudes where it crosses the 180 deg line."""
    def v(p):
        la, lo = math.radians(p[0]), math.radians(p[1]); return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
    A, B = v(a), v(b); w = math.acos(max(-1, min(1, float(A @ B))))
    pts = []
    for i in range(201):
        t = i / 200; s1, s2 = (math.sin((1 - t) * w) / math.sin(w), math.sin(t * w) / math.sin(w)) if w > 1e-9 else (1 - t, t)
        x = s1 * A + s2 * B; pts.append((math.degrees(math.atan2(x[2], math.hypot(x[0], x[1]))), math.degrees(math.atan2(x[1], x[0]))))
    eq, l180 = [], []
    for p, q in zip(pts, pts[1:]):
        if p[0] * q[0] < 0 or p[0] == 0:
            eq.append(round(p[1], 2))
        if abs(p[1] - q[1]) > 180:
            l180.append(round(p[0], 2))
    return eq, l180


def falsifier(a, b):
    eq, _ = gc_cross(a, b)
    return any(abs(x) >= 160 for x in eq), eq


def gcdist(a, b, R=6371.0):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    return R * math.acos(max(-1, min(1, math.sin(la1) * math.sin(la2) + math.cos(la1) * math.cos(la2) * math.cos(lo2 - lo1))))


DS = {}

# ---------------- pings ----------------
rows = list(csv.DictReader(open(M / "pings" / "pings_summary.csv")))
gpidx = {}
for f in (M / "pings" / "raw").glob("gp_*.json"):
    d = json.load(open(f))
    for i, r in enumerate(d["results"]):
        p = r["probe"]; gpidx[(d["target"], p["city"], p.get("asn"))] = (f.name, d["id"], i)
pings = []
for r in rows:
    a = (float(r["probe_lat"]), float(r["probe_lon"])); b = (float(r["target_lat"]), float(r["target_lon"]))
    fl, eq = falsifier(a, b)
    ref = gpidx.get((r["target_ip"], r["probe_city"], int(r["probe_asn"]) if r["probe_asn"] else None))
    pings.append(dict(a=a, b=b, probe=f"{r['probe_city']}, {r['probe_country']}", asn=r["probe_asn"], target=r["target_ip"], tnet=r["target_network"],
                      tsite=f"{r['target_site']} ({r['target_country']})", packets=int(r["packets"]), rtt=float(r["rtt_min_ms"]), globe_km=float(r["globe_km"]),
                      dmax=float(r["dmax_fibre_km"]), ok=r["target_site_ok"] == "True" and r["satellite_like"] == "False",
                      note="" if r["target_site_ok"] == "True" else "target answers too fast for its listed island: rejected",
                      sat=r["satellite_like"] == "True", fals=fl, eq=eq,
                      raw=dict(file=f"pings/gp_{r['target_ip']}.json", measurement=ref[1] if ref else None, result=ref[2] if ref else None)))
DS["pings"] = dict(items=pings, c_fibre_km_s=299792.458 / 1.468, accessed="2026-12-03")

# ---------------- flights ----------------
F = json.load(open(M / "flights.json"))
flights = []
for r in (F["rows"] if isinstance(F, dict) else F):
    if r.get("status") != "operating" or not r.get("fastest_block_min"):
        continue
    a, b = (r["from_lat"], r["from_lon"]), (r["to_lat"], r["to_lon"])
    fl, eq = falsifier(a, b)
    page = f"{r['from_iata'].lower()}-to-{r['to_iata'].lower()}.html"
    rawf = f"flights/fc/{page}" if (M / "raw" / "fc" / page).exists() else None
    flights.append(dict(a=a, b=b, frm=r["from_iata"], to=r["to_iata"], frm_name=r["from_name"], to_name=r["to_name"], airline=r["airline"], fn=r["flight_numbers"],
                        sched=r.get("scheduled_local"), aircraft=r.get("aircraft"), block=float(r["fastest_block_min"]), globe_km=float(r["globe_km"]),
                        speed=float(r["mean_speed_kmh"]), url=r["source_url"], fals=fl, eq=eq, raw=dict(file=rawf, find=(r["flight_numbers"] or "").split(" / ")[0])))
DS["flights"] = dict(items=flights, accessed=F.get("accessed", "2026-12-02") if isinstance(F, dict) else "2026-12-02", note=F.get("note", "") if isinstance(F, dict) else "")

# ---------------- cables ----------------
CJ = json.load(open(M / "cables.json"))
crows = {c["id"]: c for c in CJ["rows"]}
cables = []
for r in csv.DictReader(open(M / "cable_pairs_across.csv")):
    a, b = (float(r["a_lat"]), float(r["a_lon"])), (float(r["b_lat"]), float(r["b_lon"]))
    cid = next((k for k, v in crows.items() if v["name"] == r["cable"]), None)
    fl, eq = falsifier(a, b)
    cables.append(dict(a=a, b=b, cable=r["cable"], id=cid, pa=r["a"], pb=r["b"], crosses=r["crosses"], globe_km=float(r["globe_km"]), len_km=float(r["cable_path_at_most_km"]),
                       inservice=r["in_service"] == "True", fals=fl, eq=eq, url=crows.get(cid, {}).get("source_url"), raw=dict(file=f"cables/cables/{cid}.json" if cid else None, find="length")))
DS["cables"] = dict(items=cables, systems=[{k: v for k, v in c.items() if k in ("id", "name", "published_length_km", "ready_for_service", "in_service", "source_url", "landing_points")} for c in CJ["rows"]], accessed=CJ.get("accessed"))

# ---------------- GNSS ----------------
st = {r["code"]: r for r in csv.DictReader(open(M / "gnss" / "stations.csv"))}
gn = []
for r in csv.DictReader(open(M / "gnss" / "baselines.csv")):
    A, B = st[r["a"]], st[r["b"]]
    a, b = (float(A["lat"]), float(A["lon"])), (float(B["lat"]), float(B["lon"]))
    fl, eq = falsifier(a, b)
    gn.append(dict(a=a, b=b, sa=r["a"], sb=r["b"], na=r["a_name"], nb=r["b_name"], geod=float(r["geodesic_wgs84_km"]), chord=float(r["chord_km"]), sphere=float(r["sphere_6371_km"]),
                   fals=fl, eq=eq))
stations = [dict(code=k, name=v["name"], lat=float(v["lat"]), lon=float(v["lon"]), h=float(v["height_m"]), X=float(v["X_m"]), Y=float(v["Y_m"]), Z=float(v["Z_m"]), epoch=v["epoch"],
                 url=v["source_url"], raw=dict(file=f"gnss/{k}.txyz2.tail", find=k)) for k, v in st.items()]
DS["gnss"] = dict(items=gn, stations=stations, accessed="2026-12-03")

# ---------------- ground records, Hunga Tonga 2022 ----------------
G = M / "ground_raw"
ev = json.load(open(G / "raw" / "usgs_hunga_event.json"))["features"][0]
src = dict(lat=ev["geometry"]["coordinates"][1], lon=ev["geometry"]["coordinates"][0], time="2022-01-15T04:14:45", id=ev["id"], place=ev["properties"]["place"])
import obspy
from obspy import UTCDateTime
T0 = UTCDateTime("2022-01-15T04:14:45")


def dec(tr, t0, t1, step):
    tr = tr.copy(); tr.trim(t0, t1)
    x = tr.data.astype(float); dt = tr.stats.delta; n = max(1, int(round(step / dt)))
    m = len(x) // n
    if m < 2: return None
    y = x[:m * n].reshape(m, n).mean(1)
    tt = (tr.stats.starttime - t0) + (np.arange(m) * n + n / 2) * dt
    return dict(t=np.round(tt, 1).tolist(), v=np.round(y - np.median(y), 3).tolist())


press = []
for r in csv.DictReader(open(G / "picks_pressure.csv")):
    st_ = obspy.read(str(G / "raw" / "pressure" / r["file"]))
    st_.merge(fill_value="interpolate")
    w = dec(st_[0], T0, T0 + 10 * 3600, 20.0)
    a, b = (src["lat"], src["lon"]), (float(r["lat"]), float(r["lon"]))
    fl, eq = falsifier(a, b)
    press.append(dict(kind="pressure", id=r["id"], station=r["station"], lat=float(r["lat"]), lon=float(r["lon"]), unit=r["unit"], geod=float(r["geodesic_km"]), sphere=float(r["sphere_km"]),
                      peak_s=float(r["peak_s"]), onset_s=float(r["onset_s"]) if r["onset_s"] else None, peak_utc=r["peak_utc"], url=r["source_url"], wave=w, fals=fl, eq=eq,
                      raw=dict(file=f"ground/pressure/{r['file']}")))
seis = []
for r in csv.DictReader(open(G / "picks_seismic.csv")):
    p = G / r["file"]
    if not p.exists() or not r["pick_utc"]:
        continue
    st_ = obspy.read(str(p)); st_.merge(fill_value="interpolate")
    ot = UTCDateTime(r["pick_utc"]) - float(r["pick_s"])
    w = dec(st_[0], ot + float(r["pick_s"]) - 60, ot + float(r["pick_s"]) + 240, 0.5)
    seis.append(dict(kind="seismic", event=r["event"], mag=r["mag"], depth=r["depth_km"], flag=r["flag"], id=r["id"], station=r["station"], lat=float(r["lat"]), lon=float(r["lon"]),
                     geod=float(r["geodesic_km"]), pick_s=float(r["pick_s"]), ak135=float(r["ak135_P_s"]), resid=float(r["residual_s"]) if r["residual_s"] else None, pick_utc=r["pick_utc"], wave=w,
                     wave_t0=float(r["pick_s"]) - 60, raw=dict(file="ground/" + r["file"].replace("raw/", ""))))
sea = []
for r in csv.DictReader(open(G / "picks_sealevel.csv")):
    d = json.load(open(G / r["file"]))
    import datetime as dt
    t0 = dt.datetime(2022, 1, 15, 4, 14, 45)
    tt = [(dt.datetime.fromisoformat(x["stime"]) - t0).total_seconds() for x in d]
    vv = [x["slevel"] for x in d]
    if len(tt) > 1500:
        k = len(tt) // 1500 + 1; tt, vv = tt[::k], vv[::k]
    med = float(np.median(vv)) if vv else 0
    a, b = (src["lat"], src["lon"]), (float(r["lat"]), float(r["lon"]))
    fl, eq = falsifier(a, b)
    sea.append(dict(kind="sealevel", code=r["code"], station=r["name"], lat=float(r["lat"]), lon=float(r["lon"]), geod=float(r["geodesic_km"]),
                    pick_s=float(r["pick_min"]) * 60 if r["pick_min"] else None, pick_utc=r["pick_utc"], first=r["first_with"], url=r["source_url"],
                    wave=dict(t=tt, v=[round(x - med, 3) for x in vv]), fals=fl, eq=eq, raw=dict(file="ground/" + r["file"].replace("raw/", ""))))
pairs = list(csv.DictReader(open(G / "pairs_pressure.csv")))
DS["ground"] = dict(source=src, pressure=press, seismic=seis, sealevel=sea, pairs=pairs, accessed="2026-12-03",
                    note=(G / "README.txt").read_text().split("Files:")[0])

# ---------------- flown flights (ADS-B, adsb.lol) ----------------
FF = M / "flights_flown"
import datetime as _dt, gzip as _gz
flown = json.load(open(FF / "flown.json"))
TR = json.load(open(FF / "tracks.geojson"))["features"]
tri = {(f["properties"]["day"], f["properties"]["icao_hex"], f["properties"]["callsigns"]): f for f in TR}
fitems = []
south = json.load(open(FF / "flown_south.json"))["flights"]
for setname, r in [("Equator crossings", r) for r in flown] + [("Southern routes", r) for r in south]:
    tr = json.loads(_gz.open(FF / r["raw_file"]).read()); ts0 = tr["timestamp"]
    u1 = _dt.datetime.fromisoformat(r["first_report_utc"]).timestamp(); u2 = _dt.datetime.fromisoformat(r["last_report_utc"]).timestamp()
    rows = [(k, ts0 + x[0], x[1], x[2], x[3], x[5] if len(x) > 5 else None) for k, x in enumerate(tr["trace"]) if u1 - 0.5 <= ts0 + x[0] <= u2 + 0.5 and x[1] is not None]
    keep, last, gaps = [], None, []
    for n, (k, t, la, lo, al, trk) in enumerate(rows):
        nxt = rows[n + 1][1] if n + 1 < len(rows) else None
        if last is not None and t - rows[n - 1][1] > 600:
            gaps.append(dict(start=rows[n - 1][1], end=t, minutes=round((t - rows[n - 1][1]) / 60, 1)))
        edge = (n > 0 and t - rows[n - 1][1] > 600) or (nxt is not None and nxt - t > 600)
        if last is None or t - last >= 60 or edge or n == len(rows) - 1:
            keep.append([round(la, 4), round(lo, 4), al if isinstance(al, (int, float)) else 0, int(round(t - u1)), round(trk, 1) if isinstance(trk, (int, float)) else None]); last = t  # 5th: track over ground, deg true, as broadcast
    T_ = tr["trace"]
    def trans(i0, step):
        """Ground-flag change next to airborne row i0: step -1 = take-off (look back), +1 = landing (look forward); within 30 min."""
        j = i0
        while 0 <= j + step < len(T_) and abs(T_[j + step][0] - T_[i0][0]) <= 1800:
            j += step
            if T_[j][3] == "ground":
                return dict(ground_row=j, air_row=j - step, ground_utc=_dt.datetime.utcfromtimestamp(ts0 + T_[j][0]).isoformat() + "Z",
                            air_utc=_dt.datetime.utcfromtimestamp(ts0 + T_[j - step][0]).isoformat() + "Z")
        return None
    fi, la_ = (rows[0][0], rows[-1][0]) if rows else (None, None)
    wo = trans(fi, -1) if fi is not None else None; wn = trans(la_, +1) if la_ is not None else None
    eq = [r["equator_crossing_lon"]] if r.get("equator_crossing_lon") is not None else []
    fitems.append(dict(set=setname, r={k: v for k, v in r.items() if k not in ("raw_file", "gaps")}, pts=keep, gaps=gaps, wheels_off=wo, wheels_on=wn, a=(r["first_lat"], r["first_lon"]), b=(r["last_lat"], r["last_lon"]),
                       eq=eq, fals=bool(eq and abs(eq[0]) >= 160),
                       raw=dict(file="flights_flown/" + r["raw_file"].replace("raw_south/", "south/").replace("raw/", ""), first_row=rows[0][0] if rows else None, last_row=rows[-1][0] if rows else None)))
import collections as _co
_cnt = _co.Counter()
for f in sorted(FF.glob("raw/*/trace_full_*.json.gz")) + sorted(FF.glob("raw_south/*/trace_full_*.json.gz")):
    for x in json.loads(_gz.open(f).read())["trace"]:
        src_ = (x[9] or "") if len(x) > 9 else ""
        _cnt["ADS-B (direct)" if src_.startswith("adsb") else "TIS-B" if src_.startswith("tisb") else "ADS-R" if src_.startswith("adsr") else "MLAT" if src_.startswith("mlat") else ("other: " + src_ if src_ else "not given")] += 1
print("source types", dict(_cnt), "wheels-off found", sum(1 for x in fitems if x["wheels_off"]), "wheels-on found", sum(1 for x in fitems if x["wheels_on"]))
DS["flown_sources"] = dict(_cnt)
# heard cruise ground speeds (at or above 25,000 ft) within each flight's airborne time, all flights
_gs = []
for x in fitems:
    tr = json.loads(_gz.open(FF / (x["raw"]["file"].replace("flights_flown/south/", "raw_south/").replace("flights_flown/", "raw/"))).read())
    ts0 = tr["timestamp"]; u1 = _dt.datetime.fromisoformat(x["r"]["first_report_utc"]).timestamp(); u2 = _dt.datetime.fromisoformat(x["r"]["last_report_utc"]).timestamp()
    v = [row[4] * 1.852 for row in tr["trace"] if u1 <= ts0 + row[0] <= u2 and isinstance(row[3], (int, float)) and row[3] >= 25000 and row[4] is not None]
    x["heard_cruise_n"] = len(v); _gs += v
_gs = np.array(_gs)
_meds = [x["r"]["broadcast_gs_cruise_median_kmh"] for x in fitems if x["r"].get("broadcast_gs_cruise_median_kmh")]
DS["flown_speed_rule"] = dict(p99_kmh=float(np.percentile(_gs, 99)), max_kmh=float(_gs.max()), n=int(len(_gs)), min_flight_median_kmh=float(min(_meds)), max_flight_median_kmh=float(max(_meds)))
print("speed rule", DS["flown_speed_rule"])
DS["flown"] = dict(items=fitems, note=(FF / "README.txt").read_text().split("Files")[0], accessed="2026-12-03")

# ---------------- laser: CRD line index for every normal point ----------------
crd = {}
for f in sorted((SIM / "data" / "corroboration_raw" / "slr").glob("*.np2")):
    stn = None
    for i, l in enumerate(open(f).read().splitlines(), 1):
        if l[:2] in ("H2", "h2"): stn = l.split()[1]
        elif l.startswith("11 "):
            day = re.search(r"(\d{8})", f.name).group(1)
            crd[(stn, day, round(float(l.split()[1]), 3))] = (f"laser/{f.name}", i)
DS["laser_crd_index"] = {f"{k[0]}|{k[1]}|{k[2]}": v for k, v in crd.items()}

# ---------------- presenter's map measurement ----------------
DS["map_dateline"] = json.load(open(M / "map_dateline.json"))
DS["map_dateline"].pop("source", None)

json.dump(DS, open(OUT / "public_data.json", "w"), separators=(",", ":"))
for k, v in DS.items():
    if isinstance(v, dict) and "items" in v:
        print(k, len(v["items"]), "falsifier-region items", sum(1 for x in v["items"] if x.get("fals")))
print("ground: pressure", len(press), "seismic", len(seis), "sealevel", len(sea), "falsifier pressure", sum(x["fals"] for x in press), "sealevel", sum(x["fals"] for x in sea))
print("crd index", len(crd)); print("flown", len(fitems), "falsifier", sum(x["fals"] for x in fitems), "points", sum(len(x["pts"]) for x in fitems))

# ---------------- primary files ----------------
SCRUB = [(re.compile(r'var IP\s*=\s*"[^"]*"'), 'var IP = "[removed]"'), (re.compile(r'var intentIP\s*=\s*"[^"]*"'), 'var intentIP = "[removed]"'),
         (re.compile(r'var defaultlatlng\s*=\s*\[[^\]]*\]'), 'var defaultlatlng = [0,0]'), (re.compile(r'var user_country_code\s*=\s*"[^"]*"'), 'var user_country_code = "[removed]"'),
         (re.compile(r"67\.60\.132\.\d+"), "[removed]"), (re.compile(r"67\.60\.132\.XXX"), "[removed]")]


def scrub(b):
    try:
        t = b.decode("utf-8")
    except UnicodeDecodeError:
        return b, 0
    n = 0
    for rx, rep in SCRUB:
        t, k = rx.subn(rep, t); n += k
    return t.encode("utf-8"), n


FILES = []


def add(path, name, url, accessed, lic, kind="text"):
    b = pathlib.Path(path).read_bytes(); b, n = scrub(b) if kind == "text" else (b, 0)
    z = gzip.compress(b, 9)
    FILES.append(dict(name=name, url=url, accessed=accessed, license=lic, kind=kind, size=len(b), scrubbed=n, b64=base64.b64encode(z).decode()))


DOP = M / "doppler" / "raw"
L_IDS = "IDS data, free use with acknowledgement of the International DORIS Service."
add(DOP / "s6arx26335.001", "doris/s6arx26335.001", "ftp://doris.ign.fr/pub/doris/data/s6a/2026/s6arx26335.001.Z", "2026-12-03", L_IDS)
add(DOP / "ids_master13.0.snx", "doris/ids_master13.0.snx", "ftp://ftp.ids-doris.org/pub/ids/stations/ids_master13.0.snx", "2026-12-03", L_IDS)
add(DOP / "s6a_46984.tle", "doris/s6a_46984.tle", "https://celestrak.org/NORAD/elements/gp.php?CATNR=46984&FORMAT=TLE", "2026-12-03", "CelesTrak element sets, public.")
for f in sorted((SIM / "data" / "corroboration_raw" / "slr").glob("*.np2")):
    add(f, f"laser/{f.name}", f"https://edc.dgfi.tum.de/pub/slr/data/npt_crd_v2/sentinel6a/2026/{f.name}", "2026-12-03", "ILRS data, free use with acknowledgement of the ILRS and the EUROLAS Data Center.")
for f in sorted((SIM / "data" / "corroboration_raw" / "satnogs").glob("*.json")):
    add(f, f"satnogs/{f.name}", "https://network.satnogs.org/api/observations/", "2026-12-03", "SatNOGS Network data, CC BY-SA 4.0.")
P = M / "pings" / "raw"
for f in sorted(P.glob("gp_*.json")):
    mid = json.load(open(f))["id"]
    add(f, f"pings/{f.name}", f"https://api.globalping.io/v1/measurements/{mid}", "2026-12-03", "Globalping (jsDelivr), public measurement results.")
add(P / "probes.json", "pings/probes.json", "https://api.globalping.io/v1/probes", "2026-12-03", "Globalping (jsDelivr), public probe list.")
for f in sorted(P.glob("crl_*.json")):
    cc = f.stem.split("_")[1]
    add(f, f"pings/{f.name}", f"https://stat.ripe.net/data/country-resource-list/data.json?resource={cc}", "2026-12-03", "RIPEstat Data API, RIPE NCC terms of use.")
R = M / "raw"
for f in sorted((R / "fc").glob("*.html")):
    a, b = f.stem.split("-to-")
    add(f, f"flights/fc/{f.name}", f"https://www.flightconnections.com/flights-from-{a}-to-{b}", "2026-12-02", "FlightConnections route page, saved for reference.")
for f in sorted((R / "ff").glob("*")):
    add(f, f"flights/ff/{f.name}", "", "2026-12-02", "Saved airline timetable page, for reference.")
add(R / "ourairports_airports.csv", "flights/ourairports_airports.csv", "https://davidmegginson.github.io/ourairports-data/airports.csv", "2026-12-02", "OurAirports, public domain.")
for f in sorted((R / "cables").glob("*.json")):
    add(f, f"cables/cables/{f.name}", f"https://www.submarinecablemap.com/api/v3/cable/{f.name}", "2026-12-02", "TeleGeography Submarine Cable Map, CC BY-SA 4.0.")
add(R / "landing-point-geo.json", "cables/landing-point-geo.json", "https://www.submarinecablemap.com/api/v3/landing-point/landing-point-geo.json", "2026-12-02", "TeleGeography Submarine Cable Map, CC BY-SA 4.0.")
add(R / "cable-geo.json", "cables/cable-geo.json", "https://www.submarinecablemap.com/api/v3/cable/cable-geo.json", "2026-12-02", "TeleGeography Submarine Cable Map, CC BY-SA 4.0.")
for f in sorted((M / "gnss" / "raw").glob("*")):
    url = f"https://geodesy.unr.edu/gps_timeseries/IGS20/txyz/{f.name.replace('.tail', '')}" if f.name.endswith(".tail") else "https://geodesy.unr.edu/NGLStationPages/llh.out"
    add(f, f"gnss/{f.name}", url, "2026-12-03", "Nevada Geodetic Laboratory, free use with citation (Blewitt et al., 2018). The .tail files hold the last lines of each file.")
GR = G / "raw"
for f in sorted((GR / "pressure").glob("*")):
    kind = "binary" if f.suffix == ".mseed" else "text"
    add(f, f"ground/pressure/{f.name}", "https://service.iris.edu/fdsnws/" + ("dataselect/1/query" if kind == "binary" else "station/1/query"), "2026-12-03",
        "IRIS/EarthScope Data Services; network data per their DOIs (IU, II, G).", kind)
for d in sorted((GR / "seismic").glob("*")):
    for f in sorted(d.glob("*")):
        kind = "binary" if f.suffix == ".mseed" else "text"
        add(f, f"ground/seismic/{d.name}/{f.name}", "https://service.iris.edu/fdsnws/dataselect/1/query", "2026-12-03", "IRIS/EarthScope Data Services; network data per their DOIs.", kind)
for f in sorted((GR / "sealevel").glob("*.json")):
    add(f, f"ground/sealevel/{f.name}", f"https://www.ioc-sealevelmonitoring.org/service.php?query=data&code={f.stem}&timestart=2022-01-15T00:00&timestop=2022-01-15T20:00&format=json",
        "2026-12-03", "IOC Sea Level Station Monitoring Facility, free use with acknowledgement.")
add(GR / "ioc_stationlist.json", "ground/ioc_stationlist.json", "https://www.ioc-sealevelmonitoring.org/service.php?query=stationlist&showall=all", "2026-12-03", "IOC SLSMF.")
add(GR / "iris_pressure_channels.txt", "ground/iris_pressure_channels.txt", "https://service.iris.edu/fdsnws/station/1/query", "2026-12-03", "IRIS/EarthScope Data Services.")
for n in ("usgs_hunga_event.json", "usgs_m7_a.json", "usgs_m7_b.json", "seismic_events.json"):
    add(GR / n, f"ground/{n}", "https://earthquake.usgs.gov/fdsnws/event/1/query", "2026-12-03", "USGS, public domain.")
for d in sorted((M / "flights_flown" / "raw").glob("*")):
    for f in sorted(d.glob("trace_full_*.json.gz")):
        z = f.read_bytes()  # already gzip: embedded unchanged
        FILES.append(dict(name=f"flights_flown/{d.name}/{f.name}", url=f"https://github.com/adsblol/globe_history_2026/releases/tag/v{d.name.replace('-', '.')}-planes-readsb-prod-0",
                          accessed="2026-12-03", license="adsb.lol open data, Open Database License (ODbL) 1.0: attribution to adsb.lol; share-alike for derived databases.",
                          kind="text", size=len(_gz.decompress(z)), scrubbed=0, b64=base64.b64encode(z).decode(), trace=True))
for d in sorted((M / "flights_flown" / "raw_south").glob("*")):
    for f in sorted(d.glob("trace_full_*.json.gz")):
        z = f.read_bytes()
        FILES.append(dict(name=f"flights_flown/south/{d.name}/{f.name}", url=f"https://github.com/adsblol/globe_history_2026/releases/tag/v{d.name.replace('-', '.')}-planes-readsb-prod-0",
                          accessed="2026-12-03", license="adsb.lol open data, Open Database License (ODbL) 1.0: attribution to adsb.lol; share-alike for derived databases.",
                          kind="text", size=len(_gz.decompress(z)), scrubbed=0, b64=base64.b64encode(z).decode(), trace=True))
add(M / "flights_flown" / "README_south.txt", "flights_flown/README_south.txt", "", "2026-12-03", "Description of the southern flown-flight extraction (this page's method).")
add(M / "flights_flown" / "README.txt", "flights_flown/README.txt", "", "2026-12-03", "Description of the flown-flight extraction (this page's method).")
json.dump(FILES, open(OUT / "rawfiles.json", "w"), separators=(",", ":"))
tot = sum(len(f["b64"]) for f in FILES)
print("files", len(FILES), "embedded", round(tot / 1e6, 1), "MB; scrubbed replacements", sum(f["scrubbed"] for f in FILES))
import runpy; runpy.run_path(str(HERE / "prep_gpsdop.py"), run_name="__main__")  # adds the GPS Doppler tab data to both files
