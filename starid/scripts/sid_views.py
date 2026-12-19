"""Second set of views for each solved frame (run after sid_annotate.py and sid_stellarium.py):
 1. Stellarium render labelled with exactly the stars labelled on the photo (LabelMgr labels attached to the Stellarium
    star objects; labelEquatorial at the catalogue J2000 place where the HR lookup returns another star).
 2. Linked stars: the labelled stars joined in groups of 2 or 3 nearest neighbours on the photo (measured places) and on
    the render (Stellarium's own places: its apparent alt/az through its projection, then the centroid of the rendered
    star within 8 px in a label-free render).
 3. Stellarium trails: frames over the same span as the footage, stacked (per-pixel maximum), next to the photo
    resampled to the same projection.
 4. Field: a wide Stellarium view with the camera field from the recorded camera and lens (Oculars plugin sensor frame)
    where these are recorded, and the field from the solution.
Usage: python3 sid_views.py CARD [CARD ...]. Writes ../img/CARD_*.webp and work/CARD_views.json."""
import json, math, os, re, shutil, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sid_core as C, sid_fit as F
from sid_cards import CARDS, WORK
from sid_annotate import pix_to_hor, OUT, IMG, FONT, FONTB, proj as model_proj, load_display
import sid_stellarium as S

Image.MAX_IMAGE_PIXELS = None
TMP = S.TMP; USER = S.USER; SHOTS = S.SHOTS
RW = 2400  # render width
GROUP_COL = [(255, 99, 99), (99, 210, 255), (255, 210, 70), (140, 255, 140), (230, 130, 255), (255, 160, 60),
             (90, 255, 220), (255, 120, 200), (180, 180, 255), (200, 255, 90), (255, 255, 255), (120, 200, 160)]
# recorded camera and lens (file metadata as listed in the gallery catalogue; sensor sizes from the maker's specification)
CAMERAS = {
    "MaunaKea_Hawaii_N19.8_Dunens_2013": dict(
        body="Canon EOS 5D Mark III", lens="EF24-70mm f/2.8L II USM at 24 mm", focal_mm=24.0, aperture=2.8,
        sensor_mm=(36.0, 24.0), sensor_px=(5760, 3840),
        source="body, lens and focal length: file metadata (EXIF) of the Flickr original; sensor 36 x 24 mm, 5760 x 3840 px: "
               "Canon EOS 5D Mark III specification"),
    "MaunaKea_Hawaii_N19.8_NOIRLab_2024": dict(body=None, lens="16.0 mm f/2.0 (file metadata)", focal_mm=16.0,
                                               source="lens focal length: file metadata; camera body and sensor size not recorded"),
    "MaunaKea_Hawaii_N19.8_Gemini_2006_fulldome": dict(body=None, lens="8.0 mm (file metadata)", focal_mm=8.0,
                                                       source="lens focal length: file metadata; camera body and sensor size not recorded"),
    "MaunaLoa_Hawaii_N19.5_ATLAS_2026_blind14": dict(
        body=None, lens="10.0 mm f/4 on a Canon EOS 5D Mark III (file metadata)", focal_mm=10.0,
        source="camera, lens and focal length: file metadata of the frame; the published frame is resampled to 768 x 931 px, so the "
               "sensor scale of the frame is not known"),
}


def load(card):
    rec = json.load(open(os.path.join(WORK, f"{card}_record.json")))
    W, H = rec["image_size"]; cm = rec["camera"]
    cam = dict(az=cm["axis_azimuth_deg"], alt=cm["axis_altitude_deg"], roll=cm["roll_deg"], lst=rec["lst_deg"], f=cm["focal_px"],
               cx=cm["centre_px"][0], cy=cm["centre_px"][1], k1=cm["k1"])
    return rec, W, H, cam


