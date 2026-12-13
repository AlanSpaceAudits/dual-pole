"""Raw GNSS check, 1 November 2026: positions of KIRI (Tarawa) and NAUR (Nauru) solved from their own raw RINEX
pseudoranges (Geoscience Australia archive) with the GPS broadcast ephemeris, and the satellites both receivers tracked
at the same epochs. Method: GPS only, ionosphere-free pseudorange (C1C, C2W), satellite clock from the navigation message,
standard single-point least squares (IS-GPS-200 orbit formulae), every 10th epoch (5 min). No troposphere model, so each
position is good to a few metres; the 700 km baseline is what matters here."""
import json, math, datetime as dt
import numpy as np
C = 299792458.0; MU = 3.986005e14; OMEGA_E = 7.2921151467e-5; F1, F2 = 1575.42e6, 1227.60e6


def fnum(s):
    return float(s.replace("D", "E")) if s.strip() else 0.0


def read_nav(p):
    eph = {}
    L = open(p).read().splitlines()
    i = next(k for k, l in enumerate(L) if "END OF HEADER" in l) + 1
    while i < len(L):
        l = L[i]
        if l[:1] == "G":
            sv = l[:3]; t = dt.datetime(*map(int, l[4:23].split()))
            vals = [fnum(l[23 + 19 * k:23 + 19 * (k + 1)]) for k in range(3)]
            for k in range(1, 8):
                ln = L[i + k]
                vals += [fnum(ln[4 + 19 * j:4 + 19 * (j + 1)]) for j in range(4)]
            eph.setdefault(sv, []).append((t, vals)); i += 8
        else:
            i += 1
    return eph


def sat_pos(v, t_gps):  # v: nav values, t_gps: seconds of GPS week
    af0, af1, af2, IODE, Crs, dn, M0, Cuc, e, Cus, sqA, toe, Cic, Om0, Cis, i0, Crc, w, Omd, idot = v[:20]
    A = sqA ** 2; n = math.sqrt(MU / A ** 3) + dn
    tk = t_gps - toe
    tk -= 604800 if tk > 302400 else (-604800 if tk < -302400 else 0)
    M = M0 + n * tk; E = M
    for _ in range(10):
        E = M + e * math.sin(E)
    nu = math.atan2(math.sqrt(1 - e * e) * math.sin(E), math.cos(E) - e); phi = nu + w
    du = Cus * math.sin(2 * phi) + Cuc * math.cos(2 * phi); dr = Crs * math.sin(2 * phi) + Crc * math.cos(2 * phi); di = Cis * math.sin(2 * phi) + Cic * math.cos(2 * phi)
    u_ = phi + du; r = A * (1 - e * math.cos(E)) + dr; inc = i0 + di + idot * tk
    x, y = r * math.cos(u_), r * math.sin(u_)
    Om = Om0 + (Omd - OMEGA_E) * tk - OMEGA_E * toe
    X = x * math.cos(Om) - y * math.cos(inc) * math.sin(Om); Y = x * math.sin(Om) + y * math.cos(inc) * math.cos(Om); Z = y * math.sin(inc)
    dtr = -4.442807633e-10 * e * sqA * math.sin(E)
    dts = af0 + af1 * tk + af2 * tk * tk + dtr
    return np.array([X, Y, Z]), dts


def read_obs(p, step=10):
    L = open(p).read().splitlines(); types = {}; i = 0
    while "END OF HEADER" not in L[i]:
        if "SYS / # / OBS TYPES" in L[i]:
            sysc = L[i][0] if L[i][0] != " " else sysc
            if L[i][0] != " ":
                types[sysc] = L[i][7:58].split()
            else:
                types[sysc] += L[i][7:58].split()
        i += 1
    i += 1; ep = []; k = 0
    while i < len(L):
        l = L[i]
        if l[:1] == ">":
            f = l[2:].split(); t = dt.datetime(*map(int, f[:5]), int(float(f[5]))); n = int(f[7])
            if k % step == 0:
                obs = {}
                for j in range(n):
                    s = L[i + 1 + j]; sv = s[:3]
                    if sv[0] != "G":
                        continue
                    ty = types["G"]; d = {}
                    for q, name in enumerate(ty):
                        fld = s[3 + 16 * q:3 + 16 * q + 14]
                        if fld.strip():
                            d[name] = float(fld)
                    obs[sv] = d
                ep.append((t, obs))
            k += 1; i += n + 1
        else:
            i += 1
    return ep


