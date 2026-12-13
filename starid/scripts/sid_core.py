"""Star identification core: Yale Bright Star Catalogue, apparent places, lens rules, triangle matching, least-squares fit.

Frames: equatorial of date (x to the equinox, z to the north celestial pole); horizon frame (x east, y north, z zenith);
camera frame (x right, y down, z along the lens axis)."""
import csv, math, os
import numpy as np
import erfa
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
BSC = os.environ.get("BSC_CSV", "bsc5_v55.csv")
D2R = math.pi / 180

NAMES = {"Alp Eri": "Achernar", "Alp Car": "Canopus", "Alp1 Cru": "Acrux", "Bet Cru": "Mimosa", "Gam Cru": "Gacrux",
         "Del Cru": "Imai", "Alp UMi": "Polaris", "Bet UMi": "Kochab", "Gam UMi": "Pherkad", "Alp CMa": "Sirius",
         "Bet CMa": "Mirzam", "Del CMa": "Wezen", "Eps CMa": "Adhara", "Eta CMa": "Aludra", "Alp1 Cen": "Rigil Kentaurus",
         "Bet Cen": "Hadar", "The Cen": "Menkent", "Alp Lyr": "Vega", "Alp Boo": "Arcturus", "Alp Aur": "Capella",
         "Bet Aur": "Menkalinan", "Bet Ori": "Rigel", "Alp Ori": "Betelgeuse", "Gam Ori": "Bellatrix", "Eps Ori": "Alnilam",
         "Zet Ori": "Alnitak", "Del Ori": "Mintaka", "Kap Ori": "Saiph", "Alp CMi": "Procyon", "Alp Aql": "Altair",
         "Alp Tau": "Aldebaran", "Bet Tau": "Elnath", "Eta Tau": "Alcyone", "Alp Sco": "Antares", "Lam Sco": "Shaula",
         "The Sco": "Sargas", "Eps Sco": "Larawag", "Del Sco": "Dschubba", "Bet1 Sco": "Acrab", "Sig Sco": "Alniyat",
         "Alp Vir": "Spica", "Bet Gem": "Pollux", "Alp Gem": "Castor", "Gam Gem": "Alhena", "Alp PsA": "Fomalhaut",
         "Alp Cyg": "Deneb", "Gam Cyg": "Sadr", "Eps Cyg": "Aljanah", "Alp Leo": "Regulus", "Bet Leo": "Denebola",
         "Gam1 Leo": "Algieba", "Alp Gru": "Alnair", "Bet Gru": "Tiaki", "Alp Pav": "Peacock", "Bet Car": "Miaplacidus",
         "Eps Car": "Avior", "Iot Car": "Aspidiske", "Alp TrA": "Atria", "Lam Vel": "Suhail", "Gam2 Vel": "Regor",
         "Del Vel": "Alsephina", "Zet Pup": "Naos", "Alp Col": "Phact", "Alp Phe": "Ankaa", "Alp UMa": "Dubhe",
         "Bet UMa": "Merak", "Gam UMa": "Phecda", "Del UMa": "Megrez", "Eps UMa": "Alioth", "Zet UMa": "Mizar",
         "Eta UMa": "Alkaid", "Alp Cas": "Schedar", "Bet Cas": "Caph", "Gam Cas": "Navi", "Alp Cep": "Alderamin",
         "Alp Dra": "Thuban", "Gam Dra": "Eltanin", "Alp And": "Alpheratz", "Bet And": "Mirach", "Gam1 And": "Almach",
         "Alp Per": "Mirfak", "Bet Per": "Algol", "Alp Ari": "Hamal", "Bet Ari": "Sheratan", "Alp Peg": "Markab",
         "Bet Peg": "Scheat", "Gam Peg": "Algenib", "Eps Peg": "Enif", "Alp Oph": "Rasalhague", "Eta Oph": "Sabik",
         "Alp Ser": "Unukalhai", "Alp CrB": "Alphecca", "Bet Lib": "Zubeneschamali", "Alp2 Lib": "Zubenelgenubi",
         "Alp Hya": "Alphard", "Gam Crv": "Gienah", "Bet Crv": "Kraz", "Alp Cet": "Menkar", "Bet Cet": "Diphda",
         "Alp Aqr": "Sadalmelik", "Bet Aqr": "Sadalsuud", "Del Cap": "Deneb Algedi", "Eps Sgr": "Kaus Australis",
         "Sig Sgr": "Nunki", "Zet Sgr": "Ascella", "Del Sgr": "Kaus Media", "Lam Sgr": "Kaus Borealis",
         "Alp Lep": "Arneb", "Bet Lep": "Nihal", "Bet Eri": "Cursa", "Gam Eri": "Zaurak", "Alp Hyi": "Alpha Hydri",
         "Bet Hyi": "Beta Hydri", "Alp Ara": "Alpha Arae", "Alp Mus": "Alpha Muscae", "Alp Lup": "Alpha Lupi",
         "Eta Cen": "Eta Centauri", "Gam Cen": "Muhlifain", "Eps Cen": "Epsilon Centauri", "Alp Tri": "Mothallah",
         "Bet Lyr": "Sheliak", "Gam Lyr": "Sulafat", "Zet Aql": "Okab", "Gam Aql": "Tarazed", "Bet Her": "Kornephoros",
         "Zet Her": "Zeta Herculis", "Alp Her": "Rasalgethi", "Eps Boo": "Izar", "Eta Boo": "Muphrid",
         "Gam Vir": "Porrima", "Eps Vir": "Vindemiatrix", "Bet Vir": "Zavijava", "Alp CVn": "Cor Caroli",
         "Bet Lib": "Zubeneschamali", "Del Leo": "Zosma", "Eps Leo": "Ras Elased", "Bet CMi": "Gomeisa",
         "Eta Gem": "Propus", "Mu. Gem": "Tejat", "Eps Gem": "Mebsuta", "Xi Gem": "Alzirr"}