class View:
    """Stellarium's view: centre direction (alt, az), roll 0, its projection, frame w x h, focal length fs px."""

    def __init__(self, lens, alt, az, fs, w, h):
        self.lens, self.alt, self.az, self.fs, self.w, self.h = lens, alt, az, fs, w, h
        self.R = C.cam_from_azaltroll(az, alt, 0.0)

    def hor_to_px(self, hv):
        q, ok = C.project(hv @ self.R.T, self.lens, self.fs, self.w / 2, self.h / 2)
        return q, ok & ((hv @ self.R.T)[..., 2] > -0.99)

    def px_to_hor(self, px):
        return C.unproject(px, self.lens, self.fs, self.w / 2, self.h / 2) @ self.R

    def fov(self):
        return S.fov_for(self.lens, self.fs, self.h / 2)

    def zoom_fov(self):
        """Stellarium's field of view spans the smaller side of the window (the height for a landscape frame)."""
        return S.fov_for(self.lens, self.fs, min(self.w, self.h) / 2)


def altaz_vec(alt, az):
    a, z = np.radians(alt), np.radians(az)
    return np.stack([np.cos(a) * np.sin(z), np.cos(a) * np.cos(z), np.sin(a)], -1)


def stel_script(rec, iso, view, labels=(), milkyway=True, planets=False, shots=(), extra=(), names=(), lines=False):
    lat, lon = rec["site"]["lat_deg"], rec["site"]["lon_deg"]
    L = ['core.setGuiVisible(false);', f'core.setObserverLocation({lon}, {lat}, {rec["site"].get("elev_m", S.ELEV)}, 0, "site", "Earth");',
         f'core.setDate("{iso}", "utc");', 'core.setTimeRate(0);',
         'LandscapeMgr.setFlagLandscape(false);', 'LandscapeMgr.setFlagAtmosphere(false);', 'LandscapeMgr.setFlagFog(false);',
         'LandscapeMgr.setFlagCardinalPoints(false);', f'GridLinesMgr.setFlagEquatorLine({str(lines).lower()});',
         f'GridLinesMgr.setFlagHorizonLine({str(lines).lower()});', 'StarMgr.setFlagLabels(false);',
         f'SolarSystem.setFlagPlanets({str(planets).lower()});', 'SolarSystem.setFlagLabels(false);',
         f'MilkyWay.setFlagShow({str(milkyway).lower()});', 'ConstellationMgr.setFlagLines(false);', 'ConstellationMgr.setFlagLabels(false);',
         'NebulaMgr.setFlagHints(false);', 'StelSkyDrawer.setFlagTwinkle(false);',
         f'core.setProjectionMode("{S.PROJ[view.lens]}");', 'StelMovementMgr.setFlagEnableMouseNavigation(false);',
         f'core.moveToAltAzi({view.alt}, {view.az}, 0);', f'StelMovementMgr.zoomTo({view.zoom_fov()}, 0);']
    L += list(extra)
    for (text, obj, ra, dec, col, fsz) in labels:
        if obj:
            L.append(f'LabelMgr.labelObject("{text}", "{obj}", true, {fsz}, "{col}", "NE");')
        else:
            L.append(f'LabelMgr.labelEquatorial("{text}", "{ra}", "{dec}", true, {fsz}, "{col}", "NE", -1.0, true);')
    L.append('core.wait(1.5);')
    for n in names:
        L.append(f'var o = core.getObjectInfo("{n}"); core.output("OBJ|{n}|" + o["found"] + "|" + o["altitude"] + "|" + o["azimuth"] + "|" + o["raJ2000"] + "|" + o["decJ2000"]);')
    for iso_k, shot in shots:
        if iso_k:
            L += [f'core.setDate("{iso_k}", "utc");', 'core.wait(0.15);']
        L += [f'core.screenshot("{shot}", false, "", true);', 'core.wait(0.1);']
    L += ['core.wait(0.5);', 'core.quitStellarium();']
    return "\n".join(L)


