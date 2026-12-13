"""Claim 5: GNSS positioning quality north vs south of the equator.
1. NGL IGS20 daily position repeatability (tenv3): residual scatter after a linear trend, annual and semiannual
   sinusoids and offsets at the NGL steps.txt dates, per component (N, E, U), plus the median formal sigma.
2. Single-difference baselines between the pair-explorer stations (1 November 2026, 5-min epochs) against NGL.
3. Single-point-positioning pseudorange residuals and SPP position scatter per station (pair-explorer data).
Writes data/c5_gnss_ns.json, figs/c5_repeatability.png, figs/c5_spp.png. Run from any directory with python3 -I."""
import datetime as dt, itertools, json, math, os
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__)); FU = os.path.dirname(HERE)
DOS = os.path.dirname(os.path.dirname(FU))
RAW = os.path.join(FU, "data", "raw", "c5")
G = json.load(open(os.path.join(DOS, "pair_explorer", "data", "gnss.json")))
ACCESSED = open(os.path.join(RAW, "accessed.txt")).read().strip()

PACIFIC = ["ASPA", "AUCK", "CHAT", "CKIS", "FTNA", "GUAM", "HNIS", "KIRI", "KOKB", "KRTM", "KWJ1", "LAUT", "LORD", "MAJB", "MAJU",
           "MKEA", "NAUR", "NIUM", "NORF", "NOUM", "PNGM", "POHN", "SAMO", "SOLO", "SUVA", "THTI", "TONG", "TOW2", "TUVA", "VANU", "XMIS"]
# mid/high-latitude IGS stations fixed as north/south pairs at similar |latitude| before any result was computed
MIDHIGH_PAIRS = [("NYAL", "MCM4"), ("TRO1", "DAV1"), ("KIRU", "MAW1"), ("FAIR", "OHI3"), ("YELL", "CAS1"),
                 ("POTS", "RIO2"), ("BRUX", "FALK"), ("WTZR", "MQZG"), ("ALGO", "OUS2"), ("GRAS", "HOB2")]
SELECTION_RULE = (
    "Pacific set: every station in the dossier GNSS station table (measurements/gnss/stations.csv) and in the pair explorer "
    "(pair_explorer/data/gnss.json), 31 stations. Mid/high-latitude set: 10 long-running IGS stations north and 10 south, fixed "
    "in north/south pairs at similar |latitude| (NYAL/MCM4, TRO1/DAV1, KIRU/MAW1 (KIRU used because NGL has no KIR0 file), FAIR/OHI3, YELL/CAS1, POTS/RIO2, BRUX/FALK, "
    "WTZR/MQZG, ALGO/OUS2, GRAS/HOB2) before any statistic was computed. A station is used if NGL has at least 300 daily "
    "solutions in its window. Hemisphere is the sign of the station latitude.")
W_END = dt.date(2026, 11, 1); W_START = dt.date(2023, 11, 1); MIN_DAYS = 300
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
pdate = lambda s: dt.date(2000 + int(s[:2]) if int(s[:2]) < 80 else 1900 + int(s[:2]), MON[s[2:5]], int(s[5:7]))
A_WGS, F_WGS = 6378137.0, 1 / 298.257223563; E2 = F_WGS * (2 - F_WGS)


def ecef(lat, lon, h):
    la, lo = math.radians(lat), math.radians(lon); n = A_WGS / math.sqrt(1 - E2 * math.sin(la) ** 2)
    return np.array([(n + h) * math.cos(la) * math.cos(lo), (n + h) * math.cos(la) * math.sin(lo), (n * (1 - E2) + h) * math.sin(la)])


def neu_rot(lat, lon):
    la, lo = math.radians(lat), math.radians(lon)
    return np.array([[-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)],
                     [-math.sin(lo), math.cos(lo), 0.0],
                     [math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)]])


def read_tenv3(code):
    p = os.path.join(RAW, "ngl_tenv3", f"{code}.tenv3")
    if not os.path.exists(p):
        return None
    rows = []
    for ln in open(p):
        f = ln.split()
        if len(f) < 23 or f[0] != code:
            continue
        rows.append((pdate(f[1]), float(f[2]), float(f[8]) + float(f[9]), float(f[10]) + float(f[11]), float(f[12]) + float(f[13]),
                     float(f[14]), float(f[15]), float(f[16]), float(f[20]), float(f[21]), float(f[22])))
    return rows


