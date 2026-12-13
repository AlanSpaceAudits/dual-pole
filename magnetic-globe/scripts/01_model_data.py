"""Model side of the magnetic globe: IGRF-14 synthesis, field-line tracing, poles, magnetic equator, and the check of
the measured dip (../../data/compass.json) against IGRF-14 and the dipole formula tan I = 2 tan(lambda_m).
Coefficients: data/raw/igrf14coeffs.txt (NOAA NCEI, https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt).
Synthesis follows the IGRF definition: Schmidt semi-normalised potential, reference radius a = 6371.2 km,
WGS84 geodetic to geocentric conversion, linear time interpolation between 5-year models, SV after 2025.0.
Output: data/model.json"""
import json, math, os, datetime
import numpy as np
from scipy.optimize import brentq, minimize

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CT = os.path.dirname(HERE)
A_REF = 6371.2
WA, WB = 6378.137, 6356.7523142
NMAX = 13

# ---------------------------------------------------------------- coefficients
L = [l.split() for l in open(os.path.join(HERE, "data/raw/igrf14coeffs.txt")) if l[:2] in ("g ", "h ")]
hdr = next(l.split() for l in open(os.path.join(HERE, "data/raw/igrf14coeffs.txt")) if l.startswith("g/h"))
EPOCHS = [float(e) for e in hdr[3:-1]]
TAB = {(r[0], int(r[1]), int(r[2])): [float(v) for v in r[3:]] for r in L}


def coeffs(t):
    """g[n][m], h[n][m] at decimal year t."""
    g = np.zeros((NMAX + 1, NMAX + 1)); h = np.zeros((NMAX + 1, NMAX + 1))
    for (k, n, m), v in TAB.items():
        if t >= EPOCHS[-1]:
            val = v[len(EPOCHS) - 1] + v[-1] * (t - EPOCHS[-1])
        else:
            i = max(j for j, e in enumerate(EPOCHS) if e <= t)
            f = (t - EPOCHS[i]) / 5.0
            val = v[i] + f * (v[i + 1] - v[i])
        (g if k == "g" else h)[n, m] = val
    return g, h


def dipole_only(g, h):
    g2 = np.zeros_like(g); h2 = np.zeros_like(h)
    g2[1, 0], g2[1, 1], h2[1, 1] = g[1, 0], g[1, 1], h[1, 1]
    return g2, h2


def legendre(th):
    """Schmidt semi-normalised P[n][m](cos th) and dP/dth, th array."""
    c, s = np.cos(th), np.sin(th)
    P = np.zeros((NMAX + 1, NMAX + 1) + th.shape); dP = np.zeros_like(P)
    P[0, 0] = 1
    for n in range(1, NMAX + 1):
        if n == 1:
            P[1, 1] = s; dP[1, 1] = c
        else:
            k = math.sqrt((2 * n - 1) / (2 * n))
            P[n, n] = k * s * P[n - 1, n - 1]; dP[n, n] = k * (c * P[n - 1, n - 1] + s * dP[n - 1, n - 1])
        for m in range(0, n):
            a = math.sqrt(n * n - m * m); b = math.sqrt((n - 1) ** 2 - m * m) if n - 1 >= m else 0.0
            p2 = P[n - 2, m] if n - 2 >= m else 0.0; d2 = dP[n - 2, m] if n - 2 >= m else 0.0
            P[n, m] = ((2 * n - 1) * c * P[n - 1, m] - b * p2) / a
            dP[n, m] = ((2 * n - 1) * (c * dP[n - 1, m] - s * P[n - 1, m]) - b * d2) / a
    return P, dP