def stel(text, w, h, timeout=900):
    open(f"{USER}/scripts/sidv.ssc", "w").write(text)
    if os.path.exists(f"{USER}/output.txt"):
        os.remove(f"{USER}/output.txt")
    S.set_config(w, h)
    subprocess.run(["xvfb-run", "-a", "-s", f"-screen 0 {w + 100}x{h + 100}x24", "nice", "-n", "19", "stellarium",
                    "--user-dir", USER, "--startup-script", "sidv.ssc"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   timeout=timeout)
    return open(f"{USER}/output.txt").read() if os.path.exists(f"{USER}/output.txt") else ""


def hms(ra):
    h = ra / 15; hh = int(h); mm = int((h - hh) * 60); ss = ((h - hh) * 60 - mm) * 60
    return f"{hh}h{mm:02d}m{ss:05.2f}s"


def dms(d):
    s = "-" if d < 0 else "+"; d = abs(d); dd = int(d); mm = int((d - dd) * 60); ss = ((d - dd) * 60 - mm) * 60
    return f"{s}{dd}d{mm:02d}m{ss:04.1f}s"


def centroid(img, x, y, r=8):
    a = img.astype(float)
    H, W = a.shape
    x0, x1, y0, y1 = max(int(x) - r, 0), min(int(x) + r + 1, W), max(int(y) - r, 0), min(int(y) + r + 1, H)
    if x1 <= x0 or y1 <= y0:
        return None
    sub = a[y0:y1, x0:x1]
    if sub.size == 0 or sub.max() < 40:
        return None
    w = np.clip(sub - np.percentile(sub, 60), 0, None)
    w = np.where(w > 0.3 * w.max(), w, 0)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    return float((xx * w).sum() / w.sum()), float((yy * w).sum() / w.sum())


def font(sz, bold=True):
    return ImageFont.truetype(FONTB if bold else FONT, sz)


def warp_photo(card, cam, lens, view, W, H, cfg=None):
    """The photo resampled onto Stellarium's view: each render pixel's direction through the fitted camera."""
    im = np.asarray(load_display(cfg or CARDS[card]), float)
    yy, xx = np.mgrid[0:view.h, 0:view.w]
    hv = view.px_to_hor(np.stack([xx + 0.5, yy + 0.5], -1).reshape(-1, 2).astype(float))
    Rc = C.cam_from_azaltroll(cam["az"], cam["alt"], cam["roll"])
    vc = hv @ Rc.T
    q, ok = C.project(vc, lens, cam["f"], cam["cx"], cam["cy"], cam["k1"])
    ok &= vc[:, 2] > 0
    out = np.zeros((view.h * view.w, 3))
    for ch in range(3):
        out[:, ch] = map_coordinates(im[..., ch], [q[:, 1], q[:, 0]], order=1, cval=0)
    out[~ok] = 0
    return Image.fromarray(np.clip(out.reshape(view.h, view.w, 3), 0, 255).astype("uint8"))


def streak_span(card, rec, cam, lens):
    """Hour-angle span of the measured streaks: both ends of each matched streak through the fitted camera, median."""
    js = json.load(open(os.path.join(WORK, f"{card}_solution.json")))
    det = np.array(js["det"]); s = js["scale"]; lat = rec["site"]["lat_deg"]
    M = C.eq_to_hor(lat, cam["lst"])
    spans = []
    for i, c in js["pairs"]:
        r = det[i]
        if len(r) < 9:
            return None
        e = np.array([[r[5], r[6]], [r[7], r[8]]]) / s
        hv = pix_to_hor(cam, lens, e)
        ev = hv @ M  # horizon -> equatorial of date
        ra, dec = C.vec_radec(ev)
        if abs(dec[0]) < 70:
            spans.append(abs((ra[0] - ra[1] + 180) % 360 - 180))
    return float(np.median(spans)), len(spans)


def run(card):
    rec, W, H, cam = load(card)
    lens = rec["lens_rule"]; st = rec["stellarium"]; lat = rec["site"]["lat_deg"]
    planets = st["planets_shown"]; iso = st["utc"]
    hc = pix_to_hor(cam, lens, np.array([[(W - 1) / 2, (H - 1) / 2]]))[0]
    valt, vaz = [float(x) for x in C.hor_altaz(hc)]
    rh = int(round(RW * H / W / 2) * 2)
    view = View(lens, valt, vaz, cam["f"] * RW / W, RW, rh)
    out = dict(card=card, render_size=[RW, rh], view_alt_deg=valt, view_az_deg=vaz, fov_vertical_deg=view.fov(), utc=iso)
    lab = rec["labelled"]
    cat = C.load_bsc()
    # ---------------------------------------------------------------- 1. labelled render
    names = [f"HR {L['hr']}" for L in lab]
    txt = stel(stel_script(rec, iso, view, milkyway=False, planets=planets, names=names, shots=[(None, f"{card}_v_plain")]), RW, rh)
    found = {}
    for line in txt.splitlines():
        p = line.split("|")
        if p[0] == "OBJ" and p[2] == "true":
            found[p[1]] = dict(alt=float(p[3]), az=float(p[4]), ra=float(p[5]) % 360, dec=float(p[6]))
    labels = []
    for L in lab:
        o = found.get(f"HR {L['hr']}")
        same = o and abs(o["dec"] - L["dec_j2000_deg"]) < 0.1 and abs(((o["ra"] - L["ra_j2000_deg"] + 180) % 360 - 180) * math.cos(math.radians(L["dec_j2000_deg"]))) < 0.1
        L["stellarium_lookup"] = "object" if same else "J2000 place"
        L["stellarium_altaz"] = [o["alt"], o["az"]] if same else None
        col = "#ffaa50" if L["southern"] else "#8cd7ff"
        labels.append((L["text"], f"HR {L['hr']}" if same else None, hms(L["ra_j2000_deg"]), dms(L["dec_j2000_deg"]), col, 22))
    stel(stel_script(rec, iso, view, labels=labels, milkyway=True, planets=planets, shots=[(None, f"{card}_v_lab")]), RW, rh)
    plain = np.asarray(Image.open(f"{SHOTS}/{card}_v_plain.png").convert("L"))
    labim = Image.open(f"{SHOTS}/{card}_v_lab.png").convert("RGB")
    labim.save(os.path.join(IMG, f"{card}_stellarium_labelled.webp"), quality=85)
    # Stellarium pixel of each labelled star
    for L in lab:
        if L["stellarium_altaz"]:
            q, ok = view.hor_to_px(altaz_vec(*L["stellarium_altaz"])[None])
        else:  # J2000 place through the same apparent-place chain as the computed values
            ve = C.apparent_radec(dict(ra=np.array([L["ra_j2000_deg"]]), dec=np.array([L["dec_j2000_deg"]]), pmra=np.zeros(1),
                                       pmdec=np.zeros(1)), C.jd_of(*[int(x) for x in re.split(r"[-T:]", iso)]))
            q, ok = view.hor_to_px(F.hor_vectors(ve, lat, cam["lst"]))
        c = centroid(plain, q[0, 0], q[0, 1])
        L["stellarium_px_projected"] = [float(q[0, 0]), float(q[0, 1])]
        L["stellarium_px"] = list(c) if c else [float(q[0, 0]), float(q[0, 1])]
        L["stellarium_px_source"] = "rendered star centroid" if c else "projected place (no rendered star found within 8 px)"
    out["labelled"] = lab
    out["labels_method"] = ("labels drawn by Stellarium (LabelMgr.labelObject on the Stellarium star found by its HR number; "
                            "LabelMgr.labelEquatorial at the catalogue J2000 place where the lookup returns another star)")
    # ---------------------------------------------------------------- 2. linked stars
    mh = np.array([altaz_vec(L["alt_measured_deg"], L["az_measured_deg"]) for L in lab])
    n = len(lab)
    A = np.degrees(np.arccos(np.clip(mh @ mh.T, -1, 1))) + np.eye(n) * 1e3
    lim = 0.3 * view.fov() if lens == "rectilinear" else 25.0
    free = set(range(n)); groups = []
    order = sorted(range(n), key=lambda i: L_key(lab[i]))
    for i in order:
        if i not in free:
            continue
        nb = [j for j in np.argsort(A[i]) if j in free and j != i and A[i, j] < lim][:2]
        if not nb:
            continue
        g = [i] + [int(j) for j in nb]
        for j in g:
            free.discard(j)
        groups.append(g)
    gt = []
    ph = load_display(CARDS[card]); psc = CARDS[card].get("annotate_scale", 1.0)  # small frames are drawn enlarged
    if psc != 1.0:
        ph = ph.resize((round(W * psc), round(H * psc)), Image.LANCZOS)
    dph = ImageDraw.Draw(ph)
    sim = labim.copy(); dsi = ImageDraw.Draw(sim)
    kk = max(1.0, W * psc / 2400); ks = 1.0
    for gi, g in enumerate(groups):
        col = GROUP_COL[gi % len(GROUP_COL)]
        for dr, key, k, fnt, m in ((dph, "measured_px", kk, font(int(W * psc / 70)), psc), (dsi, "stellarium_px", ks, font(30), 1.0)):
            pts = [(lab[i][key][0] * m, lab[i][key][1] * m) for i in g]
            for a in range(len(pts)):
                for b in range(a + 1, len(pts)):
                    dr.line((pts[a], pts[b]), fill=col, width=round(3 * k))
            for p in pts:
                r = 10 * k
                dr.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), outline=col, width=round(3 * k))
            cx = sum(p[0] for p in pts) / len(pts); cy = sum(p[1] for p in pts) / len(pts)
            t = str(gi + 1)
            bb = dr.textbbox((cx, cy), t, font=fnt, anchor="mm")
            dr.rectangle((bb[0] - 6 * k, bb[1] - 4 * k, bb[2] + 6 * k, bb[3] + 4 * k), fill=(0, 0, 0))
            dr.text((cx, cy), t, font=fnt, fill=col, anchor="mm")
        for a in range(len(g)):
            for b in range(a + 1, len(g)):
                La, Lb = lab[g[a]], lab[g[b]]
                d_ph = float(A[g[a], g[b]])
                d_st = (float(C.ang(altaz_vec(*La["stellarium_altaz"]), altaz_vec(*Lb["stellarium_altaz"])))
                        if La["stellarium_altaz"] and Lb["stellarium_altaz"] else None)
                d_ct = float(C.ang(C.radec_vec(La["ra_j2000_deg"], La["dec_j2000_deg"]), C.radec_vec(Lb["ra_j2000_deg"], Lb["dec_j2000_deg"])))
                gt.append(dict(group=gi + 1, colour="#%02x%02x%02x" % col, star_a=La["name"], star_b=Lb["name"], photo_deg=d_ph,
                               stellarium_deg=d_st, catalogue_deg=d_ct, photo_minus_catalogue_deg=d_ph - d_ct,
                               stellarium_minus_catalogue_deg=(d_st - d_ct) if d_st is not None else None))
    # draw the photo labels again on the linked photo (same text)
    fnt = font(int(W * psc / 110))
    for L in lab:
        p = (L["measured_px"][0] * psc, L["measured_px"][1] * psc)
        tx = p[0] + 14 * kk
        if tx + dph.textlength(L["text"], font=fnt) > W * psc - 4:
            tx = p[0] - 14 * kk - dph.textlength(L["text"], font=fnt)
        dph.text((tx, p[1] - W * psc / 110 - 2), L["text"], font=fnt, fill=(255, 170, 80) if L["southern"] else (140, 215, 255))
    ph.save(os.path.join(IMG, f"{card}_linked_photo.webp"), quality=80, method=4)
    sim.save(os.path.join(IMG, f"{card}_linked_stellarium.webp"), quality=85)
    out["groups"] = [[lab[i]["name"] for i in g] for g in groups]
    out["group_separations"] = gt
    out["group_rule"] = (f"labelled stars taken from the brightest; each joined to its one or two nearest unjoined labelled "
                         f"neighbours within {lim:.1f} degrees (measured directions)")
    # ---------------------------------------------------------------- 3. trails
    tf = CARDS[card].get("trail_frames")
    if tf:
        trails_from_frames(card, rec, cam, lens, view, W, H, planets, tf, out, rh)
    elif rec.get("other_end"):
        l0, l1 = rec["other_end"]["lst_deg"], rec["lst_deg"]
        d = (l1 - l0 + 180) % 360 - 180
        span_deg = abs(d); lst_a = l0 if d > 0 else l1
        span_src = (f"LST of the two trail ends fitted from the stars: {l0:.3f} deg and {l1:.3f} deg "
                    f"({span_deg:.3f} deg, {span_deg / 15 * 60 * 0.99727:.1f} min)")
    else:
        sp = streak_span(card, rec, cam, lens)
        span_deg = sp[0]; lst_a = rec["lst_deg"] - span_deg / 2
        span_src = (f"median hour-angle length of the {sp[1]} matched streaks, both ends through the fitted camera: "
                    f"{span_deg:.3f} deg ({span_deg / 15 * 60 * 0.99727:.1f} min); the streak mid point is the fitted LST")
    if not tf:
        trails_from_span(card, rec, cam, lens, view, W, H, iso, planets, span_deg, lst_a, span_src, out, rh)
    # ---------------------------------------------------------------- 4. field
    out["field"] = field_view(card, rec, cam, lens, view, W, H, iso, planets)
    json.dump(out, open(os.path.join(WORK, f"{card}_views.json"), "w"), indent=1)
    print(card, "groups", len(groups), "trail frames", out["trails"]["frames"], "span min", round(out["trails"]["span_minutes"], 2),
          "field", out["field"].get("summary"))


