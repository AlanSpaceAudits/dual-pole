"""Figures for VLBI_Delays_and_Horizon_Test.html. Measured = green, computed = blue, comparison = gold."""
import csv, json, math, os, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import style

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); FIGS = os.path.join(H, "figs")
style()
GR, BL, GD, RD, GY = "#5fe08a", "#5fb4ff", "#ffc428", "#ff8a80", "#9aa6b8"
CURV = json.load(open(os.path.join(H, "data/vlbi_curves.json")))
FIT = json.load(open(os.path.join(H, "data/test7_vlbi_fit.json")))
EL = json.load(open(os.path.join(H, "data/test7_vlbi_elev.json")))
GN = json.load(open(os.path.join(H, "data/test8_gnss_horizon.json")))
RES = list(csv.DictReader(open(os.path.join(H, "data/vlbi_fit_residuals.csv"))))
OBS = list(csv.DictReader(open(os.path.join(H, "data/vlbi_obs_aum017_rv141.csv"))))
ENDS = list(csv.DictReader(open(os.path.join(H, "data/gnss_pass_ends.csv"))))
SC = ["#5fb4ff", "#c792ea", "#7fdbca", "#f78c6c"]
CUT = {"aum017": 10.0, "rv141": 5.0}

# 1. delay over the day on one baseline per session
for s, c in CURV.items():
    fig, (ax, ax2) = plt.subplots(2, 1, figsize=(12, 8.2), sharex=True, gridspec_kw=dict(height_ratios=[3, 2]))
    for k, (src, v) in enumerate(c["sources"].items()):
        t = np.array(v["t_h"]); tau = np.array(v["tau_ms"]); ea, eb = np.array(v["el_a"]), np.array(v["el_b"])
        up = (ea > 0) & (eb > 0)
        ax.plot(t, np.where(up, tau, np.nan), color=SC[k], lw=1.6, label=f"{src}: computed, source above 0° at both")
        ax.plot(t, np.where(~up, tau, np.nan), color=SC[k], lw=0.8, ls=":", alpha=0.7)
        o = c["obs"][src]
        ax.plot([x["t_h"] for x in o], [x["tau_ms"] for x in o], "o", ms=5.5, mfc=GR, mec=SC[k], mew=1.6)
        ax2.plot(t, np.minimum(ea, eb), color=SC[k], lw=1.3)
        ax2.plot([x["t_h"] for x in o], [min(x["el_a"], x["el_b"]) for x in o], "o", ms=4.5, mfc=GR, mec=SC[k])
    ax.axvline(24, color=GY, lw=1)
    ax.axvspan(24, 48, color="#1a2130", zorder=0)
    ax.text(24.3, ax.get_ylim()[1] * 0.92, "after the session: computed only;\neach curve repeats 23 h 56 m 4 s later", color=GY, fontsize=9, va="top")
    ax.plot([], [], "o", mfc=GR, mec=GY, label="observed delay minus fitted clock (green dots)")
    ax.set_ylabel("delay τ (ms)"); ax.legend(fontsize=8.5, loc="lower left", ncol=2)
    ax.set_title(f"{s.upper()}: {c['a']} to {c['b']}, delay of four quasars as the sky turns over the ground")
    ax2.axhline(CUT[s], color=GD, lw=1.2, ls="--"); ax2.text(0.3, CUT[s] + 1.5, f"schedule cutoff {CUT[s]:.0f}°", color=GD, fontsize=9)
    ax2.axhline(0, color=GY, lw=0.8)
    ax2.set_ylim(-30, 90); ax2.set_ylabel("lower of the two elevations (°)\n(computed)"); ax2.set_xlabel("hours from 2020-07-07 17:30 UTC")
    ax2.set_xlim(0, 48)
    fig.tight_layout(); fig.savefig(os.path.join(FIGS, f"t7_delay_{s}.png"), dpi=110); plt.close(fig)

# 2. residuals of the fit (model A) for the six baselines
fig, axs = plt.subplots(2, 3, figsize=(13, 6.2), sharex=True, sharey=True)
for ax, e in zip(axs.flat, FIT["baselines"]):
    r = [x for x in RES if x["sta_a"] == e["a"] and x["sta_b"] == e["b"]]
    t0 = min(x["utc"] for x in r)
    import datetime as dt
    T = lambda u: (dt.datetime.fromisoformat(u) - dt.datetime(2020, 7, 7, 17, 30)).total_seconds() / 3600
    used = [x for x in r if x["used"] == "1"]; rej = [x for x in r if x["used"] != "1"]
    ax.plot([T(x["utc"]) for x in used], [float(x["resid_ps"]) for x in used], ".", color=GD, ms=4)
    ax.plot([T(x["utc"]) for x in rej], [np.clip(float(x["resid_ps"]), -900, 900) for x in rej], "x", color=RD, ms=4)
    ax.set_ylim(-900, 900); ax.axhline(0, color=GY, lw=0.8)
    ax.set_title(f"{e['a']} - {e['b']}  (rms {e['fit']['A']['wrms_ps']:.0f} ps)", fontsize=10)
for ax in axs[1]:
    ax.set_xlabel("hours from 17:30 UTC")
for ax in axs[:, 0]:
    ax.set_ylabel("observed − model (ps)")
fig.suptitle("Delay residuals of the simple model (gold); red x = cut as outlier (beyond 4 rms, drawn at ±900 if larger)", fontsize=11)
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t7_resid.png"), dpi=110); plt.close(fig)

