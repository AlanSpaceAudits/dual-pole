"""Stripe 82 drift-scan test: star sky positions, shape trends vs declination, filter-to-filter offsets, scan rates,
and the predictions of the two divergence models. Writes data/derived/results.json, stars_pos.csv, matches.csv."""
import json, os, sys
import numpy as np
import pandas as pd
from astropy.io import fits
from astropy.time import Time
import astropy.units as u

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
DER = f"{ROOT}/data/derived"
RAW = f"{ROOT}/data/raw"
sys.path.insert(0, os.path.join(ROOT, "..", "doris_sim", "scripts"))
from presenter_proj import proj  # noqa: E402

PIX = 0.396
SID = 360.98564736629 / 86400.0      # deg of turn per second (the sky's turn, sidereal rate)
APO_LON, APO_LAT = -105.8203, 32.7803  # Apache Point Observatory (Gunn et al. 2006)
BANDS = "riuzg"                      # order the stars cross the camera rows
DRIFT = 0.25                         # gallery drifting-sky rule: deg of declination per degree turned
MI15 = 15 * 1.609344 / 111.195       # 15 statute miles as degrees of latitude
rng = np.random.default_rng(82)

stars = pd.read_csv(f"{DER}/stars.csv")
frames = pd.read_csv(f"{DER}/frames.csv")


# ------------------------------------------------------------------ asTrans: pixel -> (mu, nu) -> (RA, Dec)
TR = {}


def trans(run):
    if run not in TR:
        h = fits.open(f"{RAW}/astrom/asTrans-{run:06d}.fit")
        H = h[0].header
        cams = [int(c) for c in H["CAMCOLS"].split()]
        flt = H["FILTERS"].split()
        tab = {}
        for i, (c, b) in enumerate([(c, b) for c in cams for b in flt]):
            tab[(c, b)] = pd.DataFrame({k: np.array(h[1 + i].data[k]).astype(float) for k in h[1 + i].data.columns.names}).astype({"field": int}).set_index("field")
        TR[run] = (float(H["NODE"]), float(H["INCL"]), tab)
    return TR[run]


def pix2sky(run, cc, band, fld, row, col):
    node, incl, tab = trans(run)
    t = tab[(cc, band)].loc[fld]
    rowm = row + t.dRow0 + t.dRow1 * col + t.dRow2 * col ** 2 + t.dRow3 * col ** 3
    colm = col + t.dCol0 + t.dCol1 * col + t.dCol2 * col ** 2 + t.dCol3 * col ** 3
    mu = t.a + t.b * rowm + t.c * colm
    nu = t.d + t.e * rowm + t.f * colm
    m, n, i = np.radians(mu - node), np.radians(nu), np.radians(incl)
    x, y1, z1 = np.cos(m) * np.cos(n), np.sin(m) * np.cos(n), np.sin(n)
    y, z = y1 * np.cos(i) - z1 * np.sin(i), y1 * np.sin(i) + z1 * np.cos(i)
    ra = (np.degrees(np.arctan2(y, x)) + node) % 360
    return ra, np.degrees(np.arcsin(z)), mu, nu


# ------------------------------------------------------------------ frames: date, hour angle, ground point of the stars
fr = frames.copy()
t = Time(fr.tai.values / 86400.0, format="mjd", scale="tai")
fr["utc"] = t.utc.iso
gmst = t.sidereal_time("mean", "greenwich").deg
fr["ha"] = ((gmst + APO_LON - fr.ra_bore + 180) % 360) - 180          # local hour angle of the boresight, deg (+ = west)
fr["sub_lon"] = ((fr.ra_bore - gmst + 180) % 360) - 180               # longitude of the ground point under the boresight
fr.to_csv(f"{DER}/frames_meta.csv", index=False)
FR = fr.set_index(["run", "field", "camcol", "band"])

# ------------------------------------------------------------------ stars: sky position, crossing time, point-like flag
s = stars.copy()
ra, dec, mu, nu = [], [], [], []
for (run, cc, band, fld), g in s.groupby(["run", "camcol", "band", "field"]):
    r_, d_, m_, n_ = pix2sky(run, cc, band, fld, g.y.values, g.x.values)
    ra.append(pd.Series(r_, g.index)); dec.append(pd.Series(d_, g.index)); mu.append(pd.Series(m_, g.index)); nu.append(pd.Series(n_, g.index))