def trails_from_frames(card, rec, cam, lens, view, W, H, planets, tf, out, rh):
    """Video frames: the photo frames stacked (per-pixel maximum, each resampled into the view) next to Stellarium
    frames at the same UTC times."""
    files = sorted(os.listdir(tf["dir"]))[tf["first"]:tf["last"] + 1]
    times = json.load(open(tf["times"]))[tf["first"]:tf["last"] + 1]
    shots = [(t, f"{card}_tr_{k:04d}") for k, t in enumerate(times)]
    for f in os.listdir(SHOTS):
        if f.startswith(f"{card}_tr_"):
            os.remove(os.path.join(SHOTS, f))
    stel(stel_script(rec, shots[0][0], view, milkyway=False, planets=planets, shots=shots), RW, rh, timeout=1800)
    stack = None
    for _, sh in shots:
        a = np.asarray(Image.open(f"{SHOTS}/{sh}.png").convert("RGB"))
        stack = a if stack is None else np.maximum(stack, a)
    Image.fromarray(stack).save(os.path.join(IMG, f"{card}_stellarium_trails.webp"), quality=85)
    ph = None
    cfg = dict(CARDS[card])
    if tf.get("clean"):
        cfg["display_clean"] = tf["clean"]
    if tf.get("gain"):
        cfg["display_gain"] = tf["gain"]
    for f in files:
        cfg["path"] = os.path.join(tf["dir"], f)
        a = np.asarray(warp_photo(card, cam, lens, view, W, H, cfg=cfg))
        ph = a if ph is None else np.maximum(ph, a)
    Image.fromarray(ph).save(os.path.join(IMG, f"{card}_photo_in_view.webp"), quality=85)
    j0, j1 = jd_from_iso(times[0]), jd_from_iso(times[-1])
    span_min = (j1 - j0) * 1440
    out["trails"] = dict(span_deg=span_min / 60 * 15 / 0.99727, span_minutes=span_min, photo_frames=len(files),
                         span_source=(f"{len(files)} frames of the night, {files[0]} to {files[-1]}, at their UTC times; "
                                      f"the photo side is the same {len(files)} frames, each resampled into the view through "
                                      f"the fitted camera, stacked as the per-pixel maximum"
                                      + ("; each frame minus its local background (15 px median) and the fixed pattern of the "
                                         "camera (per-pixel median of 77 frames of the night), times the display gain" if tf.get("clean") else "")),
                         step_s=span_min * 60 / max(len(files) - 1, 1), frames=len(files), utc_first=times[0], utc_last=times[-1],
                         stack="per-pixel maximum of the frames")