# 3. fitted length minus Paris
fig, ax = plt.subplots(figsize=(11, 4.4))
lab = [f"{e['a']}\n{e['b']}" for e in FIT["baselines"]]; x = np.arange(len(lab))
for off, v, col, name in ((-0.15, "A", GD, "simple model (A)"), (0.15, "B", "#f78c6c", "A + database tide and loading terms (B)")):
    y = [e[f"diff{v}_mm"] for e in FIT["baselines"]]
    er = [math.hypot(e["fit"][v]["sigma_length_m"] * 1000, e["paris_sigma_m"] * 1000) for e in FIT["baselines"]]
    ax.errorbar(x + off, y, yerr=er, fmt="o", color=col, capsize=4, label=name)
ax.axhline(0, color=GY, lw=1); ax.set_xticks(x); ax.set_xticklabels(lab, fontsize=9)
ax.set_ylabel("our length − Paris length (mm)"); ax.legend(fontsize=9)
ax.set_title("Baseline lengths fitted from the raw delays against the Paris Observatory solution, same session")
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t7_lengths.png"), dpi=110); plt.close(fig)

# 4. VLBI observed elevations per station (database values, computed) and the schedule cutoffs
fig, axs = plt.subplots(1, 2, figsize=(12.5, 4.4), sharey=False)
for ax, (s, V) in zip(axs, (("aum017", ["KATH12M", "YARRA12M", "HOBART12"]), ("rv141", ["SC-VLBA", "FD-VLBA", "HN-VLBA"]))):
    for k, n in enumerate(V):
        e = [float(r["el1_db"]) for r in OBS if r["session"] == s and r["sta1"] == n and "5" <= r["qcode"] <= "9"] + \
            [float(r["el2_db"]) for r in OBS if r["session"] == s and r["sta2"] == n and "5" <= r["qcode"] <= "9"]
        ax.hist(e, bins=np.arange(0, 91, 2.5), histtype="step", lw=1.6, color=SC[k], label=f"{n} (lowest {EL['lowest'][s + ':' + n]['lowest_el_deg']:.1f}°)")
    ax.axvline(CUT[s], color=GD, ls="--", lw=1.4); ax.text(CUT[s] + 0.8, ax.get_ylim()[1] * 0.9, f"cutoff {CUT[s]:.0f}°", color=GD, fontsize=9)
    ax.set_xlabel("elevation of the scan (°, database value, computed)"); ax.set_ylabel("observations (triangle baselines)")
    ax.set_title(s.upper()); ax.legend(fontsize=8.5)
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t8_vlbi_elev.png"), dpi=110); plt.close(fig)

# 5. GNSS: geometric elevation at the first/last tracked epoch, and the lowest per station against the prediction
hz = [r for r in ENDS if r["horizon_end"] == "1"]
fig, (ax, ax2) = plt.subplots(1, 2, figsize=(13, 4.8), gridspec_kw=dict(width_ratios=[1.1, 1]))
el = np.array([float(r["geom_elev_deg"]) for r in hz])
ax.hist(el, bins=np.arange(-1.5, 5.01, 0.1), color=BL, alpha=0.85)
ax.axvline(0, color=GY, lw=1); ax.axvline(GN["summary"]["ray_trace_sea_level_deg"], color=GD, ls="--", lw=1.4)
ax.text(GN["summary"]["ray_trace_sea_level_deg"] - 0.05, ax.get_ylim()[1] * 0.85, "sphere + air,\nsea-level antenna", color=GD, fontsize=9, ha="right")
ax.text(2.2, ax.get_ylim()[1] * 0.75, "flat plane: no satellite\nbelow 0° ever", color=GY, fontsize=9)
ax.set_xlabel("geometric elevation at the first or last tracked epoch (°, computed)"); ax.set_ylabel("pass ends (21 stations)")
ax.set_title(f"{len(el)} pass ends at the horizon; {int((el < 0).sum())} below 0°")
ST = GN["stations"]; hh = np.array([max(v["h_sea_m"], 0) for v in ST.values()]); low = np.array([v["lowest_deg"] for v in ST.values()])
hgrid = np.array([0, 5, 10, 20, 50, 100, 200, 400, 1000, 2000, 4000])
# prediction curve from the script's ray trace (recomputed here with the same function and constants)
import importlib.util as iu
sp = iu.spec_from_file_location("g", os.path.join(H, "scripts", "14_gnss_horizon.py"))
src = open(os.path.join(H, "scripts", "14_gnss_horizon.py")).read().split("pyproj.network.set_network_enabled")[0]
g = {"__file__": os.path.join(H, "scripts", "14_gnss_horizon.py")}; exec(compile(src, "14", "exec"), g)
hg = np.geomspace(1, 4000, 40)
ax2.semilogx(hg, [g["lowest_geometric_elev"](h)[0] for h in hg], color=BL, lw=1.6, label="sphere with air (ray trace, computed)")
ax2.semilogx(hg, [g["lowest_geometric_elev"](h, air=False)[0] for h in hg], color=BL, lw=1.2, ls="--", label="sphere without air (computed)")
ax2.axhline(0, color=GY, lw=1, label="flat plane: 0° for every height")
ax2.plot(np.maximum(hh, 1), low, "o", mfc=GR, mec=GD, ms=7, mew=1.4, label="lowest tracked, per station (measured time, computed elevation)")
for (k, v), h_, l_ in zip(ST.items(), hh, low):
    if l_ < -0.2 or h_ > 1000:
        ax2.annotate(k, (max(h_, 1), l_), textcoords="offset points", xytext=(6, -4), fontsize=8.5, color=GD)
ax2.set_xlabel("antenna height above sea (m, log scale)"); ax2.set_ylabel("geometric elevation (°)"); ax2.set_ylim(-3.3, 0.6)
ax2.legend(fontsize=8, loc="lower left"); ax2.set_title("Lowest tracked elevation against the horizon limit")
fig.tight_layout(); fig.savefig(os.path.join(FIGS, "t8_gnss_horizon.png"), dpi=110); plt.close(fig)
print("figures written")
