"""Annotated frames and per-frame records from the solutions of sid_run.py.
Usage: python3 sid_annotate.py CARD [CARD ...]. Writes ../img/CARD_annotated.webp and work/CARD_record.json."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sid_core as C, sid_fit as F
from sid_cards import CARDS, WORK
from scipy.optimize import least_squares
from scipy.spatial import cKDTree

Image.MAX_IMAGE_PIXELS = None
OUT = os.path.normpath(os.path.join(HERE, ".."))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
FONT = "/usr/share/fonts/TTF/DejaVuSans.ttf"
FONTB = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
NAMES_ORDER = ["az", "alt", "roll", "lst", "f", "cx", "cy", "k1"]
OUT_W = 2400


def slug(b):
    return C.name_of(b).lower().replace(" ", "-").replace(".", "")


def camera_full(js):
    s = js["scale"]; so = js["sol"]
    return dict(az=so["az"] % 360, alt=so["alt"], roll=so["roll"], lst=so["lst"] % 360, f=so["f"] / s, cx=so["cx"] / s, cy=so["cy"] / s,
                k1=so["k1"])


def proj(cam, lens, lat, ve, lst=None):
    p = [cam[n] for n in NAMES_ORDER]
    if lst is not None:
        p[3] = lst
    return F.model_px(p, dict(lat=lat, lens=lens), ve)


def pix_to_hor(cam, lens, px):
    v = C.unproject(np.asarray(px, float), lens, cam["f"], cam["cx"], cam["cy"], cam["k1"])
    Rc = C.cam_from_azaltroll(cam["az"], cam["alt"], cam["roll"])
    return v @ Rc  # camera -> horizon


def other_end_lst(cam, lens, lat, ve, cat_v, det_px, lst0, W, H):
    """LST of the other trail end with the camera held: scan, then a one-parameter least-squares fit."""
    use = np.nonzero(cat_v <= 4.5)[0]
    tree = cKDTree(det_px)
    best = (0, None)
    for d in np.arange(-150, 150.01, 0.1):
        q, ok, h = proj(cam, lens, lat, ve[use], lst0 + d)
        ins = ok & (h[:, 2] > 0) & (q[:, 0] > 0) & (q[:, 0] < W) & (q[:, 1] > 0) & (q[:, 1] < H)
        if not ins.any():
            continue
        dd, _ = tree.query(q[ins], k=1, distance_upper_bound=6)
        n = int(np.isfinite(dd).sum())
        if abs(d) > 0.5 and n > best[0]:
            best = (n, lst0 + d)
    if best[1] is None:
        return None, []
    lst = best[1]
    for gate in (8, 5, 4):
        q, ok, h = proj(cam, lens, lat, ve[use], lst)
        ins = np.nonzero(ok & (h[:, 2] > 0) & (q[:, 0] > 0) & (q[:, 0] < W) & (q[:, 1] > 0) & (q[:, 1] < H))[0]
        dd, j = tree.query(q[ins], k=1)
        pairs = [(int(j[k]), int(use[ins[k]])) for k in range(len(ins)) if dd[k] < gate]
        if len(pairs) < 4:
            break
        pi = np.array([p[0] for p in pairs]); pc = np.array([p[1] for p in pairs])

        def res(x):
            qq, _, _ = proj(cam, lens, lat, ve[pc], x[0])
            return (qq - det_px[pi]).ravel()
        lst = float(least_squares(res, [lst], loss="soft_l1", f_scale=2.0).x[0])
    return lst, pairs


def targeted_end(gray, pred, direction, win=60, k=5.0):
    """Trail end next to a computed place, for a star left out of the automatic set (its end lies at the edge of the
    sky region used for detection). The streak with the largest summed residual within win px of the computed place is
    taken; its end is the mean of its pixels within 2 px of its furthest point along the direction of motion."""
    from scipy import ndimage as ndi
    x0, y0 = int(pred[0]) - 2 * win, int(pred[1]) - 2 * win
    x0c, y0c = max(x0, 0), max(y0, 0)
    sub = gray[y0c:int(pred[1]) + 2 * win, x0c:int(pred[0]) + 2 * win]
    hp = sub - ndi.median_filter(sub, size=21)
    noise = 1.4826 * np.median(np.abs(hp - np.median(hp)))
    lab, n = ndi.label(ndi.gaussian_filter(hp, 1.0) > k * noise)
    best = None
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(xs) < 20:
            continue
        xs = xs + x0c; ys = ys + y0c
        dmin = np.min(np.hypot(xs - pred[0], ys - pred[1]))
        if dmin > win:
            continue
        fl = float(hp[ys - y0c, xs - x0c].sum())
        if best is None or fl > best[0]:
            best = (fl, xs, ys)
    if best is None:
        return None
    _, xs, ys = best
    if direction is None:  # streak mid point
        P = np.stack([xs, ys], 1).astype(float); c = P.mean(0)
        ax = np.linalg.svd(P - c, full_matrices=False)[2][0]
        t = (P - c) @ ax; tm = (t.max() + t.min()) / 2
        sel = np.abs(t - tm) < 1.5
        return [float(xs[sel].mean()), float(ys[sel].mean())]
    t = (xs - pred[0]) * direction[0] + (ys - pred[1]) * direction[1]
    sel = t >= t.max() - 2
    return [float(xs[sel].mean()), float(ys[sel].mean())]


def load_display(cfg):
    """The frame as shown in the figures: the source image, times a linear display gain where the card sets one."""
    im = Image.open(cfg["path"]).convert("RGB")
    g = cfg.get("display_gain")
    if cfg.get("display_clean"):  # frame minus its local background (15 px median) and minus the fixed-pattern map
        from scipy import ndimage as ndi
        a = np.asarray(im, float)
        a = a - ndi.median_filter(a, size=(15, 15, 1)) - np.clip(np.load(cfg["display_clean"]), 0, None)
        im = Image.fromarray(np.clip(a * (g or 1), 0, 255).astype("uint8"))
    elif g:
        im = Image.fromarray(np.clip(np.asarray(im, float) * g, 0, 255).astype("uint8"))
    return im


def run(card):
    cfg = CARDS[card]
    js = json.load(open(os.path.join(WORK, f"{card}_solution.json")))
    s = js["scale"]; lens = js["lens"]; lat = cfg["lat"]
    cat = C.load_bsc(); ve = C.apparent_radec(cat, js["jd_cat"])
    cam = camera_full(js)
    im = load_display(cfg); W, H = im.size
    det = np.array(js["det"]); det_px = det[:, :2] / s
    pairs = js["pairs"]
    q, ok, h = proj(cam, lens, lat, ve)
    rec = dict(card=card, source_image=os.path.basename(cfg["path"]), image_size=[W, H], lens_rule=lens,
               site=dict(lat_deg=lat, lon_deg=cfg["lon"], **({"elev_m": cfg["elev"]} if cfg.get("elev") else {})), camera=dict(
                   axis_azimuth_deg=cam["az"], axis_altitude_deg=cam["alt"], roll_deg=cam["roll"], focal_px=cam["f"],
                   centre_px=[cam["cx"], cam["cy"]], k1=cam["k1"]), lst_deg=cam["lst"], lst_hours=cam["lst"] / 15,
               time_known=js["time_known"], measured_feature={"points": "star image centre", "trails": "streak mid point",
                                                              "traced": "trail end"}[cfg["kind"]])
    if cfg["kind"] == "traced":
        rec["measured_feature"] = f"trail end {cfg.get('use_end', 'B')}"
    # matched stars
    stars = []
    for i, c in pairs:
        mpx = det_px[i]; ppx = q[c]
        mh = pix_to_hor(cam, lens, mpx[None])[0]
        alt_m, az_m = C.hor_altaz(mh); alt_c, az_c = C.hor_altaz(h[c])
        stars.append(dict(hr=int(cat["hr"][c]), bsc_name=cat["bayer"][c], name=C.name_of(cat["bayer"][c]) or f"HR {int(cat['hr'][c])}", vmag=float(cat["v"][c]),
                          ra_j2000_deg=float(cat["ra"][c]), dec_j2000_deg=float(cat["dec"][c]),
                          measured_px=[float(mpx[0]), float(mpx[1])], predicted_px=[float(ppx[0]), float(ppx[1])],
                          residual_px=float(np.hypot(*(ppx - mpx))), residual_deg=float(C.ang(mh, h[c])),
                          alt_computed_deg=float(alt_c), az_computed_deg=float(az_c),
                          alt_measured_deg=float(alt_m), az_measured_deg=float(az_m),
                          southern=bool(cat["dec"][c] < 0), table7=cat["bayer"][c] in C.TABLE7))
    stars.sort(key=lambda r: r["vmag"])
    rp = np.array([r["residual_px"] for r in stars]); rd = np.array([r["residual_deg"] for r in stars])
    rec["fit"] = dict(matched=len(stars), rms_px=float(np.sqrt((rp ** 2).mean())), median_px=float(np.median(rp)),
                      rms_deg=float(np.sqrt((rd ** 2).mean())), max_px=float(rp.max()), vmag_limit_matched=5.5,
                      final_gate_px=(cfg.get("gates") or (3.5,))[-1] / s, catalogue_stars_in_frame=None)
    ins = ok & (h[:, 2] > 0) & (q[:, 0] >= 0) & (q[:, 0] < W) & (q[:, 1] >= 0) & (q[:, 1] < H)
    rec["fit"]["catalogue_stars_in_frame_v_le_4"] = int((ins & (cat["v"] <= 4.0)).sum())
    rec["fit"]["matched_v_le_4"] = int(sum(1 for r in stars if r["vmag"] <= 4.0))
    rec["fit"].pop("catalogue_stars_in_frame")
    rec["stars"] = stars
    # trail ends: LST of the other end
    other = None
    if cfg["kind"] == "traced":
        tr = np.load(cfg["traced_cache"]) / np.array([s, s, 1, 1 / s, 1, s, s, 1, s, s])
        eo = "A" if cfg.get("use_end", "B") == "B" else "B"
        od = tr[tr[:, 4] == 0][:, [0, 1]] if eo == "A" else tr[tr[:, 7] == 0][:, [5, 6]]
        lst_o, pairs_o = other_end_lst(cam, lens, lat, ve, cat["v"], od, cam["lst"], W, H)
        if lst_o is not None:
            span = (cam["lst"] - lst_o + 180) % 360 - 180
            other = dict(end=eo, lst_deg=lst_o % 360, matched=len(pairs_o), span_deg=abs(span), span_hours_sidereal=abs(span) / 15,
                         span_minutes_clock=abs(span) / 15 * 60 * 0.9972696)
            rec["other_end"] = other
    # Table 7 stars in the frame
    t7 = []
    for c in range(len(cat["hr"])):
        b = cat["bayer"][c]
        if b in C.TABLE7:
            inside = bool(ok[c] and 0 <= q[c, 0] < W and 0 <= q[c, 1] < H)
            alt_c, az_c = C.hor_altaz(h[c])
            t7.append(dict(hr=int(cat["hr"][c]), bsc_name=b, name=C.name_of(b), dec_j2000_deg=float(cat["dec"][c]),
                           alt_computed_deg=float(alt_c), az_computed_deg=float(az_c), in_frame=bool(inside and alt_c > 0),
                           predicted_px=[float(q[c, 0]), float(q[c, 1])] if inside else None,
                           matched=any(r["hr"] == int(cat["hr"][c]) for r in stars)))
    if cfg["kind"] in ("traced", "trails"):
        gray = np.asarray(im.convert("L"), float)
        for t in t7:
            if t["in_frame"] and not t["matched"]:
                c = int(np.nonzero(cat["hr"] == t["hr"])[0][0])
                p1, _, _ = proj(cam, lens, lat, ve[c:c + 1]); p0, _, _ = proj(cam, lens, lat, ve[c:c + 1], cam["lst"] - 0.5)
                d = p1[0] - p0[0]; d = d / np.linalg.norm(d)
                if cfg.get("use_end", "B") == "A":
                    d = -d
                m = targeted_end(gray, p1[0], d if cfg["kind"] == "traced" else None)
                if m:
                    mh = pix_to_hor(cam, lens, np.array([m]))[0]
                    alt_m, az_m = C.hor_altaz(mh)
                    t["targeted"] = dict(method=("trail end" if cfg["kind"] == "traced" else "streak mid point") + " next to the computed place (outside the automatic set)",
                                         measured_px=m, residual_px=float(np.hypot(m[0] - p1[0][0], m[1] - p1[0][1])),
                                         residual_deg=float(C.ang(mh, F.hor_vectors(ve[c:c + 1], lat, cam["lst"])[0])),
                                         alt_measured_deg=float(alt_m), az_measured_deg=float(az_m))
    rec["table7"] = t7
    # ------------------------------------------------------------ drawing
    sc = cfg.get("annotate_scale", 1.0)  # small frames are drawn enlarged
    imo = im.copy() if sc == 1.0 else im.resize((round(W * sc), round(H * sc)), Image.LANCZOS)
    kk = max(1.0, W * sc / 2400)
    dr = ImageDraw.Draw(imo, "RGBA")
    fs = max(14, int(W * sc / 110))
    font = ImageFont.truetype(FONT, fs); fontb = ImageFont.truetype(FONTB, fs + 2)
    Wo, Ho = imo.size

    def line_from(vecs_h, col, width=2, dash=None):
        pts = []
        Rc = C.cam_from_azaltroll(cam["az"], cam["alt"], cam["roll"])
        qq, okk = C.project(vecs_h @ Rc.T, lens, cam["f"], cam["cx"], cam["cy"], cam["k1"])
        front = (vecs_h @ Rc.T)[:, 2] > 0.05
        seg = []
        for (x, y), o in zip(qq * sc, okk & front):
            if o and -200 < x < Wo + 200 and -200 < y < Ho + 200:
                seg.append((x, y))
            else:
                if len(seg) > 1:
                    pts.append(seg)
                seg = []
        if len(seg) > 1:
            pts.append(seg)
        for sgm in pts:
            if dash:
                for k in range(0, len(sgm) - 1, 2):
                    dr.line(sgm[k:k + 2], fill=col, width=width)
            else:
                dr.line(sgm, fill=col, width=width)
    # computed celestial equator and horizon
    t = np.radians(np.arange(0, 360.01, 0.25))
    eqv = np.stack([np.cos(t), np.sin(t), np.zeros_like(t)], 1) @ C.eq_to_hor(lat, cam["lst"]).T
    line_from(eqv, (255, 196, 40, 230), 3)
    az = np.radians(np.arange(0, 360.01, 0.25))
    hv = np.stack([np.sin(az), np.cos(az), np.zeros_like(az)], 1)
    line_from(hv, (120, 220, 120, 200), 2, dash=True)
    # predicted arcs for trail images: from the other end to the measured end
    labelled = [r for r in stars if r["southern"] and (r["vmag"] <= 3.6 or r["table7"])]
    labelled += [r for r in stars if not r["southern"] and r["vmag"] <= (1.5 if labelled else 3.0)]
    if other:
        for r in labelled:
            c = int(np.nonzero(cat["hr"] == r["hr"])[0][0])
            l0, l1 = other["lst_deg"], cam["lst"]
            d = (l1 - l0 + 180) % 360 - 180
            arc = []
            for ll in np.linspace(l0, l0 + d, 60):
                arc.append(F.hor_vectors(ve[c:c + 1], lat, ll)[0])
            line_from(np.array(arc), (255, 120, 40, 170) if r["southern"] else (90, 200, 255, 170), 2)
    for r in stars:
        x, y = r["predicted_px"][0] * sc, r["predicted_px"][1] * sc
        col = (255, 140, 40, 255) if r["southern"] else (90, 200, 255, 255)
        rr = (9 if r in labelled else 6) * kk
        dr.ellipse((x - rr, y - rr, x + rr, y + rr), outline=col, width=round(2 * kk))
        mx, my = r["measured_px"][0] * sc, r["measured_px"][1] * sc
        q3 = 3 * kk
        dr.line((mx - q3, my, mx + q3, my), fill=(255, 255, 255, 255), width=round(kk)); dr.line((mx, my - q3, mx, my + q3), fill=(255, 255, 255, 255), width=round(kk))
    boxes = []
    for r in labelled:
        x, y = r["predicted_px"][0] * sc, r["predicted_px"][1] * sc
        col = (255, 170, 80, 255) if r["southern"] else (140, 215, 255, 255)
        txt = f"{r['name']}  Dec {r['dec_j2000_deg']:+.1f}°"
        tx, ty = x + 12 * kk, y - fs - 2
        bb = dr.textbbox((tx, ty), txt, font=fontb)
        if bb[2] > Wo - 4:
            tx = x - 12 * kk - (bb[2] - bb[0]); bb = dr.textbbox((tx, ty), txt, font=fontb)
        for _ in range(6):
            if not any(bb[0] < o[2] and o[0] < bb[2] and bb[1] < o[3] and o[1] < bb[3] for o in boxes):
                break
            ty += fs + 8; bb = dr.textbbox((tx, ty), txt, font=fontb)
        boxes.append(bb)
        dr.rectangle((bb[0] - 3, bb[1] - 2, bb[2] + 3, bb[3] + 2), fill=(0, 0, 0, 150))
        dr.text((tx, ty), txt, font=fontb, fill=col)
    labelled_t7 = []
    for t in t7:
        if t["in_frame"] and not t["matched"]:
            x, y = t["predicted_px"][0] * sc, t["predicted_px"][1] * sc
            q = 11 * kk
            dr.rectangle((x - q, y - q, x + q, y + q), outline=(255, 90, 90, 255), width=round(2 * kk))
            txt = f"{t['name']}  Dec {t['dec_j2000_deg']:+.1f}°"
            if t.get("targeted"):
                mx, my = t["targeted"]["measured_px"][0] * sc, t["targeted"]["measured_px"][1] * sc
                q4 = 4 * kk
                dr.line((mx - q4, my, mx + q4, my), fill=(255, 255, 255, 255), width=round(2 * kk)); dr.line((mx, my - q4, mx, my + q4), fill=(255, 255, 255, 255), width=round(2 * kk))
                labelled_t7.append(t)
            tx, ty = x + 14 * kk, y + 4
            bb = dr.textbbox((tx, ty), txt, font=fontb)
            if bb[2] > Wo - 4:
                tx = x - 14 * kk - (bb[2] - bb[0]); bb = dr.textbbox((tx, ty), txt, font=fontb)
            dr.rectangle((bb[0] - 3, bb[1] - 2, bb[2] + 3, bb[3] + 2), fill=(0, 0, 0, 150))
            dr.text((tx, ty), txt, font=fontb, fill=(255, 140, 140))
    # legend
    leg = [((255, 140, 40), "catalogue star, Dec < 0 (computed place)"), ((90, 200, 255), "catalogue star, Dec >= 0 (computed place)"),
           ((255, 255, 255), "+ measured place in the frame"), ((255, 196, 40), "celestial equator, Dec 0 (computed)"),
           ((120, 220, 120), "horizon, altitude 0 (computed)")]
    if any(t["in_frame"] and not t["matched"] for t in t7):
        leg.append(((255, 90, 90), "Table 7 star: computed place; + measured next to it, outside the fit"))
    if other:
        leg.append(((255, 120, 40), "computed path of the star between the two trail ends"))
    lh = fs + 8
    bx0, by0 = 14, (Ho - 14 - lh * len(leg) - 10) if cfg.get("legend", "bottom") == "bottom" else 14
    dr.rectangle((bx0, by0, bx0 + fs * 33, by0 + lh * len(leg) + 10), fill=(0, 0, 0, 170))
    for k, (col, txt) in enumerate(leg):
        yy = by0 + 8 + k * lh
        dr.rectangle((bx0 + 8, yy + 3, bx0 + 8 + fs, yy + 3 + fs - 4), outline=col, width=2)
        dr.text((bx0 + 16 + fs, yy), txt, font=font, fill=(235, 235, 235))
    out = os.path.join(IMG, f"{card}_annotated.webp")
    imo.save(out, quality=80, method=4)
    rec["labelled"] = [dict(hr=r["hr"], text=f"{r['name']}  Dec {r['dec_j2000_deg']:+.1f}°", name=r["name"], southern=r["southern"],
                            measured_px=r["measured_px"], ra_j2000_deg=r["ra_j2000_deg"], dec_j2000_deg=r["dec_j2000_deg"],
                            alt_measured_deg=r["alt_measured_deg"], az_measured_deg=r["az_measured_deg"], targeted=False) for r in labelled]
    rec["labelled"] += [dict(hr=t["hr"], text=f"{t['name']}  Dec {t['dec_j2000_deg']:+.1f}°", name=t["name"], southern=True,
                             measured_px=t["targeted"]["measured_px"], ra_j2000_deg=float(cat["ra"][int(np.nonzero(cat["hr"] == t["hr"])[0][0])]),
                             dec_j2000_deg=t["dec_j2000_deg"], alt_measured_deg=t["targeted"]["alt_measured_deg"],
                             az_measured_deg=t["targeted"]["az_measured_deg"], targeted=True) for t in labelled_t7]
    rec["annotated_image"] = os.path.relpath(out, OUT)
    rec["annotated_scale"] = sc
    if cfg.get("display_gain") or sc != 1.0:
        rec["display_note"] = ", ".join(x for x in (f"brightness times {cfg['display_gain']:g} (linear display gain)" if cfg.get("display_gain") else "",
                                                     f"drawn {sc:g} times enlarged" if sc != 1.0 else "") if x)
    json.dump(rec, open(os.path.join(WORK, f"{card}_record.json"), "w"), indent=1)
    print(card, "matched", len(stars), "rms px", round(rec["fit"]["rms_px"], 2), "southern", sum(r["southern"] for r in stars),
          "other end", other)
    return rec


if __name__ == "__main__":
    for c in sys.argv[1:]:
        run(c)
