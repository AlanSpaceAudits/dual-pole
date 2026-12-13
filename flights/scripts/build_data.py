"""Builds the flights data package for the ADS-B page.

Inputs (paths relative to the dossier):
  claim_tests/followup/data/c3_flights.json          the 170 flights of claim 3 (from c3_flights.py)
  measurements/flights_flown/raw/<day>/trace_full_<hex>.json.gz
                                                     adsb.lol archive records, unchanged tar members
  measurements/raw/ourairports_airports.csv          OurAirports airports.csv as downloaded
  doris_sim/scripts/presenter_proj.py                proj(lat, lon) -> sheet km
  flights/data/archive_release_assets.json           GitHub release metadata (fetch_release_meta.py)
  flights/data/archive_members.json                  tar member names, offsets, sha256 (verify_archive.py, optional)
Outputs (flights/data/):
  raw/<day>/trace_full_<hex>.json.gz                 copies of the archive records used (byte-identical)
  flights_adsb_raw.tar                               the same files in one tar
  airports_used.csv                                  the OurAirports lines used, unchanged
  ../flights_adsb_data.json (next to the page)       every flight and every fix, self-describing
Each flight is rebuilt from its raw record with the leg split of c3_flights.py and every summary number is checked
against c3_flights.json. Run with: python3 -I build_data.py"""
import csv, gzip, hashlib, io, json, math, pathlib, re, site, shutil, statistics, sys, tarfile, datetime as dt
sys.path.append(site.getusersitepackages())
FL = pathlib.Path(__file__).resolve().parent.parent          # flights/
FU = FL.parent                                               # claim_tests/followup
DOSS = FU.parent.parent                                      # dualpole_dossier
sys.path.insert(0, str(DOSS / "doris_sim" / "scripts"))
from presenter_proj import proj  # noqa: E402
from pyproj import Geod  # noqa: E402
import pyproj  # noqa: E402
import numpy as np  # noqa: E402

G = Geod(ellps="WGS84"); KT = 1.852; AREA_KM = 500
C3 = json.load(open(FU / "data" / "c3_flights.json"))
RAWSRC = DOSS / "measurements" / "flights_flown"
OUTD = FL / "data"; (OUTD / "raw").mkdir(parents=True, exist_ok=True)
REL = json.load(open(OUTD / "archive_release_assets.json"))
MEM = json.load(open(OUTD / "archive_members.json")) if (OUTD / "archive_members.json").exists() else {}


def iso(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def geo(a, b):
    return G.inv(a[1], a[0], b[1], b[0])[2] / 1000.0


def legs(d):
    """Leg split of c3_flights.py (same rules), keeping the index of each report in the archive trace array."""
    t0 = float(d["timestamp"]); pts = []
    for k, p in enumerate(d["trace"]):
        if p[1] is None or p[2] is None:
            continue
        ac = p[8] if len(p) > 8 and isinstance(p[8], dict) else {}
        pts.append(dict(k=k, raw=p, t=t0 + p[0], lat=p[1], lon=p[2], alt=p[3], gs=p[4], trk=p[5] if len(p) > 5 else None,
                        cs=(ac.get("flight") or "").strip(), src=p[9] if len(p) > 9 else None))
    out, cur, cs_cur = [], [], ""
    for q in pts:
        if q["alt"] == "ground":
            if cur:
                out.append(cur)
            cur, cs_cur = [], ""
            continue
        if cur:
            p = cur[-1]; gap = q["t"] - p["t"]
            cs = q["cs"] if q["cs"] and not re.match(r"^[@0]+$", q["cs"]) else ""
            changed = cs and cs_cur and cs != cs_cur
            slow = gap > 1800 and geo((p["lat"], p["lon"]), (q["lat"], q["lon"])) / (gap / 3600) < 400
            if gap > 14 * 3600 or changed or slow:
                out.append(cur); cur = []; cs_cur = ""
        if q["cs"] and not re.match(r"^[@0]+$", q["cs"]):
            cs_cur = q["cs"]
        cur.append(q)
    if cur:
        out.append(cur)
    return out


def unit(la, lo):
    la, lo = math.radians(la), math.radians(lo)
    return (math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la))