STEPS = {}
for ln in open(os.path.join(RAW, "ngl_steps", "steps.txt")):
    f = ln.split()
    if len(f) >= 3:
        try:
            STEPS.setdefault(f[0], set()).add(pdate(f[1]))
        except (KeyError, ValueError):
            pass


def robust(x):
    return float(1.4826 * np.median(np.abs(x - np.median(x))))


def fit(t, y, steps):
    w = 2 * math.pi
    cols = [np.ones_like(t), t - t.mean(), np.sin(w * t), np.cos(w * t), np.sin(2 * w * t), np.cos(2 * w * t)]
    cols += [(t >= s).astype(float) for s in steps]
    H = np.column_stack(cols)
    return y - H @ np.linalg.lstsq(H, y, rcond=None)[0]


def repeatability(code):
    rows = read_tenv3(code)
    if not rows:
        return dict(code=code, status="no NGL tenv3 file")
    rows = [r for r in rows if r[0] < W_END]
    win = [r for r in rows if r[0] >= W_START]
    note = "window 2023-11-01 to 2026-10-31"
    if len(win) < MIN_DAYS:
        last = rows[-1][0]; start = last - dt.timedelta(days=3 * 365)
        win = [r for r in rows if r[0] > start]; note = "last 3 years of the station record (fewer than 300 days in the common window)"
    if len(win) < MIN_DAYS:
        return dict(code=code, status=f"only {len(win)} daily solutions in the NGL file of this name")
    a = np.array([r[1:] for r in win]); t = a[:, 0]
    stp = sorted(s for s in STEPS.get(code, ()) if win[0][0] < s <= win[-1][0])
    stp_t = [s.year + (s - dt.date(s.year, 1, 1)).days / 365.25 for s in stp]
    out = dict(code=code, lat=round(float(np.median(a[:, 7])), 5), lon=round(float(((np.median(a[:, 8]) + 180) % 360) - 180), 5),
               hemisphere="N" if np.median(a[:, 7]) >= 0 else "S", first=str(win[0][0]), last=str(win[-1][0]), n_days=len(win),
               window=note, n_steps=len(stp))
    for i, c in ((2, "N"), (1, "E"), (3, "U")):
        r = fit(t, a[:, i], stp_t) * 1000; r0 = fit(t, a[:, i], []) * 1000
        out[f"{c}_rms_mm"] = round(float(np.sqrt(np.mean(r ** 2))), 2); out[f"{c}_mad_mm"] = round(robust(r), 2)
        out[f"{c}_rms_nosteps_mm"] = round(float(np.sqrt(np.mean(r0 ** 2))), 2)
    for i, c in ((5, "N"), (4, "E"), (6, "U")):
        out[f"{c}_sigma_mm"] = round(float(np.median(a[:, i])) * 1000, 2)
    return out


def ngl_on(code, day):
    rows = read_tenv3(code)
    if not rows:
        return None
    r = [x for x in rows if x[0] == day]
    return ecef(r[0][8], r[0][9], r[0][10]) if r else None


def summarise(recs, keys):
    out = {}
    for h in ("N", "S"):
        s = [r for r in recs if r.get("hemisphere") == h]
        out[h] = dict(n=len(s), **{f"median_{k}": (round(float(np.median([r[k] for r in s])), 3) if s else None) for k in keys})
    return out


# ---------------- 1. repeatability ----------------
REP = []
for code in PACIFIC + [c for p in MIDHIGH_PAIRS for c in p]:
    r = repeatability(code); r["set"] = "pacific" if code in PACIFIC else "midhigh"; REP.append(r)
OK = [r for r in REP if "N_rms_mm" in r]
KEYS = [f"{c}_{m}" for c in "NEU" for m in ("rms_mm", "mad_mm", "sigma_mm")]
rep_sum = {"all": summarise(OK, KEYS), "pacific": summarise([r for r in OK if r["set"] == "pacific"], KEYS),
           "midhigh": summarise([r for r in OK if r["set"] == "midhigh"], KEYS)}
