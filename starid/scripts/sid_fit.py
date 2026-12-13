"""Final fit in the horizon frame of the site: camera azimuth, altitude, roll, local sidereal time and the lens.
import os
With the time unknown the roll is held at 0 (image horizon level) and the LST is fitted; with the time known the LST is
fixed and the roll is fitted. Catalogue places are apparent places of date with refraction (615 hPa, 0 C)."""
import math
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
import sid_core as C

P_HPA = 615.0


def hor_vectors(ve, lat, lst, refr=True):
    h = ve @ C.eq_to_hor(lat, lst).T
    return C.refract_vec(h, P_HPA) if refr else h


def eq_R_to_azaltlst(R, lat, alt_hint=20.0):
    """R: camera <- equatorial of date. Roll 0 decomposition: the zenith lies in the camera y-z plane (up in the image)
    at angle 90 - lat from the pole. Returns az, alt of the lens axis and the LST."""
    pole = R[:, 2]  # pole in camera coordinates
    # zenith = (0, -cos(e), sin(e))... general (0, a, b) with a^2 + b^2 = 1 and dot(zenith, pole) = sin(lat)
    # zenith (0, -sin u, cos u), u the zenith angle of the lens axis: -py sin u + pz cos u = rho cos(u - phi) = sin(lat)
    py, pz = pole[1], pole[2]
    rho = math.hypot(py, pz); phi = math.atan2(-py, pz)
    sols = []
    c = math.sin(math.radians(lat)) / rho
    if abs(c) > 1:
        return None
    base = math.acos(c)
    for u in (phi + base, phi - base):
        u = (u + math.pi) % (2 * math.pi) - math.pi
        zen = np.array([0.0, -math.sin(u), math.cos(u)])
        if -0.01 <= u <= math.pi / 2 + 0.6:  # lens axis from the zenith down to 34 deg below the horizon
            sols.append((u, zen))
    if not sols:
        return None
    u, zen = min(sols, key=lambda s: abs(90 - math.degrees(s[0]) - alt_hint))
    alt = 90 - math.degrees(u)
    zen_eq = R.T @ zen
    lst = math.degrees(math.atan2(zen_eq[1], zen_eq[0])) % 360
    M = C.eq_to_hor(lat, lst)
    Rc = R @ M.T  # camera <- horizon
    az, alt2, roll = C.azaltroll_from_cam(Rc)
    return az, alt2, roll, lst


def model_px(params, fixed, ve):
    az, alt, roll, lst, f, cx, cy, k1 = params
    Rc = C.cam_from_azaltroll(az, alt, roll)
    h = hor_vectors(ve, fixed["lat"], lst)
    q, ok = C.project(h @ Rc.T, fixed["lens"], f, cx, cy, k1)
    return q, ok, h


def fit(det_px, ve, pairs, start, fixed, free):
    """start: dict az, alt, roll, lst, f, cx, cy, k1. free: names of the fitted parameters."""
    names = ["az", "alt", "roll", "lst", "f", "cx", "cy", "k1"]
    x0 = [start[n] for n in free]
    pi = np.array([p[0] for p in pairs]); pc = np.array([p[1] for p in pairs])

    def full(x):
        d = dict(start); d.update(dict(zip(free, x)))
        return [d[n] for n in names]

    def res(x):
        q, ok, _ = model_px(full(x), fixed, ve[pc])
        return (q - det_px[pi]).ravel()

    s = least_squares(res, x0, loss="soft_l1", f_scale=1.5, x_scale="jac")
    out = dict(zip(names, full(s.x)))
    # parameter standard errors from the Jacobian (pixel residual scale)
    r = s.fun.reshape(-1, 2); dof = max(len(r) * 2 - len(free), 1)
    s2 = float((s.fun ** 2).sum() / dof)
    try:
        cov = np.linalg.inv(s.jac.T @ s.jac) * s2
        out["sd"] = {n: float(math.sqrt(max(cov[i, i], 0))) for i, n in enumerate(free)}
    except np.linalg.LinAlgError:
        out["sd"] = {}
    return out


def match(det_px, ve, sol, fixed, vmax, gate, W, H, cat_v):
    use = np.nonzero(cat_v <= vmax)[0]
    q, ok, h = model_px([sol[n] for n in ["az", "alt", "roll", "lst", "f", "cx", "cy", "k1"]], fixed, ve[use])
    ins = ok & (h[:, 2] > -0.02) & (q[:, 0] > -3) & (q[:, 0] < W + 3) & (q[:, 1] > -3) & (q[:, 1] < H + 3)
    qi, ui = q[ins], use[ins]
    if len(qi) == 0:
        return []
    tree = cKDTree(qi)
    d, j = tree.query(det_px, k=1)
    taken = {}; pairs = []
    for i in np.argsort(d):
        if d[i] > gate:
            break
        c = int(ui[j[i]])
        if c in taken:
            continue
        taken[c] = int(i); pairs.append((int(i), c))
    return pairs


def iterate(det_px, ve, cat_v, start, fixed, free_all, W, H, gates=(30, 15, 8, 5, 3.5), vmax=5.5, min_k1=12, min_c=20):
    sol = dict(start)
    pairs = []
    for g in gates:
        pairs = match(det_px, ve, sol, fixed, vmax, g, W, H, cat_v)
        if len(pairs) < 5:
            break
        free = [n for n in free_all if not ((n == "k1" and len(pairs) < min_k1) or (n in ("cx", "cy") and len(pairs) < min_c))]
        sol = fit(det_px, ve, pairs, sol, fixed, free)
    pairs = match(det_px, ve, sol, fixed, vmax, gates[-1], W, H, cat_v)
    return sol, pairs
