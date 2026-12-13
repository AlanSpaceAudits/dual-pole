"""Raw GNSS detail for 1 November 2026 (KIRI, Tarawa and NAUR, Nauru): Doppler closest approaches of every GPS satellite
both stations tracked, compared with the broadcast-orbit prediction, and the data for the in-page simulator
(satellite positions, per-epoch least-squares solutions with every term, Doppler curves).
Reads data/rinex (RINEX 3 observations, 30 s, and the broadcast navigation file). Writes data/gnss_doppler.json,
data/gnss_sim.json and figs/gnss_doppler.png."""
import json, math, os, sys, datetime as dt
import numpy as np
H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(H)
src = open("scripts/05_gnss_raw_spp.py").read().split("eph = read_nav(")[0]  # reuse the orbit, parser and time code
exec(src)
LAM1 = C / F1
STA = {}
for name in ("KIRI", "NAUR"):
    last = open(f"data/{name}.txyz2").read().splitlines()[-1].split()
    STA[name] = np.array([float(last[3]), float(last[4]), float(last[5])])
eph = read_nav("data/rinex/KIRI_2026305_nav.rnx")
OBS = {s: read_obs(f"data/rinex/{s}_2026305.rnx", step=1) for s in STA}
T0 = dt.datetime(2026, 11, 1)
sec = lambda t: (t - T0).total_seconds()


def sat_ecef(sv, t, rx=None):
    """Satellite ECEF (m) at GPS time t (datetime); with rx, the transmit time and Earth-rotation correction for that receiver."""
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


# ---------------------------------------------------------------- Doppler closest approaches
dop = {s: {} for s in STA}
for s, ep in OBS.items():
    for t, obs in ep:
        for sv, d in obs.items():
            if "D1C" in d:
                dop[s].setdefault(sv, []).append((sec(t), d["D1C"]))


def zero_crossings(series):
    """Times where the measured Doppler changes sign; straight-line fit over +-10 min of continuous data around each."""
    out = []
    a = np.array(series); t, f = a[:, 0], a[:, 1]
    for i in range(1, len(t)):
        if f[i - 1] > 0 >= f[i] and t[i] - t[i - 1] <= 60:
            m = (t > t[i] - 600) & (t < t[i] + 600)
            if m.sum() < 20:
                continue
            k, b = np.polyfit(t[m] - t[i], f[m], 1)
            res = f[m] - (k * (t[m] - t[i]) + b)
            out.append(dict(t=float(t[i] - b / k), slope_hz_s=float(k), fit_rms_hz=float(res.std()), points=int(m.sum())))
    return out


def predicted_tca(sv, rx, t_guess):
    """Time of minimum range from the broadcast orbit, receiver fixed at its measured position (golden-section search)."""
    rng = lambda ts: np.linalg.norm(sat_ecef(sv, T0 + dt.timedelta(seconds=ts), rx)[0] - rx)
    a, b = t_guess - 1800, t_guess + 1800; g = (math.sqrt(5) - 1) / 2
    for _ in range(60):
        c, d = b - g * (b - a), a + g * (b - a)
        if rng(c) < rng(d):
            b = d
        else:
            a = c
    return (a + b) / 2


def sub_point(S):
    x, y, z = S
    return math.degrees(math.atan2(z, math.hypot(x, y))), math.degrees(math.atan2(y, x))


def gc_km(p, q):
    la1, lo1, la2, lo2 = map(math.radians, (*p, *q))
    return 6371.0 * math.acos(max(-1, min(1, math.sin(la1) * math.sin(la2) + math.cos(la1) * math.cos(la2) * math.cos(lo1 - lo2))))


