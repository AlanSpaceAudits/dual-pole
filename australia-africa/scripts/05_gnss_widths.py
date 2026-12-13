"""Test 2: east-west station baselines across Australia and Africa by three GNSS methods (as in the Tarawa-Nauru work).
(a) NGL IGS20 daily positions: ellipsoid (WGS84 geodesic) distance on every common day.
(b) Raw pseudoranges, 1 November 2026: shared-satellite single differences. Every 5 min, for every GPS satellite both receivers
    track, SD = P_A - P_B (ionosphere-free C1C/C2W; the satellite clock cancels). Station B is held at its NGL position; station A
    and the receiver clock difference are solved by least squares (same method as the pair explorer's sdBaseline). Satellite
    positions: broadcast ephemeris (computed). Median over the day.
(c) Doppler zero crossings only: closest-approach times (TCA) from the measured Doppler (or carrier-phase rate) at both stations,
    then A's latitude and longitude (height held) and a common time offset solved from the TCA differences (as dopbase).
Orbit formulae and TCA fitting: measurements/gnss_doppler/scripts/03_tca.py (read only, functions loaded from it).
Writes ../data/test2_gnss.json."""
import glob, subprocess
import datetime as dt
import numpy as np
from common import *
TMP = "WORK/aa/rnx"; os.makedirs(TMP, exist_ok=True)
for f in sorted(glob.glob(os.path.join(RAW, "rinex", "*.gz"))):
    b = os.path.basename(f)[:-3]; o = os.path.join(TMP, b.replace(".crx", ".rnx"))
    if not os.path.exists(o) or os.path.getsize(o) == 0:
        r_ = subprocess.run(["nice", "-n", "19", "WORK/gnssvenv/bin/python", "-c",
                        "import hatanaka,sys,pathlib; pathlib.Path(sys.argv[2]).write_bytes(hatanaka.decompress(pathlib.Path(sys.argv[1]).read_bytes()))", f, o], capture_output=True)
        if r_.returncode:
            print("could not decompress", os.path.basename(f), r_.stderr.decode().strip().splitlines()[-1][:160])
            if os.path.exists(o):
                os.remove(o)
T03 = os.path.join(DOS, "measurements", "gnss_doppler", "scripts", "03_tca.py")
g = {"__file__": T03}; exec(open(T03).read().split("nav = sorted(")[0], g)
eph = g["read_nav"](sorted(glob.glob(f"{TMP}/*_MN.rnx"))[0]); ecef = g["ecef_at_reception"]; DAY0 = g["DAY0"]
C = 299792458.0; F1, F2 = 1575.42e6, 1227.60e6
PAIRS = [("PERT", "SYDN", "Australia"), ("KARR", "TOW2", "Australia"), ("YKRO", "DJIG", "Africa"), ("NKLG", "DJIG", "Africa")]
rfile = lambda c: sorted(glob.glob(f"{TMP}/{c}00*_30S_MO.rnx"))[0]


# ---------------------------------------------------------------- (a) NGL
def ngl_pair(a, b):
    A, B = read_txyz2(a), read_txyz2(b); days = sorted(set(A) & set(B), key=lambda d: A[d][0]); out = []
    for d in days:
        la1, lo1 = ECEF2LLH.transform(*A[d][1:4])[1::-1]; la2, lo2 = ECEF2LLH.transform(*B[d][1:4])[1::-1]
        out.append((A[d][0], GEOD.inv(lo1, la1, lo2, la2)[2], math.dist(A[d][1:4], B[d][1:4])))
    v = np.array(out)
    return dict(days=len(v), first=float(v[0, 0]), last=float(v[-1, 0]), geod_mean_km=float(v[:, 1].mean() / 1000), geod_std_mm=float(v[:, 1].std() * 1000),
                trend_mm_yr=float(np.polyfit(v[:, 0], v[:, 1], 1)[0] * 1000), chord_mean_km=float(v[:, 2].mean() / 1000))


# ---------------------------------------------------------------- (b) pseudorange single differences
def read_pr(p, step=10):
    L = open(p).read().splitlines(); types = {}; i = 0; cur = None
    while "END OF HEADER" not in L[i]:
        l = L[i]
        if "SYS / # / OBS TYPES" in l:
            if l[0] != " ":
                cur = l[0]; types[cur] = l[7:58].split()
            else:
                types[cur] += l[7:58].split()
        i += 1
    ty = types["G"]; k1 = ty.index("C1C"); k2 = next(ty.index(c) for c in ("C2W", "C2L", "C2X") if c in ty)
    ep = {}; i += 1; n_ep = 0
    while i < len(L):
        l = L[i]
        if l[:1] == ">":
            f = l[2:].split(); t = dt.datetime(*map(int, f[:5])) + dt.timedelta(seconds=float(f[5])); n = int(f[7]); keep = n_ep % step == 0; n_ep += 1
            if keep:
                row = {}
                for j in range(n):
                    s = L[i + 1 + j]
                    if s[:1] != "G":
                        continue
                    a_, b_ = s[3 + 16 * k1:3 + 16 * k1 + 14], s[3 + 16 * k2:3 + 16 * k2 + 14]
                    if a_.strip() and b_.strip():
                        p1, p2 = float(a_), float(b_); row[s[:3]] = (F1 ** 2 * p1 - F2 ** 2 * p2) / (F1 ** 2 - F2 ** 2)
                ep[t] = row
            i += n + 1
        else:
            i += 1
    return ep


