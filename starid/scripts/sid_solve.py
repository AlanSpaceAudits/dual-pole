"""Detection of star images (points or the mid points of trails) and the camera solution against the catalogue."""
import os
import math
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
import sid_core as C

Image.MAX_IMAGE_PIXELS = None


def load_gray(path, maxside=None):
    im = Image.open(path).convert("RGB")
    s = 1.0
    if maxside and max(im.size) > maxside:
        s = maxside / max(im.size)
        im = im.resize((round(im.size[0] * s), round(im.size[1] * s)), Image.LANCZOS)
    a = np.asarray(im, float)
    return a.max(axis=2), a, s


def detect_points(g, sky_mask, sigma_bg=8, fwhm=1.5, nmax=200, min_sep=4, thresh=5.0, ap=3):
    """Local maxima of the background-subtracted, lightly smoothed frame. Brightness: sum of the residual in a box of
    2 ap + 1 pixels about the peak (the nmax highest peaks are kept, then sorted by that sum)."""
    hp = g - ndi.median_filter(g, size=2 * sigma_bg + 1)
    sm = ndi.gaussian_filter(hp, fwhm / 2.355)
    v = sm[sky_mask]
    noise = 1.4826 * np.median(np.abs(v - np.median(v)))
    mx = ndi.maximum_filter(sm, size=2 * min_sep + 1)
    pk = (sm == mx) & (sm > thresh * noise) & sky_mask
    ys, xs = np.nonzero(pk)
    val = sm[ys, xs]
    o = np.argsort(-val)[:nmax]
    out = []
    for i in o:
        y, x = ys[i], xs[i]
        y0, y1, x0, x1 = max(y - 2, 0), y + 3, max(x - 2, 0), x + 3
        w = np.clip(hp[y0:y1, x0:x1], 0, None)
        yy, xx = np.mgrid[y0:y1, x0:x1]
        sw = w.sum() + 1e-9
        y0, y1, x0, x1 = max(y - ap, 0), y + ap + 1, max(x - ap, 0), x + ap + 1
        flux = float(hp[y0:y1, x0:x1].sum())
        out.append((float((xx * w).sum() / sw), float((yy * w).sum() / sw), flux))
    out = np.array(out)
    if len(out):
        out = out[np.argsort(-out[:, 2])]
    return out, noise


def detect_trails(g, sky_mask, sigma_bg=10, thresh=4.0, close=3, min_len=12, nmax=300):
    """Trail mid points: connected streaks of the background-subtracted frame. For each streak the pixel on it nearest
    to the half-way point of its length (along its main axis) is the mid point; brightness is the mean of the brightest
    half of its pixels. Returns x, y, brightness, length, end points."""
    hp = g - ndi.median_filter(g, size=2 * sigma_bg + 1)
    v = hp[sky_mask]
    noise = 1.4826 * np.median(np.abs(v - np.median(v)))
    m = (ndi.gaussian_filter(hp, 0.8) > thresh * noise) & sky_mask
    if close:
        m = ndi.binary_closing(m, structure=np.ones((close, close)))
    lab, n = ndi.label(m, structure=np.ones((3, 3)))
    objs = ndi.find_objects(lab)
    out = []
    for i, sl in enumerate(objs):
        sub = lab[sl] == i + 1
        ys, xs = np.nonzero(sub)
        if len(xs) < min_len:
            continue
        ys = ys + sl[0].start; xs = xs + sl[1].start
        P = np.stack([xs, ys], 1).astype(float)
        c = P.mean(0)
        U, S, Vt = np.linalg.svd(P - c, full_matrices=False)
        ax = Vt[0]
        t = (P - c) @ ax
        L = t.max() - t.min()
        if L < min_len:
            continue
        width = len(xs) / max(L, 1)
        tm = (t.max() + t.min()) / 2
        sel = np.abs(t - tm) < 1.5
        mid = P[sel].mean(0) if sel.any() else c
        vals = hp[ys, xs]
        b = float(np.clip(vals, 0, None).sum() / max(L, 1))
        e0 = P[np.argmin(t)]; e1 = P[np.argmax(t)]
        out.append((mid[0], mid[1], b, L, width, e0[0], e0[1], e1[0], e1[1]))
    out = np.array(out)
    if len(out):
        out = out[np.argsort(-out[:, 2])][:nmax]
    return out, noise


class Solution:
    pass


def fit_camera(px, cvec, lens, f0, cx0, cy0, R0, free_center=True, free_k=1, weights=None):
    """Least squares in pixels: rotation (3), f, centre (2, optional), k1 (and k2) (optional)."""
    def unpack(p):
        R = C.rot_from_vec(p[:3]) @ R0
        f = p[3]; i = 4
        cx, cy = cx0, cy0
        if free_center:
            cx, cy = p[4], p[5]; i = 6
        k1 = p[i] if free_k >= 1 else 0.0
        k2 = p[i + 1] if free_k >= 2 else 0.0
        return R, f, cx, cy, k1, k2

    def res(p):
        R, f, cx, cy, k1, k2 = unpack(p)
        q, ok = C.project(cvec @ R.T, lens, f, cx, cy, k1, k2)
        r = (q - px)
        if weights is not None:
            r = r * weights[:, None]
        return r.ravel()

    p0 = [0, 0, 0, f0] + ([cx0, cy0] if free_center else []) + [0.0] * free_k
    sol = least_squares(res, p0, loss="soft_l1", f_scale=2.0)
    return unpack(sol.x)