def field_sph(r, th, ph, g, h, nmax=NMAX):
    """Geocentric Br, Btheta (south), Bphi (east) in nT; r in km, th colatitude rad, ph longitude rad (arrays)."""
    r, th, ph = (np.atleast_1d(np.asarray(v, float)) for v in (r, th, ph))
    P, dP = legendre(th)
    s = np.maximum(np.sin(th), 1e-12)
    Br = np.zeros_like(r); Bt = np.zeros_like(r); Bp = np.zeros_like(r)
    for n in range(1, nmax + 1):
        f = (A_REF / r) ** (n + 2)
        for m in range(0, n + 1):
            cm, sm = np.cos(m * ph), np.sin(m * ph)
            gh = g[n, m] * cm + h[n, m] * sm
            Br += (n + 1) * f * gh * P[n, m]
            Bt += -f * gh * dP[n, m]
            Bp += f * m * (g[n, m] * sm - h[n, m] * cm) * P[n, m] / s
    return Br, Bt, Bp


def geodetic_to_geocentric(lat, alt_km):
    """Returns r (km), geocentric colatitude (rad), psi = geodetic lat - geocentric lat (rad)."""
    la = np.radians(lat)
    N = WA ** 2 / np.sqrt(WA ** 2 * np.cos(la) ** 2 + WB ** 2 * np.sin(la) ** 2)
    rho = (N + alt_km) * np.cos(la); z = (N * WB ** 2 / WA ** 2 + alt_km) * np.sin(la)
    r = np.hypot(rho, z); latc = np.arctan2(z, rho)
    return r, np.pi / 2 - latc, la - latc


def xyz_geodetic(lat, lon, alt_km, g, h):
    r, th, psi = geodetic_to_geocentric(np.asarray(lat, float), alt_km)
    Br, Bt, Bp = field_sph(r, th, np.radians(lon), g, h)
    Xc, Yc, Zc = -Bt, Bp, -Br
    return Xc * np.cos(psi) + Zc * np.sin(psi), Yc, Zc * np.cos(psi) - Xc * np.sin(psi)


def angles(X, Y, Z):
    H = np.hypot(X, Y)
    return np.degrees(np.arctan2(Z, H)), np.degrees(np.arctan2(Y, X)), np.sqrt(H * H + Z * Z), H


def decyear(d):
    d = datetime.date.fromisoformat(d)
    y0 = datetime.date(d.year, 1, 1); y1 = datetime.date(d.year + 1, 1, 1)
    return d.year + (d - y0).days / (y1 - y0).days


def geomag_pole(g, h):
    """Northern geomagnetic (dipole-axis) pole: direction -(g11, h11, g10)."""
    v = -np.array([g[1, 1], h[1, 1], g[1, 0]]); v /= np.linalg.norm(v)
    return math.degrees(math.asin(v[2])), math.degrees(math.atan2(v[1], v[0])), v


# ---------------------------------------------------------------- check: measured vs IGRF and dipole formula
CMP = json.load(open(os.path.join(CT, "data", "compass.json")))
elev = {}
for f in os.listdir(os.path.join(CT, "data/raw/intermagnet")):
    for l in open(os.path.join(CT, "data/raw/intermagnet", f)):
        if l.startswith(" Elevation"):
            elev[f[:3]] = float(l[24:69].strip() or 0)
check = []
for o in CMP:
    t = decyear(o["date"]); g, h = coeffs(t)
    X, Y, Z = xyz_geodetic([o["lat"]], [o["lon"]], elev.get(o["code"], 0) / 1000, g, h)
    Im, Dm, Fm, Hm = (float(v[0]) for v in angles(X, Y, Z))
    _, _, nv = geomag_pole(g, h)
    r, th, _ = geodetic_to_geocentric(np.array([o["lat"]]), elev.get(o["code"], 0) / 1000)
    ph = math.radians(o["lon"]); thc = float(th[0])
    rh = np.array([math.sin(thc) * math.cos(ph), math.sin(thc) * math.sin(ph), math.cos(thc)])
    lam_m = math.degrees(math.asin(float(rh @ nv)))
    Idip = math.degrees(math.atan(2 * math.tan(math.radians(lam_m))))
    check.append(dict(code=o["code"], t=round(t, 3), elev_m=elev.get(o["code"], 0), I_meas=o["I"], D_meas=o["D"], F_meas=o["F"], H_meas=o["H"],
                      I_igrf=Im, D_igrf=Dm, F_igrf=Fm, H_igrf=Hm, X_igrf=float(X[0]), Y_igrf=float(Y[0]), Z_igrf=float(Z[0]), lam_m=lam_m, I_dip=Idip,
                      dI_igrf=o["I"] - Im, dD_igrf=(o["D"] - Dm + 180) % 360 - 180, dF_igrf=o["F"] - Fm, dI_dip=o["I"] - Idip))