# stars named in Table 7 of the follow-up review (claim 2)
TABLE7 = {"Del Ori", "Eps Ori", "Zet Ori", "Bet Ori", "Alp CMa", "Alp Sco", "Alp PsA", "Alp Car", "Gam Cru", "Alp1 Cru",
          "Bet Cru", "Alp Eri", "Bet Cen", "Alp1 Cen"}


def load_bsc():
    rows = [r for r in csv.reader(l for l in open(BSC) if not l.startswith("#"))]
    hr = np.array([int(r[0]) for r in rows]); ra = np.array([float(r[1]) for r in rows]); de = np.array([float(r[2]) for r in rows])
    pmra = np.array([float(r[3]) for r in rows]); pmde = np.array([float(r[4]) for r in rows])
    v = np.array([float(r[5]) for r in rows]); bayer = [r[6] for r in rows]
    return dict(hr=hr, ra=ra, dec=de, pmra=pmra, pmdec=pmde, v=v, bayer=bayer)


def name_of(b):
    return NAMES.get(b, b)


def jd_of(y, m, d, hh=0, mm=0, ss=0.0):
    j1, j2 = erfa.dtf2d("UTC", y, m, d, hh, mm, ss)
    return j1 + j2


def apparent_radec(cat, jd_utc):
    """Proper motion to the date, then precession-nutation (IAU 2006/2000A) to the true equator and equinox of date.
    Annual aberration (up to 20.5") is applied with the Earth velocity from erfa.epv00."""
    yrs = (jd_utc - 2451545.0) / 365.25
    dec = cat["dec"] + cat["pmdec"] * yrs / 3600
    ra = cat["ra"] + cat["pmra"] * yrs / 3600 / np.cos(np.radians(cat["dec"]))
    v = radec_vec(ra, dec)
    tt = jd_utc + 69.2 / 86400
    pvh, pvb = erfa.epv00(2451545.0, tt - 2451545.0)
    vel = pvb[1] / 173.1446326846693  # au/day to units of c
    v = v + vel[None, :]; v /= np.linalg.norm(v, axis=1)[:, None]
    npb = erfa.pnm06a(2451545.0, tt - 2451545.0)
    v = v @ npb.T
    return v