def sd_pair(a, b, XA0, XB):
    EA, EB = read_pr(rfile(a)), read_pr(rfile(b)); res = []
    for t in sorted(set(EA) & set(EB)):
        svs = sorted(set(EA[t]) & set(EB[t]))
        if len(svs) < 5:
            continue
        SB = {s: ecef(eph, s, t, XB) for s in svs}; X = XA0.copy(); d = 0.0
        for _ in range(25):
            H, y = [], []
            for s in svs:
                SA = ecef(eph, s, t, X)
                if SA is None or SB[s] is None:
                    continue
                rA = np.linalg.norm(SA - X); rB = np.linalg.norm(SB[s] - XB)
                H.append([*((X - SA) / rA), 1.0]); y.append((EA[t][s] - EB[t][s]) - (rA - rB + d))
            dx = np.linalg.lstsq(np.array(H), np.array(y), rcond=None)[0]; X = X + dx[:3]; d += dx[3]
            if np.linalg.norm(dx[:3]) < 1e-3:
                break
        post = np.array(y) - np.array(H) @ dx
        res.append(dict(t=t.isoformat(), n=len(svs), len_km=float(np.linalg.norm(X - XB) / 1000), shift_m=float(np.linalg.norm(X - XA0)), rms_m=float(post.std())))
    L_ = np.array([r["len_km"] for r in res]); N_ = np.array([r["n"] for r in res])
    return dict(epochs=len(res), median_km=float(np.median(L_)), p16_km=float(np.percentile(L_, 16)), p84_km=float(np.percentile(L_, 84)),
                common_sats_median=float(np.median(N_)), common_sats_min=int(N_.min()), common_sats_max=int(N_.max()), series=[(r["t"], round(r["len_km"], 4), r["n"]) for r in res])


# ---------------------------------------------------------------- (c) Doppler zero crossings only
TCA = {}


def tcas(code):
    if code not in TCA:
        marker, xyz, series, dsrc = g["read_doppler"](rfile(code)); out = []
        for sv, s in series.items():
            for a_ in g["tcas_for"](s):
                if a_["ok"]:
                    out.append(dict(sv=sv, t=a_["t"], sigma=a_["sigma"]))
        TCA[code] = dict(src=dsrc, rows=out)
    return TCA[code]


def SVA(sv, t, X, h=0.5):
    p = [ecef(eph, sv, DAY0 + dt.timedelta(seconds=t + k * h), X) for k in (-1, 0, 1)]
    return p[1], (p[2] - p[0]) / (2 * h), (p[2] - 2 * p[1] + p[0]) / h / h


def tca_model(sv, X, t):
    for _ in range(8):
        S, V, A_ = SVA(sv, t, X); f = np.dot(S - X, V); fp = np.dot(V, V) + np.dot(S - X, A_); t -= f / fp
        if abs(f / fp) < 1e-6:
            break
    S, V, A_ = SVA(sv, t, X)
    return t, V / (np.dot(V, V) + np.dot(S - X, A_))


def xyz(lat, lon, h):
    a_, f_ = 6378137.0, 1 / 298.257223563; e2 = f_ * (2 - f_); la, lo = math.radians(lat), math.radians(lon); Nn = a_ / math.sqrt(1 - e2 * math.sin(la) ** 2)
    return np.array([(Nn + h) * math.cos(la) * math.cos(lo), (Nn + h) * math.cos(la) * math.sin(lo), (Nn * (1 - e2) + h) * math.sin(la)])