def eq_cross(L):
    """Crossing of the equator by the great circle between the two reports either side (as c3_flights.py), with the time
    interpolated in proportion to the arc from the first report."""
    for i, (p, q) in enumerate(zip(L, L[1:])):
        if p["lat"] * q["lat"] < 0:
            v1, v2 = unit(p["lat"], p["lon"]), unit(q["lat"], q["lon"])
            f = v1[2] / (v1[2] - v2[2]); v = [a + f * (b - a) for a, b in zip(v1, v2)]
            lon = math.degrees(math.atan2(v[1], v[0]))
            ang = lambda a, b: math.acos(max(-1, min(1, sum(x * y for x, y in zip(a, b)) / math.sqrt(sum(x * x for x in a) * sum(y * y for y in b)))))
            frac = ang(v1, v) / ang(v1, v2)
            return dict(lon=round(lon, 2), utc=iso(p["t"] + frac * (q["t"] - p["t"])), before_fix=i, after_fix=i + 1,
                        step_s=round(q["t"] - p["t"], 2))
    return None


sha = lambda b: hashlib.sha256(b).hexdigest()
r1 = lambda x, n=1: None if x is None else round(x, n)
ap_used = set(); flights = []; raw_files = {}
for F in C3["flights"]:
    day, hx = F["date_utc"], F["icao_hex"]
    src = RAWSRC / "raw" / day / f"trace_full_{hx}.json.gz"
    rawb = src.read_bytes()
    dst = OUTD / "raw" / day / src.name; dst.parent.mkdir(parents=True, exist_ok=True)
    if not dst.exists() or dst.read_bytes() != rawb:
        shutil.copyfile(src, dst)
    rel = f"data/raw/{day}/{src.name}"
    d = json.loads(gzip.decompress(rawb))
    L = next(L for L in legs(d) if iso(L[0]["t"]) == F["measured"]["first_airborne_report"]["utc"]
             and iso(L[-1]["t"]) == F["measured"]["last_airborne_report"]["utc"])
    A, B = F["route"].split("-"); PA, PB = F["computed"]["airports"][A], F["computed"]["airports"][B]
    ap_used |= {A, B}
    lats = np.array([p["lat"] for p in L]); lons = np.array([p["lon"] for p in L]); ts = np.array([p["t"] for p in L])
    sg = G.inv(lons[:-1], lats[:-1], lons[1:], lats[1:])[2] / 1000.0
    xy = [proj(p["lat"], p["lon"]) for p in L]
    ss = [math.hypot(xy[i + 1][0] - xy[i][0], xy[i + 1][1] - xy[i][1]) for i in range(len(L) - 1)]
    dts = np.diff(ts)
    dur_h = (ts[-1] - ts[0]) / 3600
    gs_all = [p["gs"] for p in L if isinstance(p["gs"], (int, float))]
    gsc = sorted(p["gs"] for p in L if isinstance(p["gs"], (int, float)) and isinstance(p["alt"], (int, float)) and p["alt"] >= 25000)
    m, c = F["measured"], F["computed"]
    # checks against c3_flights.json
    chk = [(len(L), m["reports"]), (round(dur_h * 60, 1), m["elapsed_airborne_min"]),
           (round(float(np.median(gsc)) * KT, 1) if gsc else None, m["ground_speed_cruise_median_kmh"]),
           (round(max(gs_all) * KT, 1), m["ground_speed_max_kmh"]), (round(float(sg.sum()), 1), c["geodesic_along_reports_km"]),
           (round(sum(ss), 1), c["sheet_along_reports_km"]), (round(geo(PA, PB), 1), c["geodesic_airports_km"])]
    for a, b in chk:
        assert a == b, (F["route"], day, F["callsign"], a, b)
    eq = eq_cross(L)
    assert eq["lon"] == c["equator_crossing_lon"], (eq, c["equator_crossing_lon"])
    sx, sy = proj(*PA), proj(*PB)
    sheet_ap = math.hypot(sx[0] - sy[0], sx[1] - sy[1])
    assert round(sheet_ap, 1) == c["sheet_airports_km"]
    fixes = []
    for i, p in enumerate(L):
        rw = p["raw"]
        g = lambda j: rw[j] if len(rw) > j else None
        ac = g(8) if isinstance(g(8), dict) else {}
        step = [None] * 5 if i == 0 else [round(float(dts[i - 1]), 2), round(float(sg[i - 1]), 3), round(ss[i - 1], 3),
                                          round(float(sg[i - 1]) / (dts[i - 1] / 3600), 1) if dts[i - 1] > 0 else None,
                                          round(ss[i - 1] / (dts[i - 1] / 3600), 1) if dts[i - 1] > 0 else None]
        fixes.append([p["k"], g(0), g(1), g(2), g(3), g(4), g(5), g(6), g(7), (ac.get("flight") or "").strip() or None, g(9), g(10),
                      round(p["t"], 2), r1(g(4) * KT if isinstance(g(4), (int, float)) else None), round(xy[i][0], 1), round(xy[i][1], 1),
                      round(geo((p["lat"], p["lon"]), PA), 1), round(geo((p["lat"], p["lon"]), PB), 1)] + step)
    callsign = F["callsign"]; anchor = f"flight-{(callsign.split()[0] if callsign else hx)}-{day.replace('-', '')}"
    member = MEM.get(day, {}).get("members", {}).get(f"trace_full_{hx}.json")
    raw_files[rel] = dict(path=rel, sha256=sha(rawb), size_bytes=len(rawb), day=day, icao_hex=hx,
                          archive_member=member["member"] if member else f"./traces/{hx[-2:]}/trace_full_{hx}.json",
                          archive_member_offset_bytes=member["offset_in_joined_tar"] if member else None,
                          archive_member_sha256=member["sha256"] if member else None)
    flights.append(dict(
        id=anchor, route=F["route"], origin=A, destination=B, date_utc=day, callsign=callsign, icao_hex=hx,
        registration=F["registration"], aircraft_type=F["type"], aircraft_description=d.get("desc"),
        named_in_followup_table=F["representative"] and F["named_by_reviewer"], representative=F["representative"],
        first_fix_utc=m["first_airborne_report"]["utc"], last_fix_utc=m["last_airborne_report"]["utc"],
        airborne_min=m["elapsed_airborne_min"], fixes_count=len(L), mlat_fixes=m["mlat_reports"],
        oceanic_fixes=m["oceanic_fixes"]["count"], longest_gap_min=m["longest_gap_without_reports_min"],
        gs_mean_kmh=round(statistics.fmean(gs_all) * KT, 1), gs_cruise_median_kmh=m["ground_speed_cruise_median_kmh"],
        gs_cruise_reports=m["cruise_reports_at_or_above_25000ft"], gs_max_kmh=m["ground_speed_max_kmh"],
        equator_crossing_lon=eq["lon"], equator_crossing_utc=eq["utc"], equator_crossing_between_fixes=[eq["before_fix"], eq["after_fix"]],
        equator_crossing_step_s=eq["step_s"], crosses_180=c["crosses_180"],
        airport_origin=dict(iata=A, lat=PA[0], lon=PA[1]), airport_destination=dict(iata=B, lat=PB[0], lon=PB[1]),
        first_fix_km_from_origin=c["first_airborne_report_km_from_origin"], last_fix_km_from_destination=c["last_airborne_report_km_from_destination"],
        globe_airports_km=c["geodesic_airports_km"], globe_airports_kmh=c["geodesic_airports_needed_kmh"],
        globe_along_fixes_km=c["geodesic_along_reports_km"], globe_along_fixes_kmh=c["geodesic_along_reports_needed_kmh"],
        sheet_airports_km=c["sheet_airports_km"], sheet_airports_kmh=c["sheet_airports_needed_kmh"],
        sheet_along_fixes_km=c["sheet_along_reports_km"], sheet_along_fixes_kmh=c["sheet_along_reports_needed_kmh"],
        sheet_airports_xy_km=[[round(sx[0], 1), round(sx[1], 1)], [round(sy[0], 1), round(sy[1], 1)]],
        globe_ratio=c["geodesic_airports_needed_over_cruise_gs"], sheet_ratio=c["sheet_airports_needed_over_cruise_gs"],
        raw_trace_timestamp=d["timestamp"], raw_file=rel, raw_file_sha256=sha(rawb),
        archive_release=F["source_url"], archive_member=raw_files[rel]["archive_member"],
        fixes=fixes))
    print(anchor, len(L), flush=True) if len(flights) % 40 == 0 else None

