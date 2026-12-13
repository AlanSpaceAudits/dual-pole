"""Where are GNSS signals lost at the horizon? 21 Pacific GNSS stations, 1 November 2026 (day 305), GPS L1.

Measured: for every GPS satellite, the 30 s epochs at which the receiver logged a valid L1 C/A pseudorange (C1C) in the
raw RINEX 3 file. A pass is a run of epochs with no gap longer than 20 min. First and last epoch of each pass are measured.
Computed: the satellite's geometric elevation at those epochs, from the GPS broadcast ephemeris (IS-GPS-200 formulae)
and the station position (NGL IGS20 daily solution, else RINEX header), against the ellipsoid normal (WGS84).
Prediction for the lowest geometric elevation at which a signal can still arrive over a sea horizon:
ray trace through a spherically layered atmosphere (Bouguer invariant n r cos(e) = const), refractivity
N(h) = 315 exp(-h / 7.35 km) (ITU-R P.453 reference atmosphere), sphere radius 6371 km, antenna height above
sea = ellipsoidal height minus EGM96 geoid height. Also the same without air (geometric dip only), and ITU-R P.834 eq. (1).
Writes data/test8_gnss_horizon.json, data/gnss_pass_ends.csv."""
import csv, datetime as dt, glob, json, math, os
import numpy as np
from scipy.integrate import quad
import pyproj

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DD = "DOSSIER"
TMP = "WORK/gnssdop"  # Hatanaka-decompressed copies of measurements/gnss_doppler/raw (its 02_decompress.sh)
C = 299792458.0; MU = 3.986005e14; OMEGA_E = 7.2921151467e-5
DAY0 = dt.datetime(2026, 11, 1); RE = 6371000.0; GAP = 1200.0


def fnum(s):
    return float(s.replace("D", "E")) if s.strip() else 0.0


def read_nav(p):
    eph = {}; L = open(p).read().splitlines(); i = next(k for k, l in enumerate(L) if "END OF HEADER" in l) + 1
    while i < len(L):
        l = L[i]
        if l[:1] == "G":
            sv = l[:3]; t = dt.datetime(*map(int, l[4:23].split()))
            vals = [fnum(l[23 + 19 * k:23 + 19 * (k + 1)]) for k in range(3)]
            for k in range(1, 8):
                ln = L[i + k]; vals += [fnum(ln[4 + 19 * j:4 + 19 * (j + 1)]) for j in range(4)]
            eph.setdefault(sv, []).append((t, vals)); i += 8
        elif l[:1] in "RS":
            i += 4
        elif l[:1] in "ECJI":
            i += 8
        else:
            i += 1
    return eph


def gps_sow(t):
    d = t - dt.datetime(1980, 1, 6); return (d.days % 7) * 86400 + d.seconds + d.microseconds * 1e-6


def sat_pos(v, tg):
    af0, af1, af2, IODE, Crs, dn, M0, Cuc, e, Cus, sqA, toe, Cic, Om0, Cis, i0, Crc, w, Omd, idot = v[:20]
    A = sqA ** 2; n = math.sqrt(MU / A ** 3) + dn; tk = tg - toe
    tk -= 604800 if tk > 302400 else (-604800 if tk < -302400 else 0)
    M = M0 + n * tk; E = M
    for _ in range(10):
        E = M + e * math.sin(E)
    nu = math.atan2(math.sqrt(1 - e * e) * math.sin(E), math.cos(E) - e); phi = nu + w
    du = Cus * math.sin(2 * phi) + Cuc * math.cos(2 * phi); dr = Crs * math.sin(2 * phi) + Crc * math.cos(2 * phi); di = Cis * math.sin(2 * phi) + Cic * math.cos(2 * phi)
    u_ = phi + du; r = A * (1 - e * math.cos(E)) + dr; inc = i0 + di + idot * tk
    x, y = r * math.cos(u_), r * math.sin(u_); Om = Om0 + (Omd - OMEGA_E) * tk - OMEGA_E * toe
    return np.array([x * math.cos(Om) - y * math.cos(inc) * math.sin(Om), x * math.sin(Om) + y * math.cos(inc) * math.cos(Om), y * math.sin(inc)])


def sat_at(eph, sv, t, sta):
    lst = eph.get(sv)
    if not lst:
        return None
    v = min(lst, key=lambda e: abs((e[0] - t).total_seconds()))[1]
    tg = gps_sow(t); tau = 0.075
    for _ in range(3):
        p = sat_pos(v, tg - tau); th = OMEGA_E * tau
        p = np.array([p[0] * math.cos(th) + p[1] * math.sin(th), -p[0] * math.sin(th) + p[1] * math.cos(th), p[2]])
        tau = np.linalg.norm(p - sta) / C
    return p