s["ra"], s["dec"], s["mu"], s["nu"] = pd.concat(ra), pd.concat(dec), pd.concat(mu), pd.concat(nu)
s["T"] = s.cxx + s.cyy
key = list(zip(s.run, s.field, s.camcol, s.band))
s["t"] = FR.loc[key, "tai"].values + s.y.values * FR.loc[key, "c_obs"].values / 1e6   # read-out time of the star's row
s["ha"] = FR.loc[key, "ha"].values
s["sub_lon"] = FR.loc[key, "sub_lon"].values


def stellar_locus(g):
    """Point-like: within +-20 % of the modal size of bright sources in the frame."""
    b = g[g.snr > 40]
    if len(b) < 10:
        return pd.Series(False, g.index)
    h, e = np.histogram(np.log(b["T"]), bins=np.arange(np.log(b["T"]).min(), np.log(b["T"]).max() + 0.05, 0.05))
    mode = np.exp(e[np.argmax(h)] + 0.025)
    return (g.snr > 40) & (g["T"] / mode > 0.8) & (g["T"] / mode < 1.25)


s["point"] = s.groupby(["run", "field", "camcol", "band"], group_keys=False).apply(stellar_locus)
s.to_csv(f"{DER}/stars_pos.csv", index=False)

# ------------------------------------------------------------------ crossing times and turn angles
c_obs = frames.c_obs.median() / 1e6
t_cross = 2048 * c_obs                       # seconds for a star to cross one CCD
turn_cross = t_cross * SID                   # degrees turned during one crossing
R = dict(t_cross=t_cross, turn_cross=turn_cross, c_obs=c_obs, pix=PIX, sid_rate_arcsec=SID * 3600)


def boot(x, fn=np.median, n=1000):
    x = np.asarray(x)
    if len(x) < 3:
        return float("nan")
    return float(np.std([fn(rng.choice(x, len(x))) for _ in range(n)]))


# ------------------------------------------------------------------ shapes vs declination (r band, point-like)
P = s[(s.band == "r") & s.point].copy()
rows = []
for (run, fld, cc), g in P.groupby(["run", "field", "camcol"]):
    m = FR.loc[(run, fld, cc, "r")]
    rows.append(dict(run=int(run), field=int(fld), camcol=int(cc), n=len(g), dec=float(g.dec.median()), ra=float(g.ra.median()),
                     e=float(g.e.median()), e_err=boot(g.e), fa=float(g.fwhm_along.median()), fa_err=boot(g.fwhm_along),
                     fx=float(g.fwhm_across.median()), fx_err=boot(g.fwhm_across),
                     pa_abs=float(np.median(np.abs(g.pa))), frac_cross=float(np.mean(np.abs(g.pa) > 45)),
                     utc=m.utc[:16], ha=float(m.ha), sub_lon=float(m.sub_lon)))
shp = pd.DataFrame(rows)
# cross-scan smear upper limit per frame column: quadrature excess over the narrowest camcol of the same field
shp["fx_min"] = shp.groupby(["run", "field"]).fx.transform("min")
shp["Lx_arcsec"] = np.sqrt(12 * np.clip((shp.fx / 2.3548) ** 2 - (shp.fx_min / 2.3548) ** 2, 0, None))
shp["fa_min"] = shp.groupby(["run", "field"]).fa.transform("min")
shp["La_arcsec"] = np.sqrt(12 * np.clip((shp.fa / 2.3548) ** 2 - (shp.fa_min / 2.3548) ** 2, 0, None))
shp.to_csv(f"{DER}/shape_by_frame.csv", index=False)
R["n_point_r"] = int(len(P))
R["n_frames"] = int(len(frames))
R["n_sources"] = int(len(stars))
# linear trend of elongation and cross-scan FWHM with |dec| and with dec, per-star fit with bootstrap errors
def lin(x, y):
    A = np.c_[np.ones_like(x), x]
    co = np.linalg.lstsq(A, y, rcond=None)[0]
    bs = []
    for _ in range(300):
        k = rng.integers(0, len(x), len(x))
        bs.append(np.linalg.lstsq(A[k], y[k], rcond=None)[0])
    return [float(co[0]), float(co[1])], [float(v) for v in np.std(bs, axis=0)]