BANDS = [(0, 15), (15, 30), (30, 50), (50, 90)]
rep_sum["common_window_only"] = summarise([r for r in OK if r["window"].startswith("window")], KEYS)
rep_sum["bands_abs_lat"] = {f"{a}-{b}": summarise([r for r in OK if a <= abs(r["lat"]) < b], KEYS) for a, b in BANDS}

# ---------------- 2. single-difference baselines (pair explorer method, both ends held at / compared with NGL) ----------------
DAY = dt.date(2026, 11, 1); ST = G["stations"]; SPP = G["spp"]
NGLX = {c: ngl_on(c, DAY) for c in ST}
NGLX = {c: (x if x is not None and np.linalg.norm(x - np.array(ST[c]["xyz"])) < 1000 else None) for c, x in NGLX.items()}  # same-name NGL files elsewhere are rejected


def sd_baseline(A, B, k, XB):
    a, b = SPP[A][k], SPP[B][k]
    if not a or not b:
        return None
    rb = {s[0]: s for s in b["s"]}; rows = [(s, rb[s[0]]) for s in a["s"] if s[0] in rb]
    if len(rows) < 5:
        return None
    X = XB.copy(); d = 0.0
    for _ in range(10):
        H, y = [], []
        for sa, sb in rows:
            SA, SB = np.array(sa[7:10]), np.array(sb[7:10]); rA = np.linalg.norm(SA - X); rB = np.linalg.norm(SB - XB)
            H.append([*((X - SA) / rA), 1.0]); y.append((sa[3] + sa[4]) - (sb[3] + sb[4]) - (rA - rB + d))
        dx = np.linalg.lstsq(np.array(H), np.array(y), rcond=None)[0]; X = X + dx[:3]; d += dx[3]
        if np.linalg.norm(dx[:3]) < 1e-3:
            break
    return X


check = [sd_baseline("KIRI", "NAUR", k, np.array(ST["NAUR"]["xyz"])) for k in range(len(SPP["KIRI"]))]
check = sorted(float(np.linalg.norm(x - np.array(ST["NAUR"]["xyz"]))) for x in check if x is not None)
BL = []
for A, B in itertools.combinations(sorted(ST), 2):
    if NGLX[A] is None or NGLX[B] is None:
        continue
    ref = float(np.linalg.norm(NGLX[A] - NGLX[B])); errs = []; hz = []
    R = neu_rot(ST[A]["lat"], ST[A]["lon"])
    for k in range(len(SPP[A])):
        X = sd_baseline(A, B, k, NGLX[B])
        if X is not None:
            errs.append(float(np.linalg.norm(X - NGLX[B])) - ref); hz.append(R @ (X - NGLX[A]))
    if len(errs) < 12:
        continue
    e = np.array(errs); hz = np.array(hz)
    la, lb = ST[A]["lat"], ST[B]["lat"]
    kind = "north-north" if la >= 0 and lb >= 0 else "south-south" if la < 0 and lb < 0 else "cross-equator"
    BL.append(dict(a=A, b=B, kind=kind, ngl_length_m=round(ref, 3), n_epochs=len(e), median_length_error_m=round(float(np.median(e)), 3),
                   median_abs_length_error_m=round(float(np.median(np.abs(e))), 3), length_error_mad_m=round(robust(e), 3),
                   median_3d_offset_m=round(float(np.median(np.linalg.norm(hz, axis=1))), 3),
                   length_error_ppm=round(float(np.median(e)) / ref * 1e6, 3)))
bl_sum = {}
for kind in ("north-north", "south-south", "cross-equator"):
    s = [b for b in BL if b["kind"] == kind]
    bl_sum[kind] = dict(n_pairs=len(s), median_abs_length_error_m=round(float(np.median([abs(b["median_length_error_m"]) for b in s])), 3) if s else None,
                        median_3d_offset_m=round(float(np.median([b["median_3d_offset_m"] for b in s])), 3) if s else None,
                        median_length_error_mad_m=round(float(np.median([b["length_error_mad_m"] for b in s])), 3) if s else None,
                        median_abs_ppm=round(float(np.median([abs(b["length_error_ppm"]) for b in s])), 3) if s else None)