ids = [f["id"] for f in flights]
dup = {i for i in ids if ids.count(i) > 1}
for f in flights:  # two flights with one callsign on one day: suffix with the hex
    if f["id"] in dup:
        f["id"] += "-" + f["icao_hex"]
routes = []
for rs in C3["route_summary"]:
    xs = [f for f in flights if f["route"] == rs["route"]]
    routes.append(dict(id=f"route-{rs['route']}", route=rs["route"], flights=rs["flights"], named_in_followup_table=rs["named_by_reviewer"],
                       representative=rs["representative"], airborne_min_range=rs["elapsed_airborne_min_range"],
                       gs_cruise_median_kmh_range=rs["ground_speed_cruise_median_kmh_range"],
                       globe_airports_km=rs["geodesic_airports_km"], sheet_airports_km=rs["sheet_airports_km"],
                       globe_airports_kmh_range=rs["geodesic_airports_needed_kmh_range"], sheet_airports_kmh_range=rs["sheet_airports_needed_kmh_range"],
                       globe_ratio_range=[min(x["globe_ratio"] for x in xs), max(x["globe_ratio"] for x in xs)],
                       sheet_ratio_range=[min(x["sheet_ratio"] for x in xs), max(x["sheet_ratio"] for x in xs)],
                       equator_crossing_lon_range=rs["equator_crossing_lon_range"], crosses_180=rs["crosses_180"],
                       flight_ids=[x["id"] for x in xs]))

