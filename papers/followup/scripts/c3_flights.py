"""Claim 3: flown flights that cross the equator in the Pacific between 90 E and 90 W with ends on opposite sides of the
equator. Reads the dossier's flown-flight records and their raw readsb traces (adsb.lol globe_history_2026), the island-route
traces streamed by c3_stream_islands.py, the flight table and the presenter's sheet projection. Writes data/c3_flights.json and
figs/c3_tracks.png.
Run with: python3 -I scripts/c3_flights.py"""
import csv, gzip, json, math, pathlib, re, site, sys, datetime as dt
sys.path.append(site.getusersitepackages())
HERE = pathlib.Path(__file__).resolve().parent.parent            # claim_tests/followup
DOSS = HERE.parent.parent                                        # dualpole_dossier
sys.path.insert(0, str(DOSS / "doris_sim" / "scripts"))
from presenter_proj import proj  # noqa: E402
from pyproj import Geod  # noqa: E402
import numpy as np  # noqa: E402
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

MEAS = DOSS / "measurements"
FLOWN = MEAS / "flights_flown"
ISL = HERE / "data" / "raw" / "c3"
OUT_JSON = HERE / "data" / "c3_flights.json"
OUT_FIG = HERE / "figs" / "c3_tracks.png"
G = Geod(ellps="WGS84")
KT = 1.852                     # km/h per knot
AREA_KM = 500                  # "origin / destination area" radius; reports beyond this from both airports are oceanic
GAP_S = 600                    # a step longer than this has no reports in between

NAMED = ["HNL-AKL", "AKL-HNL", "HNL-SYD", "SYD-HNL", "HNL-BNE", "BNE-HNL", "ZQN-HNL", "KOA-MEL",
         "LAX-AKL", "AKL-LAX", "SFO-AKL", "AKL-SFO", "LAX-SYD", "SYD-LAX"]
US_END = {"HNL", "KOA", "OGG", "LAX", "SFO"}
SW_END = {"AKL", "SYD", "BNE", "MEL", "ZQN", "CHC"}
ISLAND_ROUTES = [("HNL", "PPG"), ("PPG", "HNL"), ("HNL", "NAN"), ("NAN", "HNL"), ("HNL", "PPT"), ("PPT", "HNL"),
                 ("HNL", "APW"), ("APW", "HNL")]
AIRLINE_ICAO = {"AS": "ASA", "HA": "HAL", "FJ": "FJI", "NZ": "ANZ", "TN": "THT", "QF": "QFA", "UA": "UAL"}