kn = next(b for b in BL if {b["a"], b["b"]} == {"KIRI", "NAUR"})

# ---------------- 3. SPP residuals and SPP position scatter ----------------
SP = []
for c in sorted(SPP):
    eps = [e for e in SPP[c] if e]; res = np.array([s[6] for e in eps for s in e["s"]])
    ref = NGLX[c] if NGLX[c] is not None else np.array(ST[c]["xyz"])
    R = neu_rot(ST[c]["lat"], ST[c]["lon"]); d = np.array([R @ (np.array(e["x"]) - ref) for e in eps])
    SP.append(dict(code=c, lat=round(ST[c]["lat"], 5), lon=round(ST[c]["lon"], 5), hemisphere="N" if ST[c]["lat"] >= 0 else "S",
                   ref_position="NGL IGS20 daily solution 2026-11-01" if NGLX[c] is not None else "RINEX header approximate position",
                   n_epochs=len(eps), n_residuals=int(res.size), res_rms_m=round(float(np.sqrt(np.mean(res ** 2))), 3),
                   res_median_abs_m=round(float(np.median(np.abs(res))), 3), mean_sats=round(float(np.mean([len(e["s"]) for e in eps])), 2),
                   **{f"pos_{k}_rms_m": round(float(np.sqrt(np.mean(d[:, i] ** 2))), 3) for i, k in enumerate("NEU")},
                   **{f"pos_{k}_median_m": round(float(np.median(d[:, i])), 3) for i, k in enumerate("NEU")},
                   pos_3d_median_m=round(float(np.median(np.linalg.norm(d, axis=1))), 3)))
SPK = ["res_rms_m", "res_median_abs_m", "pos_N_rms_m", "pos_E_rms_m", "pos_U_rms_m", "pos_3d_median_m", "mean_sats"]
sp_sum = summarise(SP, SPK); sp_sum_ngl = summarise([s for s in SP if s["ref_position"].startswith("NGL")], SPK)

