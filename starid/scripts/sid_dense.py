"""Solve a stacked star-trail photo whose trails are dense and concentric (no separate star images).
Steps, all from the frame and the catalogue:
 1. Trail centre (celestial pole pixel): the point closest to the normal lines of the trail pixels near a start point.
 2. Trails: followed one by one from the brightest seeds (sid_solve.trace_trail); a trail is kept once. Its two ends are
    ordered in time from the sense of the sky's turn about the pole; an end on the border of the sky region is "cut".
 3. Start solution near the pole: a local model (equidistant about the pole pixel, scale k px/deg) gives each trail its
    polar distance and the position angle of its ends. A catalogue star with the same polar distance (within tol_rho)
    votes, for each uncut end, for the LST of that end (right ascension minus position angle). The peak over k and LST
    gives the start pairs. Chance level: the same search with the right ascensions of the catalogue stars shuffled.
 4. Camera: rotation from the start pairs (Kabsch) for each lens rule and focal length, then the fit of sid_fit.iterate
    on all uncut trail ends of that end (horizon frame, roll held 0, LST fitted).
Writes work/CARD_traced.npy (rows as sid_run.traced) and work/CARD_solution.json (as sid_run.run), and work/CARD_dense.json
(the pole, the vote peak and its chance level).
Usage: python3 sid_dense.py CARD"""
import json, math, os, sys, time
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sid_core as C, sid_solve as S, sid_fit as F
from sid_cards import CARDS, WORK
from sid_run import sky_mask

Image.MAX_IMAGE_PIXELS = None


def load(cfg):
    im = Image.open(cfg["path"]).convert("RGB")
    s = 1.0
    if cfg.get("maxside") and max(im.size) > cfg["maxside"]:
        s = cfg["maxside"] / max(im.size)
        im = im.resize((round(im.size[0] * s), round(im.size[1] * s)), Image.LANCZOS)
    a = np.asarray(im, float)
    g = a[..., cfg["channel"]] if cfg.get("channel") is not None else a.max(axis=2)
    m = sky_mask(g.shape, cfg, s)
    m_end = m.copy()
    cm = cfg.get("colour_mask")
    if cm:  # coloured light (lasers): red well above blue over a wide area; trails are followed through it, ends there are cut
        R = ndi.median_filter(a[..., 0], 9); B = ndi.median_filter(a[..., 2], 9)
        c = R > B * cm["r_over_b"] + cm["offset"]
        c = ndi.binary_dilation(ndi.binary_opening(c, iterations=cm["open"]), iterations=cm["grow"])
        m_end &= ~c
    hp = g - ndi.median_filter(g, size=cfg.get("bg", 15))
    hp = ndi.gaussian_filter(hp, cfg.get("blur", 1.0))
    v = hp[m_end]
    noise = 1.4826 * np.median(np.abs(v - np.median(v)))
    return g, hp / noise, m, s, m_end


def pole_from_normals(g, m, P0, rad, iters=6, sig=2.0):
    """Centre of curvature of the trails within rad px of P0: least-squares point nearest to the normal lines (local
    gradient directions) of the coherent trail pixels, with Cauchy weights; repeated about the new centre."""
    gx = ndi.gaussian_filter(g, sig, order=(0, 1)); gy = ndi.gaussian_filter(g, sig, order=(1, 0))
    Jxx = ndi.gaussian_filter(gx * gx, 2 * sig); Jyy = ndi.gaussian_filter(gy * gy, 2 * sig); Jxy = ndi.gaussian_filter(gx * gy, 2 * sig)
    tr = Jxx + Jyy; det = Jxx * Jyy - Jxy ** 2
    coh = np.sqrt(np.maximum(tr ** 2 - 4 * det, 0)) / (tr + 1e-9)
    th = 0.5 * np.arctan2(2 * Jxy, Jxx - Jyy)
    H, W = g.shape
    yy, xx = np.mgrid[0:H, 0:W]
    P = np.array(P0, float)
    thr = np.percentile(tr[m], 80)
    for _ in range(iters):
        r = np.hypot(xx - P[0], yy - P[1])
        sel = m & (r < rad) & (r > 8) & (coh > 0.6) & (tr > thr)
        x, y = xx[sel], yy[sel]; tx, ty = -np.sin(th[sel]), np.cos(th[sel])
        w = np.ones(len(x))
        for _ in range(5):
            A = np.array([[np.sum(w * tx * tx), np.sum(w * tx * ty)], [np.sum(w * tx * ty), np.sum(w * ty * ty)]])
            b = np.array([np.sum(w * tx * (tx * x + ty * y)), np.sum(w * ty * (tx * x + ty * y))])
            P = np.linalg.solve(A, b)
            d = (P[0] - x) * tx + (P[1] - y) * ty
            sd = 1.4826 * np.median(np.abs(d)) + 1e-6
            w = 1 / (1 + (d / (2 * sd)) ** 2)
    return P, int(sel.sum())


