"""Solve one frame: detection, triangle hypotheses against the Yale Bright Star Catalogue, final fit in the horizon frame.
Usage: python3 sid_run.py CARD (cards in sid_cards.py). Writes work/CARD_solution.json."""
import json, math, os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sid_core as C, sid_solve as S, sid_fit as F
from sid_cards import CARDS, WORK


def sky_mask(shape, cfg, scale):
    H, W = shape
    m = np.zeros(shape, bool)
    yy, xx = np.mgrid[0:H, 0:W]
    m[:] = True
    if "sky_poly" in cfg:  # polygon in full-resolution pixels: sky inside
        from PIL import Image, ImageDraw
        im = Image.new("L", (W, H), 0)
        ImageDraw.Draw(im).polygon([(x * scale, y * scale) for x, y in cfg["sky_poly"]], fill=1)
        m &= np.asarray(im, bool)
    if "circle" in cfg:
        cx, cy, r = [v * scale for v in cfg["circle"]]
        m &= (xx - cx) ** 2 + (yy - cy) ** 2 < r ** 2
    if cfg.get("excl_polys"):  # polygons in full-resolution pixels: not sky
        from PIL import Image, ImageDraw
        im = Image.new("L", (W, H), 0)
        for pg in cfg["excl_polys"]:
            ImageDraw.Draw(im).polygon([(x * scale, y * scale) for x, y in pg], fill=1)
        m &= ~np.asarray(im, bool)
    for x0, y0, x1, y1 in cfg.get("masks", []):
        m[int(y0 * scale):int(y1 * scale), int(x0 * scale):int(x1 * scale)] = False
    e = cfg.get("edge", 6)
    m[:e] = m[-e:] = False; m[:, :e] = m[:, -e:] = False
    return m


def detections(cfg):
    g, rgb, s = S.load_gray(cfg.get("det_path", cfg["path"]), maxside=cfg.get("maxside"))
    H, W = g.shape
    m = sky_mask(g.shape, cfg, s)
    if cfg["kind"] == "points":
        det, noise = S.detect_points(g, m, **cfg.get("det", {}))
    elif cfg["kind"] == "traced":
        tr = np.load(cfg["traced_cache"]) if cfg.get("traced_cache") and os.path.exists(cfg["traced_cache"]) else traced(g, m, cfg)
        if cfg.get("traced_cache"):
            np.save(cfg["traced_cache"], tr)
        e = cfg.get("use_end", "A")
        if e == "A":
            det = tr[tr[:, 4] == 0][:, [0, 1, 2, 3]]
        elif e == "B":
            det = tr[tr[:, 7] == 0][:, [5, 6, 2, 3]]
        else:
            det = tr[:, [8, 9, 2, 3]]
    else:
        det, noise = S.detect_trails(g, m, **cfg.get("det", {}))
        # keep streaks whose both ends lie inside the sky mask, away from its border
        from scipy import ndimage as ndi
        inner = ndi.binary_erosion(m, iterations=cfg.get("end_margin", 4))
        keep = [inner[int(round(r[6])), int(round(r[5]))] and inner[int(round(r[8])), int(round(r[7]))] for r in det]
        det = det[np.array(keep, bool)] if len(det) else det
    return det, W, H, s