R["trend_e_absdec"] = lin(np.abs(P.dec.values), P.e.values)
R["trend_e_dec"] = lin(P.dec.values, P.e.values)
R["trend_fx_absdec"] = lin(np.abs(P.dec.values), P.fwhm_across.values)
R["trend_fa_absdec"] = lin(np.abs(P.dec.values), P.fwhm_along.values)
R["median_e"] = float(P.e.median()); R["median_pa_abs"] = float(np.median(np.abs(P.pa)))
R["frac_pa_cross"] = float(np.mean(np.abs(P.pa) > 45))
R["median_e_cross"] = float(P[np.abs(P.pa) > 45].e.median())
# cross-scan elongation component: e projected on the cross-scan axis (positive = longer across the scan)
P["e_cross"] = (P.cxx - P.cyy) / (P.cxx + P.cyy)
R["trend_ecross_absdec"] = lin(np.abs(P.dec.values), P.e_cross.values)
R["median_ecross"] = float(P.e_cross.median())
# by camcol (all runs) and by dec bin
bc = []
for cc, g in P.groupby("camcol"):
    bc.append(dict(camcol=int(cc), n=len(g), dec_lo=float(g.dec.quantile(0.02)), dec_hi=float(g.dec.quantile(0.98)), e=float(g.e.median()), e_err=boot(g.e),
                   ex=float(g.e_cross.median()), ex_err=boot(g.e_cross), fa=float(g.fwhm_along.median()), fx=float(g.fwhm_across.median())))
R["by_camcol"] = bc
P.to_csv(f"{DER}/point_r.csv", index=False)

# ------------------------------------------------------------------ filter-to-filter matching (five-filter fields)
match_rows, offs = [], []
for (run, fld), gf in s[s.snr > 15].groupby(["run", "field"]):
    if set(gf.band) != set(BANDS):
        continue
    for cc in range(1, 7):
        r0 = gf[(gf.camcol == cc) & (gf.band == "r")]
        for b in "iuzg":
            b0 = gf[(gf.camcol == cc) & (gf.band == b)]
            if len(r0) < 5 or len(b0) < 5:
                continue
            # full-frame search for the common offset: every pair, 4 px bins
            dx = (b0.x.values[None, :] - r0.x.values[:, None]).ravel()
            dy = (b0.y.values[None, :] - r0.y.values[:, None]).ravel()
            H, xe, ye = np.histogram2d(dx, dy, bins=[np.arange(-2048, 2049, 4), np.arange(-1361, 1362, 4)])
            i, j = np.unravel_index(np.argmax(H), H.shape)
            ox, oy = xe[i] + 2, ye[j] + 2
            sel = (np.abs(dx - ox) < 6) & (np.abs(dy - oy) < 6)
            ox, oy = np.median(dx[sel]), np.median(dy[sel])
            peak2 = np.sort(H.ravel())[-2]
            offs.append(dict(run=int(run), field=int(fld), camcol=cc, band=b, ox=float(ox), oy=float(oy), peak=int(H.max()), second=int(peak2)))
            for _, a in r0.iterrows():
                d = np.hypot(b0.x.values - a.x - ox, b0.y.values - a.y - oy)
                k = np.argmin(d)
                if d[k] < 2.5:
                    bb = b0.iloc[k]
                    match_rows.append(dict(run=int(run), field=int(fld), camcol=cc, band=b, x_r=a.x, y_r=a.y, x_b=bb.x, y_b=bb.y,
                                           dx=bb.x - a.x, dy=bb.y - a.y, t_r=a.t, t_b=bb.t, dt=bb.t - a.t, dec=a.dec, ra=a.ra, snr=min(a.snr, bb.snr)))