def trails_from_span(card, rec, cam, lens, view, W, H, iso, planets, span_deg, lst_a, span_src, out, rh):
    if card == "MaunaKea_Hawaii_N19.8_Dunens_2013":
        span_src += "; file metadata exposure 177.5 s"
    span_min = span_deg / 15 * 60 * 0.99727
    step = 10.0 if span_min > 5 else 5.0
    if span_min > 200:  # trails of several hours: at most 1200 frames
        step = span_min * 60 / 1200
    nfr = int(math.floor(span_min * 60 / step)) + 1
    jd_mid = jd_from_iso(iso) + ((((lst_a + span_deg / 2) - rec["lst_deg"] + 180) % 360 - 180) / 360.9856)
    jd0 = jd_mid - span_min / 2 / 1440
    shots = [(S.jd_to_iso(jd0 + k * step / 86400), f"{card}_tr_{k:04d}") for k in range(nfr)]
    for f in os.listdir(SHOTS):
        if f.startswith(f"{card}_tr_"):
            os.remove(os.path.join(SHOTS, f))
    stel(stel_script(rec, shots[0][0], view, milkyway=False, planets=planets, shots=shots), RW, rh, timeout=3600)
    stack = None
    for _, sh in shots:
        a = np.asarray(Image.open(f"{SHOTS}/{sh}.png").convert("RGB"))
        stack = a if stack is None else np.maximum(stack, a)
    Image.fromarray(stack).save(os.path.join(IMG, f"{card}_stellarium_trails.webp"), quality=85)
    wp = warp_photo(card, cam, lens, view, W, H)
    wp.save(os.path.join(IMG, f"{card}_photo_in_view.webp"), quality=85)
    out["trails"] = dict(span_deg=span_deg, span_minutes=span_min, span_source=span_src, step_s=step, frames=nfr,
                         utc_first=shots[0][0], utc_last=shots[-1][0], stack="per-pixel maximum of the frames")