def traced(g, m, cfg):
    """Seeds from detect_trails, each followed to both ends with trace_trail. Ends are ordered: end A is the end that
    comes first along cfg['order'] (a fixed image direction (dx, dy), or 'pole' with cfg['pole_px'] and the sense).
    Rows: xA, yA, brightness, length, cutA, xB, yB, cutB, xmid, ymid."""
    from scipy import ndimage as ndi
    seeds, noise = S.detect_trails(g, m, **cfg.get("det", {}))
    hp = g - ndi.median_filter(g, size=2 * cfg.get("det", {}).get("sigma_bg", 8) + 1)
    hp = ndi.gaussian_filter(hp, 0.8)
    v = hp[m]; noise = 1.4826 * np.median(np.abs(v - np.median(v)))
    inner = ndi.binary_erosion(m, iterations=4)
    out = []
    for r in seeds[:cfg.get("nseed", 150)]:
        d = np.array([r[7] - r[5], r[8] - r[6]]); d /= np.linalg.norm(d) + 1e-12
        e1, e2, pts = S.trace_trail(hp, noise, r[0], r[1], d, m, k_stop=cfg.get("k_stop", 2.5))
        pts = np.array(pts)
        L = float(np.sum(np.hypot(*np.diff(pts, axis=0).T))) if len(pts) > 1 else 0
        if L < cfg.get("min_traced", 30):
            continue
        cut1 = not inner[int(round(e1[1])), int(round(e1[0]))]
        cut2 = not inner[int(round(e2[1])), int(round(e2[0]))]
        if cfg.get("order") == "pole":
            px, py = cfg["pole_px"][0] * g.shape[1] / cfg["full_w"], cfg["pole_px"][1] * g.shape[1] / cfg["full_w"]
            a1 = math.atan2(e1[1] - py, e1[0] - px); a2 = math.atan2(e2[1] - py, e2[0] - px)
            first1 = ((a2 - a1 + math.pi) % (2 * math.pi) - math.pi) * cfg.get("sense", 1) > 0
        else:
            od = cfg["order"]
            first1 = (e2[0] - e1[0]) * od[0] + (e2[1] - e1[1]) * od[1] > 0
        A, B, cA, cB = (e1, e2, cut1, cut2) if first1 else (e2, e1, cut2, cut1)
        mid = pts[len(pts) // 2]
        out.append((A[0], A[1], r[2], L, float(cA), B[0], B[1], float(cB), mid[0], mid[1]))
    out = np.array(out)
    # one row per trail: drop rows whose ends repeat an earlier (brighter) row
    keep = []
    for i, r in enumerate(out):
        if any(math.hypot(r[0] - out[j][0], r[1] - out[j][1]) < 4 and math.hypot(r[5] - out[j][5], r[6] - out[j][6]) < 4 for j in keep):
            continue
        keep.append(i)
    return out[keep]


def run(card):
    cfg = CARDS[card]
    t0 = time.time()
    det, W, H, s = detections(cfg)
    print(card, "detections", len(det), "size", W, H, "scale", s)
    cat = C.load_bsc()
    jd = cfg.get("jd_cat") or C.jd_of(*cfg["date_cat"])
    ve = C.apparent_radec(cat, jd)
    lat = cfg["lat"]
    vtri = cfg.get("vtri", 3.5); vall = cfg.get("vall", 4.5)
    sel = np.nonzero(cat["v"] <= vall)[0]
    tri = np.nonzero(cat["v"][sel] <= vtri)[0]
    maxside = cfg.get("maxside_tri", 45)
    ct, cver = C.triangles(ve[sel], tri, maxside) if cfg.get("solver") != "pole" else (None, None)
    best = None
    for lens, f0 in cfg["lens_f"]:
        f0s = f0 * s
        cx0, cy0 = (cfg["center"][0] * s, cfg["center"][1] * s) if cfg.get("center") else ((W - 1) / 2, (H - 1) / 2)
        un = lambda px, sc, lens=lens, f0s=f0s, cx0=cx0, cy0=cy0: C.unproject(px, lens, f0s * sc, cx0, cy0)
        if cfg.get("solver") == "pole":
            fs = np.exp(np.linspace(math.log(cfg.get("scale_range", (0.6, 1.7))[0]), math.log(cfg.get("scale_range", (0.6, 1.7))[1]), 80))
            n, R, sc = C.solve_pole(det[:cfg.get("nver", 60), :2], un, np.array(cfg["pole_px"]) * s, ve[sel], cat["v"][sel], fs,
                                    tol_match=cfg.get("tol_match", 0.3), tol_p=cfg.get("tol_p", 0.3))
        else:
            n, R, sc = C.solve_scaled(det[:cfg.get("nver", 60), :2], un, ve[sel], ct, cver, ndet=cfg.get("ndet", 15),
                                      tol_match=cfg.get("tol_match", 0.25), maxside=maxside,
                                      scale_range=cfg.get("scale_range", (0.6, 1.7)))
        print(f"  {lens:13s} f0 {f0s:8.1f} matched {n} f {f0s * sc:8.1f}  ({time.time() - t0:.0f} s)")
        if R is not None and (best is None or n > best[0]):
            best = (n, lens, f0s * sc, R)
    n, lens, f, R = best
    fixed = dict(lat=lat, lens=lens)
    if cfg.get("time_utc"):
        jd_t = C.jd_of(*cfg["time_utc"])
        lst = (C.gast_deg(jd_t) + cfg["lon"]) % 360
        Rc = R @ C.eq_to_hor(lat, lst).T
        az, alt, roll = C.azaltroll_from_cam(Rc)
        free = ["az", "alt", "roll", "f", "cx", "cy", "k1"]
    else:
        az, alt, roll, lst = F.eq_R_to_azaltlst(R, lat, cfg.get("alt_hint", 20))
        free = ["az", "alt", "lst", "f", "cx", "cy", "k1"]
    if cfg.get("hold_center"):
        free = [x for x in free if x not in ("cx", "cy")]
    start = dict(az=az, alt=alt, roll=roll, lst=lst, f=f, cx=(W - 1) / 2, cy=(H - 1) / 2, k1=0.0)
    if cfg.get("center"):
        start["cx"], start["cy"] = cfg["center"][0] * s, cfg["center"][1] * s
    sol, pairs = F.iterate(det[:, :2], ve, cat["v"], start, fixed, free, W, H, gates=cfg.get("gates", (30, 15, 8, 5, 3.5)),
                           vmax=cfg.get("vmax_fit", 5.5))
    q, ok, h = F.model_px([sol[n] for n in ["az", "alt", "roll", "lst", "f", "cx", "cy", "k1"]], fixed, ve)
    pi = np.array([p[0] for p in pairs]); pc = np.array([p[1] for p in pairs])
    r = np.hypot(*(q[pc] - det[pi, :2]).T)
    print(f"  solved: {lens} n={len(pairs)} rms {math.sqrt((r ** 2).mean()):.2f} px  az {sol['az']:.2f} alt {sol['alt']:.2f} "
          f"roll {sol['roll']:.2f} lst {sol['lst']:.3f} f {sol['f']:.1f} k1 {sol['k1']:.4f}")
    out = dict(card=card, scale=s, W=W, H=H, lens=lens, triangle_matches=n, sol={k: (float(v) if not isinstance(v, dict) else v)
               for k, v in sol.items()}, pairs=pairs, det=det.tolist(), jd_cat=jd, time_known=bool(cfg.get("time_utc")))
    json.dump(out, open(os.path.join(WORK, f"{card}_solution.json"), "w"))
    return out


if __name__ == "__main__":
    for c in sys.argv[1:]:
        run(c)