OUT = dict(
    claim="GNSS positioning quality north vs south of the equator", selection_rule=SELECTION_RULE,
    method=dict(
        repeatability="NGL IGS20 tenv3 daily solutions. Per component: least-squares fit of offset, linear trend, annual and semiannual "
                      "sinusoids and an offset at every date listed for the station in NGL steps.txt (equipment changes and earthquakes) "
                      "inside the window; RMS and 1.4826*MAD of the residuals in mm. Variant without step offsets: *_rms_nosteps_mm. "
                      "Formal sigma: median of the tenv3 sig_n, sig_e, sig_u.",
        baselines="Pair-explorer single differences, 1 November 2026, 288 epochs at 5 min: SD = (P_IF + c dt_s) at A minus the same at B for "
                  "every satellite seen by both (at least 5); unknowns: position of A and receiver clock difference; B held at its NGL IGS20 "
                  "position of 2026-11-01. Error = SD baseline length minus NGL baseline length (same day). Only pairs where both stations "
                  "have an NGL solution for 2026-11-01 and at least 12 epochs.",
        spp="Pair-explorer single-point-positioning, 1 November 2026, 5-min epochs, ionosphere-free pseudoranges with broadcast orbits and "
            "clocks. Residual = element 6 of each satellite row. Position scatter: each epoch's solved position minus the NGL position of "
            "2026-11-01 (RINEX header position where NGL has none), rotated to local north/east/up."),
    sources=dict(ngl_tenv3="https://geodesy.unr.edu/gps_timeseries/IGS20/tenv3/IGS20/<STA>.tenv3",
                 ngl_steps="https://geodesy.unr.edu/NGLStationPages/steps.txt", accessed=ACCESSED,
                 pair_explorer="pair_explorer/data/gnss.json (RINEX 2026 day 305 from the IGS/CDDIS archive, processed by the dossier)"),
    repeatability=dict(stations=REP, summary=rep_sum),
    baselines=dict(kiri_naur=dict(ngl=kn, explorer_reproduction_median_m=round(float(check[len(check) // 2]), 3), explorer_value_median_m=json.load(
        open(os.path.join(DOS, "tarawa_nauru", "data", "explorer_values.json")))["sd_median"], explorer_n=len(check)), pairs=BL, summary=bl_sum),
    spp=dict(stations=SP, summary=sp_sum, summary_ngl_reference_only=sp_sum_ngl))
json.dump(OUT, open(os.path.join(FU, "data", "c5_gnss_ns.json"), "w"), indent=1)

# ---------------- figures ----------------
plt.rcParams.update({"font.size": 12})
COL = {"N": "#1f5fbf", "S": "#c8501e"}
f, axs = plt.subplots(3, 1, figsize=(12, 12), dpi=150, sharex=True, facecolor="white")
for ax, c in zip(axs, ("N", "E", "U")):
    for h in ("N", "S"):
        for st, mk, fc in (("pacific", "o", None), ("midhigh", "s", "white")):
            s = [r for r in OK if r["hemisphere"] == h and r["set"] == st]
            ax.scatter([r["lat"] for r in s], [r[f"{c}_mad_mm"] for r in s], marker=mk, s=46, edgecolor=COL[h], facecolor=fc or COL[h], lw=1.5,
                       label=f"{'northern' if h == 'N' else 'southern'}, {'Pacific' if st == 'pacific' else 'mid/high-latitude IGS'}")
        m = rep_sum["all"][h][f"median_{c}_mad_mm"]
        ax.axhline(m, color=COL[h], ls="--", lw=1, alpha=.8)
    ax.axvline(0, color="0.5", lw=.8); ax.set_ylabel(f"{ {'N': 'north', 'E': 'east', 'U': 'up'}[c]} scatter (mm)"); ax.grid(alpha=.3); ax.set_ylim(0, 1.08 * max(r[f"{c}_mad_mm"] for r in OK))
axs[0].legend(loc="upper left", fontsize=10, ncol=2)
axs[-1].set_xlabel("station latitude (degrees)")
axs[0].set_title("NGL IGS20 daily positions: residual scatter (1.4826 x MAD) after trend, seasonal terms and steps\n"
                 "dashed lines: median of northern and southern stations", fontsize=12)
f.tight_layout(); f.savefig(os.path.join(FU, "figs", "c5_repeatability.png"), facecolor="white"); plt.close(f)

f, axs = plt.subplots(1, 2, figsize=(12, 5.5), dpi=150, facecolor="white")
for h in ("N", "S"):
    s = [r for r in SP if r["hemisphere"] == h]
    axs[0].scatter([r["lat"] for r in s], [r["res_median_abs_m"] for r in s], color=COL[h], s=50, label="northern" if h == "N" else "southern")
    axs[1].scatter([r["lat"] for r in s], [r["pos_3d_median_m"] for r in s], color=COL[h], s=50, label="northern" if h == "N" else "southern")
    axs[0].axhline(sp_sum[h]["median_res_median_abs_m"], color=COL[h], ls="--", lw=1)
    axs[1].axhline(sp_sum[h]["median_pos_3d_median_m"], color=COL[h], ls="--", lw=1)
axs[0].set_ylabel("median |pseudorange residual| (m)"); axs[1].set_ylabel("median 3D SPP position offset from NGL (m)")
for ax in axs:
    ax.set_xlabel("station latitude (degrees)"); ax.axvline(0, color="0.5", lw=.8); ax.grid(alpha=.3); ax.legend(); ax.set_ylim(bottom=0)
f.suptitle("Single-point positioning, 1 November 2026, 5-min epochs (dashed: hemisphere medians)", fontsize=12)
f.tight_layout(); f.savefig(os.path.join(FU, "figs", "c5_spp.png"), facecolor="white"); plt.close(f)

print(json.dumps(dict(rep={k: v for k, v in rep_sum.items() if k != "bands_abs_lat"}, bl=bl_sum, kn=OUT["baselines"]["kiri_naur"], spp=sp_sum, spp_ngl=sp_sum_ngl), indent=1))
for r in REP:
    print(r.get("code"), r.get("hemisphere"), r.get("lat"), r.get("n_days"), r.get("first"), r.get("last"), r.get("n_steps"),
          r.get("N_mad_mm"), r.get("E_mad_mm"), r.get("U_mad_mm"), r.get("status", ""))
