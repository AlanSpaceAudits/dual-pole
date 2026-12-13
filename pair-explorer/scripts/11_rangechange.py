"""Model-free range change from Doppler, every Doppler Kit pass at KIRI and NAUR (no orbit, no coordinates, no model).
Range rate r' = -(c / 1575.42 MHz) * Doppler (the trace's offset from 1575.42 MHz: D1C, or the L1C phase rate where no D1C is logged),
range change = trapezoid integral of r' over the 30 s trace, zeroed at the closest approach (Doppler zero crossing, straight line
between the two points either side). Compared with the change of the measured C1C pseudorange over the same epochs (zeroed at the
same instant, linear between the two epochs either side). Kit t_s = GPS time of day (first epoch 00:00:00 GPS = 2026-10-31 23:59:42 UTC).
Writes ../data/rangechange.json: per pass the summary at 30 s and a 4-min series (Doppler range change, pseudorange change)."""
import csv, glob, json, os
import numpy as np
DK = "DOSSIER/measurements/gnss_doppler/doppler_kit"
TMP = "WORK/gnssdop"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "rangechange.json")
C = 299792458.0; F1 = 1575.42e6; LAM = C / F1


def read_c1(path):
    L = open(path).read().splitlines(); ty = {}; cur = None; i = 0
    while "END OF HEADER" not in L[i]:
        l = L[i]
        if "SYS / # / OBS TYPES" in l:
            if l[0] != " ":
                cur = l[0]; ty[cur] = l[7:58].split()
            else:
                ty[cur] += l[7:58].split()
        i += 1
    col = {s: next((k for k, t in enumerate(v) if t.startswith("C1")), None) for s, v in ty.items()}
    out = {}; i += 1
    while i < len(L):
        l = L[i]
        if l[:1] == ">":
            f = l[2:].split(); t = int(f[3]) * 3600 + int(f[4]) * 60 + float(f[5]) + (86400 * (int(f[2]) - 1) if int(f[2]) != 31 else -86400 + 0); n = int(f[7])
            if int(f[2]) == 31:
                t = int(f[3]) * 3600 + int(f[4]) * 60 + float(f[5]) - 86400
            for s in L[i + 1:i + 1 + n]:
                k = col.get(s[0])
                if k is None:
                    continue
                v = s[3 + 16 * k:17 + 16 * k]
                if v.strip():
                    out.setdefault(s[:3], {})[round(t)] = float(v)
            i += n + 1
        else:
            i += 1
    return out


P = {st: read_c1(glob.glob(f"{TMP}/{st}00*_30S_MO.rnx")[0]) for st in ("KIRI", "NAUR")}
res = {}
for q in json.load(open(f"{DK}/all_passes.json"))["passes"]:
    st, sv = q["station"], q["sat"]
    rows = list(csv.DictReader(open(f"{DK}/{q['trace_csv']}")))
    t = np.array([float(r["t_s"]) for r in rows]); D = np.array([float(r["f_offset_Hz"]) for r in rows])
    rr = -LAM * D; I = np.concatenate([[0], np.cumsum((rr[1:] + rr[:-1]) / 2 * np.diff(t))])
    z = [i for i in range(1, len(t)) if (D[i - 1] > 0) != (D[i] > 0) and t[i] - t[i - 1] <= 60]
    key = f"{st}_{sv}_{q['pass_no']}"
    if not z:
        res[key] = dict(tz=None); continue
    i = min(z, key=lambda j: abs(j - len(t) / 2)); f = D[i - 1] / (D[i - 1] - D[i]); tz = t[i - 1] + f * (t[i] - t[i - 1]); Iz = I[i - 1] + f * (I[i] - I[i - 1])
    R = I - Iz
    ps = P[st].get(sv, {}); pt = np.array([ps.get(round(x), np.nan) for x in t])
    pz = pt[i - 1] + f * (pt[i] - pt[i - 1]); dP = pt - pz
    ok = ~np.isnan(dP); diff = np.abs(R - dP)[ok]
    res[key] = dict(tz=round(float(tz), 3), t1=float(t[0]), t2=float(t[-1]), shrank=float(R[0]), grew=float(R[-1]), p_shrank=float(dP[0]) if ok[0] else None, p_grew=float(dP[-1]) if ok[-1] else None,
                    maxdiff=float(diff.max()) if diff.size else None, p_tca=None if np.isnan(pz) else float(pz), n=len(t), npr=int(ok.sum()),
                    s=[[int(x), round(float(a)), None if np.isnan(b) else round(float(b))] for x, a, b in zip(t, R, dP) if round(x) % 240 == 0])
json.dump(res, open(OUT, "w"), separators=(",", ":"), allow_nan=False)
g = res["KIRI_G29_1"]; print({k: v for k, v in g.items() if k != "s"})
print(round(os.path.getsize(OUT) / 1e6, 3), "MB", sum(1 for v in res.values() if v.get("tz") is not None), "passes")
