"""Fit each baseline vector from the observed X-band group delays of AUM017 and RV141 (2020-07-07/08).

Observed: tau = ambiguity-resolved group delay minus the ionosphere delay from the S/X pair (both from the vgosDB).
Model per baseline (station 1 -> station 2, b = R2 - R1 in the ground-fixed frame ITRF):
  tau = tau_geo(b) + [A2 - A1] + [T2 - T1] + clock(t)
  tau_geo: IERS Conventions (2010) eq. 11.9 consensus delay with b turned into the celestial frame (GCRS) by
           erfa.c2t06a (IAU 2006/2000A, IERS EOP for the date), source direction from ICRF3 S/X, Earth barycentric
           velocity from erfa.epv00, gravitational delay of the Sun and of the Earth (eq. 11.2 form).
  A_i:     axis offset term, -AO_i cos(E_i) / c (az-el mount), AO from the database antenna file.
  T_i:     troposphere, ZHD_i m_h(E_i) + ZWD_i(t) m_w(E_i); ZHD from Saastamoinen with the measured pressure,
           m_h and m_w from Chao (1974), ZWD_i piecewise linear with nodes every 6 h (fitted).
  clock:   offset + rate t + quadratic t^2 (fitted), plus a step at each clock break listed in the database.
Variant B adds the database's computed solid Earth tide, ocean loading and pole tide delays to the model.
Lengths are compared with the Paris Observatory IVS solution opa2026c for the same session (epoch 2020.51808).
Writes data/test7_vlbi_fit.json, data/vlbi_fit_residuals.csv."""
import csv, glob, json, math, os, tarfile
import numpy as np
import erfa
from astropy.utils import iers
from scipy.io import netcdf_file

H = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW = os.path.join(H, "data/raw/vlbi_sessions"); X12 = "WORK/vlbi12"; OPA = "WORK/opa"
C = 299792458.0; GM_SUN = 1.32712442099e20; GM_E = 3.986004418e14; AU = 149597870700.0
TT_UTC = 69.184  # TAI-UTC 37 s in 2020 + 32.184 s
ELMIN = 0.0
GROUPS = {"aum017": ["KATH12M", "YARRA12M", "HOBART12"], "rv141": ["SC-VLBA", "FD-VLBA", "HN-VLBA"]}
OPA_EPOCH = "2020.51808"

for f in ("opa2026c.lstr.tar.gz", "opa2026c.basr.tar.gz"):
    if not os.path.isdir(os.path.join(OPA, "baselines" if "basr" in f else "stations")):
        tarfile.open(os.path.join(H, "data/published", f)).extractall(OPA, filter="data")


def nc(d, rel):
    f = netcdf_file(os.path.join(d, rel), "r", mmap=False)
    return {k: v.data.copy() for k, v in f.variables.items()}


def chars(a):
    return [b"".join(r).decode().strip() for r in np.atleast_2d(a)]


def icrf3():
    out = []
    for l in open(os.path.join(RAW, "icrf3sx.txt")):
        if not l.startswith("ICRF J"):
            continue
        f = l[40:].split()
        ra = (float(f[0]) + float(f[1]) / 60 + float(f[2]) / 3600) * 15
        sg = -1 if f[3].startswith("-") else 1
        de = sg * (abs(float(f[3])) + float(f[4]) / 60 + float(f[5]) / 3600)
        out.append((l[5:22].strip(), l[24:33].strip(), math.radians(ra), math.radians(de)))
    return out


ICRF = icrf3()
IRA = np.array([x[2] for x in ICRF]); IDE = np.array([x[3] for x in ICRF])


def source_dirs(d):
    s = nc(d, "Apriori/Source.nc"); names = chars(s["AprioriSourceList"]); rd = s["AprioriSource2000RaDec"]
    out = {}
    for n, (ra, de) in zip(names, rd):
        sep = np.degrees(np.arccos(np.clip(np.sin(de) * np.sin(IDE) + np.cos(de) * np.cos(IDE) * np.cos(IRA - ra), -1, 1))) * 3600
        k = int(np.argmin(sep))
        if sep[k] < 1.0:
            ra, de = IRA[k], IDE[k]; tag = ICRF[k][0]
        else:
            tag = "database a priori"
        out[n] = (np.array([math.cos(de) * math.cos(ra), math.cos(de) * math.sin(ra), math.sin(de)]), tag, float(sep[k]))
    return out