SHEET = json.load(open("data/computed_sats_transits.json"))["sheet"]["presenter_grid_straight_km"]
rows = []
for sv in sorted(set(dop["KIRI"]) & set(dop["NAUR"])):
    zk, zn = zero_crossings(dop["KIRI"][sv]), zero_crossings(dop["NAUR"][sv])
    for a in zk:
        b = min(zn, key=lambda q: abs(q["t"] - a["t"]), default=None)
        if not b or abs(b["t"] - a["t"]) > 3600:
            continue
        pk, pn = predicted_tca(sv, STA["KIRI"], a["t"]), predicted_tca(sv, STA["NAUR"], b["t"])
        Sk = sat_ecef(sv, T0 + dt.timedelta(seconds=a["t"]))[0]; Sn = sat_ecef(sv, T0 + dt.timedelta(seconds=b["t"]))[0]
        v = np.linalg.norm(sat_ecef(sv, T0 + dt.timedelta(seconds=a["t"] + 1))[0] - Sk)  # ECEF speed, m/s
        d_sub = gc_km(sub_point(Sk), sub_point(Sn))
        dtca = b["t"] - a["t"]
        rows.append(dict(sv=sv, kiri_tca_utc=str(T0 + dt.timedelta(seconds=a["t"]))[:19], naur_tca_utc=str(T0 + dt.timedelta(seconds=b["t"]))[:19],
                         dtca_s=dtca, dtca_pred_s=pn - pk, diff_s=dtca - (pn - pk), kiri_vs_pred_s=a["t"] - pk, naur_vs_pred_s=b["t"] - pn,
                         sat_speed_ecef_km_s=v / 1000, subpoint_km_between_tcas=d_sub,
                         sheet_speed_needed_km_s=(SHEET / abs(dtca)) if abs(dtca) > 1 else None,
                         fit_rms_hz=[a["fit_rms_hz"], b["fit_rms_hz"]]))
diffs = np.array([r["diff_s"] for r in rows]); dts_ = np.array([abs(r["dtca_s"]) for r in rows])
summ = dict(passes=len(rows), satellites=len({r["sv"] for r in rows}), dtca_abs_median_s=float(np.median(dts_)), dtca_abs_range_s=[float(dts_.min()), float(dts_.max())],
            measured_minus_predicted_median_s=float(np.median(diffs)), measured_minus_predicted_abs_max_s=float(np.abs(diffs).max()),
            measured_minus_predicted_rms_s=float(np.sqrt((diffs ** 2).mean())),
            station_vs_pred_median_s=[float(np.median([r["kiri_vs_pred_s"] for r in rows])), float(np.median([r["naur_vs_pred_s"] for r in rows]))],
            sat_speed_km_s=float(np.median([r["sat_speed_ecef_km_s"] for r in rows])), sheet_km=SHEET,
            note="TCA = zero crossing of the measured D1C Doppler (straight-line fit over +-10 min); predicted = minimum range from the broadcast orbit at the station's measured (NGL) position.")
json.dump(dict(summary=summ, passes=rows), open("data/gnss_doppler.json", "w"), indent=1)
print(json.dumps(summ, indent=1))

# ---------------------------------------------------------------- figure: Doppler at both stations, 3 satellites
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
plt.style.use("dark_background")
ex = sorted(rows, key=lambda r: abs(r["dtca_s"]))[: 1] + sorted(rows, key=lambda r: -abs(r["dtca_s"]))[: 1]
ex += [r for r in rows if r not in ex][: 3 - len(ex)]
fig, axs = plt.subplots(1, 3, figsize=(16, 4.8))
for ax, r in zip(axs, ex):
    for s, col in (("KIRI", "#ffc428"), ("NAUR", "#5fb0ff")):
        a = np.array(dop[s][r["sv"]]); tc = sec(dt.datetime.fromisoformat((r["kiri_tca_utc"] if s == "KIRI" else r["naur_tca_utc"])))
        m = (a[:, 0] > tc - 5400) & (a[:, 0] < tc + 5400)
        ax.plot((a[m, 0] - tc) / 60 if s == "KIRI" else (a[m, 0] - sec(dt.datetime.fromisoformat(r["kiri_tca_utc"]))) / 60, a[m, 1], ".", ms=2, color=col, label=f"{s} measured D1C")
    k0 = 0; n0 = r["dtca_s"] / 60
    ax.axvline(k0, color="#ffc428", lw=1); ax.axvline(n0, color="#5fb0ff", lw=1); ax.axhline(0, color="#777", lw=.8)
    ax.set_title(f"{r['sv']}: closest approach {r['dtca_s']:+.0f} s apart (orbit predicts {r['dtca_pred_s']:+.0f} s)", fontsize=10)
    ax.set_xlabel("minutes from Tarawa's closest approach"); ax.set_ylabel("Doppler (Hz)"); ax.legend(fontsize=8); ax.grid(alpha=.2)
fig.tight_layout(); fig.savefig("figs/gnss_doppler.png", dpi=110); plt.close(fig)

# ---------------------------------------------------------------- simulator data (every 5 min)
sys.path.insert(0, os.path.join(os.path.dirname(H), "doris_sim", "scripts"))
from presenter_proj import proj