# airports: the OurAirports lines used, unchanged
apf = DOSS / "measurements" / "raw" / "ourairports_airports.csv"; apb = apf.read_bytes()
lines = apb.decode("utf-8").split("\n"); first = {}
rdr = csv.reader(io.StringIO(apb.decode("utf-8")))
hdr = next(rdr); ii, it = hdr.index("iata_code"), hdr.index("type")
for row in rdr:
    if row[ii] in ap_used and row[it] in ("large_airport", "medium_airport", "small_airport") and row[ii] not in first:
        first[row[ii]] = rdr.line_num
open(OUTD / "airports_used.csv", "w", encoding="utf-8", newline="").write(
    "\n".join([lines[0]] + [lines[first[k] - 1] for k in sorted(first)]) + "\n")
assert set(first) == ap_used

# one tar of the raw files (sorted, fixed metadata so the tar is reproducible)
tpath = OUTD / "flights_adsb_raw.tar"
with tarfile.open(tpath, "w", format=tarfile.USTAR_FORMAT) as tf:
    for rel in sorted(raw_files):
        b = (FL / rel).read_bytes(); ti = tarfile.TarInfo(rel.replace("data/", "flights_adsb_raw/", 1))
        ti.size = len(b); ti.mtime = 0; ti.mode = 0o644; ti.uname = ti.gname = ""
        tf.addfile(ti, io.BytesIO(b))