def radec_vec(ra, dec):
    a, d = np.radians(ra), np.radians(dec)
    return np.stack([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)], -1)


def vec_radec(v):
    return np.degrees(np.arctan2(v[..., 1], v[..., 0])) % 360, np.degrees(np.arcsin(np.clip(v[..., 2], -1, 1)))


def gast_deg(jd_utc):
    """Greenwich apparent sidereal time (IAU 2006/2000A); UT1 taken as UTC (difference under 1 s)."""
    tt = jd_utc + 69.2 / 86400
    return math.degrees(erfa.gst06a(2451545.0, jd_utc - 2451545.0, 2451545.0, tt - 2451545.0))


def eq_to_hor(lat_deg, lst_deg):
    """Matrix taking equatorial-of-date vectors to the horizon frame (x east, y north, z zenith)."""
    p, t = math.radians(lat_deg), math.radians(lst_deg)
    # hour-angle frame: x to (HA 0, Dec 0), y to HA -6h (east), z pole
    Rz = np.array([[math.cos(t), math.sin(t), 0], [-math.sin(t), math.cos(t), 0], [0, 0, 1]])  # ra frame -> ha frame (x at meridian)
    # in HA frame: meridian-equator point (south for northern sites), y toward east? Build explicitly:
    # east = (-sin t, cos t, 0) in eq; north = (-sin p cos t, -sin p sin t, cos p); zenith = (cos p cos t, cos p sin t, sin p)
    E = np.array([-math.sin(t), math.cos(t), 0.0])
    N = np.array([-math.sin(p) * math.cos(t), -math.sin(p) * math.sin(t), math.cos(p)])
    Z = np.array([math.cos(p) * math.cos(t), math.cos(p) * math.sin(t), math.sin(p)])
    return np.stack([E, N, Z])


def hor_altaz(h):
    alt = np.degrees(np.arcsin(np.clip(h[..., 2], -1, 1)))
    az = np.degrees(np.arctan2(h[..., 0], h[..., 1])) % 360
    return alt, az


def refract_deg(alt, p_hpa=615.0, t_c=0.0):
    """Saemundsson (1986) refraction for the apparent altitude from the true altitude, scaled by pressure and temperature."""
    a = np.asarray(alt, float)
    R = 1.02 / np.tan(np.radians(a + 10.3 / (a + 5.11))) / 60
    R = R * (p_hpa / 1010) * (283 / (273 + t_c))
    return np.where(a > -2, R, 0.0)


def refract_vec(h, p_hpa=615.0):
    alt, az = hor_altaz(h)
    alt2 = alt + refract_deg(alt, p_hpa)
    a, z = np.radians(alt2), np.radians(az)
    return np.stack([np.cos(a) * np.sin(z), np.cos(a) * np.cos(z), np.sin(a)], -1)


# ---------------------------------------------------------------- lens rules
LENSES = ("rectilinear", "equisolid", "equidistant", "stereographic")


def g_of(theta, lens):
    if lens == "rectilinear":
        return np.tan(theta)
    if lens == "equisolid":
        return 2 * np.sin(theta / 2)
    if lens == "equidistant":
        return theta
    if lens == "stereographic":
        return 2 * np.tan(theta / 2)
    raise ValueError(lens)


def ginv(r, lens):
    if lens == "rectilinear":
        return np.arctan(r)
    if lens == "equisolid":
        return 2 * np.arcsin(np.clip(r / 2, -1, 1))
    if lens == "equidistant":
        return r
    if lens == "stereographic":
        return 2 * np.arctan(r / 2)


def project(vc, lens, f, cx, cy, k1=0.0, k2=0.0):
    """Camera-frame unit vectors to pixels. r = f g(theta) (1 + k1 theta^2 + k2 theta^4)."""
    th = np.arccos(np.clip(vc[..., 2], -1, 1))
    rr = np.hypot(vc[..., 0], vc[..., 1]) + 1e-15
    r = f * g_of(th, lens) * (1 + k1 * th ** 2 + k2 * th ** 4)
    ok = th < (math.radians(88) if lens == "rectilinear" else math.radians(110))
    x = cx + r * vc[..., 0] / rr; y = cy + r * vc[..., 1] / rr
    return np.stack([x, y], -1), ok


