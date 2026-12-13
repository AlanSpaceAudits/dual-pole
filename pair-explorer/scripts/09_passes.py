"""Every Doppler Kit pass at KIRI and NAUR for the interactive waterfall: trace (every 60 s: time of day s, offset from 1575.42 MHz Hz,
S1C dB-Hz) from each pass's trace CSV, and the app's numbers from doppler_kit/all_passes.json. t_s in the kit counts from the first
epoch 2026-10-31T23:59:42 UTC, so time of day = t_s - 18 s. Writes ../data/passes.json."""
import csv, json, math, os
DK = "DOSSIER/measurements/gnss_doppler/doppler_kit"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "passes.json")
F1 = 1575.42e6; T0 = -18.0
off = lambda v: None if v is None else round(v - F1, 2)
out = []
for q in json.load(open(f"{DK}/all_passes.json"))["passes"]:
    rows = list(csv.DictReader(open(f"{DK}/{q['trace_csv']}")))
    tr = [[round(float(r["t_s"]) + T0), round(float(r["f_offset_Hz"]), 1), float(r["snr_dB"]) if r["snr_dB"] else None] for r in rows if round(float(r["t_s"])) % 60 == 0]
    ff = q["full_fit"]
    out.append(dict(st=q["station"], sv=q["sat"], p=q["pass_no"], tr=tr, found=q["pass_found"], why=q["no_pass_reasons"], src=q["doppler"],
                    D=dict(t0=round(ff["t0_s"] + T0, 2), v=ff["v_m_s"], d=ff["d_m"], f0=off(ff["f0_Hz"]), rms=ff["rms_Hz"], ev=ff["err"]["v_m_s"], ed=ff["err"]["d_m"], et0=ff["err"]["t0_s"], n=ff["n"]),
                    A=dict(v=q["raw_ends"]["v_m_s"], d=q["raw_ends"]["d_m"], f0=off(q["raw_ends"]["f0_Hz"])),
                    M=dict(fp=off(q["plateau_f_plus_Hz"]), fm=off(q["plateau_f_minus_Hz"]), hh=[off(x) for x in q["half_plateau_Hz"]], ht=[round(x + T0, 2) for x in q["half_plateau_t_s"]],
                           dt=q["dt_s"], slope=q["slope_at_middle_Hz_s"], vp=q["v_plateaus_m_s"], dw=q["d_width_m"], ds=q["d_slope_m"]),
                    path=dict(kind=q["path"], p=q["path_p_value"], pat=q["path_pattern_rms_Hz"], sc=q["path_scatter_rms_Hz"], det=None),
                    rc=(lambda r: dict(tz=r["closest_approach_t_s"], d1=r["first_to_closest_m"], d2=r["closest_to_last_m"], p1=r.get("pseudorange_first_to_closest_m"), p2=r.get("pseudorange_closest_to_last_m"), mz=r.get("max_abs_diff_zero_at_closest_m"), mf=r.get("max_abs_diff_zero_at_first_m"), v1=r.get("rdot_first_m_s"), v2=r.get("rdot_last_m_s")) if r else None)(q.get("range_change"))))
def clean(o):
    if isinstance(o, float) and not math.isfinite(o): return None
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, list): return [clean(v) for v in o]
    return o
json.dump(clean(out), open(OUT, "w"), separators=(",", ":"), allow_nan=False)
print(len(out), "passes", sum(1 for x in out if x["found"]), "valid", round(os.path.getsize(OUT) / 1e6, 2), "MB")
