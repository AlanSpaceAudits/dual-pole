"""KIRI-NAUR distance from Doppler timing only (no pseudoranges), 1 November 2026.
Observations: for every satellite pass seen at both stations, the measured closest approach (Doppler zero crossing, cubic fit,
measurements/gnss_doppler/tca.json; the times there are GPS time) at KIRI, t_K, and at NAUR, t_N. Observation = dT = t_K - t_N.
Model: closest approach at station X is the root of f(t, X) = (S(t) - X) . V(t), S, V from the broadcast orbit in the ground-fixed
(ECEF) frame with signal travel time; implemented as the zero of the range rate d|S - X|/dt. NAUR is held at its surveyed position;
unknowns: the KIRI position as latitude and longitude on the WGS84 ellipsoid at NAUR's ellipsoid height (the zero crossings fix the
horizontal position; height is held), and tau, a common receiver-time offset between the two stations.
Weighted Gauss-Newton (weight 1/(sigma_K^2 + sigma_N^2), the cubic-fit sigmas) with dt/dX = V / (|V|^2 + (S - X) . A) and dX/d(lat, lon) from the ellipsoid; start at NAUR's position. Writes ../data/dopbase.json."""
import datetime as dt, json, math, os
import numpy as np
DOS = "DOSSIER"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "dopbase.json")
g = {"__file__": f"{DOS}/measurements/gnss_doppler/scripts/03_tca.py"}
src = open(g["__file__"]).read().split("nav = sorted(")[0]
exec(src, g)
import glob
eph = g["read_nav"](sorted(glob.glob("WORK/gnssdop/*_MN.rnx"))[0]); ecef = g["ecef_at_reception"]
DAY0 = dt.datetime(2026, 11, 1)
T = json.load(open(f"{DOS}/measurements/gnss_doppler/tca.json")); ST = T["stations"]
XN = np.array([ST["NAUR"]["X"], ST["NAUR"]["Y"], ST["NAUR"]["Z"]]); XKs = np.array([ST["KIRI"]["X"], ST["KIRI"]["Y"], ST["KIRI"]["Z"]])
sod = lambda s: (dt.datetime.fromisoformat(s) - DAY0).total_seconds()
at = lambda s: DAY0 + dt.timedelta(seconds=s)


def SVA(sv, t, X, h=0.5):
    p = [ecef(eph, sv, at(t + k * h), X) for k in (-1, 0, 1)]
    return p[1], (p[2] - p[0]) / (2 * h), (p[2] - 2 * p[1] + p[0]) / h / h


def tca(sv, X, t):
    for _ in range(8):  # Newton on f(t) = (S - X).V, f' = |V|^2 + (S - X).A
        S, V, A = SVA(sv, t, X); f = np.dot(S - X, V); fp = np.dot(V, V) + np.dot(S - X, A); t -= f / fp
        if abs(f / fp) < 1e-6:
            break
    S, V, A = SVA(sv, t, X)
    return t, V / (np.dot(V, V) + np.dot(S - X, A))


pairs = []
for sv, a, b, dm, *_ in [p for p in json.load(open(f"{DOS}/measurements/gnss_doppler/pairs.json")) and [[p["sat"], p["a"], p["b"], p["dt_meas_s"]] for p in json.load(open(f"{DOS}/measurements/gnss_doppler/pairs.json"))]]:
    if {a, b} != {"KIRI", "NAUR"}:
        continue
    K = [r for r in T["tcas"] if r["station"] == "KIRI" and r["sat"] == sv]; N = [r for r in T["tcas"] if r["station"] == "NAUR" and r["sat"] == sv]
    best = min(((k, n) for k in K for n in N), key=lambda q: abs(abs(sod(q[1]["tca_utc"]) - sod(q[0]["tca_utc"])) - abs(dm)), default=None)
    if best and abs(abs(sod(best[1]["tca_utc"]) - sod(best[0]["tca_utc"])) - abs(dm)) < 0.01 and not any(p["sv"] == sv and p["tK"] == sod(best[0]["tca_utc"]) for p in pairs):
        pairs.append(dict(sv=sv, tK=sod(best[0]["tca_utc"]), tN=sod(best[1]["tca_utc"]), sK=best[0]["sigma_s"], sN=best[1]["sigma_s"]))