FIX_COLS = [
    ("trace_index", "raw", "", "Index of this report in the archive record's trace array (0-based)."),
    ("t_offset_s", "raw", "s", "trace[i][0]: seconds after the record's timestamp field."),
    ("lat_deg", "raw", "deg", "trace[i][1]: latitude, WGS84, as broadcast."),
    ("lon_deg", "raw", "deg", "trace[i][2]: longitude, WGS84, east positive, as broadcast."),
    ("alt_baro_ft", "raw", "ft", "trace[i][3]: barometric altitude (pressure altitude), or the text 'ground'."),
    ("gs_kt", "raw", "kt", "trace[i][4]: ground speed broadcast by the aircraft."),
    ("track_deg", "raw", "deg", "trace[i][5]: track over ground broadcast by the aircraft, clockwise from true north."),
    ("flags", "raw", "", "trace[i][6]: readsb bit field (1: position stale, 2: new leg start, 4: vertical rate is geometric, 8: altitude is geometric)."),
    ("vert_rate_fpm", "raw", "ft/min", "trace[i][7]: vertical rate."),
    ("callsign", "raw", "", "trace[i][8].flight: callsign, when the report carries the aircraft details object; otherwise null."),
    ("source_type", "raw", "", "trace[i][9]: how the position was received (adsb_icao: ADS-B from the aircraft's transponder; mlat: multilateration by ground receivers; other readsb values as written)."),
    ("alt_geom_ft", "raw", "ft", "trace[i][10]: geometric (GNSS) altitude, when broadcast."),
    ("t_unix_s", "computed", "s", "timestamp + t_offset_s: time of the report, UNIX seconds, UTC."),
    ("gs_kmh", "computed", "km/h", "gs_kt x 1.852."),
    ("sheet_x_km", "computed", "km", "x of proj(lat, lon) on the presenter's sheet (east on the sheet)."),
    ("sheet_y_km", "computed", "km", "y of proj(lat, lon) on the presenter's sheet (north on the sheet)."),
    ("km_from_origin", "computed", "km", "WGS84 geodesic from this fix to the origin airport."),
    ("km_from_destination", "computed", "km", "WGS84 geodesic from this fix to the destination airport."),
    ("step_dt_s", "computed", "s", "Time from the previous fix of this flight (null for the first fix)."),
    ("step_globe_km", "computed", "km", "WGS84 geodesic from the previous fix to this fix."),
    ("step_sheet_km", "computed", "km", "Straight line on the presenter's sheet from proj(previous fix) to proj(this fix)."),
    ("step_globe_kmh", "computed", "km/h", "step_globe_km / (step_dt_s / 3600)."),
    ("step_sheet_kmh", "computed", "km/h", "step_sheet_km / (step_dt_s / 3600)."),
]
M, Cm = "measured (ADS-B archive)", "computed"
FIELDS = {
    "id": ("", "", "Anchor of the flight on the page: flight-<callsign>-<yyyymmdd> (callsign of the first broadcast callsign; -<hex> added if two flights share it)."),
    "route": ("", "", "Origin IATA code - destination IATA code: the airports within 60 km of the first and last airborne fix (dossier flight records)."),
    "date_utc": ("", "UTC", "Day of the adsb.lol daily archive that holds the record."),
    "callsign": (M, "", "Callsign(s) broadcast during the flight (trace[i][8].flight), space separated."),
    "icao_hex": (M, "", "24-bit ICAO aircraft address in hex as in the archive file name (a leading ~ marks a non-ICAO address in readsb)."),
    "registration": ("archive database field r", "", "Aircraft registration from the archive record."),
    "aircraft_type": ("archive database field t", "", "ICAO aircraft type designator from the archive record."),
    "aircraft_description": ("archive database field desc", "", "Aircraft type description from the archive record."),
    "first_fix_utc": (M, "UTC", "Time of the first airborne fix of the flight."),
    "last_fix_utc": (M, "UTC", "Time of the last airborne fix of the flight."),
    "airborne_min": (M, "min", "last_fix_utc - first_fix_utc."),
    "fixes_count": (M, "", "Number of airborne position reports in the flight."),
    "mlat_fixes": (M, "", "Fixes with source_type mlat."),
    "oceanic_fixes": (M, "", f"Fixes more than {AREA_KM} km (WGS84 geodesic) from both airports."),
    "longest_gap_min": (M, "min", "Longest time between consecutive fixes, counting only steps over 600 s."),
    "gs_mean_kmh": (M, "km/h", "Mean of gs_kt over all fixes of the flight that carry a ground speed, x 1.852."),
    "gs_cruise_median_kmh": (M, "km/h", "Median of gs_kt over fixes at or above 25,000 ft barometric altitude, x 1.852. The ratio denominator."),
    "gs_cruise_reports": (M, "", "Number of fixes in gs_cruise_median_kmh."),
    "gs_max_kmh": (M, "km/h", "Largest gs_kt of the flight, x 1.852."),
    "equator_crossing_lon": (Cm, "deg", "Longitude where the great circle between the last fix north (south) and the first fix south (north) of the equator meets latitude 0 (unit vectors, linear in z, normalised)."),
    "equator_crossing_utc": (Cm, "UTC", "Time of the equator crossing: the two fixes' times interpolated in proportion to the arc from the first of the two fixes."),
    "equator_crossing_between_fixes": (Cm, "", "Indices (in fixes) of the two fixes either side of the equator."),
    "equator_crossing_step_s": (M, "s", "Time between those two fixes."),
    "crosses_180": (Cm, "", "True if two consecutive fixes lie on opposite sides of the 180 deg meridian (one lon > 90, the other < -90)."),
    "airport_origin / airport_destination": ("OurAirports airports.csv", "deg", "IATA code, latitude and longitude of the airport (first large, medium or small airport row with that IATA code)."),
    "first_fix_km_from_origin / last_fix_km_from_destination": (Cm, "km", "WGS84 geodesic from the first (last) fix to the origin (destination) airport."),
    "globe_airports_km": (Cm, "km", "WGS84 geodesic between the two airports (pyproj.Geod(ellps='WGS84').inv)."),
    "globe_airports_kmh": (Cm, "km/h", "globe_airports_km / (airborne_min / 60)."),
    "globe_along_fixes_km": (Cm, "km", "Sum of WGS84 geodesics between consecutive fixes."),
    "globe_along_fixes_kmh": (Cm, "km/h", "globe_along_fixes_km / (airborne_min / 60)."),
    "sheet_airports_km": (Cm, "km", "Straight line between proj(origin airport) and proj(destination airport) on the presenter's sheet."),
    "sheet_airports_kmh": (Cm, "km/h", "sheet_airports_km / (airborne_min / 60)."),
    "sheet_along_fixes_km": (Cm, "km", "Sum of straight lines on the sheet between proj() of consecutive fixes."),
    "sheet_along_fixes_kmh": (Cm, "km/h", "sheet_along_fixes_km / (airborne_min / 60)."),
    "sheet_airports_xy_km": (Cm, "km", "proj() of the origin and of the destination airport, [x, y]."),
    "globe_ratio": (Cm, "", "globe_airports_kmh / gs_cruise_median_kmh."),
    "sheet_ratio": (Cm, "", "sheet_airports_kmh / gs_cruise_median_kmh."),
    "named_in_followup_table": ("", "", "True for the flight listed in the follow-up review's claim 3 table for its route and direction."),
    "representative": ("", "", "True for the flight with the most oceanic fixes (then most fixes) of a route between HNL/KOA/LAX/SFO and AKL/SYD/BNE/MEL/ZQN."),
    "raw_trace_timestamp": (M, "s", "The archive record's timestamp field (UNIX seconds); fix times are this plus t_offset_s."),
    "raw_file": ("", "", "Path of the unchanged archive record in this package."),
    "raw_file_sha256": ("", "", "sha256 of raw_file."),
    "archive_release": ("", "", "GitHub release page of the daily archive."),
    "archive_member": ("", "", "Name of the record inside the release tar."),
    "fixes": ("", "", "Every airborne fix of the flight, one array per fix, columns as in _fix_columns."),
}
SRC_ADSB = dict(
    id="adsb_lol", citation="adsb.lol. (2026). globe_history_2026: daily readsb archives, 29 November to 2 December 2026 [Data set]. GitHub. ODbL 1.0. https://github.com/adsblol/globe_history_2026",
    licence="Open Database License (ODbL) 1.0", accessed="2026-12-03 (archives streamed); 2026-12-13 (release metadata)",
    releases=REL["releases"], release_metadata_retrieved=REL["retrieved_utc"],
    record_format="readsb trace_full JSON, gzip-compressed: {icao, r, t, desc, timestamp, trace: [[t_offset_s, lat, lon, alt, gs, track, flags, vert_rate, aircraft|null, source_type, alt_geom, geom_rate, ias, roll], ...]}",
    extraction=("The two parts of each daily release were downloaded and joined (part .aa then .ab) and read as one tar stream by "
                "scripts/stream_filter.py, which kept every member named trace_full_<hex>.json with any position at lat 50 S to 35 N "
                "and lon >= 140 E or <= 140 W (or lat 45 S to 20 S, lon 80 W to 65 W). The kept bytes are unchanged; they are "
                "gzip data and are stored here with the extension .json.gz."),
    archive_check=("scripts/verify_archive.py streams the same parts, computes the sha256 of each part and of each record used, "
                   "and its byte offset in the joined tar." + (" Done for all four days; results in data/archive_members.json." if MEM else "")),
    archive_check_parts={day: v["parts"] for day, v in MEM.items()}, archive_check_utc=next((v["checked_utc"] for v in MEM.values()), None),
    files=[raw_files[k] for k in sorted(raw_files)])