M = pd.DataFrame(match_rows)
M.to_csv(f"{DER}/matches.csv", index=False)
OFF = pd.DataFrame(offs)
OFF.to_csv(f"{DER}/filter_offsets.csv", index=False)

# r -> g (first and last filter): cross-scan offset vs column within each CCD and per camcol across fields/nights
G = M[M.band == "g"].copy()
fits_rg = []
for (run, fld, cc), g in G.groupby(["run", "field", "camcol"]):
    g = g[np.abs(g.dx - g.dx.median()) < 1.0]
    xx = (g.x_r.values - 1024) / 1024.0
    (A, B), (eA, eB) = lin(xx, g.dx.values)
    fits_rg.append(dict(run=int(run), field=int(fld), camcol=int(cc), n=len(g), dec=float(g.dec.median()), dx_med=float(g.dx.median()),
                        A=A, B=B, eA=eA, eB=eB, rms=float(np.std(g.dx - (A + B * xx))), dt_med=float(g.dt.median()), dt_err=boot(g.dt),
                        dt_rms=float(g.dt.std())))
FRG = pd.DataFrame(fits_rg)
FRG.to_csv(f"{DER}/rg_fits.csv", index=False)
dt_rg = float(G.dt.median())
R["dt_rg"] = dt_rg
R["turn_rg"] = dt_rg * SID
# camera row order timing (median per band, relative to r)
R["dt_bands"] = {b: float(M[M.band == b].dt.median()) for b in "iuzg"}
R["n_match_rg"] = int(len(G))
R["n_match_all"] = int(len(M))
R["offset_peaks"] = dict(min_peak=int(OFF.peak.min()), max_second=int(OFF.second.max()))
# spread of the per-camcol offsets between fields and nights
spread = []
for cc, g in FRG.groupby("camcol"):
    spread.append(dict(camcol=int(cc), A_mean=float(g.A.mean()), A_sd=float(g.A.std()), B_mean=float(g.B.mean()), B_sd=float(g.B.std()),
                       dt_mean=float(g.dt_med.mean()), dt_sd=float(g.dt_med.std()), dec=float(g.dec.mean()), n=int(g.n.sum())))
R["rg_by_camcol"] = spread
# measured relative divergence per degree turned: B is half the column-span change (px) between x=-1024 and x=0
# d(dx)/d(col) = B/1024 px/px = arcsec/arcsec; relative divergence over the r->g turn = d(ddec)/d(dec)
FRG["slope"] = FRG.B / 1024.0
FRG["eslope"] = FRG.eB / 1024.0
w = 1 / FRG.eslope ** 2
R["rg_slope_wmean"] = float(np.sum(w * FRG.slope) / np.sum(w))
R["rg_slope_werr"] = float(np.sqrt(1 / np.sum(w)))
R["rg_slope_sd"] = float(FRG.slope.std())
R["div_per_deg_meas"] = R["rg_slope_wmean"] / R["turn_rg"]
R["div_per_deg_err"] = max(R["rg_slope_werr"], R["rg_slope_sd"] / np.sqrt(len(FRG))) / R["turn_rg"]
# camcol-to-camcol: A vs dec across the 6 columns (hardware offsets plus any divergence)
(A0, A1), (eA0, eA1) = lin(FRG.dec.values, FRG.A.values)
R["A_vs_dec"] = [A0, A1, eA0, eA1]
R["dx_rms_star"] = float(np.median(FRG.rms))

# ------------------------------------------------------------------ whole-run scan rate and declination of each camcol from asTrans
runs_rate = []
for run in sorted(frames.run.unique()):
    node, incl, tab = trans(run)
    for cc in (1, 6):
        tb = tab[(cc, "r")]
        tt = (tb.mjd.values - tb.mjd.values[0]) * 86400
        col = 1024.0
        mu_ = tb.a.values + tb.c.values * col
        mu_ = np.unwrap(np.radians(mu_)) * 180 / np.pi
        nu_ = tb.d.values + tb.f.values * col
        k = np.isfinite(mu_) & np.isfinite(tt)
        pm = np.polyfit(tt[k], mu_[k], 1)
        pn = np.polyfit(tt[k] / 3600, nu_[k] * 3600, 1)
        runs_rate.append(dict(run=int(run), camcol=cc, nfield=int(k.sum()), hours=float(tt[k].max() / 3600), rate_arcsec_s=float(pm[0] * 3600),
                              mu_resid_rms=float(np.std(mu_[k] - np.polyval(pm, tt[k])) * 3600),
                              nu_mean_deg=float(nu_[k].mean()), nu_slope_arcsec_h=float(pn[0]), nu_rms_arcsec=float(np.std(nu_[k] * 3600 - np.polyval(pn, tt[k] / 3600)))))