# airport coordinates: OurAirports (public domain), saved in measurements/raw
AP = {}
with open(MEAS / "raw" / "ourairports_airports.csv", newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["iata_code"] and r["type"] in ("large_airport", "medium_airport", "small_airport"):
            AP.setdefault(r["iata_code"], (float(r["latitude_deg"]), float(r["longitude_deg"])))


def geo(a, b):
    return G.inv(a[1], a[0], b[1], b[0])[2] / 1000.0


def sheet(a, b):
    xa, ya = proj(*a); xb, yb = proj(*b)
    return math.hypot(xa - xb, ya - yb)


def iso(t):
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def load(path):
    raw = path.read_bytes()
    return json.loads(gzip.decompress(raw) if raw[:2] == b"\x1f\x8b" else raw)


def legs(d):
    """Same leg split as the dossier's analyse_flown.py: a new leg at a ground report, a callsign change, a gap over 14 h,
    or a gap over 30 min whose implied speed is under 400 km/h."""
    t0 = float(d["timestamp"]); pts = []
    for p in d["trace"]:
        if p[1] is None or p[2] is None:
            continue
        ac = p[8] if len(p) > 8 and isinstance(p[8], dict) else {}
        pts.append(dict(t=t0 + p[0], lat=p[1], lon=p[2], alt=p[3], gs=p[4], trk=p[5] if len(p) > 5 else None,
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


def fix(p, extra=False):
    r = dict(utc=iso(p["t"]), lat=round(p["lat"], 4), lon=round(p["lon"], 4), alt_ft=p["alt"])
    if extra:
        r.update(gs_kmh=round(p["gs"] * KT, 1) if isinstance(p["gs"], (int, float)) else None,
                 track_deg=round(p["trk"], 1) if isinstance(p["trk"], (int, float)) else None, source_type=p["src"])
    return r


def eq_cross_lon(L):
    for p, q in zip(L, L[1:]):
        if p["lat"] * q["lat"] < 0:  # great circle between these reports at latitude 0
            la1, lo1, la2, lo2 = map(math.radians, (p["lat"], p["lon"], q["lat"], q["lon"]))
            v1 = (math.cos(la1) * math.cos(lo1), math.cos(la1) * math.sin(lo1), math.sin(la1))
            v2 = (math.cos(la2) * math.cos(lo2), math.cos(la2) * math.sin(lo2), math.sin(la2))
            f = v1[2] / (v1[2] - v2[2]); v = [a + f * (b - a) for a, b in zip(v1, v2)]
            return round(math.degrees(math.atan2(v[1], v[0])), 2)
    return None


def crosses_180(L):
    return any((p["lon"] > 90 and q["lon"] < -90) or (p["lon"] < -90 and q["lon"] > 90) for p, q in zip(L, L[1:]))


def flight_record(L, d, day, A, B):
    a, b = L[0], L[-1]; PA, PB = AP[A], AP[B]
    dur_h = (b["t"] - a["t"]) / 3600
    dA = [geo((p["lat"], p["lon"]), PA) for p in L]; dB = [geo((p["lat"], p["lon"]), PB) for p in L]
    near_o = [i for i, x in enumerate(dA) if x <= AREA_KM]; near_d = [i for i, x in enumerate(dB) if x <= AREA_KM]
    ocean = [L[i] for i in range(len(L)) if dA[i] > AREA_KM and dB[i] > AREA_KM]
    on = [p for p in ocean if p["lat"] >= 0]; os_ = [p for p in ocean if p["lat"] < 0]
    gsc = sorted(p["gs"] for p in L if isinstance(p["gs"], (int, float)) and isinstance(p["alt"], (int, float)) and p["alt"] >= 25000)
    gsa = [p["gs"] for p in L if isinstance(p["gs"], (int, float))]
    med = float(np.median(gsc)) * KT if gsc else None
    along_g = sum(geo((p["lat"], p["lon"]), (q["lat"], q["lon"])) for p, q in zip(L, L[1:]))
    along_s = sum(sheet((p["lat"], p["lon"]), (q["lat"], q["lon"])) for p, q in zip(L, L[1:]))
    gaps = [(q["t"] - p["t"]) / 60 for p, q in zip(L, L[1:]) if q["t"] - p["t"] > GAP_S]
    km = dict(geodesic_airports_km=geo(PA, PB), geodesic_first_last_report_km=geo((a["lat"], a["lon"]), (b["lat"], b["lon"])),
              geodesic_along_reports_km=along_g, sheet_airports_km=sheet(PA, PB),
              sheet_first_last_report_km=sheet((a["lat"], a["lon"]), (b["lat"], b["lon"])), sheet_along_reports_km=along_s)
    needed = {k.replace("_km", "_needed_kmh"): v / dur_h for k, v in km.items()}
    ratio = {k.replace("_needed_kmh", "_needed_over_cruise_gs"): (v / med if med else None) for k, v in needed.items()}
    cs = sorted({p["cs"] for p in L if p["cs"] and not re.match(r"^[@0]+$", p["cs"])})
    rnd = lambda x, n=1: round(x, n) if isinstance(x, float) else x
    return dict(
        route=f"{A}-{B}", date_utc=day, callsign=" ".join(cs), icao_hex=d.get("icao"), registration=d.get("r"), type=d.get("t"),
        measured=dict(
            note="ADS-B position reports as broadcast by the aircraft and stored by adsb.lol",
            reports=len(L), mlat_reports=sum(1 for p in L if p["src"] == "mlat"),
            first_airborne_report=fix(a), last_airborne_report=fix(b),
            last_fix_leaving_origin_area=fix(L[max(near_o)], True) if near_o else None,
            first_fix_arriving_destination_area=fix(L[min(near_d)], True) if near_d else None,
            oceanic_fixes=dict(definition=f"reports more than {AREA_KM} km from both airports", count=len(ocean),
                               nearest_equator_north=fix(min(on, key=lambda p: p["lat"]), True) if on else None,
                               nearest_equator_south=fix(max(os_, key=lambda p: p["lat"]), True) if os_ else None),
            elapsed_airborne_min=round(dur_h * 60, 1), longest_gap_without_reports_min=round(max(gaps), 1) if gaps else 0.0,
            ground_speed_cruise_median_kmh=rnd(med), cruise_reports_at_or_above_25000ft=len(gsc),
            ground_speed_max_kmh=rnd(max(gsa) * KT) if gsa else None),
        computed=dict(
            note="WGS84 geodesic (pyproj.Geod, ellps WGS84); sheet = presenter_proj straight line between projected points; "
                 "speeds = distance / measured elapsed airborne time",
            airports={A: list(PA), B: list(PB)},
            first_airborne_report_km_from_origin=rnd(dA[0]), last_airborne_report_km_from_destination=rnd(dB[-1]),
            equator_crossing_lon=eq_cross_lon(L), crosses_180=crosses_180(L),
            **{k: rnd(v) for k, v in km.items()}, **{k: rnd(v) for k, v in needed.items()},
            **{k: rnd(v, 3) for k, v in ratio.items()}),
        source_file=f"raw/{day}/trace_full_{d.get('icao')}.json.gz",
        source_url=f"https://github.com/adsblol/globe_history_2026/releases/tag/v{day.replace('-', '.')}-planes-readsb-prod-0",
        _track=[(p["lat"], p["lon"], p["t"]) for p in L])


# ---------------- 1. flown records: ends on opposite sides of the equator, equator crossed between 90 E and 90 W ----------
flown = json.load(open(FLOWN / "flown.json"))
recs = []
for r in flown:
    A, B = r["route"].split("-")
    if AP[A][0] * AP[B][0] >= 0:
        continue
    d = load(FLOWN / r["raw_file"])
    for L in legs(d):
        if iso(L[0]["t"]) == r["first_report_utc"].replace("+00:00", "Z") and iso(L[-1]["t"]) == r["last_report_utc"].replace("+00:00", "Z"):
            rec = flight_record(L, d, r["day"], A, B)
            lon = rec["computed"]["equator_crossing_lon"]
            if lon is not None and abs(lon) >= 90:
                recs.append(rec)
            break
    else:
        print("no leg match", r["day"], r["route"], r["icao_hex"])
recs.sort(key=lambda x: (x["route"], x["date_utc"], x["measured"]["first_airborne_report"]["utc"]))

reps = {}
for x in recs:
    A, B = x["route"].split("-")
    if not ({A, B} & US_END and {A, B} & SW_END):
        continue
    cov = lambda y: (y["measured"]["oceanic_fixes"]["count"], y["measured"]["reports"])
    if x["route"] not in reps or cov(x) > cov(reps[x["route"]]):
        reps[x["route"]] = x
for x in recs:
    x["representative"] = reps.get(x["route"]) is x
    x["named_by_reviewer"] = x["route"] in NAMED

route_summary = []
for rt in sorted({x["route"] for x in recs}):
    xs = [x for x in recs if x["route"] == rt]
    rr = lambda k, s: [round(min(s), 1), round(max(s), 1)]
    route_summary.append(dict(
        route=rt, flights=len(xs), named_by_reviewer=rt in NAMED,
        representative=(reps[rt]["date_utc"] + " " + reps[rt]["callsign"]) if rt in reps else None,
        elapsed_airborne_min_range=rr(0, [x["measured"]["elapsed_airborne_min"] for x in xs]),
        ground_speed_cruise_median_kmh_range=rr(0, [x["measured"]["ground_speed_cruise_median_kmh"] for x in xs if x["measured"]["ground_speed_cruise_median_kmh"]]),
        geodesic_airports_km=xs[0]["computed"]["geodesic_airports_km"], sheet_airports_km=xs[0]["computed"]["sheet_airports_km"],
        geodesic_airports_needed_kmh_range=rr(0, [x["computed"]["geodesic_airports_needed_kmh"] for x in xs]),
        sheet_airports_needed_kmh_range=rr(0, [x["computed"]["sheet_airports_needed_kmh"] for x in xs]),
        equator_crossing_lon_range=rr(0, [x["computed"]["equator_crossing_lon"] for x in xs]),
        crosses_180=sorted({x["computed"]["crosses_180"] for x in xs})))
missing = [dict(route=rt, reason="no flown record with both ends at the airports in the four archived days (29 Nov to 2 Dec 2026)")
           for rt in NAMED if rt not in reps]

# ---------------- 2. island routes from Honolulu: traces streamed from one archive day per route ------------------------
sched = {}
with open(MEAS / "flights.csv", newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        sched[(r["from_iata"], r["to_iata"])] = r
islands = []
days = sorted(p.name for p in ISL.iterdir() if p.is_dir()) if ISL.exists() else []
traces = {day: [load(f) for f in sorted((ISL / day).iterdir())] for day in days}
hexes = {day: [d.get("icao") for d in traces[day]] for day in days}
allpts = {day: np.array([(p[1], p[2], float(d["timestamp"]) + p[0], j) for j, d in enumerate(traces[day]) for p in d["trace"]
                         if p[1] is not None and p[2] is not None]) for day in days}
for A, B in ISLAND_ROUTES:
    s = sched.get((A, B), {})
    fns = [x.strip() for x in (s.get("flight_numbers") or "").split("/") if x.strip()]
    css = {AIRLINE_ICAO.get(fn.split()[0], fn.split()[0]) + fn.split()[1] for fn in fns if len(fn.split()) == 2}
    entry = dict(route=f"{A}-{B}", schedule=dict(airline=s.get("airline"), flight_numbers=s.get("flight_numbers"),
                                                   scheduled_local=s.get("scheduled_local"), source_url=s.get("source_url"),
                                                   accessed=s.get("accessed")) if s else None,
                 callsigns_searched=sorted(css), days_searched=days, flights=[])
    PB, PA = AP[B], AP[A]
    isl = A if A != "HNL" else B
    for day in days:
        P = allpts[day]
        dd = G.inv(P[:, 1], P[:, 0], np.full(len(P), AP[isl][1]), np.full(len(P), AP[isl][0]))[2] / 1000.0
        i = int(np.argmin(dd))
        near_island = (float(dd[i]), hexes[day][int(P[i, 3])], float(P[i, 2]), float(P[i, 0]), float(P[i, 1]))
        for d in traces[day]:
            for L in legs(d):
                cs = {p["cs"] for p in L if p["cs"]}
                if not (cs & css):
                    continue
                # keep the Honolulu-side run of reports: split at gaps over 30 min; the next run after a gap can belong to a
                # later flight of the same aircraft (no new callsign broadcast), so it is reported apart, not joined
                runs, cur = [], [L[0]]
                for p, q in zip(L, L[1:]):
                    if q["t"] - p["t"] > 1800:
                        runs.append(cur); cur = []
                    cur.append(q)
                runs.append(cur)
                other = None
                if A == "HNL":
                    L = runs[0]; other = runs[1][0] if len(runs) > 1 else None
                else:
                    L = runs[-1]; other = runs[-2][-1] if len(runs) > 1 else None
                dA = [geo((p["lat"], p["lon"]), PA) for p in L]; dB = [geo((p["lat"], p["lon"]), PB) for p in L]
                gsc = [p["gs"] for p in L if isinstance(p["gs"], (int, float)) and isinstance(p["alt"], (int, float)) and p["alt"] >= 25000]
                far = max(range(len(L)), key=lambda i: dA[i])
                entry["flights"].append(dict(
                    date_utc=day, callsign=" ".join(sorted(cs)), icao_hex=d.get("icao"), registration=d.get("r"), type=d.get("t"),
                    measured=dict(reports=len(L), first_report=fix(L[0], True), last_report=fix(L[-1], True),
                                  report_farthest_from_origin=fix(L[far], True),
                                  same_aircraft_report_across_gap=(dict(fix(other, True), note=(
                                      "first report after the gap over 30 min (departure side)" if A == "HNL" else
                                      "last report before the gap over 30 min (arrival side)")) if other else None),
                                  ground_speed_cruise_median_kmh=round(float(np.median(gsc)) * KT, 1) if gsc else None),
                    computed=dict(first_report_km_from_origin=round(dA[0], 1), last_report_km_from_destination=round(dB[-1], 1),
                                  farthest_report_km_from_origin=round(dA[far], 1), farthest_report_km_to_destination=round(dB[far], 1),
                                  geodesic_airports_km=round(geo(PA, PB), 1), sheet_airports_km=round(sheet(PA, PB), 1)),
                    source_url=f"https://github.com/adsblol/globe_history_2026/releases/tag/v{day.replace('-', '.')}-planes-readsb-prod-0",
                    _track=[(p["lat"], p["lon"], p["t"]) for p in L]))
        if near_island:
            entry.setdefault("nearest_report_to_island_airport", []).append(dict(
                date_utc=day, airport=isl, km=round(near_island[0], 1), icao_hex=near_island[1], utc=iso(near_island[2]),
                lat=round(near_island[3], 4), lon=round(near_island[4], 4),
                note="closest position report of any aircraft in the streamed box (lat 30 S to 30 N, lon 160 E to 140 W) that day"))
    islands.append(entry)

for e in islands:
    isl = e["route"].replace("HNL", "").strip("-")
    near = min(e.get("nearest_report_to_island_airport", []), key=lambda n: n["km"], default=None)
    if not e["flights"]:
        missing.append(dict(route=e["route"], reason=f"no aircraft with callsign {', '.join(e['callsigns_searched']) or '(none listed)'} "
                                                     f"in the streamed archive days {', '.join(e['days_searched'])}"))
        continue
    for fl in e["flights"]:
        m, c = fl["measured"], fl["computed"]
        if c["last_report_km_from_destination"] > 60 or c["first_report_km_from_origin"] > 60:
            lr, fr = m["last_report"], m["first_report"]
            msg = (f"{fl['date_utc']} {fl['callsign']} ({fl['icao_hex']}): first report {fr['utc']} at {fr['lat']}, {fr['lon']} "
                   f"({c['first_report_km_from_origin']} km from {e['route'][:3]}); last report {lr['utc']} at {lr['lat']}, {lr['lon']}, "
                   f"{lr['alt_ft']} ft, track {lr['track_deg']} deg ({c['last_report_km_from_destination']} km from {e['route'][4:]}).")
            if near:
                msg += f" Closest report of any aircraft to {isl} that day: {near['km']} km."
            missing.append(dict(route=e["route"], reason="one end not covered: " + msg))

missing.append(dict(route="HNL-RAR / RAR-HNL", reason="no row for this pair in the saved FlightConnections flight table (accessed 2026-12-02); not searched"))

# ---------------- 3. AIS ------------------------------------------------------------------------------------------------
ais = dict(statement=(
    "The open US AIS archive (NOAA Office for Coastal Management and BOEM, Marine Cadastre) comes from the US Coast Guard "
    "Nationwide Automatic Identification System, about 200 land-based receiving stations. Its FAQ states that data are "
    "generally available for the US Exclusive Economic Zone, major inland waterways, the Great Lakes and Guam, that coverage "
    "is unavailable for remote Pacific territories, foreign waters, or waters more than 40 to 50 miles from the coast, and "
    "that no satellite AIS is included (satellite AIS is sold by commercial providers and may not be redistributed). It "
    "therefore has no positions on the open equatorial Pacific between Hawaii and the South Pacific. No AIS files were "
    "downloaded (one year of daily files is 116.7 GB)."),
    source_url="https://coast.noaa.gov/data/marinecadastre/ais/faq.pdf",
    file_index_url="https://coast.noaa.gov/htdata/CMSP/AISDataHandler/2024/index.html", accessed="2026-12-13")

# ---------------- write JSON ------------------------------------------------------------------------------------------
strip = lambda x: {k: v for k, v in x.items() if not k.startswith("_")}
out = dict(
    description=("Flown flights (ADS-B position reports) between the US west coast or Hawaii and New Zealand or Australia "
                 "that cross the equator between 90 E and 90 W, with the geodesic and the presenter's sheet distances and "
                 "the speed each distance needs over the measured airborne time."),
    data_sources=dict(adsb="adsb.lol globe_history_2026 daily readsb archives (ODbL 1.0), https://github.com/adsblol/globe_history_2026",
                      flown_records="measurements/flights_flown/flown.json and raw traces (29 Nov to 2 Dec 2026)",
                      airports="OurAirports airports.csv, https://davidmegginson.github.io/ourairports-data/airports.csv",
                      schedules="FlightConnections route pages, accessed 2026-12-02 (measurements/flights.csv)",
                      sheet="doris_sim/scripts/presenter_proj.py (presenter's sheet, km)"),
    method=dict(geodesic="pyproj.Geod(ellps='WGS84').inv", sheet="straight line between presenter_proj points; along-track = sum over consecutive reports",
                selection="origin and destination on opposite sides of the equator; reported track (gaps joined by great circle) crosses the equator at |lon| >= 90",
                representative="per route-direction with one end in HNL/KOA/LAX/SFO and the other in AKL/SYD/BNE/MEL/ZQN: the flight with the most oceanic fixes, then the most reports",
                area_radius_km=AREA_KM, gap_seconds=GAP_S, knot_kmh=KT),
    flights=[strip(x) for x in recs],
    route_summary=route_summary,
    island_routes=[dict(e, flights=[strip(f) for f in e["flights"]]) for e in islands],
    missing=missing, ais=ais)
OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
json.dump(out, open(OUT_JSON, "w"), indent=1)

# ---------------- 4. figure -------------------------------------------------------------------------------------------
FAM = [("HNL-AKL", "#257de0"), ("HNL-SYD", "#f47230"), ("HNL-BNE", "#f47230"), ("HNL-ZQN", "#00b894"), ("KOA-MEL", "#f2a600"),
       ("AKL-LAX", "#ee7fac"), ("AKL-SFO", "#6a4ce2"), ("LAX-SYD", "#008a17")]
col = lambda rt: next(c for k, c in FAM if set(k.split("-")) == set(rt.split("-")))
fig_reps = [reps[r] for r in NAMED if r in reps]
X = lambda lon: lon % 360
fig = plt.figure(figsize=(12, 11.5), dpi=150, facecolor="white")
ax = fig.add_axes([0.06, 0.40, 0.92, 0.57]); bx = fig.add_axes([0.20, 0.10, 0.77, 0.25])
land = json.load(open(DOSS / "claim_tests" / "data" / "raw" / "slr" / "ne_110m_land.geojson"))
for ft in land["features"]:
    g = ft["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    for poly in polys:
        xs = np.array([c[0] for c in poly[0]]); ys = np.array([c[1] for c in poly[0]])
        for off in (0, 360):
            ax.fill(xs + off, ys, color="#ebe6dc", ec="#b9b2a4", lw=0.5, zorder=1)
ax.axhline(0, color="#191919", lw=1.0, zorder=2); ax.text(111, 0.8, "equator", fontsize=9, color="#191919")
ax.axvline(180, color="#191919", lw=1.0, ls=(0, (6, 4)), zorder=2); ax.text(180.6, 52, "180°", fontsize=9, color="#191919")
for x in fig_reps:
    T = x["_track"]; c = col(x["route"])
    for p, q in zip(T, T[1:]):
        if q[2] - p[2] > GAP_S:
            gc = G.npts(p[1], p[0], q[1], q[0], 60)
            ln = [X(p[1])] + [X(o) for o, _ in gc] + [X(q[1])]; lt = [p[0]] + [a for _, a in gc] + [q[0]]
            ax.plot(ln, lt, color=c, lw=1.2, ls=(0, (4, 3)), zorder=3)
    seg = []
    for p, q in zip(T, T[1:]):
        if q[2] - p[2] <= GAP_S and abs(X(p[1]) - X(q[1])) < 180:
            seg.append([(X(p[1]), p[0]), (X(q[1]), q[0])])
    for s in seg:
        ax.plot([s[0][0], s[1][0]], [s[0][1], s[1][1]], color=c, lw=2.2, solid_capstyle="round", zorder=4)
used = {}
for x in fig_reps:
    for k, ll in x["computed"]["airports"].items():
        used[k] = ll
for k, (la, lo) in used.items():
    ax.plot(X(lo), la, "o", ms=8, mfc="white", mec="#191919", mew=1.6, zorder=5)
    dx = {"SFO": 1.5, "LAX": 1.5, "HNL": -1.5, "KOA": 1.5, "SYD": -1.5, "BNE": -1.5, "MEL": -1.5, "AKL": 1.5, "ZQN": -1.5}.get(k, 1.5)
    ax.text(X(lo) + dx, la + (1.2 if k != "MEL" else -2.6), k, fontsize=10, fontweight="bold", color="#191919",
            ha="left" if dx > 0 else "right", zorder=6)
ax.set_xlim(110, 250); ax.set_ylim(-50, 45); ax.set_aspect("equal")
tk = range(110, 251, 10)
ax.set_xticks(list(tk)); ax.set_xticklabels([f"{t}°E" if t < 180 else ("180°" if t == 180 else f"{360 - t}°W") for t in tk], fontsize=8)
ax.set_yticks(range(-50, 46, 10)); ax.set_yticklabels([f"{abs(t)}°{'N' if t > 0 else ('S' if t < 0 else '')}" for t in range(-50, 46, 10)], fontsize=8)
ax.grid(color="#dddddd", lw=0.5, zorder=0)
from matplotlib.lines import Line2D  # noqa: E402
hand = []
seen = set()
for k, c in FAM:
    rts = [x["route"] for x in fig_reps if col(x["route"]) == c]
    if rts and c not in seen:
        seen.add(c); hand.append(Line2D([], [], color=c, lw=2.2, label=", ".join(rts)))
hand += [Line2D([], [], color="#666666", lw=2.2, label="position reports (ADS-B)"),
         Line2D([], [], color="#666666", lw=1.2, ls=(0, (4, 3)), label="no reports: great circle between reports")]
ax.legend(handles=hand, loc="lower right", fontsize=8.5, frameon=True, framealpha=0.95, title="One flown flight per route and direction, 29 Nov to 2 Dec 2026",
          title_fontsize=9)
# panel b: speed needed over the measured airborne time
ys = np.arange(len(fig_reps))[::-1]
for y, x in zip(ys, fig_reps):
    m, c = x["measured"], x["computed"]
    bx.plot([c["geodesic_airports_needed_kmh"], c["sheet_airports_needed_kmh"]], [y, y], color="#cccccc", lw=1.5, zorder=1)
    bx.plot(m["ground_speed_cruise_median_kmh"], y, "|", ms=16, mew=2.5, color="#191919", zorder=4)
    bx.plot(c["geodesic_airports_needed_kmh"], y, "D", ms=8, mfc="#257de0", mec="white", mew=1.5, zorder=3)
    bx.plot(c["sheet_airports_needed_kmh"], y, "s", ms=8, mfc="#f47230", mec="white", mew=1.5, zorder=3)
    bx.text(c["sheet_airports_needed_kmh"] + 60, y, f"{c['sheet_airports_needed_kmh']:,.0f}", va="center", fontsize=8, color="#666666")
bx.set_yticks(ys); bx.set_yticklabels([f"{x['route']}  {x['callsign']}  {x['date_utc'][5:]}" for x in fig_reps], fontsize=8.5)
bx.set_xlabel("km/h", fontsize=9); bx.set_xlim(0, max(x["computed"]["sheet_airports_needed_kmh"] for x in fig_reps) * 1.12)
bx.grid(axis="x", color="#e5e5e5", lw=0.6); bx.tick_params(axis="x", labelsize=8)
for s in ("top", "right"):
    bx.spines[s].set_visible(False)
bx.legend(handles=[Line2D([], [], ls="", marker="|", ms=12, mew=2.5, color="#191919", label="measured: aircraft ground speed, median at or above 25,000 ft"),
                   Line2D([], [], ls="", marker="D", ms=7, mfc="#257de0", mec="white", label="needed: airport-to-airport geodesic (WGS84) / airborne time"),
                   Line2D([], [], ls="", marker="s", ms=7, mfc="#f47230", mec="white", label="needed: airport-to-airport distance on the presenter's sheet / airborne time")],
          loc="upper center", bbox_to_anchor=(0.45, -0.16), ncol=1, fontsize=8, frameon=False)
fig.text(0.06, 0.36, "b", fontsize=12, fontweight="bold"); fig.text(0.02, 0.975, "a", fontsize=12, fontweight="bold")
fig.text(0.02, 0.005, "ADS-B data: adsb.lol (ODbL 1.0). Land: Natural Earth 1:110m.", ha="left", fontsize=7, color="#666666")
OUT_FIG.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(OUT_FIG, facecolor="white"); plt.close(fig)

print(len(recs), "qualifying flights;", len(reps), "representatives")
for x in reps.values():
    m, c = x["measured"], x["computed"]
    print(x["route"], x["date_utc"], x["callsign"], x["icao_hex"], m["elapsed_airborne_min"], c["geodesic_airports_km"], c["sheet_airports_km"],
          c["geodesic_airports_needed_kmh"], c["sheet_airports_needed_kmh"], m["ground_speed_cruise_median_kmh"], c["crosses_180"], c["equator_crossing_lon"],
          m["oceanic_fixes"]["count"])
for e in islands:
    print(e["route"], e["callsigns_searched"], len(e["flights"]), e.get("nearest_report_to_island_airport"))
for mm in missing:
    print("MISSING", mm)