def unproject(px, lens, f, cx, cy, k1=0.0, k2=0.0):
    dx = px[..., 0] - cx; dy = px[..., 1] - cy
    r = np.hypot(dx, dy) + 1e-15
    th = ginv(r / f, lens)
    for _ in range(6):  # undo the radial term
        if k1 == 0 and k2 == 0:
            break
        th = ginv(r / f / (1 + k1 * th ** 2 + k2 * th ** 4), lens)
    s = np.sin(th)
    return np.stack([s * dx / r, s * dy / r, np.cos(th)], -1)


def rot_from_vec(w):
    th = np.linalg.norm(w)
    if th < 1e-12:
        return np.eye(3)
    k = w / th; K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


def vec_from_rot(R):
    c = (np.trace(R) - 1) / 2; th = math.acos(max(-1, min(1, c)))
    if th < 1e-9:
        return np.zeros(3)
    w = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * math.sin(th))
    return w * th


def kabsch(a, b):
    """Rotation R with R a_i ~ b_i (rows are vectors)."""
    H = a.T @ b
    U, S, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    D = np.diag([1, 1, d])
    return Vt.T @ D @ U.T


def ang(a, b):
    return np.degrees(np.arccos(np.clip(np.sum(a * b, -1), -1, 1)))


# ---------------------------------------------------------------- triangle matching
def triangles(vecs, idx, maxside):
    """Sorted side angles (deg) and the vertex order (opposite the smallest, middle, largest side)."""
    out, verts = [], []
    n = len(idx)
    V = vecs[idx]
    A = ang(V[:, None, :], V[None, :, :])
    for i in range(n):
        for j in range(i + 1, n):
            if A[i, j] > maxside or A[i, j] < 0.5:
                continue
            for k in range(j + 1, n):
                if A[i, k] > maxside or A[j, k] > maxside or A[i, k] < 0.5 or A[j, k] < 0.5:
                    continue
                s = [(A[j, k], i), (A[i, k], j), (A[i, j], k)]  # side opposite vertex
                s.sort()
                out.append([s[0][0], s[1][0], s[2][0]]); verts.append([idx[s[0][1]], idx[s[1][1]], idx[s[2][1]]])
    return np.array(out), np.array(verts)


def tri_features(t):
    return np.stack([t[:, 0] / t[:, 2], t[:, 1] / t[:, 2]], 1)


def solve_scaled(det_px, unproj, cat_vec, cv_tri, cv_ver, ndet=14, tol_ratio=0.012, scale_range=(0.6, 1.7), tol_match=0.3,
                 maxside=60, max_cand=200000):
    """Scale-free triangle hypotheses. unproj(px, s) gives camera vectors for a scale factor s applied to the nominal
    focal length. For each detection triangle, catalogue triangles with the same side ratios give a scale and a rotation;
    the hypothesis is scored by the number of detections within tol_match degrees of a catalogue star."""
    ctree_pts = cKDTree(cat_vec)
    feat = tri_features(cv_tri)
    ftree = cKDTree(feat)
    k = min(ndet, len(det_px))
    dv0 = unproj(det_px, 1.0)
    dt, dver = triangles(dv0, np.arange(k), maxside / scale_range[0])
    best = (0, None, 1.0)
    chord = 2 * math.sin(math.radians(tol_match) / 2)
    ncand = 0
    for t, vv in zip(dt, dver):
        if t[2] < 3:
            continue
        cand = ftree.query_ball_point(tri_features(t[None])[0], tol_ratio)
        for c in cand:
            sc = cv_tri[c][2] / t[2]
            if not (scale_range[0] < sc < scale_range[1]):
                continue
            ncand += 1
            if ncand > max_cand:
                return best
            # focal length scale: angles grow when f shrinks
            s = 1.0 / sc
            for _ in range(2):
                dv3 = unproj(det_px[vv], s)
                a3 = ang(dv3[0], dv3[2])
                s *= a3 / cv_tri[c][2] if cv_tri[c][2] > 0 else 1
            if s <= 0 or not (1 / scale_range[1] / 1.5 < s < 1 / scale_range[0] * 1.5):
                continue
            dv = unproj(det_px, s)
            R = kabsch(cat_vec[cv_ver[c]], dv[vv])
            d, j = ctree_pts.query(dv @ R, k=1)
            n = int((d < chord).sum())
            if n > best[0]:
                best = (n, R, s)
    return best