def stations(d):
    s = nc(d, "Apriori/Station.nc"); names = chars(s["AprioriStationList"]); xyz = s["AprioriStationXYZ"]
    a = nc(d, "Apriori/Antenna.nc"); an = chars(a["AntennaStationList"]); ao = np.broadcast_to(a["AntennaAxisOffset"], (len(an),))
    aot = dict(zip(an, ao))
    return {n: dict(xyz=np.array(x, float), ao=float(aot.get(n, 0.0))) for n, x in zip(names, xyz)}


def opa_xyz(n):
    f = glob.glob(f"{OPA}/stations/{n}*.txt")[0]
    for l in open(f):
        if l.startswith(OPA_EPOCH):
            v = l.split(); return np.array([float(v[1]), float(v[3]), float(v[5])]) / 1000.0
    return None


def opa_len(a, b):
    f = (glob.glob(f"{OPA}/baselines/{a}*-{b}*.txt") + glob.glob(f"{OPA}/baselines/{b}*-{a}*.txt"))[0]
    for l in open(f):
        if l.startswith(OPA_EPOCH):
            v = l.split(); return float(v[1]) / 1000.0, float(v[2]) / 1000.0
    return None, None


def geodetic(p):
    x, y, z = p; a = 6378137.0; f = 1 / 298.257223563; e2 = f * (2 - f)
    lon = math.atan2(y, x); pr = math.hypot(x, y); lat = math.atan2(z, pr * (1 - e2))
    for _ in range(6):
        N = a / math.sqrt(1 - e2 * math.sin(lat) ** 2); h = pr / math.cos(lat) - N; lat = math.atan2(z, pr * (1 - e2 * N / (N + h)))
    return lat, lon, h


def up_vec(lat, lon):
    return np.array([math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)])


EOP = iers.IERS_B.open()


def frames(mjd_utc):
    """rc2t (GCRS->ITRS) at t and its time derivative, Earth barycentric pos/vel, Sun barycentric pos (m, m/s)."""
    dut1 = float(np.interp(mjd_utc, EOP["MJD"].value, EOP["UT1_UTC"].value))
    xp = math.radians(float(np.interp(mjd_utc, EOP["MJD"].value, EOP["PM_x"].value)) / 3600)
    yp = math.radians(float(np.interp(mjd_utc, EOP["MJD"].value, EOP["PM_y"].value)) / 3600)
    def r(dt):
        tt = mjd_utc + (TT_UTC + dt) / 86400; ut = mjd_utc + (dut1 + dt) / 86400
        return erfa.c2t06a(2400000.5, tt, 2400000.5, ut, xp, yp)
    R0 = r(0.0); Rd = (r(1.0) - r(-1.0)) / 2.0
    pvh, pvb = erfa.epv00(2400000.5, mjd_utc + TT_UTC / 86400)
    Eb = pvb[0] * AU; Vb = pvb[1] * AU / 86400; Sb = (pvb[0] - pvh[0]) * AU
    return R0, Rd, Eb, Vb, Sb


def consensus(K, x1, b, w2, Eb, Vb, Sb):
    """IERS Conventions (2010) eq. 11.9 with Sun and Earth gravitational delays (eq. 11.2 form). Vectors in GCRS (m)."""
    x2 = x1 + b
    U = GM_SUN / np.linalg.norm(Eb - Sb)
    X1 = Eb + x1 - Sb; X2 = Eb + x2 - Sb
    tg = 2 * GM_SUN / C ** 3 * math.log((np.linalg.norm(X1) + K @ X1) / (np.linalg.norm(X2) + K @ X2))
    tg += 2 * GM_E / C ** 3 * math.log((np.linalg.norm(x1) + K @ x1) / (np.linalg.norm(x2) + K @ x2))
    num = tg - (K @ b) / C * (1 - 2 * U / C ** 2 - (Vb @ Vb) / (2 * C ** 2) - (Vb @ w2) / C ** 2) - (Vb @ b) / C ** 2 * (1 + (K @ Vb) / (2 * C))
    return num / (1 + K @ (Vb + w2) / C)


