"""Read the raw IVS vgosDB files of AUM017 and RV141 (both start 2020-07-07 17:30 UTC, 24 h) and write one row per
observation for the baselines among KATH12M, YARRA12M, HOBART12 (AUM017) and SC-VLBA, FD-VLBA, HN-VLBA (RV141).
Per observation: UTC time, scan, source, both stations, X-band group delay as recorded by the correlator, its sigma,
the ambiguity-resolved delay, ambiguity count and spacing, fringe quality code, ionosphere delay from the S/X pair,
the analyst's delay flag, the station elevations and azimuths in the database (computed by the database software,
not measured), the station pressure and temperature (measured), and the database's computed tide terms.
Also: lowest observed elevation per station for every station of both sessions, and the schedule's cutoffs and masks."""
import csv, datetime as dt, json, os, re, tarfile
import numpy as np
from scipy.io import netcdf_file

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(H, "data/raw/vlbi_sessions")
TMP = "WORK/vlbi12"
SESS = {"aum017": ["KATH12M", "YARRA12M", "HOBART12"], "rv141": ["SC-VLBA", "FD-VLBA", "HN-VLBA"]}


def nc(d, rel):
    f = netcdf_file(os.path.join(d, rel), "r", mmap=False)
    return {k: v.data.copy() for k, v in f.variables.items()}


def chars(a):
    a = np.atleast_2d(a)
    return [b"".join(r).decode().strip() for r in a]


def utc(ymdhm, sec):
    y, mo, d, h, mi = (int(v) for v in ymdhm)
    y += 2000 if y < 100 else 0
    return dt.datetime(y, mo, d, h, mi) + dt.timedelta(seconds=float(sec))


def skd_limits(p):
    L = open(p).read().splitlines()
    cut = float(next(l for l in L if l.startswith("ELEVATION")).split()[-1])
    lower = {}; masks = {}
    for l in L:
        f = l.split()
        if len(f) > 12 and f[0] in ("A", "-A") and f[3] in ("AZEL", "HADC"):
            lower[f[2]] = float(f[11])
        if f[:1] in (["H"], ["-H"]):
            v = [float(x) for x in f[2:]]
            masks[f[1]] = v
    codes = {}
    for l in L:
        f = l.split()
        if f[:1] in (["P"], ["-P"]) and len(f) > 3:
            codes[f[2]] = f[1]
    return cut, lower, masks, codes


def mask_el(m, az):
    """Step-function horizon mask: az0 el0 az1 el1 ... (el holds from az_i to az_{i+1})."""
    az_pts = m[0::2]; el_pts = m[1::2]
    for i in range(len(el_pts)):
        if i + 1 < len(az_pts) and az_pts[i] <= az < az_pts[i + 1]:
            return el_pts[i]
    return el_pts[-1]