def trace_all(hp, m, P, nseed=500, zseed=8.0, k_stop=3.0, min_len=60, sep=3, max_steps=6000):
    """Trails followed from the brightest seeds (hp in noise units); the start direction is the tangent of the circle
    about P. Seeds on an already followed trail are skipped."""
    H, W = hp.shape
    mx = ndi.maximum_filter(hp, size=5)
    pk = (hp == mx) & (hp > zseed) & ndi.binary_erosion(m, iterations=4)
    ys, xs = np.nonzero(pk)
    occ = np.zeros((H, W), bool)
    out = []; tried = 0
    for i in np.argsort(-hp[ys, xs]):
        x, y = xs[i], ys[i]
        if occ[y, x]:
            continue
        tried += 1
        if tried > nseed:
            break
        r = np.array([x - P[0], y - P[1]]); t = np.array([-r[1], r[0]]) / (np.hypot(*r) + 1e-9)
        e1, e2, pts = S.trace_trail(hp, 1.0, float(x), float(y), t, m, k_stop=k_stop, max_steps=max_steps)
        pts = np.array(pts)
        q = np.clip(np.round(pts).astype(int), 0, [W - 1, H - 1])
        mark = np.zeros((H, W), bool); mark[q[:, 1], q[:, 0]] = True
        occ |= ndi.binary_dilation(mark, iterations=sep)
        L = float(np.sum(np.hypot(*np.diff(pts, axis=0).T))) if len(pts) > 1 else 0.0
        if L >= min_len:
            out.append(dict(pts=pts, L=L, b=float(np.median(hp[q[:, 1], q[:, 0]]))))
    return out


def basis(p):
    a = np.array([0.0, -1.0, 0.0]) if abs(p[1]) < 0.9 else np.array([1.0, 0.0, 0.0])
    e1 = np.cross(a, p); e1 /= np.linalg.norm(e1)
    return e1, np.cross(p, e1)


def rho_phi(px, lens, f, cx, cy, P, k1=0.0):
    """Angle from the pole direction and position angle about it (the sky's turn makes it decrease with time)."""
    p = C.unproject(np.array([P], float), lens, f, cx, cy, k1)[0]
    e1, e2 = basis(p)
    v = C.unproject(np.asarray(px, float), lens, f, cx, cy, k1)
    return np.degrees(np.arccos(np.clip(v @ p, -1, 1))), np.degrees(np.arctan2(v @ e2, v @ e1)) % 360