def chao_h(e):
    return 1 / (math.sin(e) + 0.00143 / (math.tan(e) + 0.0445))


def chao_w(e):
    return 1 / (math.sin(e) + 0.00035 / (math.tan(e) + 0.017))


def zhd(P, lat, h):
    return 0.0022768 * P / (1 - 0.00266 * math.cos(2 * lat) - 0.28e-6 * h)


def mjd_of(iso):
    y, mo, d = int(iso[:4]), int(iso[5:7]), int(iso[8:10]); hh, mm, ss = int(iso[11:13]), int(iso[14:16]), float(iso[17:])
    return erfa.cal2jd(y, mo, d)[1] + (hh + mm / 60 + ss / 3600) / 24


rows = list(csv.DictReader(open(os.path.join(H, "data/vlbi_obs_aum017_rv141.csv"))))
OUT = dict(model={}, sessions={}, baselines=[], triangles={}, notes={}); RES = []
for s, V in GROUPS.items():
    d = os.path.join(X12, s)
    SRC = source_dirs(d); ST = stations(d)
    cb = {}
    if os.path.exists(os.path.join(d, "Session/ClockBreak.nc")):
        c = nc(d, "Session/ClockBreak.nc"); cb_st = chars(c["ClockBreakStationList"])
        for n, m in zip(cb_st, c["ClockBreakEpoch"]):
            cb.setdefault(n, []).append(float(m))
    OUT["sessions"][s] = dict(sources=len(SRC), icrf3_matched=sum(1 for v in SRC.values() if v[1] != "database a priori"),
                              clock_breaks={k: v for k, v in cb.items() if k in V})
    R = [r for r in rows if r["session"] == s]
    t0 = min(mjd_of(r["utc"]) for r in R)
    cache = {}
    for r in R:
        m = mjd_of(r["utc"])
        if m not in cache:
            cache[m] = frames(m)
    for i in range(3):
        a, b_ = V[i], V[(i + 1) % 3]
        obs = []
        for r in R:
            if {r["sta1"], r["sta2"]} != {a, b_}:
                continue
            if not ("5" <= r["qcode"] <= "9") or int(r["iono_flag"]) != 0:
                continue
            sgn = 1.0 if r["sta1"] == a else -1.0  # express every delay as station a -> station b_
            obs.append(r | {"sgn": sgn})
        x1t = ST[a]["xyz"]; b0 = ST[b_]["xyz"] - ST[a]["xyz"]
        lat1, lon1, h1 = geodetic(x1t); lat2, lon2, h2 = geodetic(ST[b_]["xyz"])
        u1, u2 = up_vec(lat1, lon1), up_vec(lat2, lon2)
        nodes = np.arange(0, 1.0 + 1e-9, 0.25)
        brk = sorted([(m, n) for n in (a, b_) for m in cb.get(n, [])])

        def design(bt, variant):
            """Return (y, Jgeo, Afix, meta) for baseline vector bt (ITRF)."""
            y, Jg, A, meta = [], [], [], []
            for o in obs:
                m = mjd_of(o["utc"]); R0, Rd, Eb, Vb, Sb = cache[m]
                K = SRC[o["source"]][0]
                kt = R0 @ K
                e1 = math.asin(np.clip(kt @ u1, -1, 1)); e2 = math.asin(np.clip(kt @ u2, -1, 1))
                def tg(bv):
                    # the database delay refers to the arrival time at its own first station: evaluate in that order
                    if o["sgn"] > 0:
                        r1, bb = x1t, bv
                    else:
                        r1, bb = x1t + bv, -bv
                    return o["sgn"] * consensus(K, R0.T @ r1, R0.T @ bb, Rd.T @ (r1 + bb), Eb, Vb, Sb)
                g = tg(bt); jac = np.array([(tg(bt + dv) - g) / 1.0 for dv in np.eye(3)])
                tau_obs = o["sgn"] * (float(o["tau_full_s"]) - float(o["iono_s"]))
                ax = (-ST[b_]["ao"] * math.cos(e2) + ST[a]["ao"] * math.cos(e1)) / C
                P1 = float(o["P1_hPa"] if o["sta1"] == a else o["P2_hPa"]); P2 = float(o["P2_hPa"] if o["sta1"] == a else o["P1_hPa"])
                hyd = (zhd(P2, lat2, h2) * chao_h(e2) - zhd(P1, lat1, h1) * chao_h(e1)) / C
                geo_extra = 0.0
                if variant == "B":
                    geo_extra = o["sgn"] * (float(o["tide_db_s"]) + float(o["ocean_db_s"]) + float(o["pole_db_s"]))
                y.append(tau_obs - g - ax - hyd - geo_extra); Jg.append(jac)
                tt = m - t0
                row = [1.0, tt, tt * tt] + [1.0 * (m >= mb) for mb, _ in brk]
                for (mw, e) in ((-chao_w(e1), e1), (chao_w(e2), e2)):
                    hat = np.maximum(0, 1 - np.abs(tt - nodes) / 0.25)
                    row += list(mw * hat / C)
                A.append(row)
                meta.append(dict(utc=o["utc"], source=o["source"], el_a=math.degrees(e1), el_b=math.degrees(e2),
                                 el_a_db=float(o["el1_db"] if o["sta1"] == a else o["el2_db"]), el_b_db=float(o["el2_db"] if o["sta1"] == a else o["el1_db"]),
                                 sigma=float(o["sigma_s"]), tau_obs=tau_obs, edit_flag=int(o["edit_flag"])))
            return np.array(y), np.array(Jg), np.array(A), meta

        res_var = {}
        for variant in ("A", "B"):
            bt = b0.copy(); keep = None
            for it in range(8):
                y, Jg, A, meta = design(bt, variant)
                sig = np.array([mm["sigma"] for mm in meta]); w = 1 / np.sqrt(sig ** 2 + (30e-12) ** 2)
                if keep is None:
                    keep = np.array([mm["el_a"] > ELMIN and mm["el_b"] > ELMIN for mm in meta])
                M = np.hstack([Jg, A]); sel = keep
                x, *_ = np.linalg.lstsq(M[sel] * w[sel, None], y[sel] * w[sel], rcond=None)
                bt = bt + x[:3]
                r_ = y - M @ x
                rms = math.sqrt(np.mean(r_[keep] ** 2))
                newkeep = keep & (np.abs(r_) < 4 * rms) if it >= 2 else keep
                if np.max(np.abs(x[:3])) < 1e-4 and it >= 3 and (newkeep == keep).all():
                    break
                keep = newkeep
            y, Jg, A, meta = design(bt, variant)
            M = np.hstack([Jg, A]); x, *_ = np.linalg.lstsq(M[keep] * w[keep, None], y[keep] * w[keep], rcond=None)
            r_ = y - M @ x
            wrms = math.sqrt(np.sum((r_[keep] * w[keep]) ** 2) / np.sum(w[keep] ** 2))
            N = (M[keep] * w[keep, None]); cov = np.linalg.inv(N.T @ N)
            chi2 = np.sum((r_[keep] * w[keep]) ** 2) / (keep.sum() - M.shape[1])
            Cb = cov[:3, :3] * chi2
            L = float(np.linalg.norm(bt)); sL = float(math.sqrt(bt @ Cb @ bt) / L)
            res_var[variant] = dict(b_xyz_m=bt.tolist(), length_m=L, sigma_length_m=sL, n_used=int(keep.sum()), n_obs=len(obs),
                                    rms_ps=float(math.sqrt(np.mean(r_[keep] ** 2)) * 1e12), wrms_ps=wrms * 1e12,
                                    clock_offset_s=float(x[3]), clock_rate=float(x[4] / 86400), n_params=int(M.shape[1]))
            if variant == "A":
                for mm, rr, kk, jj in zip(meta, r_, keep, range(len(meta))):
                    clk = x[3] + x[4] * (mjd_of(mm["utc"]) - t0) + x[5] * (mjd_of(mm["utc"]) - t0) ** 2 + sum(x[6 + q] * (mjd_of(mm["utc"]) >= brk[q][0]) for q in range(len(brk)))
                    RES.append(dict(session=s, sta_a=a, sta_b=b_, utc=mm["utc"], source=mm["source"], tau_obs_s=mm["tau_obs"],
                                    tau_obs_minus_clock_s=mm["tau_obs"] - clk, resid_ps=rr * 1e12, used=int(kk), el_a=mm["el_a"], el_b=mm["el_b"],
                                    el_a_db=mm["el_a_db"], el_b_db=mm["el_b_db"]))
        Lp, sLp = opa_len(a, b_)
        OUT["baselines"].append(dict(session=s, a=a, b=b_, apriori_length_m=float(np.linalg.norm(b0)), paris_length_m=Lp, paris_sigma_m=sLp,
                                     fit=res_var, diffA_mm=(res_var["A"]["length_m"] - Lp) * 1000, diffB_mm=(res_var["B"]["length_m"] - Lp) * 1000))
        print(s, a, b_, len(obs), {v: (round(res_var[v]["length_m"], 4), round(res_var[v]["sigma_length_m"] * 1000, 1), round(res_var[v]["wrms_ps"], 1)) for v in res_var},
              "paris", Lp, "dA mm", round((res_var["A"]["length_m"] - Lp) * 1000, 1), "dB mm", round((res_var["B"]["length_m"] - Lp) * 1000, 1))

    # triangles from the three fitted vectors (each fitted on its own)
    def angles(Pos, bvec, geocentric=False):
        """Pos: vertex positions (for the local vertical), bvec[(i,j)]: vector i->j. Vertical: ellipsoid normal, or the geocentric direction."""
        ang = []
        for i in range(3):
            la, lo, _ = geodetic(Pos[i]); u = Pos[i] / np.linalg.norm(Pos[i]) if geocentric else up_vec(la, lo)
            hs = []
            for j in (1, 2):
                dd = bvec[(i, (i + j) % 3)]; hh = dd - (dd @ u) * u; hs.append(hh / np.linalg.norm(hh))
            ang.append(math.degrees(math.acos(np.clip(hs[0] @ hs[1], -1, 1))))
        return ang
    Pos = [ST[n]["xyz"] for n in V]
    tri = {}
    for variant in ("A", "B"):
        bl = {}
        for k, e in enumerate([x for x in OUT["baselines"] if x["session"] == s]):
            v = np.array(e["fit"][variant]["b_xyz_m"]); bl[(k, (k + 1) % 3)] = v; bl[((k + 1) % 3, k)] = -v
        ang = angles(Pos, bl)
        clos = bl[(0, 1)] + bl[(1, 2)] + bl[(2, 0)]
        tri[variant] = dict(angles=ang, sum=sum(ang), sum_geocentric_up=sum(angles(Pos, bl, True)), closure_m=clos.tolist(), closure_norm_mm=float(np.linalg.norm(clos) * 1000))
    PP = [opa_xyz(n) for n in V]
    bp = {}
    for k in range(3):
        bp[(k, (k + 1) % 3)] = PP[(k + 1) % 3] - PP[k]; bp[((k + 1) % 3, k)] = -bp[(k, (k + 1) % 3)]
    ap = angles(PP, bp); tri["paris"] = dict(angles=ap, sum=sum(ap), sum_geocentric_up=sum(angles(PP, bp, True)))
    OUT["triangles"][s] = dict(vertices=V, **tri)
    print(s, "triangle sums A", round(tri["A"]["sum"], 5), "B", round(tri["B"]["sum"], 5), "Paris", round(tri["paris"]["sum"], 5), "closure mm", round(tri["A"]["closure_norm_mm"], 1))