RR = pd.DataFrame(runs_rate)
RR.to_csv(f"{DER}/run_rates.csv", index=False)
R["run_rates"] = runs_rate


# ------------------------------------------------------------------ model predictions
def gap_km(lon):
    xn, yn = proj(MI15, lon); xs, ys = proj(-MI15, lon)
    return float(np.hypot(xn - xs, yn - ys))


def rel_rate(lon, h=0.5):
    """d ln(gap)/d(degree turned west) on the presenter's sheet, 15 mi N and 15 mi S ground points."""
    return (gap_km(lon - h) - gap_km(lon + h)) / (2 * h) / gap_km(lon)


lons = np.arange(-180, 180.01, 1.0)
R["sheet_curve"] = [dict(lon=float(l), gap_km=gap_km(l), rel=rel_rate(l)) for l in lons]
run_meta = []
for run, g in fr.groupby("run"):
    g0 = g.iloc[0]
    sub = float(g.sub_lon.median())
    k = rel_rate(sub)
    run_meta.append(dict(run=int(run), utc=g.utc.min()[:16], utc_end=g.utc.max()[:16], ha=float(g.ha.median()), sub_lon=sub, alt=float(g.alt.median()),
                         strip=("N" if trans(run)[2][(1, "r")].d.iloc[0] > -1.15 else "S"), fields=sorted(int(f) for f in g.field.unique()),
                         bands="".join(b for b in BANDS if b in set(g.band)), ra_bore=sorted(float(round(x, 2)) for x in g.groupby("field").ra_bore.first()),
                         rel_rate=k))
R["runs"] = run_meta
R["rel_rate_at"] = {str(l): rel_rate(l) for l in (-150, -130, -105.8, -90, -60, -30, -10, 10, 30, 60, 90)}
R["gap_at"] = {str(l): gap_km(l) for l in (-150, -130, -105.8, -90, -60, -30, -10, 0, 10, 30, 60, 90)}
# gallery model: every star moves 0.25 deg per degree turned away from the equator (sign by hemisphere)
R["gal_cross_px"] = DRIFT * turn_cross * 3600 / PIX
R["gal_rg_px"] = DRIFT * R["turn_rg"] * 3600 / PIX
R["gal_nu_slope_arcsec_h"] = DRIFT * 15.041 * 3600
# Dave / presenter sheet: dec(t) = dec0 * gap(lon(t)) / gap(lon0): d(dec)/d(turn) = dec * rel_rate(lon)
for rm in run_meta:
    k = rm["rel_rate"]
    rm["dave_cross_px_125"] = 1.25 * k * turn_cross * 3600 / PIX
    rm["dave_rg_px_125"] = 1.25 * k * R["turn_rg"] * 3600 / PIX
    rm["dave_rg_slope"] = k * R["turn_rg"]
    rm["dave_nu_slope_arcsec_h_115"] = 1.15 * k * 15.041 * 3600
kmax = max(abs(c["rel"]) for c in R["sheet_curve"] if 5 <= abs(c["lon"]) <= 175)
R["rel_rate_max"] = kmax
R["sheet_lon_max"] = [c["lon"] for c in R["sheet_curve"] if abs(c["rel"]) == kmax][0]


def elong_line(sig_px, L_px):
    """Elongation 1 - b/a of a Gaussian PSF (sigma) drawn out along a straight line of length L."""
    return 1 - sig_px / np.sqrt(sig_px ** 2 + L_px ** 2 / 12.0)