def match_count(R, dv, cv, tol_deg):
    """dv: detection camera vectors; cv: catalogue equatorial vectors. Count detections with a catalogue star within tol."""
    pc = cv @ R.T
    t = cKDTree(pc)
    d, j = t.query(dv, k=1)
    a = np.degrees(2 * np.arcsin(np.clip(d / 2, 0, 1)))
    return int((a < tol_deg).sum()), a, j


def solve_rotation(dv, cv_tri, cv_ver, cv_all, tri_tree, ndet=14, tol_tri=0.35, tol_match=0.6, maxside=60, min_good=6):
    """Triangle hypotheses from the ndet first detections (brightest first), verified on all detections."""
    k = min(ndet, len(dv))
    dt, dver = triangles(dv, np.arange(k), maxside)
    best = (0, None)
    if len(dt) == 0:
        return best
    for t, vv in zip(dt, dver):
        tol = tol_tri + 0.01 * t[2]
        cand = tri_tree.query_ball_point(t, tol)
        for c in cand:
            cvv = cv_ver[c]
            R = kabsch(cv_all[cvv], dv[vv])
            n, a, j = match_count(R, dv, cv_all, tol_match)
            if n > best[0]:
                best = (n, R)
    return best


def cam_from_azaltroll(az, alt, roll):
    """Rows: camera x (right), y (down), z (axis) in the horizon frame. az from north toward east, roll turns the
    image clockwise as seen by the viewer."""
    a, h, r = math.radians(az), math.radians(alt), math.radians(roll)
    z = np.array([math.cos(h) * math.sin(a), math.cos(h) * math.cos(a), math.sin(h)])
    x0 = np.array([math.cos(a), -math.sin(a), 0.0])  # horizontal, to the right of the view
    y0 = np.cross(z, x0)  # down in the image
    x = math.cos(r) * x0 - math.sin(r) * y0
    y = math.sin(r) * x0 + math.cos(r) * y0
    return np.stack([x, y, z])


def azaltroll_from_cam(R):
    z = R[2]; x = R[0]
    alt = math.degrees(math.asin(max(-1, min(1, z[2]))))
    az = math.degrees(math.atan2(z[0], z[1])) % 360
    a = math.radians(az)
    x0 = np.array([math.cos(a), -math.sin(a), 0.0]); y0 = np.cross(z, x0)
    roll = math.degrees(math.atan2(-np.dot(x, y0), np.dot(x, x0)))
    return az, alt, roll


def grid_search(det_px, W, H, hor_vec, lens_list, f_list, az_step=1.0, alt_rng=(-5, 75), alt_step=1.0, rolls=(0,),
                gate=3.0, verbose=False, cx=None, cy=None):
    """Brute-force pointing search for a frame whose time is known: horizon-frame catalogue vectors are projected for
    every az, alt, roll and focal length; the score is the number of catalogue stars with a detection within gate px,
    less the number expected by chance (stars in the frame x the fraction of the frame covered by the gates)."""
    cx = (W - 1) / 2 if cx is None else cx; cy = (H - 1) / 2 if cy is None else cy
    tree = cKDTree(det_px)
    p_chance = len(det_px) * math.pi * gate ** 2 / (W * H)
    azs = np.radians(np.arange(0, 360, az_step)); alts = np.arange(alt_rng[0], alt_rng[1] + 1e-9, alt_step)
    ca, sa = np.cos(azs)[:, None], np.sin(azs)[:, None]
    x, y, z = hor_vec[:, 0][None], hor_vec[:, 1][None], hor_vec[:, 2][None]
    rot = np.stack([x * ca - y * sa, x * sa + y * ca, np.broadcast_to(z, (len(azs), len(hor_vec)))], -1)
    best = (-1e9, None)
    for lens in lens_list:
        for f in f_list:
            for roll in rolls:
                for alt in alts:
                    R0 = cam_from_azaltroll(0.0, alt, roll)
                    vc = rot @ R0.T
                    q, ok = project(vc, lens, f, cx, cy)
                    ins = ok & (vc[..., 2] > 0) & (q[..., 0] >= 0) & (q[..., 0] < W) & (q[..., 1] >= 0) & (q[..., 1] < H)
                    d, _ = tree.query(np.where(ins[..., None], q, -1e6).reshape(-1, 2), k=1, distance_upper_bound=gate)
                    hit = (np.isfinite(d).reshape(ins.shape)) & ins
                    score = hit.sum(1) - p_chance * ins.sum(1)
                    k = int(np.argmax(score))
                    if score[k] > best[0]:
                        best = (float(score[k]), dict(lens=lens, f=f, roll=roll, alt=float(alt), az=float(np.degrees(azs[k])),
                                                      hits=int(hit[k].sum()), n_in=int(ins[k].sum())))
            if verbose:
                print(lens, round(f, 1), best[0], best[1])
    return best