SRC_AP = dict(id="ourairports", citation="OurAirports. (2026). airports.csv [Data set]. Public domain. https://davidmegginson.github.io/ourairports-data/airports.csv",
              accessed="2026-12-02", saved_copy_sha256=sha(apb), saved_copy_size_bytes=len(apb), lines_used="data/airports_used.csv",
              note="The file is updated by its publisher; a new download can differ from the saved copy. The lines used are in airports_used.csv.")
SRC_GEOD = dict(id="geodesic", citation=[
    "Karney, C. F. F. (2013). Algorithms for geodesics. Journal of Geodesy, 87(1), 43-55. https://doi.org/10.1007/s00190-012-0578-z",
    f"pyproj contributors. (2026). pyproj (Version {pyproj.__version__}) [Computer software]. https://pyproj4.github.io/pyproj/",
    "National Imagery and Mapping Agency. (2000). Department of Defense World Geodetic System 1984: Its definition and relationships with local geodetic systems (NIMA TR8350.2, 3rd ed., amendment 1). https://earth-info.nga.mil/"],
    use="pyproj.Geod(ellps='WGS84').inv: geodesic distance on the WGS84 ellipsoid (a = 6378137 m, 1/f = 298.257223563) by Karney's algorithm.")
SRC_SHEET = dict(id="presenter_sheet", citation=[
    "Aether Cosmology Research Group. (2026). A measurement review of the dual-pole flat Earth model's key claims [Review, 11 December 2026], section 'Distances on the presenter's sheet'. https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Review.pdf",
    "I talk with E One about satellites and the ISS transits over a dual pole FE... (part 1) [Video]. (2026, October 27). YouTube. https://www.youtube.com/watch?v=qYaNg4izRtc"],
    use="proj(lat, lon): bilinear lookup in the digitised grid of the presenter's map scan (rings every 15 deg, meridians every 15 deg), sheet km at the map's own scale; doris_sim/scripts/presenter_proj.py and doris_sim/data/presenter_grid.json in the dual-pole repository.")