R["sig_px_median"] = float(np.sqrt(np.median(P.cxx)))
json.dump(R, open(f"{DER}/results.json", "w"), indent=1, default=float)
print(json.dumps({k: v for k, v in R.items() if k not in ("sheet_curve",)}, indent=1, default=float)[:6000])

# ------------------------------------------------------------------ r -> g time vs declination: per-field level + common quadratic term
G = M[M.band == "g"].copy()
G = G[np.abs(G.dt - G.groupby(["run", "field", "camcol"]).dt.transform("median")) < 0.3]
keys = sorted(set(zip(G.run, G.field)))
X = np.zeros((len(G), len(keys) + 2))
for i, kk in enumerate(keys):
    X[:, i] = ((G.run == kk[0]) & (G.field == kk[1])).values
d_rad = np.radians(G.dec.values)
X[:, -2] = d_rad ** 2 / 2
X[:, -1] = d_rad
co = np.linalg.lstsq(X, G.dt.values, rcond=None)[0]
bs = []
for _ in range(300):
    k = rng.integers(0, len(G), len(G))
    bs.append(np.linalg.lstsq(X[k], G.dt.values[k], rcond=None)[0][-2:])
bs = np.array(bs)
R["dt_quad"] = dict(q=float(co[-2]), q_err=float(bs[:, 0].std()), lin=float(co[-1]), lin_err=float(bs[:, 1].std()), q_expected=float(np.mean(co[:-2])),
                    levels={f"{a}-{b}": float(c) for (a, b), c in zip(keys, co[:-2])})
# north-edge minus south-edge time (camcol 6 minus camcol 1), per field
ns = []
for (run, fld), g in FRG.groupby(["run", "field"]):
    a6, a1 = g[g.camcol == 6].iloc[0], g[g.camcol == 1].iloc[0]
    ns.append(dict(run=int(run), field=int(fld), d=float(a6.dt_med - a1.dt_med), e=float(np.hypot(a6.dt_err, a1.dt_err))))
R["dt_north_minus_south"] = ns

# ------------------------------------------------------------------ predicted elongation from real stars: each star's own moments plus the model smear
def e_from(cxx, cyy, cxy):
    tr, det = cxx + cyy, cxx * cyy - cxy ** 2
    disc = np.sqrt(np.clip(tr ** 2 / 4 - det, 0, None))
    return 1 - np.sqrt((tr / 2 - disc) / (tr / 2 + disc))


P["L_dave"] = [abs(dd) * next(r for r in run_meta if r["run"] == rn)["rel_rate"] * turn_cross * 3600 / PIX for dd, rn in zip(P.dec, P.run)]
P["e_dave"] = e_from(P.cxx + P.L_dave ** 2 / 12, P.cyy, P.cxy)
P["e_gal"] = e_from(P.cxx + R["gal_cross_px"] ** 2 / 12, P.cyy, P.cxy)
P.to_csv(f"{DER}/point_r.csv", index=False)
pe = []
for (run, fld, cc), g in P.groupby(["run", "field", "camcol"]):
    pe.append(dict(run=int(run), field=int(fld), camcol=int(cc), dec=float(g.dec.median()), e=float(g.e.median()), e_dave=float(g.e_dave.median()),
                   e_gal=float(g.e_gal.median()), L_dave=float(g.L_dave.median())))
pd.DataFrame(pe).to_csv(f"{DER}/pred_elong.csv", index=False)
R["pred_e_dave_edge"] = float(P[np.abs(P.dec) > 0.9].e_dave.median())
R["pred_e_gal"] = float(P.e_gal.median())
R["meas_e_edge"] = float(P[np.abs(P.dec) > 0.9].e.median())
R["meas_e_center"] = float(P[np.abs(P.dec) < 0.35].e.median())
R["kappa_meas"] = R["A_vs_dec"][1] * PIX / 3600 / R["turn_rg"]
R["kappa_meas_err"] = R["A_vs_dec"][3] * PIX / 3600 / R["turn_rg"]
json.dump(R, open(f"{DER}/results.json", "w"), indent=1, default=float)
print("dt_quad", R["dt_quad"], "ns", ns, R["pred_e_dave_edge"], R["pred_e_gal"], R["meas_e_edge"], R["meas_e_center"])