def stats(v):
    v = np.array(v); return dict(mean=float(v.mean()), mean_abs=float(np.abs(v).mean()), rms=float(np.sqrt((v ** 2).mean())), max_abs=float(np.abs(v).max()))


def corr(a, b):
    return float(np.corrcoef(a, b)[0, 1])


summary = dict(n=len(check),
               dI_igrf=stats([c["dI_igrf"] for c in check]), dD_igrf=stats([c["dD_igrf"] for c in check]),
               dF_igrf=stats([c["dF_igrf"] for c in check]), dF_igrf_pct=stats([100 * c["dF_igrf"] / c["F_igrf"] for c in check]),
               dI_dip=stats([c["dI_dip"] for c in check]),
               r_igrf=corr([c["I_meas"] for c in check], [c["I_igrf"] for c in check]),
               r_dip=corr([c["I_meas"] for c in check], [c["I_dip"] for c in check]),
               sign_igrf=sum((c["I_meas"] > 0) == (c["I_igrf"] > 0) for c in check),
               sign_dip=sum((c["I_meas"] > 0) == (c["I_dip"] > 0) for c in check))

# ---------------------------------------------------------------- 2026.0 model products
T = 2026.0
GF, HF = coeffs(T); GD, HD = dipole_only(GF, HF)
B0 = math.sqrt(GF[1, 0] ** 2 + GF[1, 1] ** 2 + HF[1, 1] ** 2)
gn_lat, gn_lon, NV = geomag_pole(GF, HF)


def dip_pole(lat0, lon0, g, h):
    f = lambda p: float(angles(*xyz_geodetic([p[0]], [p[1]], 0.0, g, h))[3][0])
    res = minimize(f, [lat0, lon0], method="Nelder-Mead", options=dict(xatol=1e-6, fatol=1e-4, maxiter=4000))
    la, lo = res.x; I = float(angles(*xyz_geodetic([la], [lo], 0.0, g, h))[0][0])
    return dict(lat=float(la), lon=float((lo + 180) % 360 - 180), H=float(res.fun), I=I)


poles = dict(dip_n=dip_pole(85, -140, GF, HF), dip_s=dip_pole(-64, 135, GF, HF),
             geo_n=dict(lat=gn_lat, lon=gn_lon), geo_s=dict(lat=-gn_lat, lon=(gn_lon + 360) % 360 - 180))


def mag_equator(g, h):
    pts = []
    for lon in np.arange(-180, 180.01, 2.0):
        z = lambda la: float(xyz_geodetic([la], [lon], 0.0, g, h)[2][0])
        pts.append([round(float(brentq(z, -40, 40, xtol=1e-6)), 3), float(lon)])
    return pts


# field lines: footpoints in the southern magnetic hemisphere (field points up out of the ground there),
# placed in the dipole frame at geomagnetic latitude -20..-60 and geomagnetic longitude every 45 deg; traced along B.
zg = NV; xg = np.cross([0, 0, 1], zg); xg /= np.linalg.norm(xg); yg = np.cross(zg, xg)
foot = []
for lm in (-20, -30, -40, -50, -60):
    for lg in range(0, 360, 45):
        a, b = math.radians(lm), math.radians(lg)
        u = math.cos(a) * math.cos(b) * xg + math.cos(a) * math.sin(b) * yg + math.sin(a) * zg
        foot.append((lm, lg, u / np.linalg.norm(u)))