def geodetic(p):
    x, y, z = p; a = 6378137.0; f = 1 / 298.257223563; e2 = f * (2 - f)
    lon = math.atan2(y, x); pr = math.hypot(x, y); lat = math.atan2(z, pr * (1 - e2))
    for _ in range(6):
        N = a / math.sqrt(1 - e2 * math.sin(lat) ** 2); h = pr / math.cos(lat) - N; lat = math.atan2(z, pr * (1 - e2 * N / (N + h)))
    return lat, lon, h


def elev(p, sta, up):
    d = p - sta; return math.degrees(math.asin(np.dot(d, up) / np.linalg.norm(d)))


def read_c1c(p):
    L = open(p).read().splitlines(); types = {}; i = 0; xyz = None; cur = None; rec = ant = ""
    while "END OF HEADER" not in L[i]:
        l = L[i]
        if "SYS / # / OBS TYPES" in l:
            if l[0] != " ":
                cur = l[0]; types[cur] = l[7:58].split()
            else:
                types[cur] += l[7:58].split()
        if "APPROX POSITION XYZ" in l:
            xyz = np.array([float(v) for v in l[:60].split()])
        if "REC # / TYPE" in l:
            rec = l[20:40].strip()
        if "ANT # / TYPE" in l:
            ant = l[20:40].strip()
        i += 1
    k = types["G"].index("C1C"); ks = types["G"].index("S1C") if "S1C" in types["G"] else None
    out = {}; i += 1
    while i < len(L):
        l = L[i]
        if l[:1] == ">":
            f = l[2:].split(); t = dt.datetime(*map(int, f[:5])) + dt.timedelta(seconds=float(f[5])); n = int(f[7])
            for j in range(n):
                s = L[i + 1 + j]
                if s[:1] != "G":
                    continue
                fld = s[3 + 16 * k:3 + 16 * k + 14]
                if fld.strip() and float(fld) > 1e6:
                    snr = s[3 + 16 * ks:3 + 16 * ks + 14] if ks is not None else ""
                    out.setdefault(s[:3], []).append(((t - DAY0).total_seconds(), float(snr) if snr.strip() else None))
            i += n + 1
        else:
            i += 1
    return xyz, rec, ant, out


# ---------- prediction: ray trace over a sea horizon ----------
N0, HS = 315e-6, 7350.0


def n_of(r):
    return 1 + N0 * math.exp(-(r - RE) / HS)


def phi_between(c, r1, r2, air=True):
    """Central angle swept by a ray with Bouguer constant c between radii r1 < r2 (r1 may be the perigee)."""
    if not air:
        return math.acos(min(1.0, c / r2)) - math.acos(min(1.0, c / r1))
    top = RE + 120e3
    def f(u):
        r = r1 + u * u; nr = n_of(r) * r
        return 2 * u * c / (r * math.sqrt(max(nr * nr - c * c, 1e-30)))
    a = quad(f, 0, math.sqrt(min(r2, top) - r1), limit=400)[0]
    if r2 > top:
        a += math.acos(c / r2) - math.acos(c / top)
    return a


def lowest_geometric_elev(h0, r_sat=26560e3, air=True):
    """Geometric elevation of a satellite at radius r_sat whose signal just grazes the sea surface on its way to an antenna h0 above sea."""
    r0 = RE + h0; c = (n_of(RE) if air else 1.0) * RE
    phi = phi_between(c, RE, r0, air) + phi_between(c, RE, r_sat, air)
    S = np.array([r_sat * math.cos(phi), r_sat * math.sin(phi)])
    app = -math.degrees(math.acos(min(1.0, c / ((n_of(r0) if air else 1.0) * r0))))
    return math.degrees(math.atan2(S[0] - r0, S[1])), app


def itu834(h_km, th):
    return 1 / (1.314 + 0.6437 * th + 0.02869 * th ** 2 + h_km * (0.2305 + 0.09428 * th + 0.01096 * th ** 2) + 0.008583 * h_km ** 2)


pyproj.network.set_network_enabled(True)
GEOID = pyproj.Transformer.from_crs("EPSG:4979", "EPSG:4326+5773", always_xy=True)
ngl = {r["code"]: r for r in csv.DictReader(open(os.path.join(DD, "measurements", "gnss", "stations.csv")))}
eph = read_nav(sorted(glob.glob(f"{TMP}/*_MN.rnx"))[0])

