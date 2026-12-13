"""GPS data for the pair explorer, 1 November 2026, all 21 central Pacific stations.
Satellite ECEF every 60 s from the broadcast ephemeris (IS-GPS-200); per station every 5 min a single-point least-squares
solution with every term (ionosphere-free C1C/C2W, 10 deg mask, no troposphere model); measured Doppler (D1C, or -dL1C/dt
where no D1C is logged) every 60 s. Closest approaches and pairs come from measurements/gnss_doppler.
Writes ../data/gnss.json."""
import glob, json, math, os, datetime as dt
import numpy as np
DOS = "DOSSIER"
TMP = "WORK/gnssdop"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "gnss.json")
g = {"__file__": f"{DOS}/measurements/gnss_doppler/scripts/03_tca.py"}
exec(open(f"{DOS}/measurements/gnss_doppler/scripts/03_tca.py").read().split("nav = sorted(")[0], g)
read_doppler = g["read_doppler"]
exec(open(f"{DOS}/tarawa_nauru/scripts/05_gnss_raw_spp.py").read().split("def spp(")[0], g)
read_nav, read_obs, sat_pos, gps_sow, C, F1, F2, OMEGA_E = (g[k] for k in ("read_nav", "read_obs", "sat_pos", "gps_sow", "C", "F1", "F2", "OMEGA_E"))
T0 = dt.datetime(2026, 11, 1)
eph = read_nav(sorted(glob.glob(f"{TMP}/*_MN.rnx"))[0])


def sat_ecef(sv, t, rx=None):
    e = min(eph[sv], key=lambda q: abs((q[0] - t).total_seconds()))[1]
    tt = gps_sow(t) + (t - t.replace(microsecond=0)).total_seconds()
    S, dts = sat_pos(e, tt)
    if rx is not None:
        for _ in range(2):
            tau = np.linalg.norm(S - rx) / C
            S, dts = sat_pos(e, tt - tau)
            ang = OMEGA_E * tau
            S = np.array([S[0] * math.cos(ang) + S[1] * math.sin(ang), -S[0] * math.sin(ang) + S[1] * math.cos(ang), S[2]])
    return S, dts


def spp_detail(obs, t, x0):
    rows_ = [(sv, d["C1C"], d["C2W"], (F1 ** 2 * d["C1C"] - F2 ** 2 * d["C2W"]) / (F1 ** 2 - F2 ** 2))
             for sv, d in obs.items() if "C1C" in d and "C2W" in d and sv in eph]
    if len(rows_) < 5:
        return None
    x = np.array(x0, float); b = 0.0; steps = []
    for _ in range(8):
        Hm, y, used = [], [], []
        for sv, c1, c2, pif in rows_:
            S, dts = sat_ecef(sv, t, x); rr = np.linalg.norm(S - x)
            if np.dot((S - x) / rr, x / np.linalg.norm(x)) < math.sin(math.radians(10)):
                continue
            Hm.append(np.r_[(x - S) / rr, 1.0]); y.append(pif + C * dts - rr - b); used.append((sv, c1, c2, pif, S, dts))
        if len(Hm) < 5:
            return None
        dx = np.linalg.lstsq(np.array(Hm), np.array(y), rcond=None)[0]; x = x + dx[:3]; b += dx[3]
        steps.append(float(np.linalg.norm(dx[:3])))
        if steps[-1] < 1e-3:
            break
    out = []
    for sv, c1, c2, pif, S, dts in used:
        rr = float(np.linalg.norm(S - x))
        out.append([sv, round(c1, 3), round(c2, 3), round(pif, 3), round(C * dts, 3), round(rr, 3), round(pif + C * dts - rr - b, 3), *[round(v, 1) for v in S]])
    return dict(x=[round(v, 3) for v in x], clk=round(b, 3), steps=[round(s, 4) for s in steps], s=out)


tca = json.load(open(f"{DOS}/measurements/gnss_doppler/tca.json"))
ST = tca["stations"]
sats = {}
for sv in sorted(eph):
    sats[sv] = [round(v / 1000, 1) for m in range(1441) for v in sat_ecef(sv, T0 + dt.timedelta(minutes=m))[0]]
stations, spp, dop = {}, {}, {}
for f in sorted(glob.glob(f"{TMP}/*_30S_MO.rnx")):
    code = os.path.basename(f)[:4]
    if code not in ST:
        continue
    s = ST[code]; x0 = np.array([s["X"], s["Y"], s["Z"]])
    marker, _, series, kind = read_doppler(f)
    d = {}
    for sv, ser in series.items():
        a = np.array(ser); v = [None] * 1440
        for t, fz in ser:
            m = int(round(t / 60))
            if 0 <= m < 1440 and abs(t - 60 * m) <= 16 and v[m] is None:
                v[m] = round(fz, 1)
        d[sv] = v
    dop[code] = d
    ep = {t: o for t, o in read_obs(f, step=10)}
    spp[code] = [spp_detail(ep[T0 + dt.timedelta(minutes=5 * k)], T0 + dt.timedelta(minutes=5 * k), x0) if (T0 + dt.timedelta(minutes=5 * k)) in ep else None for k in range(288)]
    stations[code] = dict(lat=s["lat"], lon=s["lon"], h=s["h"], xyz=[s["X"], s["Y"], s["Z"]], pos=s["position_source"], dop=kind, file=s["file"])
    print(code, kind, sum(1 for e in spp[code] if e), flush=True)
tc = [dict(st=r["station"], sv=r["sat"], t=r["tca_utc"][11:], tp=(r["tca_pred_utc"] or "")[11:], r=r["meas_minus_pred_s"], sig=r["sigma_s"], el=r["max_elev_deg"],
           sub=[r["sub_lat"], r["sub_lon"]]) for r in tca["tcas"]]
pairs = [[p["sat"], p["a"], p["b"], p["dt_meas_s"], p["dt_pred_s"], p["resid_s"], p["sigma_s"]] for p in json.load(open(f"{DOS}/measurements/gnss_doppler/pairs.json"))]
segs = [[s["sat"], s["from_station"], s["to_station"], s["tca_from_utc"][11:], s["tca_to_utc"][11:], s["dt_s"], s["sigma_dt_s"], s["sub_from"], s["sub_to"]]
        for s in json.load(open(f"{DOS}/measurements/gnss_doppler/segments.json"))]
json.dump(dict(day="2026-11-01", c=C, f1=F1, f2=F2, sats=sats, stations=stations, spp=spp, dop=dop, tca=tc, pairs=pairs, segs=segs),
          open(OUT, "w"), separators=(",", ":"))
print("MB", round(os.path.getsize(OUT) / 1e6, 2))