def bcart(P, g, h):
    r = np.linalg.norm(P, axis=1); th = np.arccos(np.clip(P[:, 2] / r, -1, 1)); ph = np.arctan2(P[:, 1], P[:, 0])
    Br, Bt, Bp = field_sph(r * A_REF, th, ph, g, h)
    st, ct, sp, cp = np.sin(th), np.cos(th), np.sin(ph), np.cos(ph)
    rh = np.stack([st * cp, st * sp, ct], 1); th_ = np.stack([ct * cp, ct * sp, -st], 1); ph_ = np.stack([-sp, cp, np.zeros_like(sp)], 1)
    return Br[:, None] * rh + Bt[:, None] * th_ + Bp[:, None] * ph_


def trace_raw(P0, g, h, sign=None, step=0.01, maxn=6000, rmax=12.0):
    """Trace from points P0 (units of a) along +B (sign +1) or -B (-1) per line until r < 1 or r > rmax."""
    P = np.array(P0, float); lines = [[p.copy()] for p in P]; alive = np.ones(len(P), bool)
    sg = np.ones(len(P)) if sign is None else np.asarray(sign, float)
    def d(Q):
        B = bcart(Q, g, h) * sg[idx][:, None]; return B / np.linalg.norm(B, axis=1)[:, None]
    for _ in range(maxn):
        if not alive.any():
            break
        idx = np.where(alive)[0]; Q = P[idx]
        ds = step * np.linalg.norm(Q, axis=1)[:, None]
        k1 = d(Q); k2 = d(Q + ds / 2 * k1); k3 = d(Q + ds / 2 * k2); k4 = d(Q + ds * k3)
        Qn = Q + ds / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        rn = np.linalg.norm(Qn, axis=1)
        for j, i in enumerate(idx):
            if rn[j] < 1.0:  # back at the surface: end on r = 1
                q0, q1 = Q[j], Qn[j]; r0 = np.linalg.norm(q0); f = (r0 - 1) / max(r0 - rn[j], 1e-12)
                lines[i].append(q0 + f * (q1 - q0)); alive[i] = False
            elif rn[j] > rmax:
                alive[i] = False
            else:
                lines[i].append(Qn[j].copy())
        P[idx] = Qn
    return lines


def trace(g, h):
    lines = trace_raw([f[2] * 1.0005 for f in foot], g, h)
    out = []
    for (lm, lg, _), ln in zip(foot, lines):
        ln = np.array(ln); keep = [0]
        for k in range(1, len(ln) - 1):
            if np.linalg.norm(ln[k] - ln[keep[-1]]) > 0.025:
                keep.append(k)
        keep.append(len(ln) - 1)
        out.append(dict(lm=lm, lg=lg, closed=bool(abs(np.linalg.norm(ln[-1]) - 1) < 1e-3), rmax=float(np.linalg.norm(ln, axis=1).max()),
                        p=np.round(ln[keep], 4).tolist()))
    return out


lines_full = trace(GF, HF); lines_dip = trace(GD, HD)

# conjugate points of the observatories (IGRF-14, 2026.0): follow the field line from each observatory to where it
# meets the ground in the other hemisphere (along +B from the south, along -B from the north)
def ecef_unit(lat, lon):
    la, lo = math.radians(lat), math.radians(lon); return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])


def azimuth(lat1, lon1, lat2, lon2):
    p1, p2, dl = math.radians(lat1), math.radians(lat2), math.radians(lon2 - lon1)
    return math.degrees(math.atan2(math.sin(dl) * math.cos(p2), math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)))


starts, sgn = [], []
for o in CMP:
    r, th, _ = geodetic_to_geocentric(np.array([o["lat"]]), elev.get(o["code"], 0) / 1000)
    thc, ph = float(th[0]), math.radians(o["lon"])
    starts.append(np.array([math.sin(thc) * math.cos(ph), math.sin(thc) * math.sin(ph), math.cos(thc)]) * 1.0005)
    sgn.append(1.0 if o["I"] < 0 else -1.0)