def trail_rows(traces, P, m_inner, step=4):
    """Rows (xA, yA, b, L, cutA, xB, yB, cutB, xmid, ymid): end A first in time. Trails that turn by more than 300 deg
    about P (a walk that crossed to a neighbour) are dropped."""
    H, W = m_inner.shape
    rows = []
    for t in traces:
        q = t["pts"]
        a = np.unwrap(np.arctan2(-(q[:, 1] - P[1]), -(q[:, 0] - P[0])))
        if np.degrees(a.max() - a.min()) > 300:
            continue
        A, B = (q[-1], q[0]) if a[-1] > a[0] else (q[0], q[-1])
        def cut(p):
            x, y = int(round(p[0])), int(round(p[1]))
            return float(not (0 <= x < W and 0 <= y < H and m_inner[y, x]))
        mid = q[len(q) // 2]
        rows.append((A[0], A[1], t["b"], t["L"], cut(A), B[0], B[1], cut(B), mid[0], mid[1]))
    rows = np.array(rows)
    return rows[np.argsort(-rows[:, 2])]


def votes(rows, P, k, rho_c, ra_c, rho_max, tol_rho, tol_phi, bins=0.5, nbright=2.0):
    """Vote histogram over the LST of a trail end (local model: equidistant about P, k px/deg). Only the brightest trails
    within rho_max are used (nbright x the number of catalogue stars there); a bin counts the catalogue stars with at
    least one voting trail end (a star is counted once)."""
    f = k * 180 / math.pi
    nb = int(round(360 / bins))
    pts = np.concatenate([rows[:, [0, 1]], rows[:, [5, 6]]])
    rho, phi = rho_phi(pts, "equidistant", f, P[0], P[1], P)
    n = len(rows)
    rA, rB = rho[:n], rho[n:]
    ok = (np.abs(rA - rB) < 0.6) & (np.maximum(rA, rB) < rho_max)
    nt = int(round(nbright * (rho_c < rho_max).sum()))
    idx = np.nonzero(ok)[0][:nt]  # rows are sorted by brightness
    hit = np.zeros((len(rho_c), nb), bool)
    w = int(math.ceil(tol_phi / bins))
    for i in idx:
        r = 0.5 * (rA[i] + rB[i])
        cand = np.nonzero(np.abs(rho_c - r) < tol_rho)[0]
        for ph, cut in ((phi[i], rows[i, 4]), (phi[n + i], rows[i, 7])):
            if cut:
                continue
            for c in cand:
                j = int(((ra_c[c] - ph) % 360) / bins)
                hit[c, [(j + d) % nb for d in range(-w, w + 1)]] = True
    return hit.sum(0).astype(float)


def coverage_score(rows_pts, P, k, m, rho_c, ra_c, span, rho_max, tol_rho, bins=0.5, nbright=2.0, ras=None):
    """Score over the end LST L_B (local model: equidistant about P, k px/deg). For each catalogue star within rho_max,
    its arc at polar distance rho runs over position angles ra - L_B .. ra - L_B + span. The bright trails with a polar
    distance within tol_rho of the star cover some position angles; the score of the star is the covered fraction of
    the visible part of its arc minus the covered fraction of the visible rest of its circle. Returns the mean score
    over the stars with at least 20 % of their circle visible, for every L_B bin, and the star count."""
    nb = int(round(360 / bins))
    H, W = m.shape
    f = k * 180 / math.pi
    ph_bins = (np.arange(nb) + 0.5) * bins
    use = [r for r in rows_pts if r["rho"] < rho_max + 1][:int(round(nbright * (rho_c < rho_max).sum()))]
    ras = ra_c if ras is None else ras
    sel = np.nonzero(rho_c < rho_max)[0]
    S = int(round(span / bins))
    tot = np.zeros(nb); cnt = np.zeros(nb)
    for c in sel:
        r = rho_c[c] * k
        x = P[0] - np.cos(np.radians(ph_bins)) * r; y = P[1] - np.sin(np.radians(ph_bins)) * r
        xi, yi = np.round(x).astype(int), np.round(y).astype(int)
        vis = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
        vis[vis] = m[yi[vis], xi[vis]]
        if vis.mean() < 0.2:
            continue
        cov = np.zeros(nb, bool)
        for t in use:
            if abs(t["rho"] - rho_c[c]) < tol_rho:
                cov[t["bins"]] = True
        cov &= vis
        # arc start bin for each L_B: (ra - L_B) / bins; cumulative sums over two turns
        cv2 = np.concatenate([[0], np.cumsum(np.concatenate([cov, cov]))]); vs2 = np.concatenate([[0], np.cumsum(np.concatenate([vis, vis]))])
        j0 = (np.round(((ras[c] - ph_bins) % 360) / bins).astype(int)) % nb  # ph_bins used as the L_B grid
        cin = cv2[j0 + S] - cv2[j0]; vin = vs2[j0 + S] - vs2[j0]
        cout = cov.sum() - cin; vout = vis.sum() - vin
        good = (vin >= 0.3 * S) & (vout >= 0.1 * (nb - S))
        sc = np.where(good, cin / np.maximum(vin, 1) - cout / np.maximum(vout, 1), 0.0)
        tot += sc; cnt += good
    return np.where(cnt >= 4, tot / np.maximum(cnt, 1), np.nan), cnt


def fragments(rows_full, traces_pts, P, k, step=3):
    """Polar distance (median) and covered position-angle bins (0.5 deg) of each trail, local model."""
    f = k * 180 / math.pi
    out = []
    for pts, b in traces_pts:
        q = pts[::step]
        rho, phi = rho_phi(q, "equidistant", f, P[0], P[1], P)
        if np.std(rho) > 0.4:
            continue
        bins_ = np.unique((phi / 0.5).astype(int) % 720)
        # fill single-bin gaps along the trail
        out.append(dict(rho=float(np.median(rho)), bins=bins_, b=b))
    return out


def cam_dirs_eq(px, sol, lens, lat):
    """Pixels to equatorial-of-date unit vectors through the camera (roll 0) at the LST of sol."""
    v = C.unproject(np.asarray(px, float), lens, sol["f"], sol["cx"], sol["cy"], sol["k1"])
    hv = v @ C.cam_from_azaltroll(sol["az"], sol["alt"], 0.0)
    return hv @ C.eq_to_hor(lat, sol["lst"])


def curve_fit(traces, ids, rows, ve, lat, lens, start, W, H, k_px, inner=None, step=6, free_span=True):
    """Camera from identified trails: every point of a trail lies on its star's declination circle and inside the star's
    arc (hour angle from LST - span to LST at the end LST); an uncut trail end lies at the star's place at that end
    (end B: LST, end A: LST - span). Residuals in pixels at a fixed scale k_px per degree. Parameters: az, alt, lst, f,
    cx, cy, k1 and span (roll held 0). Returns the solution and the median absolute residual."""
    from scipy.optimize import least_squares
    names = ["az", "alt", "lst", "f", "cx", "cy", "k1"] + (["span"] if free_span else [])
    pts = [traces[j]["pts"][::step] for j, _ in ids]
    ends = []
    for j, _ in ids:
        q = traces[j]["pts"]
        ok = []
        for p in (q[0], q[-1]):
            x, y = int(round(p[0])), int(round(p[1]))
            ok.append(inner is not None and 0 <= x < inner.shape[1] and 0 <= y < inner.shape[0] and bool(inner[y, x]))
        ends.append((np.array([q[0], q[-1]]), ok))
    dec = np.array([C.vec_radec(ve[c])[1] for _, c in ids]); ra = np.array([C.vec_radec(ve[c])[0] for _, c in ids])

    def res(x):
        d = dict(start); d.update(zip(names, x))
        out = []
        for q, (ep, eok), de, a in zip(pts, ends, dec, ra):
            ev = cam_dirs_eq(q, d, lens, lat)
            r_ra, r_de = C.vec_radec(ev)
            cd = math.cos(math.radians(de))
            out.append((r_de - de) * k_px)
            dd = (r_ra - a + 180) % 360 - 180  # 0 at the end LST, span at the start
            out.append((np.maximum(-dd, 0) + np.maximum(dd - d["span"], 0)) * cd * k_px * 0.5)
            e_ra, _ = C.vec_radec(cam_dirs_eq(ep, d, lens, lat))
            de2 = (e_ra - a + 180) % 360 - 180
            iB, iA = (0, 1) if de2[0] < de2[1] else (1, 0)
            out.append(np.array([de2[iB] * cd * k_px if eok[iB] else 0.0, (de2[iA] - d["span"]) * cd * k_px if eok[iA] else 0.0]))
        return np.concatenate(out)
    x0 = [start[n] for n in names]
    sl = least_squares(res, x0, loss="soft_l1", f_scale=2.0, x_scale="jac", max_nfev=300)
    d = dict(start); d.update(zip(names, sl.x))
    r = sl.fun[sl.fun != 0]
    return d, float(np.median(np.abs(r))) if len(r) else 0.0


def assign(traces, sol, lens, lat, ve, cand, gate, k_px, step=6):
    """Each trail joined to the catalogue star (from cand) whose declination circle it follows within gate px (median)
    with its points inside the star's arc; a star takes the trail closest to its circle."""
    dec_c = C.vec_radec(ve[cand])[1]; ra_c = C.vec_radec(ve[cand])[0]
    sc = k_px
    best = {}
    for j, t in enumerate(traces):
        q = t["pts"][::step]
        if len(q) < 5:
            continue
        ev = cam_dirs_eq(q, sol, lens, lat)
        r_ra, r_de = C.vec_radec(ev)
        if np.std(r_de) * sc > gate:
            continue
        dm = float(np.median(r_de))
        for i in np.nonzero(np.abs(dec_c - dm) * sc < gate)[0]:
            ha = (sol["lst"] - ra_c[i] + 180) % 360 - 180
            ha_pt = ((-(r_ra - ra_c[i])) + 180) % 360 - 180 + ha
            if np.mean((ha_pt <= ha + 1.0) & (ha_pt >= ha - sol["span"] - 1.0)) < 0.9:
                continue
            dd = abs(dec_c[i] - dm) * sc
            c = int(cand[i])
            if c not in best or dd < best[c][1]:
                best[c] = (j, dd)
    used = {}
    for c, (j, dd) in sorted(best.items(), key=lambda kv: kv[1][1]):
        if j not in used:
            used[j] = c
    return [(j, c) for j, c in used.items()]


def run(card):
    cfg = CARDS[card]; dz = cfg["dense"]
    t0 = time.time()
    g, hp, m, s, m_end = load(cfg)
    H, W = hp.shape
    P, npx = pole_from_normals(g, m, np.array(dz["pole_start"]) * s, dz["pole_rad"] * s)
    print(card, "size", W, H, "scale", round(s, 4), "pole", P.round(2), "pixels", npx)
    cache = cfg["traced_cache"]
    traces = trace_all(hp, m, P, nseed=dz.get("nseed", 500), zseed=dz.get("zseed", 8.0), k_stop=dz.get("k_stop", 3.0),
                       min_len=dz.get("min_len", 60) * s)
    inner = ndi.binary_erosion(m_end, iterations=dz.get("end_margin", 6))
    rows = trail_rows(traces, P, inner)
    if not os.environ.get("SID_SHUFFLE"):
        np.save(cache, rows)
    print(f"  trails {len(rows)}, uncut ends A {int((rows[:, 4] == 0).sum())} B {int((rows[:, 7] == 0).sum())} ({time.time() - t0:.0f} s)")
    cat = C.load_bsc(); jd = C.jd_of(*cfg["date_cat"]); ve = C.apparent_radec(cat, jd)
    if os.environ.get("SID_SHUFFLE"):  # null test: right ascensions shuffled among the catalogue stars, nothing written
        r0, d0 = C.vec_radec(ve)
        ve = C.radec_vec(np.random.default_rng(int(os.environ["SID_SHUFFLE"])).permutation(r0), d0)
    ra, dec = C.vec_radec(ve)
    selb = np.nonzero(cat["v"] <= dz.get("vboot", 3.6))[0]
    rho_c, ra_c = 90 - dec[selb], ra[selb]
    ks = np.exp(np.linspace(math.log(dz["k_range"][0] * s), math.log(dz["k_range"][1] * s), dz.get("nk", 80)))
    spans = dz.get("spans", [dz.get("span")]); rho_max = dz.get("rho_max", 30.0); tol_rho = dz.get("tol_rho", 0.3)
    traces.sort(key=lambda t: -t["b"])
    tp = [(t["pts"], t["b"]) for t in traces]
    frs = {}
    best = (-1.0, None, None, 0, None)
    for k in ks:
        frs[k] = fragments(None, tp, P, k)
        for sp in spans:
            sc, cnt = coverage_score(frs[k], P, k, m, rho_c, ra_c, sp, rho_max, tol_rho)
            j = int(np.nanargmax(sc))
            if sc[j] > best[0]:
                best = (float(sc[j]), k, (j + 0.5) * 0.5, int(cnt[j]), sp)
    rng = np.random.default_rng(11)
    null = []
    for _ in range(dz.get("nshuf", 30)):
        rs = rng.permutation(ra_c)
        null.append(max(float(np.nanmax(coverage_score(frs[k], P, k, m, rho_c, ra_c, sp, rho_max, tol_rho, ras=rs)[0]))
                        for k in ks for sp in spans))
    span = best[4]
    print(f"  start: coverage score {best[0]:.3f} ({best[3]} stars) for end LST {best[2]:.2f}, span {span:.1f} at k {best[1] / s:.2f} px/deg "
          f"(full frame); shuffled right ascensions ({len(null)}): max {max(null):.3f}, mean {np.mean(null):.3f} ({time.time() - t0:.0f} s)")
    best = best[:4]
    nv, k, L0, _ = best
    f_loc = k * 180 / math.pi
    # start identifications: bright trails near the pole whose polar distance matches one catalogue star and whose
    # position angles lie inside that star's arc (local model)
    ids = []
    for j, t in enumerate(traces[:dz.get("nstart", 150)]):
        q = t["pts"][::4]
        rho, phi = rho_phi(q, "equidistant", f_loc, P[0], P[1], P)
        if len(q) < 10 or np.std(rho) > 0.4 or np.median(rho) > rho_max:
            continue
        r = float(np.median(rho))
        cand = [c for c in np.nonzero(np.abs(rho_c - r) < dz.get("tol_rho_pair", 0.8))[0]
                if np.mean((phi - (ra_c[c] - L0)) % 360 <= span + 2) > 0.95]
        if cand:
            c = min(cand, key=lambda c: abs(rho_c[c] - r))
            if all(cc != selb[c] for _, cc in ids):
                ids.append((j, int(selb[c])))
    print(f"  start identifications ({len(ids)}): {[C.name_of(cat['bayer'][c]) for _, c in ids]}")
    n_start = len(ids)
    lat = cfg["lat"]
    best = None
    for lens in dz["lenses"]:
        for f0 in dz.get("f_start", [k * 180 / math.pi * 0.8, k * 180 / math.pi, k * 180 / math.pi * 1.25]):
            for alt0 in dz.get("alt_start", (0, 15, 30, 45)):
                for lst0 in np.arange(0, 360, 30):
                    try:
                        sol, cost = curve_fit(traces, ids, rows, ve, lat, lens, dict(az=dz.get("az_start", 0.0), alt=alt0, lst=lst0,
                                              f=f0, cx=(W - 1) / 2, cy=(H - 1) / 2, k1=0.0, span=span), W, H, k, inner,
                                              free_span=False)
                    except Exception:
                        continue
                    if best is None or cost < best[1]:
                        best = (sol, cost, lens)
    sol, cost, lens = best
    print(f"  start camera: {lens} f {sol['f']:.1f} c ({sol['cx']:.1f}, {sol['cy']:.1f}) az {sol['az']:.2f} alt {sol['alt']:.2f} "
          f"lst {sol['lst']:.2f} span {sol['span']:.2f}; median trail residual {cost:.2f} px ({time.time() - t0:.0f} s)")
    # grow: every bright trail joined to the catalogue star whose circle and arc it follows, then the fit again
    vgrow = np.nonzero(cat["v"] <= dz.get("vgrow", 4.5))[0]
    for gate in dz.get("grow_gates", (12, 8, 5, 4)):
        ids = assign(traces[:dz.get("ngrow", 400)], sol, lens, lat, ve, vgrow, gate, k)
        sol, cost = curve_fit(traces[:dz.get("ngrow", 400)], ids, rows, ve, lat, lens, sol, W, H, k, inner)
        print(f"  grow gate {gate} px: {len(ids)} trails, median residual {cost:.2f} px, f {sol['f']:.1f} c ({sol['cx']:.1f}, {sol['cy']:.1f}) "
              f"k1 {sol['k1']:.4f} span {sol['span']:.2f}")
    span = sol["span"]
    import pickle
    if not os.environ.get("SID_SHUFFLE"):
        pickle.dump(dict(sol=sol, ids=ids, lens=lens, traces=traces, rows=rows, P=P, k=k, inner=inner), open(os.path.join(WORK, f"{card}_dense_state.pkl"), "wb"))
    # final: trail ends as star places (sid_fit), roll held 0, LST fitted
    det = rows[rows[:, 7] == 0][:, [5, 6, 2, 3]] if cfg.get("use_end", "B") == "B" else rows[rows[:, 4] == 0][:, [0, 1, 2, 3]]
    fixed = dict(lat=lat, lens=lens)
    free = ["az", "alt", "lst", "f", "cx", "cy", "k1"]
    start = dict(az=sol["az"], alt=sol["alt"], roll=0.0, lst=sol["lst"], f=sol["f"], cx=sol["cx"], cy=sol["cy"], k1=sol["k1"])
    gates = tuple(gg * s for gg in dz.get("final_gates", (30, 15, 8, 5, 3.5)))
    sol, pairs = F.iterate(det[:, :2], ve, cat["v"], start, fixed, free, W, H, gates=gates, vmax=cfg.get("vmax_fit", 5.5))
    q, ok, h = F.model_px([sol[n] for n in ["az", "alt", "roll", "lst", "f", "cx", "cy", "k1"]], fixed, ve)
    pi = np.array([p[0] for p in pairs]); pc = np.array([p[1] for p in pairs])
    rms = float(np.sqrt(np.mean(np.hypot(*(q[pc] - det[pi, :2]).T) ** 2))) if len(pairs) else float("nan")
    p0 = [(0, 0, c) for _, c in ids][:n_start]
    e = cfg.get("use_end", "B")
    print(f"  solved: {lens} n={len(pairs)} of {len(det)} ends, rms {rms:.2f} px  az {sol['az']:.2f} alt {sol['alt']:.2f} "
          f"lst {sol['lst']:.3f} f {sol['f']:.1f} c ({sol['cx']:.1f}, {sol['cy']:.1f}) k1 {sol['k1']:.4f} ({time.time() - t0:.0f} s)")
    if os.environ.get("SID_SHUFFLE"):
        print(f"  NULL seed {os.environ['SID_SHUFFLE']}: trails joined {len(ids)}, end pairs {len(pairs)}")
        return None
    out = dict(card=card, scale=s, W=W, H=H, lens=lens, triangle_matches=len(p0), sol={kk: (float(vv) if not isinstance(vv, dict) else vv)
               for kk, vv in sol.items()}, pairs=pairs, det=det.tolist(), jd_cat=jd, time_known=False)
    json.dump(out, open(os.path.join(WORK, f"{card}_solution.json"), "w"))
    json.dump(dict(pole_px=(P / s).tolist(), pole_pixels_used=npx, trails=len(rows), start_score=nv, start_k_px_per_deg=k / s,
                   start_lst=L0, span_deg=span, start_end=e, trail_ids=[[int(j), int(cat["hr"][c])] for j, c in ids],
                   shuffled_max=max(null), shuffled_mean=float(np.mean(null)), shuffles=len(null)),
              open(os.path.join(WORK, f"{card}_dense.json"), "w"), indent=1)
    return out


if __name__ == "__main__":
    for c in sys.argv[1:]:
        run(c)