OUT["model"] = dict(delay="IERS Conventions 2010 eq. 11.9 (consensus model) with Sun and Earth gravitational delay",
                    frames="erfa.c2t06a, IERS EOP C04 (astropy IERS-B table), no celestial pole offsets",
                    sources="ICRF3 S/X (Charlot et al. 2020)", troposphere="Saastamoinen ZHD with measured pressure; Chao (1974) mapping; ZWD piecewise linear 6 h",
                    clock="quadratic per baseline + steps at database clock breaks", weights="1/sqrt(sigma^2 + (30 ps)^2), 4-RMS outlier cut",
                    not_modelled_A="solid Earth tide, ocean loading, pole tide, thermal antenna deformation, troposphere gradients, cable calibration, source structure",
                    variant_B="A + database solid Earth tide, ocean loading, pole tide delays")
json.dump(OUT, open(os.path.join(H, "data/test7_vlbi_fit.json"), "w"), indent=1)
with open(os.path.join(H, "data/vlbi_fit_residuals.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(RES[0])); w.writeheader(); w.writerows(RES)

# ---------- curves for the figures: computed delay and elevations of a few sources over 48 h ----------
CURV = {}
for s, pair in (("aum017", ("KATH12M", "YARRA12M")), ("rv141", ("HN-VLBA", "SC-VLBA"))):
    d = os.path.join(X12, s); SRC = source_dirs(d); ST = stations(d)
    e = next(x for x in OUT["baselines"] if x["session"] == s and {x["a"], x["b"]} == set(pair))
    a, b_ = e["a"], e["b"]; bt = np.array(e["fit"]["A"]["b_xyz_m"])
    R = [r for r in RES if r["session"] == s and r["sta_a"] == a and r["sta_b"] == b_ and r["used"] == 1]
    from collections import Counter
    top = [k for k, _ in Counter(r["source"] for r in R).most_common(4)]
    t0 = min(mjd_of(r["utc"]) for r in rows if r["session"] == s)
    grid = t0 + np.arange(0, 2.0 + 1e-9, 5 / 1440)
    x1t = ST[a]["xyz"]; u1 = up_vec(*geodetic(x1t)[:2]); u2 = up_vec(*geodetic(x1t + bt)[:2])
    cur = dict(a=a, b=b_, t0_mjd=t0, sources={}, obs={})
    FR = [frames(m) for m in grid]
    for src in top:
        K = SRC[src][0]; tau, e1, e2 = [], [], []
        for (R0, Rd, Eb, Vb, Sb) in FR:
            kt = R0 @ K
            e1.append(math.degrees(math.asin(kt @ u1))); e2.append(math.degrees(math.asin(kt @ u2)))
            tau.append(consensus(K, R0.T @ x1t, R0.T @ bt, Rd.T @ (x1t + bt), Eb, Vb, Sb))
        cur["sources"][src] = dict(t_h=((grid - t0) * 24).tolist(), tau_ms=(np.array(tau) * 1e3).tolist(), el_a=e1, el_b=e2)
        cur["obs"][src] = [dict(t_h=(mjd_of(r["utc"]) - t0) * 24, tau_ms=r["tau_obs_minus_clock_s"] * 1e3, el_a=r["el_a"], el_b=r["el_b"]) for r in R if r["source"] == src]
    # same source observed again one sidereal day (23 h 56 m 4 s) later, inside the session?
    rep = []
    for r1 in R:
        for r2 in R:
            dtt = (mjd_of(r2["utc"]) - mjd_of(r1["utc"])) * 86400
            if r1["source"] == r2["source"] and abs(dtt - 86164.09) < 600:
                K = SRC[r1["source"]][0]; mod = []
                for r_ in (r1, r2):
                    R0, Rd, Eb, Vb, Sb = frames(mjd_of(r_["utc"]))
                    mod.append(consensus(K, R0.T @ x1t, R0.T @ bt, Rd.T @ (x1t + bt), Eb, Vb, Sb) * 1e3)
                rep.append(dict(source=r1["source"], t1=r1["utc"], t2=r2["utc"], dt_s=dtt, tau1_ms=r1["tau_obs_minus_clock_s"] * 1e3, tau2_ms=r2["tau_obs_minus_clock_s"] * 1e3,
                                model1_ms=mod[0], model2_ms=mod[1]))
    cur["sidereal_repeats"] = rep
    CURV[s] = cur
    print(s, a, b_, "curve sources", top, "sidereal repeats in session:", len(rep))
json.dump(CURV, open(os.path.join(H, "data/vlbi_curves.json"), "w"))