out = dict(
    _about=dict(
        title="ADS-B flights across the equator in the Pacific, 29 November to 2 December 2026",
        content=("170 flown flights whose two airports are on opposite sides of the equator and whose fixes (gaps joined by a great "
                 "circle) cross the equator between 90 E and 90 W. For each flight: every airborne ADS-B fix as stored in the "
                 "adsb.lol archive, the airborne time, the broadcast ground speed, the WGS84 geodesic distance between the "
                 "airports and the straight-line distance between the same airports on the presenter's sheet, and the average "
                 "speed each distance gives over the airborne time."),
        selection=C3["method"]["selection"] + "; both ends within 60 km of a named airport (dossier flown-flight records).",
        flight_split="A trace is split into flights at a ground report, a callsign change, a gap over 14 h, or a gap over 30 min whose implied speed is under 400 km/h.",
        units="km, km/h, UTC; raw fields keep the archive units (ft, kt, deg).",
        kinds="Each field is marked raw (as in the archive record), measured (from the archive values) or computed (from a model: WGS84 geodesic or the presenter's sheet).",
        built_by="flights/scripts/build_data.py", built_utc=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
        page="https://alanspaceaudits.github.io/dual-pole/flights/Pacific_Equator_Flights_ADSB.html"),
    _fields={k: dict(kind=v[0], unit=v[1], definition=v[2]) for k, v in FIELDS.items()},
    _fix_columns=[dict(name=n, kind=k, unit=u, definition=dsc) for n, k, u, dsc in FIX_COLS],
    _sources=[SRC_ADSB, SRC_AP, SRC_GEOD, SRC_SHEET],
    _reproduce=[
        "For each day D in 2026.11.29, 2026.11.30, 2026.12.01, 2026.12.02: download v<D>-planes-readsb-prod-0.tar.aa and .tar.ab from https://github.com/adsblol/globe_history_2026/releases/tag/v<D>-planes-readsb-prod-0 and check each part's sha256 against _sources[0].releases.",
        "Join the parts (cat .aa .ab) and extract the members listed in _sources[0].files (archive_member), e.g. tar -xf joined.tar ./traces/d1/trace_full_c820d1.json; the sha256 of each extracted member equals the file's sha256.",
        "Or run scripts/stream_filter.py on the joined stream (scripts/run_days.sh), which keeps the same members without storing the whole archive.",
        "Run claim_tests/followup scripts/c3_flights.py (dual-pole repository: papers/followup/scripts/c3_flights.py) to select the 170 flights, then flights/scripts/build_data.py, which rebuilds every flight from its raw record and checks each number against c3_flights.json."],
    routes=routes,
    flights=flights)
s = json.dumps(out, separators=(",", ":"), ensure_ascii=False)
open(FL / "flights_adsb_data.json", "w", encoding="utf-8").write(s)
print(len(flights), "flights;", sum(len(f["fixes"]) for f in flights), "fixes;", round(len(s) / 1e6, 2), "MB json;",
      round(tpath.stat().st_size / 1e6, 2), "MB tar;", len(raw_files), "raw files")