def spp_detail(obs, t, x0):
    rows_ = []
    for sv, d in obs.items():
        if "C1C" in d and "C2W" in d and sv in eph:
            rows_.append((sv, d["C1C"], d["C2W"], (F1 ** 2 * d["C1C"] - F2 ** 2 * d["C2W"]) / (F1 ** 2 - F2 ** 2)))
    if len(rows_) < 5:
        return None
    x = np.array(x0, float); b = 0.0; steps = []
    for it in range(8):
        Hm, y, used = [], [], []
        for sv, c1, c2, pif in rows_:
            S, dts = sat_ecef(sv, t - dt.timedelta(seconds=pif / C) + dt.timedelta(seconds=pif / C), x)
            rr = np.linalg.norm(S - x)
            up = x / np.linalg.norm(x)
            if np.dot((S - x) / rr, up) < math.sin(math.radians(10)):
                continue
            Hm.append(np.r_[(x - S) / rr, 1.0]); y.append(pif + C * dts - rr - b); used.append((sv, c1, c2, pif, S, dts, rr))
        dx = np.linalg.lstsq(np.array(Hm), np.array(y), rcond=None)[0]; x = x + dx[:3]; b += dx[3]
        steps.append(float(np.linalg.norm(dx[:3])))
        if steps[-1] < 1e-3:
            break
    out = []
    for sv, c1, c2, pif, S, dts, _ in used:
        rr = float(np.linalg.norm(S - x))
        out.append(dict(sv=sv, c1=round(c1, 3), c2=round(c2, 3), pif=round(pif, 3), sat=[round(v, 1) for v in S], dts_m=round(C * dts, 3), rho=round(rr, 3),
                        res=round(pif + C * dts - rr - b, 3)))
    return dict(x=[round(v, 3) for v in x], clock_m=round(b, 3), steps_m=[round(s_, 4) for s_ in steps], sats=out)


sim_ep = []
by_t = {s: {t: o for t, o in OBS[s]} for s in STA}
for k in range(288):
    t = T0 + dt.timedelta(minutes=5 * k)
    e = dict(t=str(t)[11:16], sats={}, st={})
    for sv in sorted(eph):
        S = sat_ecef(sv, t)[0]
        e["sats"][sv] = [round(v / 1000, 1) for v in S]
    for s in STA:
        o = by_t[s].get(t)
        e["st"][s] = spp_detail(o, t, STA[s]) if o else None
        if e["st"][s]:
            e["st"][s]["seen"] = sorted(sv for sv in o if sv.startswith("G"))
    if e["st"]["KIRI"] and e["st"]["NAUR"]:
        e["chord"] = round(float(np.linalg.norm(np.array(e["st"]["KIRI"]["x"]) - np.array(e["st"]["NAUR"]["x"]))), 2)
    sim_ep.append(e)
dsim = {}
for s in STA:
    for sv, ser in dop[s].items():
        if sv in set(dop["KIRI"]) & set(dop["NAUR"]):
            dsim.setdefault(sv, {})[s] = [[int(tt), round(f, 1)] for tt, f in ser[::2]]  # 1 min
lla = {s: sub_point(STA[s]) for s in STA}
grid = []
for lat in range(-75, 90, 15):
    grid.append([[round(v, 1) for v in proj(lat, lo)] for lo in range(-180, 181, 3)])
for lo in range(-180, 180, 15):
    grid.append([[round(v, 1) for v in proj(la, lo)] for la in range(-89, 90, 2)])
sheet = dict(KIRI=[round(v, 1) for v in proj(*lla["KIRI"])], NAUR=[round(v, 1) for v in proj(*lla["NAUR"])], grid=grid, km=SHEET,
             tracks={sv: [[round(v, 1) for v in proj(*sub_point(e["sats"][sv]))] for e in sim_ep] for sv in sim_ep[0]["sats"]})
sim = dict(day="2026-11-01", stations={s: dict(xyz=STA[s].tolist(), lat=lla[s][0], lon=lla[s][1]) for s in STA}, epochs=sim_ep, doppler=dsim,
           tca={r["sv"]: [sec(dt.datetime.fromisoformat(r["kiri_tca_utc"])), sec(dt.datetime.fromisoformat(r["naur_tca_utc"]))] for r in rows},
           sheet=sheet, c=C, f1=F1, f2=F2)
json.dump(sim, open("data/gnss_sim.json", "w"), separators=(",", ":"))
print("sim json MB", round(os.path.getsize("data/gnss_sim.json") / 1e6, 2), "epochs with chord", sum(1 for e in sim_ep if "chord" in e))