def solve(det, W, H, cat_vec, cat_v, lens_list=C.LENSES, f_list=None, vlim_tri=3.5, vlim_all=5.0, ndet=14,
          tol_match=0.6, maxside=70, verbose=True, center=None):
    """det: N x >=3 array (x, y, brightness), brightest first. cat_vec: catalogue vectors in the frame to solve in
    (equatorial of date, or horizon frame when the time is known)."""
    cx0, cy0 = center if center else ((W - 1) / 2, (H - 1) / 2)
    tri_idx = np.nonzero(cat_v <= vlim_tri)[0]
    all_idx = np.nonzero(cat_v <= vlim_all)[0]
    ct, cver = C.triangles(cat_vec, tri_idx, maxside)
    tree = cKDTree(ct)
    best = None
    for lens in lens_list:
        for f in f_list:
            dv = C.unproject(det[:, :2], lens, f, cx0, cy0)
            n, R = C.solve_rotation(dv, ct, cver, cat_vec, tree, ndet=ndet, tol_match=tol_match, maxside=maxside)
            if verbose:
                print(f"  {lens:13s} f {f:8.1f}  matched {n}")
            if R is not None and (best is None or n > best[0]):
                best = (n, lens, f, R)
    return best


def refine(det, cat_vec, cat_v, cat_ids, lens, f, R, W, H, gates=(40, 20, 10, 6, 4), vlim=5.5, free_k=1, free_center=True,
           center=None, min_n=6):
    """Iterative match and fit. Returns the fitted camera and the matched pairs (detection index, catalogue index)."""
    cx, cy = center if center else ((W - 1) / 2, (H - 1) / 2)
    k1 = k2 = 0.0
    use = np.nonzero(cat_v <= vlim)[0]
    pairs = []
    for gate in gates:
        q, ok = C.project(cat_vec[use] @ R.T, lens, f, cx, cy, k1, k2)
        inside = ok & (q[:, 0] > -5) & (q[:, 0] < W + 5) & (q[:, 1] > -5) & (q[:, 1] < H + 5)
        qi = q[inside]; ui = use[inside]
        if len(qi) == 0:
            break
        tree = cKDTree(qi)
        d, j = tree.query(det[:, :2], k=1)
        # one catalogue star per detection and one detection per catalogue star (the nearest)
        pairs = []
        taken = {}
        for i in np.argsort(d):
            if d[i] > gate:
                break
            c = ui[j[i]]
            if c in taken:
                continue
            taken[c] = i; pairs.append((int(i), int(c)))
        if len(pairs) < min_n:
            break
        pi = np.array([p[0] for p in pairs]); pc = np.array([p[1] for p in pairs])
        fk = free_k if len(pairs) >= 12 else 0
        fc = free_center and len(pairs) >= 15
        R, f, cx, cy, k1, k2 = fit_camera(det[pi, :2], cat_vec[pc], lens, f, cx, cy, R, free_center=fc, free_k=fk)
    return dict(lens=lens, f=f, cx=cx, cy=cy, k1=k1, k2=k2, R=R, pairs=pairs)


def trace_trail(hp, noise, x, y, d, sky_mask, k_stop=2.5, half=2, look=6, max_steps=4000, turn=0.15):
    """Follow a streak from (x, y) along the unit direction d (and against it): at each 1 px step the point is moved
    across the streak to the brightness-weighted centre of a 2*half+1 px cut, and the direction is updated slowly. The
    walk stops where the mean residual of the next `look` px along the streak falls below k_stop x noise. Returns both
    ends (x, y) and the points walked."""
    H, W = hp.shape
    ends, paths = [], []
    for sgn in (1, -1):
        px, py = x, y
        dx, dy = d[0] * sgn, d[1] * sgn
        path = []
        for _ in range(max_steps):
            # look ahead
            vals = []
            for t in range(1, look + 1):
                qx, qy = int(round(px + dx * t)), int(round(py + dy * t))
                if not (0 <= qx < W and 0 <= qy < H) or not sky_mask[qy, qx]:
                    vals = None; break
                vals.append(hp[qy, qx])
            if vals is None or np.mean(vals) < k_stop * noise:
                break
            nx, ny = px + dx, py + dy
            # re-centre across the streak
            ox, oy = -dy, dx
            w, sx, sy = 0.0, 0.0, 0.0
            for o in range(-half, half + 1):
                qx, qy = int(round(nx + ox * o)), int(round(ny + oy * o))
                v = max(hp[qy, qx], 0.0)
                w += v; sx += v * o
            if w > 0:
                off = sx / w
                nx += ox * off * 0.5; ny += oy * off * 0.5
            ddx, ddy = nx - px, ny - py
            n = math.hypot(ddx, ddy)
            dx, dy = (1 - turn) * dx + turn * ddx / n, (1 - turn) * dy + turn * ddy / n
            m = math.hypot(dx, dy); dx, dy = dx / m, dy / m
            px, py = nx, ny
            path.append((px, py))
        ends.append((px, py)); paths.append(path)
    pts = paths[1][::-1] + [(x, y)] + paths[0]
    return ends[0], ends[1], pts