cl = trace_raw(starts, GF, HF, sgn, maxn=20000, rmax=25.0)
conj = []
for o, ln in zip(CMP, cl):
    ln = np.array(ln); end = ln[-1]; rmx = float(np.linalg.norm(ln, axis=1).max())
    if abs(np.linalg.norm(end) - 1) > 1e-3:
        conj.append(dict(code=o["code"], found=False, rmax=rmx)); continue
    la = math.degrees(math.asin(end[2] / np.linalg.norm(end))); lo = math.degrees(math.atan2(end[1], end[0]))
    az = azimuth(o["lat"], o["lon"], la, lo)
    end_dir = o["D"] if o["I"] < 0 else o["D"] + 180  # the needle end that points along the field line's path
    conj.append(dict(code=o["code"], found=True, lat=la, lon=lo, rmax=rmx, az_globe=az,
                     dang_globe=(end_dir - az + 180) % 360 - 180))

# surface dip grid (for colouring the globe): I on a 3-deg grid, full IGRF 2026.0
glat = np.arange(-90, 90.01, 3.0); glon = np.arange(-180, 180.01, 3.0)
LA, LO = np.meshgrid(glat, glon, indexing="ij")
Ig = angles(*xyz_geodetic(LA.ravel(), LO.ravel(), 0.0, GF, HF))[0].reshape(LA.shape)
Igd = angles(*xyz_geodetic(LA.ravel(), LO.ravel(), 0.0, GD, HD))[0].reshape(LA.shape)

out = dict(epoch=T, B0=B0, g10=GF[1, 0], g11=GF[1, 1], h11=HF[1, 1], coeff_epochs=[EPOCHS[-1]], poles=poles,
           poles_dip=dict(geo_n=poles["geo_n"], geo_s=poles["geo_s"]),
           equator_full=mag_equator(GF, HF), equator_dip=mag_equator(GD, HD),
           lines_full=lines_full, conj=conj, lines_dip=lines_dip, check=check, summary=summary,
           grid=dict(lat0=-90, lon0=-180, step=3, nlat=len(glat), nlon=len(glon),
                     I_full=np.round(Ig, 1).ravel().tolist(), I_dip=np.round(Igd, 1).ravel().tolist()))
json.dump(out, open(os.path.join(HERE, "data", "model.json"), "w"))

print(f"IGRF-14 at {T}: g10 {GF[1,0]:.2f} g11 {GF[1,1]:.2f} h11 {HF[1,1]:.2f}  B0 {B0:.1f} nT")
print("poles", json.dumps({k: {q: round(w, 2) for q, w in v.items()} for k, v in poles.items()}))
print("lines full closed", sum(l["closed"] for l in lines_full), "/", len(lines_full), "max r", round(max(l["rmax"] for l in lines_full), 2),
      "| dipole closed", sum(l["closed"] for l in lines_dip), "/", len(lines_dip))
print(f"{'code':5}{'t':>9}{'I_meas':>9}{'I_igrf':>9}{'dI':>7}{'I_dip':>8}{'dI':>7}{'D_meas':>9}{'D_igrf':>9}{'dD':>7}{'F_meas':>8}{'F_igrf':>8}{'dF':>6}")
for c in check:
    print(f"{c['code']:5}{c['t']:9.3f}{c['I_meas']:9.2f}{c['I_igrf']:9.2f}{c['dI_igrf']:7.2f}{c['I_dip']:8.2f}{c['dI_dip']:7.2f}"
          f"{c['D_meas']:9.2f}{c['D_igrf']:9.2f}{c['dD_igrf']:7.2f}{c['F_meas']:8.0f}{c['F_igrf']:8.0f}{c['dF_igrf']:6.0f}")
print(json.dumps(summary, indent=1))
for c in conj:
    print(c["code"], {k: round(v, 2) if isinstance(v, float) else v for k, v in c.items() if k != "code"})