rows = []; lowest = {}; sched = {}
for s, keep in SESS.items():
    d = os.path.join(TMP, s)
    if not os.path.isdir(d):
        tarfile.open(os.path.join(RAW, s, f"20200707-{s}.tgz")).extractall(TMP, filter="data")
        os.rename(os.path.join(TMP, f"20200707-{s}"), d)
    st_list = chars(nc(d, "CrossReference/StationCrossRef.nc")["CrossRefStationList"])
    xr = nc(d, "CrossReference/StationCrossRef.nc")["Scan2Station"]
    o2s = nc(d, "CrossReference/ObsCrossRef.nc")["Obs2Scan"]
    bl = nc(d, "Observables/Baseline.nc")["Baseline"]
    b1 = chars(bl[:, 0, :]); b2 = chars(bl[:, 1, :])
    src = chars(nc(d, "Observables/Source.nc")["Source"])
    T = nc(d, "Observables/TimeUTC.nc")
    gd = nc(d, "Observables/GroupDelay_bX.nc"); full = nc(d, "ObsEdit/GroupDelayFull_bX.nc")["GroupDelayFull"]
    namb = nc(d, "ObsEdit/NumGroupAmbig_bX.nc")["NumGroupAmbig"]; amb = float(nc(d, "Observables/AmbigSize_bX.nc")["AmbigSize"][0])
    qc = chars(nc(d, "Observables/QualityCode_bX.nc")["QualityCode"].reshape(-1, 1))
    io = nc(d, "ObsDerived/Cal-SlantPathIonoGroup_bX.nc")
    iof = np.broadcast_to(io["Cal-SlantPathIonoGroupDataFlag"], (len(gd["GroupDelay"]),))
    flag = nc(d, "ObsEdit/Edit.nc")["DelayFlag"]
    theo = nc(d, "ObsTheoretical/DelayTheoretical.nc")["DelayTheoretical"]
    tide = nc(d, "ObsCalTheo/Cal-EarthTide_kIERS2003.nc")["Cal-EarthTide"][:, 0]
    ocean = nc(d, "ObsCalTheo/Cal-OceanLoad.nc")["Cal-OceanLoad"][:, 0]
    pole = nc(d, "ObsCalTheo/Cal-PoleTide_kIERS2003.nc")["Cal-PoleTide"][:, 0]
    stn = {}
    for k, n in enumerate(st_list):
        ae = nc(d, f"{n}/AzEl.nc")
        met = nc(d, f"{n}/Met.nc") if os.path.exists(os.path.join(d, n, "Met.nc")) else None
        stn[n] = dict(k=k, el=np.degrees(ae["ElTheo"][:, 0]), az=np.degrees(ae["AzTheo"][:, 0]),
                      P=met["AtmPres"] if met is not None else None, Tc=met["TempC"] if met is not None else None)
    cut, lower, masks, codes = skd_limits(os.path.join(RAW, s, f"{s}.skd"))
    used = {n: [] for n in st_list}
    for i in range(len(b1)):
        sc = int(o2s[i]) - 1
        ok = qc[i] >= "5" and qc[i] <= "9" and iof[i] == 0
        e = {}
        for n in (b1[i], b2[i]):
            j = int(xr[sc, stn[n]["k"]]) - 1
            e[n] = (j, stn[n]["el"][j], stn[n]["az"][j])
            if ok:
                used[n].append((stn[n]["el"][j], stn[n]["az"][j], utc(T["YMDHM"][i], T["Second"][i]).isoformat(), src[i]))
        if b1[i] in keep and b2[i] in keep:
            j1, j2 = e[b1[i]][0], e[b2[i]][0]; m1, m2 = stn[b1[i]], stn[b2[i]]
            rows.append(dict(session=s, utc=utc(T["YMDHM"][i], T["Second"][i]).isoformat(), scan=sc + 1, source=src[i],
                             sta1=b1[i], sta2=b2[i], tau_x_s=float(gd["GroupDelay"][i]), sigma_s=float(gd["GroupDelaySig"][i]),
                             tau_full_s=float(full[i]), n_ambig=int(namb[i]), ambig_s=amb, qcode=qc[i],
                             iono_s=float(io["Cal-SlantPathIonoGroup"][i, 0]), iono_flag=int(iof[i]),
                             edit_flag=int(flag[i]), el1_db=float(e[b1[i]][1]), el2_db=float(e[b2[i]][1]),
                             az1_db=float(e[b1[i]][2]), az2_db=float(e[b2[i]][2]),
                             P1_hPa=float(m1["P"][j1]) if m1["P"] is not None else None, T1_C=float(m1["Tc"][j1]) if m1["Tc"] is not None else None,
                             P2_hPa=float(m2["P"][j2]) if m2["P"] is not None else None, T2_C=float(m2["Tc"][j2]) if m2["Tc"] is not None else None,
                             theo_db_s=float(theo[i]), tide_db_s=float(tide[i]), ocean_db_s=float(ocean[i]), pole_db_s=float(pole[i])))
    for n in st_list:
        if not used[n]:
            continue
        u = min(used[n], key=lambda x: x[0]); code = codes.get(n)
        m = masks.get(code)
        lowest[f"{s}:{n}"] = dict(session=s, station=n, code=code, n_obs=len(used[n]), lowest_el_deg=float(u[0]), az_deg=float(u[1]),
                                  utc=u[2], source=u[3], schedule_cutoff_deg=cut, antenna_lower_limit_deg=lower.get(n),
                                  mask_at_az_deg=mask_el(m, u[1]) if m else None,
                                  n_below_cutoff=int(sum(1 for x in used[n] if x[0] < cut - 0.05)))
    sched[s] = dict(cutoff_deg=cut, antenna_lower_limit_deg=lower, masks={k: v for k, v in masks.items()})

out = os.path.join(H, "data/vlbi_obs_aum017_rv141.csv")
with open(out, "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump(dict(lowest=lowest, schedule=sched), open(os.path.join(H, "data/test7_vlbi_elev.json"), "w"), indent=1)
print(len(rows), "obs rows")
for k, v in lowest.items():
    print(k, v["n_obs"], round(v["lowest_el_deg"], 2), v["schedule_cutoff_deg"], v["antenna_lower_limit_deg"], v["mask_at_az_deg"], v["n_below_cutoff"])