ends, stations = [], {}
for f in sorted(glob.glob(f"{TMP}/*_30S_MO.rnx")):
    code = os.path.basename(f)[:4]
    xyz, rec, ant, obs = read_c1c(f)
    if code in ngl:
        sta = np.array([float(ngl[code][k]) for k in ("X_m", "Y_m", "Z_m")]); psrc = "NGL IGS20"
    else:
        sta = xyz; psrc = "RINEX header"
    lat, lon, h = geodetic(sta); up = np.array([math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)])
    hsea = GEOID.transform(math.degrees(lon), math.degrees(lat), h)[2]
    pred_air, app = lowest_geometric_elev(max(hsea, 0.0)); pred_dry, _ = lowest_geometric_elev(max(hsea, 0.0), air=False)
    sel = []
    for sv, ser in obs.items():
        ts = [x[0] for x in ser]; snr = [x[1] for x in ser]
        cuts = [0] + [k for k in range(1, len(ts)) if ts[k] - ts[k - 1] > GAP] + [len(ts)]
        for a, b in zip(cuts, cuts[1:]):
            if b - a < 4:
                continue
            for which, k, k2 in (("first", a, a + 3), ("last", b - 1, b - 4)):
                t = ts[k]
                if t <= 0 or t >= 86370:  # pass cut by the start or end of the day file
                    continue
                T = DAY0 + dt.timedelta(seconds=t)
                p = sat_at(eph, sv, T, sta)
                if p is None:
                    continue
                e = elev(p, sta, up)
                p2 = sat_at(eph, sv, DAY0 + dt.timedelta(seconds=ts[k2]), sta); e2 = elev(p2, sta, up)
                # the pass end is at the horizon only if elevation falls toward that end
                horizon_end = e2 > e
                row = dict(station=code, sv=sv, end=which, utc=T.isoformat(), geom_elev_deg=e, horizon_end=int(horizon_end),
                           snr_dbhz=snr[k], az_deg=None)
                d = p - sta; east = np.array([-math.sin(lon), math.cos(lon), 0]); north = np.cross(up, east)
                row["az_deg"] = (math.degrees(math.atan2(d @ east, d @ north)) + 360) % 360
                ends.append(row); sel.append(row)
    hz = [r for r in sel if r["horizon_end"]]
    el = np.array([r["geom_elev_deg"] for r in hz])
    stations[code] = dict(position=psrc, lat=math.degrees(lat), lon=math.degrees(lon), h_ell_m=h, h_sea_m=hsea, receiver=rec, antenna=ant,
                          n_horizon_ends=len(hz), n_below_0=int((el < 0).sum()), lowest_deg=float(el.min()) if len(el) else None,
                          p05_deg=float(np.percentile(el, 5)) if len(el) else None, median_deg=float(np.median(el)) if len(el) else None,
                          lowest_row=min(hz, key=lambda r: r["geom_elev_deg"]) if hz else None,
                          pred_sea_horizon_with_air_deg=pred_air, pred_sea_horizon_no_air_deg=pred_dry, apparent_elev_of_sea_horizon_deg=app,
                          itu834_bending_at_app_deg=itu834(max(hsea, 0) / 1000, max(app, 0)))
    s = stations[code]
    print(code, rec, round(hsea, 1), s["n_horizon_ends"], s["n_below_0"], round(s["lowest_deg"], 2), round(s["p05_deg"], 2), "pred", round(pred_air, 2), round(pred_dry, 2))

allel = np.array([r["geom_elev_deg"] for r in ends if r["horizon_end"]])
summary = dict(n_stations=len(stations), n_horizon_ends=int(len(allel)), n_below_0=int((allel < 0).sum()), n_below_m05=int((allel < -0.5).sum()),
               lowest_deg=float(allel.min()), lowest_row=min((r for r in ends if r["horizon_end"]), key=lambda r: r["geom_elev_deg"]),
               ray_trace_sea_level_deg=lowest_geometric_elev(0.0)[0], itu834_h0_th0_deg=itu834(0, 0),
               bennett_h0_deg=(1 / math.tan(math.radians(7.31 / 4.4))) / 60)
json.dump(dict(summary=summary, stations=stations, method=__doc__), open(os.path.join(H, "data/test8_gnss_horizon.json"), "w"), indent=1)
with open(os.path.join(H, "data/gnss_pass_ends.csv"), "w", newline="") as fo:
    w = csv.DictWriter(fo, fieldnames=list(ends[0])); w.writeheader(); w.writerows(ends)
print({k: v for k, v in summary.items() if k != "lowest_row"}, summary["lowest_row"])