def L_key(L):
    return (not L["southern"], L["name"])


def jd_from_iso(iso):
    y, mo, d, hh, mi, ss = [int(float(x)) for x in re.split(r"[-T:]", iso)[:6]]
    return C.jd_of(y, mo, d, hh, mi, ss)


def frame_field(cam, lens, W, H):
    """Angular width and height of the frame through its centre (solution)."""
    cx, cy = (W - 1) / 2, (H - 1) / 2
    e = pix_to_hor(cam, lens, np.array([[0, cy], [W - 1, cy], [cx, 0], [cx, H - 1]], float))
    return float(C.ang(e[0], e[1])), float(C.ang(e[2], e[3]))


def field_view(card, rec, cam, lens, view, W, H, iso, planets):
    spec = CAMERAS.get(card, {})
    fw, fh = frame_field(cam, lens, W, H)
    res = dict(solved_width_deg=fw, solved_height_deg=fh, spec=spec)
    wide_fov = min(max(view.fov() * 1.6, 70), 200) if lens == "rectilinear" else 200
    wl = "stereographic" if lens == "rectilinear" else lens
    wv = View(wl, view.alt, view.az, 1.0, RW, int(RW * 0.62))
    # focal length for the wide view from its vertical field
    half = math.radians(wide_fov / 2)
    wv.fs = (wv.h / 2) / {"rectilinear": math.tan(half), "equisolid": 2 * math.sin(half / 2), "equidistant": half,
                          "stereographic": 2 * math.tan(half / 2)}[wl]
    extra = []
    if spec.get("sensor_mm"):
        sw, sh = spec["sensor_mm"]; px, py = spec["sensor_px"]; fl = spec["focal_mm"]
        res["spec_width_deg"] = math.degrees(2 * math.atan(sw / 2 / fl)); res["spec_height_deg"] = math.degrees(2 * math.atan(sh / 2 / fl))
        res["diff_width_deg"] = fw - res["spec_width_deg"]; res["diff_height_deg"] = fh - res["spec_height_deg"]
        res["solved_focal_mm"] = cam["f"] * sw / px
        write_oculars(spec, card, -cam["roll"])
        extra = ['Oculars.selectCCDAtIndex(0);', 'Oculars.selectTelescopeAtIndex(0);',
                 f'Oculars.setSelectedCCDRotationAngle({-cam["roll"]});', 'Oculars.enableCCD = true;', 'core.wait(1);',
                 f'core.moveToAltAzi({view.alt}, {view.az}, 0);', f'StelMovementMgr.zoomTo({wide_fov}, 0);', 'core.wait(1);']
        res["oculars"] = dict(ccd=f"{spec['body']}: {sw} x {sh} mm, {px} x {py} px", telescope=f"{spec['lens']}: focal length {fl} mm",
                              rotation_deg=-cam["roll"])
        res["summary"] = (f"recorded camera and lens {res['spec_width_deg']:.2f} x {res['spec_height_deg']:.2f} deg; "
                          f"solution {fw:.2f} x {fh:.2f} deg")
    else:
        res["summary"] = f"camera not recorded; solution {fw:.2f} x {fh:.2f} deg"
    shot = f"{card}_field"
    stel(stel_script(rec, iso, wv, milkyway=True, planets=planets, shots=[(None, shot)], extra=extra, lines=True), wv.w, wv.h)
    im = Image.open(f"{SHOTS}/{shot}.png").convert("RGB"); d = ImageDraw.Draw(im)
    # solved field outline: frame border pixels through the fitted camera, into the wide view
    t = np.linspace(0, 1, 200)
    border = np.concatenate([np.stack([t * (W - 1), np.zeros_like(t)], 1), np.stack([np.full_like(t, W - 1), t * (H - 1)], 1),
                             np.stack([(1 - t) * (W - 1), np.full_like(t, H - 1)], 1), np.stack([np.zeros_like(t), (1 - t) * (H - 1)], 1)])
    q, ok = wv.hor_to_px(pix_to_hor(cam, lens, border))
    pts = [tuple(p) for p, o in zip(q, ok) if o]
    d.line(pts + [pts[0]], fill=(90, 255, 140), width=3)
    f = font(26)
    lbl = "field from the solution" if spec.get("sensor_mm") else "field from the solution, camera not recorded"
    xs = min(p[0] for p in pts); ys = max(min(p[1] for p in pts), 44)
    d.rectangle((xs, ys - 36, xs + d.textlength(lbl, font=f) + 12, ys - 4), fill=(0, 0, 0))
    d.text((xs + 6, ys - 34), lbl, font=f, fill=(90, 255, 140))
    if spec.get("sensor_mm"):
        tl = f"Stellarium Oculars sensor frame: {spec['body']}, {spec['focal_mm']:.0f} mm (recorded)"
        d.rectangle((14, im.height - 50, 24 + d.textlength(tl, font=f), im.height - 14), fill=(0, 0, 0))
        d.text((20, im.height - 48), tl, font=f, fill=(255, 120, 120))
    im.save(os.path.join(IMG, f"{card}_field.webp"), quality=85)
    res["wide_view"] = dict(projection=S.PROJ[wl], fov_vertical_deg=wide_fov, size=[wv.w, wv.h])
    return res