def gps_sow(t):
    d = t - dt.datetime(1980, 1, 6)
    return (d.days % 7) * 86400 + d.seconds


def spp(obs, t, eph, x0):
    x = np.array(x0, float); b = 0.0
    rows = []
    for sv, d in obs.items():
        if "C1C" not in d or "C2W" not in d or sv not in eph:
            continue
        rho = (F1 ** 2 * d["C1C"] - F2 ** 2 * d["C2W"]) / (F1 ** 2 - F2 ** 2)
        e = min(eph[sv], key=lambda q: abs((q[0] - t).total_seconds()))[1]
        rows.append((sv, rho, e))
    if len(rows) < 5:
        return None
    for _ in range(8):
        H, y = [], []
        for sv, rho, e in rows:
            ttx = gps_sow(t) - rho / C
            S, dts = sat_pos(e, ttx)
            tau = np.linalg.norm(S - x) / C; ang = OMEGA_E * tau
            S = np.array([S[0] * math.cos(ang) + S[1] * math.sin(ang), -S[0] * math.sin(ang) + S[1] * math.cos(ang), S[2]])
            rr = np.linalg.norm(S - x)
            # elevation mask 10 deg
            up = x / np.linalg.norm(x)
            if np.dot((S - x) / rr, up) < math.sin(math.radians(10)):
                continue
            H.append(np.r_[(x - S) / rr, 1.0]); y.append(rho + C * dts - rr - b)
        H = np.array(H); y = np.array(y)
        dx = np.linalg.lstsq(H, y, rcond=None)[0]; x += dx[:3]; b += dx[3]
        if np.linalg.norm(dx[:3]) < 1e-3:
            break
    return x, len(y), [r[0] for r in rows]


eph = read_nav("data/rinex/KIRI_2026305_nav.rnx")
res = {}
seen = {}
for st, x0 in (("KIRI", (-6327822.27, 785605.55, 149769.72)), ("NAUR", (-6212555.05, 1442786.75, -61018.80))):
    ep = read_obs(f"data/rinex/{st}_2026305.rnx")
    P = []
    for t, obs in ep:
        r = spp(obs, t, eph, x0)
        seen.setdefault(st, {})[t] = set(obs)
        if r:
            P.append(r[0])
    P = np.array(P); med = np.median(P, axis=0)
    res[st] = dict(epochs=len(P), median_xyz_m=med.tolist(), spread_m=float(np.median(np.linalg.norm(P - med, axis=1))))
common = [len(seen["KIRI"][t] & seen["NAUR"][t]) for t in seen["KIRI"] if t in seen["NAUR"]]
ex_t = sorted(t for t in seen["KIRI"] if t in seen["NAUR"])[144]
ngl = json.load(open("data/gnss_baseline_stats.json"))
chord = float(np.linalg.norm(np.array(res["KIRI"]["median_xyz_m"]) - np.array(res["NAUR"]["median_xyz_m"])))
out = dict(day="2026-11-01", stations=res, chord_from_raw_m=chord, ngl_mean_chord_m=ngl["chord_mean_m"], diff_m=chord - ngl["chord_mean_m"],
           common_gps_median=float(np.median(common)), common_gps_min=int(min(common)), common_gps_max=int(max(common)), epochs_compared=len(common),
           example_epoch=ex_t.isoformat(), example_common=sorted(seen["KIRI"][ex_t] & seen["NAUR"][ex_t]),
           example_kiri_only=sorted(seen["KIRI"][ex_t] - seen["NAUR"][ex_t]), example_naur_only=sorted(seen["NAUR"][ex_t] - seen["KIRI"][ex_t]),
           sources=["https://data.gnss.ga.gov.au (KIRI00KIR_R_20263050000_01D_30S_MO.crx.gz, NAUR00NRU_R_20263050000_01D_30S_MO.crx.gz, broadcast navigation)"])
json.dump(out, open("data/gnss_raw_spp.json", "w"), indent=1); print(json.dumps(out, indent=1, default=str))