def solve_pole(det_px, unproj, pole_px, cat_vec, cat_v, f_scales, vmax=4.5, tol_p=0.3, max_p=80, tol_match=0.3,
               pole_vec=None):
    """Hypotheses held to the celestial pole: each detection is placed by its angle from the pole pixel (the rotation
    centre of the trails, fitted by the Star Trails app) and its angle around it. Catalogue stars are placed by their
    angle from the pole of date and their right ascension. For each focal-length scale and each sense, pairs with equal
    polar angle (within tol_p) vote for the turn about the pole; the peak gives a rotation that is then scored as in
    solve_scaled."""
    ctree = cKDTree(cat_vec)
    chord = 2 * math.sin(math.radians(tol_match) / 2)
    pv_cat = np.array([0, 0, 1.0]) if pole_vec is None else pole_vec
    sel = np.nonzero(cat_v <= vmax)[0]
    pc = ang(cat_vec[sel], pv_cat[None])
    # catalogue angle about the pole, measured from the x axis of the equatorial frame
    ra_c = np.degrees(np.arctan2(cat_vec[sel, 1], cat_vec[sel, 0]))
    best = (0, None, 1.0)
    for s in f_scales:
        dv = unproj(det_px, s)
        pv = unproj(np.array([pole_px]), s)[0]
        pd = ang(dv, pv[None])
        # basis about the pole in the camera frame
        e1 = np.cross(pv, [0, -1.0, 0]); e1 /= np.linalg.norm(e1); e2 = np.cross(pv, e1)
        pa = np.degrees(np.arctan2(dv @ e2, dv @ e1))
        ok = pd < max_p
        for sense in (1, -1):
            diff = (pa[ok][:, None] - sense * ra_c[None, :])
            close = np.abs(pd[ok][:, None] - pc[None, :]) < tol_p
            offs = (diff[close] + 180) % 360 - 180
            if offs.size == 0:
                continue
            h, edges = np.histogram(offs, bins=720, range=(-180, 180))
            h = h + np.roll(h, 1) + np.roll(h, -1)
            k = int(np.argmax(h)); off = (edges[k] + edges[k + 1]) / 2
            # rotation: catalogue frame -> camera. pole -> pv; RA direction alpha -> PA = sense*alpha + off
            o = math.radians(off)
            # catalogue x axis (RA 0) maps to camera direction at PA = off on the equator about pv
            cx_cam = math.cos(o) * e1 + math.sin(o) * e2
            cy_cam = math.cos(o + sense * math.pi / 2) * e1 + math.sin(o + sense * math.pi / 2) * e2
            Rm = np.stack([cx_cam, cy_cam, pv], 1)  # columns: images of catalogue x, y, z
            if np.linalg.det(Rm) < 0:
                continue  # a mirror: not a rotation
            d, j = ctree.query(dv @ Rm, k=1)
            n = int((d < chord).sum())
            if n > best[0]:
                best = (n, Rm, s)
    return best