def write_oculars(spec, card, rot):
    p = f"{USER}/modules/Oculars/ocular.ini"
    if not os.path.exists(p + ".orig"):
        shutil.copy(p, p + ".orig")
    s = open(p + ".orig").read()
    head = s.split("[ccd]")[0]
    head = re.sub(r"ccd_count=\d+", "ccd_count=1", head); head = re.sub(r"telescope_count=\d+", "telescope_count=1", head)
    head = re.sub(r"ccd_index=-?\d+", "ccd_index=0", head); head = re.sub(r"telescope_index=-?\d+", "telescope_index=0", head)
    head = re.sub(r"use_ccd_fov_scaling=\w+", "use_ccd_fov_scaling=false", head)
    head = re.sub(r"require_selection_to_zoom=\w+", "require_selection_to_zoom=false", head)
    head = re.sub(r"hide_grids_and_lines=\w+", "hide_grids_and_lines=false", head)
    lens_ocular = s[s.index("[lens]"):s.index("[telescope]")]
    sw, sh = spec["sensor_mm"]; px, py = spec["sensor_px"]
    ccd = (f"[ccd]\n0\\binningX=1\n0\\binningY=1\n0\\chip_height={sh}\n0\\chip_rot_angle={rot}\n0\\chip_width={sw}\n0\\has_oag=false\n"
           f"0\\name={spec['body']}\n0\\prism_distance=0\n0\\prism_height=0\n0\\prism_pos_angle=0\n0\\prism_width=0\n"
           f"0\\resolutionX={px}\n0\\resolutionY={py}\n")
    tel = (f"[telescope]\n0\\diameter={spec['focal_mm'] / spec['aperture']:.2f}\n0\\equatorial=false\n0\\focalLength={spec['focal_mm']}\n"
           f"0\\hFlip=false\n0\\name={spec['lens']}\n0\\vFlip=false\n")
    open(p, "w").write(head + ccd + lens_ocular + tel)


if __name__ == "__main__":
    for c in sys.argv[1:]:
        run(c)