def dop_pair(a, b, XA_s, XB):
    TA, TB = tcas(a), tcas(b); pairs = []
    for ra in TA["rows"]:
        cand = [rb for rb in TB["rows"] if rb["sv"] == ra["sv"] and abs(rb["t"] - ra["t"]) < 3 * 3600]
        if cand:
            rb = min(cand, key=lambda r: abs(r["t"] - ra["t"]))
            pairs.append(dict(sv=ra["sv"], tA=ra["t"], tB=rb["t"], sA=ra["sigma"], sB=rb["sigma"]))
    # start: B's position (no knowledge of A) moved 1 degree toward... nothing: start exactly at B, as in dopbase
    latB, lonB, hB = g["geodetic"](XB); lat, lon, tau = latB, lonB, 0.0
    latA_s, lonA_s, hA_s = g["geodetic"](XA_s)
    tB_pred = {i: tca_model(p["sv"], XB, p["tB"])[0] for i, p in enumerate(pairs)}
    Wh = np.array([1 / math.sqrt(p["sA"] ** 2 + p["sB"] ** 2 + 0.05 ** 2) for p in pairs])
    for it in range(40):
        X = xyz(lat, lon, hA_s); dla = (xyz(lat + 1e-5, lon, hA_s) - X) / 1e-5; dlo = (xyz(lat, lon + 1e-5, hA_s) - X) / 1e-5
        H, y = [], []
        for i, p in enumerate(pairs):
            tk, dtdx = tca_model(p["sv"], X, p["tA"]); H.append([dtdx @ dla, dtdx @ dlo, 1.0]); y.append((p["tA"] - p["tB"]) - (tk - tB_pred[i] + tau))
        H, y = np.array(H), np.array(y)
        # drop gross outliers (wrong pass matched) after the first iterations
        keep = np.abs(y - np.median(y)) < (5 * 1.4826 * np.median(np.abs(y - np.median(y))) + 1.0 if it > 4 else np.inf)
        dx = np.linalg.lstsq((H * Wh[:, None])[keep], (y * Wh)[keep], rcond=None)[0]
        k = min(1.0, 3.0 / max(abs(dx[0]), abs(dx[1]), 1e-12)); lat += k * dx[0]; lon += k * dx[1]; tau += k * dx[2]
        if abs(dx[0]) < 1e-8 and abs(dx[1]) < 1e-8 and it > 6:
            break
    X = xyz(lat, lon, hA_s); r = (y * Wh)[keep]; dof = max(1, keep.sum() - 3); s0 = math.sqrt(float(r @ r) / dof)
    Hw = (H * Wh[:, None])[keep]; Q = np.linalg.inv(Hw.T @ Hw) * s0 ** 2; u = (X - XB) / np.linalg.norm(X - XB); Jv = np.array([u @ dla, u @ dlo])
    gk = GEOD.inv(lonB, latB, lon, lat)[2] / 1000
    return dict(n=int(keep.sum()), n_all=len(pairs), lat=lat, lon=lon, chord_km=float(np.linalg.norm(X - XB) / 1000), geod_km=gk,
                sigma_km=float(math.sqrt(float(Jv @ Q[:2, :2] @ Jv)) / 1000), rms_s=float(np.sqrt(np.mean(y[keep] ** 2))), tau_s=tau,
                shift_from_survey_km=float(np.linalg.norm(X - XA_s) / 1000), src_a=TA["src"], src_b=TB["src"], iters=it + 1)


def clk_rate(code):
    """Receiver clock offset recorded in the epoch lines: its rate, as a range-rate term (m/s), median over the day."""
    v = []
    for l in open(rfile(code)):
        if l[:1] == ">":
            f = l[2:].split()
            if len(f) > 8:
                v.append(float(f[8]))
    d = np.diff(np.array(v)) / 30.0 * C
    return float(np.median(d)) if len(d) else None


out = {}
for a, b, cont in PAIRS:
    SA, SB = station(a), station(b); XA = np.array([SA["X"], SA["Y"], SA["Z"]]); XB = np.array([SB["X"], SB["Y"], SB["Z"]])
    r = dict(a=a, b=b, continent=cont, a_name=SA["name"], b_name=SB["name"], a_lat=SA["lat"], a_lon=SA["lon"], b_lat=SB["lat"], b_lon=SB["lon"])
    r["ngl"] = ngl_pair(a, b); print(a, b, "NGL", r["ngl"]["geod_mean_km"], flush=True)
    r["sheet_km"] = sheet_dist((SA["lat"], SA["lon"]), (SB["lat"], SB["lon"]))
    r["sd"] = sd_pair(a, b, XB.copy(), XB) ; print(a, b, "SD", r["sd"]["median_km"], r["sd"]["common_sats_median"], flush=True)
    r["sd"]["chord_ngl_km"] = float(np.linalg.norm(XA - XB) / 1000)
    if all(tcas(c)["src"].startswith("recorded") or abs(clk_rate(c) or 99) < 1.0 for c in (a, b)):
        r["dop"] = dop_pair(a, b, XA, XB); print(a, b, "DOP", {k: v for k, v in r["dop"].items()}, flush=True)
    else:
        r["dop"] = dict(skipped=True, src_a=tcas(a)["src"], src_b=tcas(b)["src"], clk_rate={c: clk_rate(c) for c in (a, b)})
    out[f"{a}-{b}"] = r
dump(out, "test2_gnss.json")