geod = g["geodetic"]
def xyz(lat, lon, h):
    a_, f_ = 6378137.0, 1 / 298.257223563; e2 = f_ * (2 - f_); la, lo = math.radians(lat), math.radians(lon); Nn = a_ / math.sqrt(1 - e2 * math.sin(la) ** 2)
    return np.array([(Nn + h) * math.cos(la) * math.cos(lo), (Nn + h) * math.cos(la) * math.sin(lo), (Nn * (1 - e2) + h) * math.sin(la)])
latN, lonN, hN = geod(XN); lat, lon, tau = latN, lonN, 0.0; X = XN.copy(); iters = []
tN_pred = {i: tca(p["sv"], XN, p["tN"])[0] for i, p in enumerate(pairs)}
for it in range(15):
    X = xyz(lat, lon, hN); dla = (xyz(lat + 1e-5, lon, hN) - X) / 1e-5; dlo = (xyz(lat, lon + 1e-5, hN) - X) / 1e-5
    H, y = [], []
    for i, p in enumerate(pairs):
        tk, dtdx = tca(p["sv"], X, p["tK"]); H.append([dtdx @ dla, dtdx @ dlo, 1.0]); y.append((p["tK"] - p["tN"]) - (tk - tN_pred[i] + tau))
    H, y = np.array(H), np.array(y); Wh = np.array([1 / math.sqrt(p["sK"] ** 2 + p["sN"] ** 2) for p in pairs]); dx = np.linalg.lstsq(H * Wh[:, None], y * Wh, rcond=None)[0]
    k = min(1.0, 3.0 / max(abs(dx[0]), abs(dx[1]), 1e-12)); lat += k * dx[0]; lon += k * dx[1]; tau += k * dx[2]
    X = xyz(lat, lon, hN)
    iters.append(dict(dlat_deg=float(k * dx[0]), dlon_deg=float(k * dx[1]), dtau=float(k * dx[2]), base_km=float(np.linalg.norm(X - XN) / 1000), rms_s=float(np.sqrt(np.mean(y ** 2)))))
    print(it, iters[-1], flush=True)
    if abs(dx[0]) < 1e-8 and abs(dx[1]) < 1e-8:
        break
res = []
for i, p in enumerate(pairs):
    tk, _ = tca(p["sv"], X, p["tK"]); p.update(dTmeas=p["tK"] - p["tN"], dTpred=tk - tN_pred[i] + tau, resid=(p["tK"] - p["tN"]) - (tk - tN_pred[i] + tau))
r = np.array([p["resid"] for p in pairs]) * Wh; dof = len(pairs) - 3; s0 = math.sqrt(float(r @ r) / dof)
Hw = H * Wh[:, None]; Q = np.linalg.inv(Hw.T @ Hw) * s0 ** 2; u = (X - XN) / np.linalg.norm(X - XN); J = np.array([u @ dla, u @ dlo]); sb = math.sqrt(float(J @ Q[:2, :2] @ J))
out = dict(n=len(pairs), lat=lat, lon=lon, h_held_m=hN, lat_survey=ST['KIRI']['lat'], lon_survey=ST['KIRI']['lon'], X_K=X.tolist(), X_N=XN.tolist(), tau_s=tau, base_km=float(np.linalg.norm(X - XN) / 1000), sigma_km=sb / 1000, s0=s0, rms_s=float(np.sqrt(np.mean(np.array([p['resid'] for p in pairs]) ** 2))),
           survey_km=float(np.linalg.norm(XKs - XN) / 1000), shift_from_survey_km=float(np.linalg.norm(X - XKs) / 1000), iters=iters, pairs=pairs)
json.dump(out, open(OUT, "w"), indent=0)
print({k: v for k, v in out.items() if k not in ("pairs", "iters")})
