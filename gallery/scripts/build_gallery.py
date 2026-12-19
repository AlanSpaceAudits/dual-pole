#!/usr/bin/env python3
"""Star Trails before/after gallery: every footage run with v0.2.7 (plus the stacked-photo equator runs, newest run there),
the app's own reprojections, and a rendered drifting sky (declination moves 0.25 deg per degree of hour angle away from
the celestial equator, the control rule of src/slope.rs) in the declination layout and in the 360 frame."""
import csv, glob, html, json, math, os, re, sys
from multiprocessing import Pool
import numpy as np
LIGHTBOX = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lightbox.html")).read()
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates

TD = os.environ["STAR_TRAILS_TESTDATA"]
OUT = f"{TD}/footage_gallery"
IMG = f"{OUT}/img"
POOL_MANIFEST = os.environ["STAR_TRAILS_POOL_MANIFEST"]
TMP = os.environ["GALLERY_TMP"]
DRIFT = 0.25
LINE = (255, 196, 40)
E = html.escape
os.makedirs(IMG, exist_ok=True)


def rj(p):
    return json.load(open(p))


# ------------------------------------------------------------------ collect runs
manifest = {os.path.splitext(os.path.basename(r["file"]))[0]: r for r in csv.DictReader(open(POOL_MANIFEST))}
runs = {}


def fnum(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def add(group, clip, d, res, site=None, lat=None, verdict=None, src=None, lic=None, display=None, lon=None):
    prev = runs.get(clip)
    if prev and os.path.getmtime(prev["res"]) > os.path.getmtime(res):
        return
    runs[clip] = dict(group=group, clip=clip, dir=d, res=res, site=site, lat=lat, verdict=verdict, src=src, lic=lic,
                      display=display or clip, lon=lon)


for f, grp in (("pool_dev_runs/dev_v027.csv", "Development pool (v0.2.7)"), ("holdout_v027/holdout_v027.csv", "Holdout pool (v0.2.7)")):
    for r in csv.DictReader(open(f"{TD}/{f}")):
        d = os.path.normpath(os.path.join(TD, os.path.dirname(f), r["output_folder"]))
        res = glob.glob(f"{d}/*_results.json")
        if not res:
            continue
        m = manifest.get(r["clip"], {})
        add(grp, r["clip"], d, res[0], r["site_name"], float(r["listed_lat"]), r["verdict"], m.get("source"), m.get("license"),
            lon=fnum(m.get("lon")))

# site longitudes of the named sites (degrees east positive): ESO, FLWO and NPS site data; Greendale from the pool manifest
LON = {"ESO4K": -70.7317, "VERITAS_20261127": -110.952, "ASK056_20261128": fnum(manifest.get("ASK056_20261128", {}).get("lon")) or 172.0,
       "ARCHES_203_1110": -109.4993, "CraterLake_Brummel_2020": -122.10}

REL = {
    "ESO4K": ("La Silla Observatory, Chile (ESO fulldome footage)", -29.2567, "ESO fulldome preview (La Silla), https://www.eso.org/public/videos/"),
    "VERITAS_20261127": ("VERITAS, Fred Lawrence Whipple Observatory, Arizona", 31.675, "VERITAS all-sky camera (veritas.sao.arizona.edu)"),
    "ASK056_20261128": ("Greendale Observatory, New Zealand", -44.0, "AllSkyKamera network (allskykamera.space)"),
    "ARCHES_203_1110": ("Delicate Arch, Arches National Park, Utah (360 video)", 38.7436, "Brady, V. (2017). Astro Arches 360: Nocturnal time-lapse video [Video]. YouTube. https://www.youtube.com/watch?v=nB7XiD4e6TA"),
}


def report_verdict(d):
    for h in glob.glob(f"{d}/*report.html"):
        t = open(h, errors="ignore").read()
        m = re.search(r"(No verdict[^<]*|The trails measure[^<]*|The trail slope is closer[^<]*)", t)
        if m:
            return html.unescape(m.group(1)).strip()
    return None


for k, (site, lat, src) in REL.items():
    d = f"{TD}/release_v027/{k}"
    res = glob.glob(f"{d}/*_results.json")[0]
    add("Release reference runs (v0.2.7)", k, d, res, site, lat, report_verdict(d), src, None,
        "Arches National Park 360" if k == "ARCHES_203_1110" else ("ESO La Silla fisheye (4K)" if k == "ESO4K" else k), lon=LON.get(k))

d = f"{TD}/final_report/paranal_v027"
m = manifest.get("ESO-PARANAL_vltfisheyetimelapse", {})
add("Release reference runs (v0.2.7)", "ESO-PARANAL_vltfisheyetimelapse", d, glob.glob(f"{d}/*_results.json")[0],
    m.get("site_name") or "Paranal Observatory, Chile", float(m.get("lat") or -24.627), report_verdict(d), m.get("source"), m.get("license"),
    lon=fnum(m.get("lon")) or -70.4045)

# footage added on request, one run each in gallery_additions/
ADDED = {
    "FrozenTrails_20261106": ("Location not listed by the uploader", None,
                              "Night sky time lapse on November 6, 2026 [Video]. (2026, November 9). YouTube. https://www.youtube.com/watch?v=aurMo8zaLdI",
                              "Night sky time lapse, 6 November 2026 (4K)"),
    "CraterLake_Brummel_2020": ("Crater Lake, Oregon (sky-stabilized footage, turned back to a fixed camera by the app)", 42.94,
                                "Brummel, E. (2020, November 3). Crater Lake: Stabilized sky timelapse, visualization of Earth's rotation, 4K [Video]. YouTube. https://youtu.be/zRTJ5ISmVXE",
                                "Crater Lake, sky-stabilized, turned back to fixed (4K)"),
}
for k, (site, lat, src, disp) in ADDED.items():
    d = f"{TD}/gallery_additions/{k}"
    res = glob.glob(f"{d}/*_results.json")
    if res:
        add("Added footage (v0.2.7)", k, d, res[0], site, lat, report_verdict(d), src, None, disp, lon=LON.get(k))

blind_lat = {}
for r in csv.DictReader(open(f"{TD}/blind_run/real_score/latitudes.csv")):
    if r["Version"] == "v0.2.7":
        try:
            blind_lat[r["Clip"]] = float(r["Listed (as written)"])
        except ValueError:
            pass
blind_v = {s["clip"]: s.get("verdict_text") for s in rj(f"{TD}/blind_run/real_score/scores.json") if s.get("version") == "v0.2.7"}
for res in glob.glob(f"{TD}/blind_run/real/runs/*/v0.2.7/attempt1/out/*_results.json"):
    clip = res.split("/runs/")[1].split("/")[0]
    add("Blind test (v0.2.7)", clip, os.path.dirname(res), res, "blind clip (site key held in the blind-test record)",
        blind_lat.get(clip), blind_v.get(clip), "blind test pool", None)

EQ_CATALOG = os.environ["STAR_TRAILS_EQUATOR_CATALOG"]
EQ_CAT = {os.path.splitext(r["file"])[0]: r for r in csv.DictReader(open(EQ_CATALOG))} if os.path.exists(EQ_CATALOG) else {}
eq_v = {r["image"]: r.get("verdict") for r in csv.DictReader(open(f"{TD}/equator_hq_runs/run_summary.csv")) if r["run"] == "nolat"}
for d in sorted(glob.glob(f"{TD}/equator_hq_runs/*/nolat")):
    clip = d.split("/")[-2]
    res = glob.glob(f"{d}/*_results.json")
    if not res:
        continue
    parts = clip.split("_")
    m = re.search(r"_([NS])(\d+(?:\.\d+)?)_", clip)
    lat = (float(m.group(2)) * (-1 if m.group(1) == "S" else 1)) if m else None
    # site words come before the latitude token; author and year after it
    i = next((j for j, p in enumerate(parts) if re.match(r"^([NS]\d|latunknown)", p)), len(parts) - 2)
    site = " ".join(parts[:i])
    author, year = parts[i + 1] if i + 1 < len(parts) else "", parts[-1]
    c = EQ_CAT.get(clip, {})  # photo catalogue: title, author, licence, source page, longitude
    src = (f"{c.get('author') or author} ({year}). {c['title']} [Photograph]. {c['source_url']}" if c.get("source_url")
           else f"{author} ({year}). Star trails photograph, {site}.")
    add("Equator stacked photos (one image each; newest run available, made before v0.2.7)", clip, d, res[0], site, lat,
        eq_v.get(clip), src, c.get("license"), f"{site}, {year}", lon=fnum(c.get("lon")))

print(len(runs), "runs", file=sys.stderr)


# ------------------------------------------------------------------ geometry (src/sky.rs conventions)
def V(a):
    return np.asarray(a, float)


def layout_dec(y, H, top):
    return top - (y + 0.5) / H * (top + 90.0)


def drift_src_dec(dec_out, h_deg):
    """Declination in the fixed sky that the drifting sky moves to dec_out at hour angle h (0.25 deg per degree, away from 0)."""
    s = np.sign(dec_out)
    dec0 = dec_out - s * DRIFT * np.abs(h_deg)
    ok = (np.sign(dec0) == s) & (s != 0)
    return dec0, ok


def warp_layout(img, top, S):
    a = np.asarray(img, float)
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    h = ((xx + 0.5) / W * 360.0) - 180.0
    dec = layout_dec(yy, H, top)
    dec0, ok = drift_src_dec(dec, h)
    ys = (top - dec0) / (top + 90.0) * H - 0.5
    out = np.stack([map_coordinates(a[..., c], [ys, xx], order=1, mode="constant") for c in range(3)], -1)
    out[~ok] = 0
    ground = np.tensordot(S["zenith"], cel_v(S, np.radians(h), np.radians(dec)), 1) < 0
    out[ground] = a[ground]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def sky_vecs(sky):
    return {k: V(sky[k]) for k in ("pole", "zenith", "north", "east", "e1", "e2")}


def cel_v(S, h, dec):  # radians, visible pole at dec = -90
    p = dec + np.pi / 2
    return (S["pole"][:, None, None] * np.cos(p) + (S["e1"][:, None, None] * np.cos(h) + S["e2"][:, None, None] * np.sin(h)) * np.sin(p))


def pano_xy(S, v, W, H):
    az = np.mod(np.arctan2(np.tensordot(S["east"], v, 1), np.tensordot(S["north"], v, 1)), 2 * np.pi)
    alt = np.arcsin(np.clip(np.tensordot(S["zenith"], v, 1), -1, 1))
    return az / (2 * np.pi) * W - 0.5, (np.pi / 2 - alt) / np.pi * H - 0.5


def warp_pano(img, S):
    a = np.asarray(img, float)
    H, W = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    az = (xx + 0.5) / W * 2 * np.pi
    alt = np.pi / 2 - (yy + 0.5) / H * np.pi
    v = (S["north"][:, None, None] * np.cos(az) + S["east"][:, None, None] * np.sin(az)) * np.cos(alt) + S["zenith"][:, None, None] * np.sin(alt)
    h = np.arctan2(np.tensordot(S["e2"], v, 1), np.tensordot(S["e1"], v, 1))
    dec = np.arccos(np.clip(np.tensordot(S["pole"], v, 1), -1, 1)) - np.pi / 2
    dec0, ok = drift_src_dec(np.degrees(dec), np.degrees(h))
    xs, ys = pano_xy(S, cel_v(S, h, np.radians(dec0)), W, H)
    out = np.stack([map_coordinates(a[..., c], [ys, np.mod(xs, W)], order=1, mode="grid-wrap") for c in range(3)], -1)
    out[~ok] = 0
    out[alt < 0] = a[alt < 0]  # the ground stays where it is; only the sky is redrawn
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def equirect_dirs(S, W, H, top, cel):
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    if cel:
        return cel_v(S, np.radians((xx + 0.5) / W * 360.0 - 180.0), np.radians(layout_dec(yy, H, top)))
    az = (xx + 0.5) / W * 2 * np.pi
    alt = np.pi / 2 - (yy + 0.5) / H * np.pi
    return (S["north"][:, None, None] * np.cos(az) + S["east"][:, None, None] * np.sin(az)) * np.cos(alt) + S["zenith"][:, None, None] * np.sin(alt)


def equirect_render(stack, S, W, H, top, drift, cel):
    """Render a level equirect input (camera frame: az = atan2(-y, x), alt = asin z) to the declination layout (cel) or the 360 frame."""
    a = np.asarray(stack, float)
    sh, sw = a.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    if cel:
        h = np.radians((xx + 0.5) / W * 360.0 - 180.0)
        dec = layout_dec(yy, H, top)
        ok = np.ones_like(dec, bool)
        ground = np.tensordot(S["zenith"], cel_v(S, h, np.radians(dec)), 1) < 0
        if drift:
            dec, ok = drift_src_dec(dec, np.degrees(h))
        v = cel_v(S, h, np.radians(dec))
    else:
        az = (xx + 0.5) / W * 2 * np.pi
        alt = np.pi / 2 - (yy + 0.5) / H * np.pi
        v = (S["north"][:, None, None] * np.cos(az) + S["east"][:, None, None] * np.sin(az)) * np.cos(alt) + S["zenith"][:, None, None] * np.sin(alt)
        ok = np.ones(v.shape[1:], bool)
        ground = alt < 0
        if drift:
            h = np.arctan2(np.tensordot(S["e2"], v, 1), np.tensordot(S["e1"], v, 1))
            dec = np.arccos(np.clip(np.tensordot(S["pole"], v, 1), -1, 1)) - np.pi / 2
            dec0, ok = drift_src_dec(np.degrees(dec), np.degrees(h))
            v = cel_v(S, h, np.radians(dec0))
    if drift:  # the ground is drawn from the fixed sky geometry
        v = np.where(ground[None], equirect_dirs(S, W, H, top, cel), v)
        ok = ok | ground
    caz = np.mod(np.arctan2(-v[1], v[0]), 2 * np.pi)
    calt = np.arcsin(np.clip(v[2], -1, 1))
    xs, ys = caz / (2 * np.pi) * sw - 0.5, (np.pi / 2 - calt) / np.pi * sh - 0.5
    out = np.stack([map_coordinates(a[..., c], [ys, np.mod(xs, sw)], order=1, mode="grid-wrap") for c in range(3)], -1)
    out[~ok] = 0
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def circle_decs(top):
    return [d for d in range(-80, 91, 10) if d <= top + 1e-9]


def dec_label(d, south):
    """Declination as written by astronomers for a layout value d (the layout counts from the visible pole, -90)."""
    v = -d if south is False else (d if south is True else abs(d))
    if abs(v) < 1e-9:
        return "0°"
    return f"{v:+.0f}°" if south is not None else f"{v:.0f}°"


def _font(W):
    try:
        return ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans-Bold.ttf", max(14, W // 70))
    except OSError:
        return ImageFont.load_default()


def lines_layout(im, top, south=None):
    dr = ImageDraw.Draw(im)
    W, H = im.size
    F = _font(W)
    for d in circle_decs(top):
        y = (top - d) / (top + 90.0) * H - 0.5
        dr.line([(0, y), (W, y)], fill=LINE, width=max(1, W // 800) * (3 if abs(d) < 1e-9 else 1))
        ty = y + 3 if y < F.size + 4 else y - F.size - 3
        dr.text((6, ty), dec_label(d, south) + (" (celestial equator)" if abs(d) < 1e-9 else ""), fill=LINE, font=F, stroke_width=2, stroke_fill=(0, 0, 0))
    dr.text((6, H - F.size - 6), dec_label(-90.0, south) + " (pole)", fill=LINE, font=F, stroke_width=2, stroke_fill=(0, 0, 0))
    return im


def lines_pano(im, S, top):
    dr = ImageDraw.Draw(im)
    W, H = im.size
    F = _font(W)
    hs = np.linspace(-np.pi, np.pi, 721)
    for d in circle_decs(top):
        v = cel_v(S, hs[None, :], np.full((1, 721), np.radians(d)))
        x, y = pano_xy(S, v, W, H)
        x, y = x[0], y[0]
        seg = [(x[0], y[0])]
        for i in range(1, len(x)):
            if abs(x[i] - x[i - 1]) > W / 2:
                if len(seg) > 1:
                    dr.line(seg, fill=LINE, width=max(1, W // 800))
                seg = []
            seg.append((x[i], y[i]))
        if len(seg) > 1:
            dr.line(seg, fill=LINE, width=max(1, W // 800))
        k = int(np.argmin(np.where((y > F.size) & (y < H - F.size) & (x > 10) & (x < W - 200), y, np.inf)))
        if np.isfinite(y[k]) and F.size < y[k] < H - F.size:
            dr.text((x[k] + 4, y[k] - F.size - 2), dec_label(d, S.get("south")), fill=LINE, font=F, stroke_width=2, stroke_fill=(0, 0, 0))
    return im


def save(im, name, width=1200, q=84):
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.convert("RGB").save(f"{IMG}/{name}", quality=q)
    return f"img/{name}"


def stretch(im):
    """Brighten for viewing: the 99.5th percentile of the sky goes to 235 (gamma 0.8); same for the real and the drift picture."""
    a = np.asarray(im, float)
    nz = a[a.max(-1) > 3]
    hi = max(np.percentile(nz, 99.5), 1.0) if nz.size else 255.0
    b = np.clip(a / hi, 0, 1) ** 0.8 * 235
    return Image.fromarray(b.astype(np.uint8))


def first(d, pat):
    g = sorted(glob.glob(f"{d}/{pat}"))
    return g[0] if g else None


IMG_EXT = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp")


def original_frame(js, key):
    """One frame of the original footage, colours untouched: the middle used frame of a video or frame folder, or the photo itself."""
    src = js.get("input") or ""
    if not os.path.exists(src):  # added footage keeps its source video beside the run
        cand = glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(js.get("_res", "")))) if js.get("_res") else "", "source", "*"))
        src = cand[0] if cand else src
    if os.path.isdir(src):
        fs = sorted(f for f in os.listdir(src) if f.lower().endswith(IMG_EXT))
        return Image.open(os.path.join(src, fs[len(fs) // 2])) if fs else None
    if not os.path.exists(src):
        return None
    if src.lower().endswith(IMG_EXT):
        return Image.open(src)
    import subprocess
    fps = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate,nb_frames",
                          "-show_entries", "format=duration", "-of", "json", src], capture_output=True, text=True)
    info = json.loads(fps.stdout or "{}")
    st = (info.get("streams") or [{}])[0]
    n, dnm = (st.get("avg_frame_rate") or "30/1").split("/")
    rate = float(n) / float(dnm or 1) if float(dnm or 1) else 30.0
    m = re.search(r"frames (\d+) to (\d+)", js.get("frame_range") or "")
    t = (int(m.group(1)) + int(m.group(2))) / 2 / rate if m else float(info.get("format", {}).get("duration", 0)) / 2
    tmp = f"{TMP}/gallery_orig/{key}.png"
    os.makedirs(os.path.dirname(tmp), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", tmp], check=False)
    return Image.open(tmp) if os.path.exists(tmp) else None


def process(r):
    os.nice(0)
    d, key = r["dir"], re.sub(r"[^A-Za-z0-9_.-]", "_", r["clip"])
    js = rj(r["res"]); js["_res"] = os.path.join(r["dir"], "x", "x")
    sky = js["sky"]
    top = float(sky["dec_top"])
    S = sky_vecs(sky)
    S["south"] = sky.get("south")
    o = {}
    try:
        try:
            im = original_frame(js, key)
            if im is not None:
                o["orig"] = save(im.convert("RGB"), f"{key}_orig.jpg", 1600)
        except Exception:
            pass
        before = first(d, "*_stack.png") or first(d, "*_input_circles.png")
        if before:
            o["before"] = save(Image.open(before), f"{key}_before.jpg")
        bc = first(d, "*_stack_circles.png") or first(d, "*_input_circles.png")
        if bc and bc != before:
            o["before_circles"] = save(Image.open(bc), f"{key}_before_circles.jpg")
        stack = first(d, "*_stack.png")
        if js.get("kind") == "equirect" and stack and isinstance(js.get("camera"), dict) and js["camera"].get("model") == "Equirect":
            st = stretch(Image.open(stack).convert("RGB"))
            W, H = 1600, 800
            o["dec_real"] = save(lines_layout(equirect_render(st, S, W, H, top, False, True), top, S.get("south")), f"{key}_dec_real.jpg", 1600)
            o["dec_drift"] = save(lines_layout(equirect_render(st, S, W, H, top, True, True), top, S.get("south")), f"{key}_dec_drift.jpg", 1600)
            o["pano_real"] = save(lines_pano(equirect_render(st, S, W, H, top, False, False), S, top), f"{key}_pano_real.jpg", 1600)
            o["pano_drift"] = save(lines_pano(equirect_render(st, S, W, H, top, True, False), S, top), f"{key}_pano_drift.jpg", 1600)
            o["hires"] = True
        else:
            dl = first(d, "*_declination.png")
            if dl:
                im = stretch(Image.open(dl).convert("RGB"))
                o["dec_real"] = save(lines_layout(im.copy(), top, S.get("south")), f"{key}_dec_real.jpg", 1600)
                o["dec_drift"] = save(lines_layout(warp_layout(im, top, S), top, S.get("south")), f"{key}_dec_drift.jpg", 1600)
            pn = first(d, "*_360.png")
            if pn:
                im = stretch(Image.open(pn).convert("RGB"))
                o["pano_real"] = save(lines_pano(im.copy(), S, top), f"{key}_pano_real.jpg", 1600)
                o["pano_drift"] = save(lines_pano(warp_pano(im, S), S, top), f"{key}_pano_drift.jpg", 1600)
    except Exception as e:  # keep going; the card says what is missing
        o["error"] = f"{type(e).__name__}: {e}"
    return r["clip"], o


# ------------------------------------------------------------------ numbers for a card
def num(x, n=2):
    return "" if x is None else f"{x:,.{n}f}"


def facts(r):
    js = rj(r["res"]); js["_res"] = os.path.join(r["dir"], "x", "x")
    f = {}
    f["kind"] = js.get("kind")
    cam = js.get("camera") or {}
    lm = (js.get("lens_models") or {}).get("chosen")
    mdl = cam.get("model") if isinstance(cam, dict) else None
    f["lens"] = lm or (mdl if isinstance(mdl, str) else (next(iter(mdl)) if isinstance(mdl, dict) else ""))
    f["pole_px"] = js.get("pole_pixel")
    f["pole_axis"] = js.get("pole_angle_from_lens_axis_deg")
    sky = js.get("sky") or {}
    f["pole_name"] = {True: "south celestial pole", False: "north celestial pole"}.get(sky.get("south"), "pole (sense not known)")
    st = js.get("slope_test") or {}
    om = st.get("om_rad_per_frame")
    f["om"] = abs(om) if om is not None else None
    f["frames_used"], f["frames"] = js.get("frames_used"), js.get("frames")
    if js.get("kind") == "photo":
        f["om"] = None
    if f["om"]:
        f["om_deg"] = math.degrees(f["om"])
        f["interval_s"] = f["om_deg"] / (360.0 / 86164.0905)
    lf = js.get("latitude_from_stars") or {}
    nm = (js.get("latitude_checks") or {}).get("not_measurable")
    f["lat"] = None if nm else lf.get("deg")
    f["lat_sd"] = lf.get("sd_deg")
    f["lat_nm"] = nm
    if f["lat"] is not None and sky.get("south") is True and f["lat"] > 0:
        f["lat"] = -f["lat"]
    rt = js.get("rotation_test") or {}
    if rt.get("gaps") and rt.get("real"):
        g = rt["gaps"][-1]
        pick = lambda k: next((x.get("median_px") for x in (rt.get(k) or []) if x and x.get("gap") == g), None)
        f["rot"] = (g, pick("real"), pick("fixed"), pick("drift"))
    f["slope"] = tuple((st.get(k) or {}).get("median") for k in ("real", "fixed", "drift")) if st else None
    f["mirror"] = (js.get("mirror_check") or {}).get("verdict")
    return f


def card_id(r):
    """Stable card anchor: card-<clip key, lowercased, non-alphanumerics as '-'>."""
    return "card-" + re.sub(r"[^a-z0-9]+", "-", r["clip"].lower()).strip("-")


ANCHOR_JS = """<style>.card.hl{outline:3px solid #ffc428;transition:outline-color 1.5s}</style><script>
(() => {
  function go() {
    const id = decodeURIComponent(location.hash.slice(1)); if (!id) return;
    const el = document.getElementById(id); if (!el) return;
    const c = el.closest('.card') || el; c.scrollIntoView({block: 'start'});
    c.classList.add('hl'); setTimeout(() => c.classList.remove('hl'), 2500);
  }
  window.addEventListener('hashchange', go); window.addEventListener('load', go);
})();
</script>"""


def card(r, o, f, idx):
    lat_s = "not measurable" if f.get("lat_nm") else (f"{abs(f['lat']):.2f}° {'S' if f['lat'] < 0 else 'N'} ± {f['lat_sd']:.2f}°" if f.get("lat") is not None else "none")
    cat = f"{abs(r['lat']):.2f}° {'S' if r['lat'] < 0 else 'N'}" if r.get("lat") is not None else "not known"
    lon_s = f"{abs(r['lon']):.2f}° {'W' if r['lon'] < 0 else 'E'}" if r.get("lon") is not None else "not listed"
    err = ""
    if f.get("lat") is not None and r.get("lat") is not None:
        err = f" (difference {f['lat'] - r['lat']:+.2f}°)"
    rows = [("Set", E(r["group"].split(" (")[0])), ("Site", E(r.get("site") or "")), ("Listed latitude", cat), ("Listed longitude", lon_s), ("Footage kind, lens rule", E(f"{f.get('kind')}, {f.get('lens')}")),
            ("Latitude from the stars", E(lat_s) + err + (f"<br><span class=m>{E(f['lat_nm'])}</span>" if f.get("lat_nm") else ""))]
    rot = []
    if f.get("pole_px"):
        rot.append(f"{E(f['pole_name'])} at pixel ({f['pole_px'][0]:,.1f}, {f['pole_px'][1]:,.1f})")
    if f.get("pole_axis") is not None:
        rot.append(f"{f['pole_axis']:.2f}° from the lens axis")
    if f.get("om"):
        rot.append(f"turn {f['om']:.6f} rad ({f['om_deg']:.4f}°) per frame, which is one frame every {f['interval_s']:.1f} s at the sidereal rate (15.04°/h)")
    if f.get("frames"):
        rot.append(f"{f.get('frames_used') or f['frames']} of {f['frames']} frames used")
    rows.append(("Rotation found", "; ".join(rot) or "one image: pole from the streak directions"))
    if f.get("rot"):
        g, a, b, c = f["rot"]
        rows.append((f"Rotation test, {g}-frame gap (median miss)", f"footage <b>{num(a)} px</b>, fixed sky {num(b)} px, drifting sky <span class=dr>{num(c)} px</span>"))
    if f.get("slope"):
        a, b, c = f["slope"]
        rows.append(("Trail slope in the layout (°/°)", f"footage <b>{num(a, 4)}</b>, fixed sky {num(b, 4)}, drifting sky <span class=dr>{num(c, 4)}</span>"))
    if f.get("mirror"):
        rows.append(("Mirror check", E(f["mirror"])))
    if r.get("verdict"):
        rows.append(("App verdict", E(r["verdict"])))
    tbl = "".join(f"<tr><th>{k}</th><td>{v}</td></tr>" for k, v in rows)

    def fig(k, cap):
        return f'<figure><a href="{o[k]}"><img loading="lazy" src="{o[k]}"></a><figcaption>{cap}</figcaption></figure>' if k in o else ""
    imgs = (f'<div class=g2>{fig("before", "Before: the footage as stacked (or the photo)")}{fig("before_circles", "Before, with the fitted circles of fixed declination")}</div>'
            f'<div class=g3>{fig("orig", "Original frame, colours as recorded")}{fig("dec_real", "After: declination layout of the footage. One rotation, every trail flat on its row.")}'
            f'{fig("dec_drift", "Drifting sky, same layout: what the trails would look like if each star moved 0.25° away from the equator per degree turned. Chevrons, not rows.")}</div>'
            f'<div class=g2>{fig("pano_real", "After: 360 frame (azimuth across, altitude up) with circles of fixed declination")}'
            f'{fig("pano_drift", "Drifting sky in the same 360 frame: trails cross the circles")}</div>')
    if o.get("error"):
        imgs += f"<p class=m>Not rendered: {E(o['error'])}</p>"
    hi = " <span class=m>(drawn here at 1600 px from the full 3840 px footage)</span>" if o.get("hires") else ""
    return f'<section class=card id="c{idx}"><h3><span class=anc id="{card_id(r)}"></span>{idx}. {E(r["display"])}{hi}</h3><table class=f>{tbl}</table>{imgs}</section>'


def montage_grid(paths, cols, tile_w, labels):
    """Montage as a grid of separate tiles: each tile is a thumbnail that links to its full image."""
    os.makedirs(f"{IMG}/thumb", exist_ok=True)
    tiles = []
    for p, lab in zip(paths, labels):
        t = f"img/thumb/{os.path.basename(p)}"
        im = Image.open(f"{OUT}/{p}").convert("RGB")
        im.resize((tile_w, round(im.height * tile_w / im.width)), Image.LANCZOS).save(f"{OUT}/{t}", quality=80)
        tiles.append(f'<a href="{p}"><img loading="lazy" src="{t}" alt="{E(lab)}" title="{E(lab)}"></a>')
    cls = "mg mg3" if cols == 3 else "mg"
    return f'<div class="{cls}" style="grid-template-columns:repeat({cols},1fr)">{"".join(tiles)}</div>' if tiles else None


def montage(paths, cols, tile_w, name, labels=None):
    ims = [Image.open(f"{OUT}/{p}").convert("RGB") for p in paths]
    if not ims:
        return None
    th = max(round(i.height * tile_w / i.width) for i in ims)
    rows = math.ceil(len(ims) / cols)
    sheet = Image.new("RGB", (cols * tile_w, rows * th), (8, 10, 14))
    for k, im in enumerate(ims):
        im = im.resize((tile_w, round(im.height * tile_w / im.width)), Image.LANCZOS)
        sheet.paste(im, ((k % cols) * tile_w, (k // cols) * th + (th - im.height) // 2))
    sheet.save(f"{IMG}/{name}", quality=82)
    return f"img/{name}"


SDSS = f"{TD}/dualpole_dossier/sdss_stripe82"
SDSS_DOC = "../dualpole_dossier/sdss_stripe82/SDSS_Stripe82_Parallel_Trails_Test.html"
STARID_BASE = "../dualpole_dossier/claim_tests/followup/starid/"


def sdss_videos():
    """Two short muted loops from the raw strip (real data, and the same stars moved by the dual-pole models), embedded."""
    import base64
    V = f"{SDSS}/video"
    if not os.path.exists(f"{V}/video_meta.json"):
        return ""

    def v(name, poster, label, color):
        b = base64.b64encode(open(f"{V}/{name}", "rb").read()).decode()
        p = base64.b64encode(open(f"{V}/{poster}", "rb").read()).decode()
        return (f'<figure><figcaption style="color:{color};font-weight:700;font-size:1em">{label}</figcaption>'
                f'<video controls loop muted playsinline autoplay preload="auto" poster="data:image/jpeg;base64,{p}" style="width:100%;border-radius:4px;background:#000">'
                f'<source type="video/mp4" src="data:video/mp4;base64,{b}"></video></figure>')
    return (f'<div class=g2>{v("SDSS_Stripe82_Timelapse_Real_loop.mp4", "SDSS_Stripe82_Timelapse_Real_poster.jpg", "Time-lapse from the raw data (20x)", "#5fe08a")}'
            f'{v("SDSS_Stripe82_Timelapse_DualPole_loop.mp4", "SDSS_Stripe82_Timelapse_DualPole_poster.jpg", "If the dual pole were true (simulation from the same stars)", "#ff8a80")}</div>'
            f'<p class=m>Full 1080p videos: <a href="../dualpole_dossier/sdss_stripe82/video/SDSS_Stripe82_Drift_Scan_Raw_Data.mp4">real data</a> · '
            f'<a href="../dualpole_dossier/sdss_stripe82/video/SDSS_Stripe82_If_Dual_Pole_Were_True.mp4">if the dual pole were true</a></p>')


def sdss_photos():
    """Photo strip of the telescope, site and camera (licences in the site photo README)."""
    P = f"{SDSS}/figs/site"
    if not os.path.exists(f"{P}/README.txt"):
        return ""
    CC = "CC BY 4.0"
    items = [("sdss_telescope.jpg", "The 2.5 m telescope and its wind baffle", f"Sloan Digital Sky Survey, {CC}"),
             ("sdss_telescope_observing_gaulme.jpg", "Observing at night, enclosure rolled away", f"SDSS/Patrick Gaulme, {CC}"),
             ("apo_site_rc.jpg", "Apache Point Observatory, New Mexico", "-r.c. (Wikimedia Commons), public domain"),
             ("sdss_camera_faceplate_annotated.jpg", "The camera: 6 columns x 5 filters, all used here", f"Sloan Digital Sky Survey, {CC}, annotated")]
    figs = []
    for f, cap, cr in items:
        t = save(Image.open(f"{P}/{f}"), f"sdss82_site_{os.path.splitext(f)[0]}.jpg", 1200)
        figs.append(f'<figure><a href="{t}"><img loading="lazy" src="{t}" style="aspect-ratio:4/3;object-fit:cover"></a><figcaption>{cap}. <span class=m>Photo: {cr}.</span></figcaption></figure>')
    return f'<div style="display:grid;grid-template-columns:repeat(4,1fr);gap:.6em;margin:.6em 0">{"".join(figs)}</div>'


def sdss_card():
    """Card for the SDSS Stripe 82 drift-scan test: thumbnails from its figures, the one-line result and the link."""
    if not os.path.exists(f"{SDSS}/data/derived/results.json"):
        return ""
    R = rj(f"{SDSS}/data/derived/results.json")
    th = {k: save(Image.open(f"{SDSS}/figs/{f}"), f"sdss82_{k}.jpg", 1600) for k, f in
          (("star", "f05_star_real_vs_predicted.png"), ("elong", "f06_elongation_vs_dec.png"), ("strips", "f04_strips_real_vs_predicted.png"))}
    ks = [r["rel_rate"] for r in R["runs"]]
    lo, hi = (1.25 * k * R["turn_cross"] * 3600 / R["pix"] for k in (min(ks), max(ks)))

    def fig(k, cap):
        return f'<figure><a href="{th[k]}"><img loading="lazy" src="{th[k]}"></a><figcaption>{cap}</figcaption></figure>'
    return (f'<section class=card id="sdss82"><h2 style="margin-top:.2em">SDSS Stripe 82: drift-scan test at the celestial equator</h2>'
            f'<p><b>Result:</b> in {R["n_frames"]} raw drift-scan frames from a fixed telescope on the celestial equator, {R["n_point_r"]:,} stars from −1.27° to +1.27° '
            f'cross in parallel straight lines at one rate: round (median elongation {R["median_e"]:.3f}), the same column in five filters over {R["dt_rg"]:.0f} s, '
            f'and the same crossing time north and south. Divergence would draw them into streaks of {lo:.0f} to {hi:.0f} px (presenter sheet) or {R["gal_cross_px"]:.0f} px (drifting sky).</p>'
            f'<div class=g3>{fig("star", "Real raw star (left) next to the predicted streaks: presenter sheet (middle), drifting sky (right)")}'
            f'{fig("elong", "Measured elongation and FWHM against declination, with both predicted curves")}'
            f'{fig("strips", "Full-width strips of three CCDs: real, presenter sheet, drifting sky")}</div>'
            f'{sdss_videos()}'
            f'{sdss_photos()}'
            f'<p><a href="{SDSS_DOC}">Open the full analysis: SDSS Stripe 82 parallel-trails test</a></p>'
            f'<p class=m>Images: Sloan Digital Sky Survey (SDSS DR17).</p></section>')


REGIONS = [("equator", "Equator (tropics, 23.44° S to 23.44° N)"), ("north", "North (above 23.44° N)"), ("south", "South (below 23.44° S)"),
           ("unlisted", "Location not listed")]


def region(r):
    """Region from the listed latitude; the equator photos without a listed latitude are all from tropical countries."""
    lat = r.get("lat")
    if lat is None and r["group"].startswith("Added"):
        return "unlisted"
    if lat is None or abs(lat) <= 23.44:
        return "equator"
    return "north" if lat > 0 else "south"


if __name__ == "__main__":
    RK = [k for k, _ in REGIONS]
    order = sorted(runs.values(), key=lambda r: (RK.index(region(r)), -(r["lat"] if r.get("lat") is not None else 0), r["clip"]))
    with Pool(6) as p:
        outs = dict(p.map(process, order, chunksize=1))
    groups = {}
    for r in order:
        groups.setdefault(dict(REGIONS)[region(r)], []).append(r)
    F = {r["clip"]: facts(r) for r in order}

    # summary table
    srows = []
    for i, r in enumerate(order, 1):
        f = F[r["clip"]]
        lat = "n.m." if f.get("lat_nm") else (f"{f['lat']:+.2f}" if f.get("lat") is not None else "")
        cat = f"{r['lat']:+.2f}" if r.get("lat") is not None else ""
        lon = f"{r['lon']:+.2f}" if r.get("lon") is not None else "not listed"
        rot = f.get("rot") or (None, None, None, None)
        sl = f.get("slope") or (None, None, None)
        v = (r.get("verdict") or "").split(":")[0].split(". ")[0]
        srows.append(f'<tr><td><a href="#c{i}">{i}</a></td><td>{E(r["display"])}</td><td>{region(r).title()}</td><td>{E(r["group"].split(" (")[0])}</td><td>{cat}</td><td>{lon}</td><td>{lat}</td>'
                     f'<td>{num(rot[1])}</td><td class=dr>{num(rot[3])}</td><td>{num(sl[0], 4)}</td><td class=dr>{num(sl[2], 4)}</td><td>{E(v)}</td></tr>')

    mont = []
    for g, rs in groups.items():
        b = [outs[r["clip"]]["before"] for r in rs if "before" in outs[r["clip"]]]
        bl = [r["display"] + ": before" for r in rs if "before" in outs[r["clip"]]]
        pairs, pl = [], []
        for r in rs:
            o = outs[r["clip"]]
            if "dec_real" in o and "dec_drift" in o:
                pairs += [o.get("orig") or o.get("before"), o["dec_real"], o["dec_drift"]]
                pl += [r["display"] + (": original frame, colours as recorded" if o.get("orig") else ": before (no original frame on disk)"),
                       r["display"] + ": declination layout, footage", r["display"] + ": declination layout, drifting sky"]
        key = re.sub(r"\W+", "_", g.split(" (")[0])
        mb = montage_grid(b, 8 if len(b) > 16 else 6, 400, bl)
        mp = montage_grid(pairs, 3, 600, pl)
        rk = next(k for k, n in REGIONS if n == g)
        mont.append(f'<h3 id="m-{rk}">{E(g)}: {len(rs)} footage</h3>'
                    + (f'<figure>{mb}<figcaption>Before: every footage in this region, stacked, from north to south.</figcaption></figure>' if mb else "")
                    + (f'<figure>{mp}<figcaption>One row per footage: the original frame with its own colours (left), the footage in the declination layout (middle, flat rows), and the drifting sky drawn from the same footage (right, chevrons).</figcaption></figure>' if mp else ""))

    cards, i = [], 0
    for g, rs in groups.items():
        rk = next(k for k, n in REGIONS if n == g)
        cards.append(f'<h2 id="c-{rk}">{E(g)}: footage cards</h2>')
        for r in rs:
            i += 1
            cards.append(card(r, outs[r["clip"]], F[r["clip"]], i))

    refs = sorted({r["src"] for r in order if r.get("src") and r["src"] not in ("blind test pool",)})
    missing = [r["clip"] for r in order if not {"dec_real", "dec_drift"} <= outs[r["clip"]].keys()]
    page = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Star Trails: before and after, every footage</title><style>
body{{font:15px/1.5 system-ui,sans-serif;background:#0d1016;color:#dde3ec;margin:0}} main{{max-width:1144px;margin:auto;padding:1em 1.5em}}
a{{color:#7fb6ff}} h2{{border-bottom:1px solid #334;padding-bottom:.2em;margin-top:2em}} img{{width:100%;display:block;border-radius:4px}}
figure{{margin:.4em 0}} figcaption{{font-size:.85em;color:#9aa6b8}} .g2{{display:grid;grid-template-columns:1fr 1fr;gap:.8em}} .g3{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:.8em}}
.card{{background:#151a23;border:1px solid #273042;border-radius:8px;padding:.8em 1em;margin:1.2em 0}}
table{{border-collapse:collapse}} .f th{{text-align:left;color:#9aa6b8;font-weight:500;padding:.15em .8em .15em 0;vertical-align:top;white-space:nowrap}}
.sum td,.sum th{{border:1px solid #2a3344;padding:.2em .45em;font-size:.82em}} .dr{{color:#ff8a80}} .m{{color:#9aa6b8;font-size:.9em}}
.mg{{display:grid;gap:0;background:#080a0e;align-items:center;border-radius:4px;overflow:hidden}} .mg img{{border-radius:0}} .mg3 img{{aspect-ratio:2/1;object-fit:contain;background:#080a0e}} .mg a:hover img{{outline:2px solid #ffc428;outline-offset:-2px}}
.notes ul{{margin:.3em 0 .6em}} .notes li{{margin:.15em 0}}
.legend{{position:sticky;top:0;z-index:5;background:#0d1016ee;border-bottom:1px solid #334;padding:.5em 0;display:flex;flex-wrap:wrap;gap:.4em 1.4em;align-items:baseline}}
.key{{background:#1b2230;border-left:4px solid #ffc428;padding:.6em 1em}}</style></head><body><main>
<h1>Star Trails: before and after, every footage</h1>
<p class=m>Aether Cosmology Research Group. Built {__import__("datetime").date.today().strftime("%-d %B %Y")} from the saved runs of the Star Trails app (v0.2.7; the equator photos are the newest runs there).</p>
<div class=key><p><b>How to read a star-trail image.</b> A star-trail image is a flat picture of a rotation in three dimensions. The trails converge and diverge because of the projection from the sky, through the lens, onto a flat image (a print, or a computer or phone screen). This pattern comes from the lens and the flat image.</p>
<p>Start from the footage, a 360 frame or a normal star-trail shot. Find the one axis the stars turn about, and redraw the image about that axis, with the pole at the centre of the grid. Every trail then lies flat on its own row of fixed declination. That is what one rotation about one axis predicts, and it is the globe's prediction. The pole's height also gives the site's latitude.</p>
<p>The dual-pole model describes the "magnetic field line" look as two separate rotations. In the layouts below, one rotation removes that look. The look comes from the projection of the sky, through a lens, onto a flat image.</p>
<p>For contrast, the drifting-sky pictures draw the same footage as if the stars moved apart, 0.25° per degree turned. No single rotation lays those trails flat: they stay chevrons and cross the circles of fixed declination.</p></div>
<div class=key><p><b>The same geometry, in a published optics paper.</b> Hickson and Richardson (1998) derive star-trail curvature for a fixed telescope from one celestial sphere turning about one pole:
"the line of sight to the star sweeps out a cone... The intersection of this cone with the tangent plane defines the track of the star’s image on the focal plane. This track is by definition a conic section" (p. 4).
The curvature "depends only on the declination of the object, and is independent of the pointing direction or location of the telescope" (radius cot δ, p. 4), and the tracks are straight only on the celestial equator (p. 2).
Their corrector tilts and offsets the lenses so that "the images track in parallel straight lines at a common constant rate with high accuracy" (p. 3), to within 0.074″.
The declination layout does the same in software: it turns the one rotation into level rows. A real change in the separation of the stars could not be removed by a lens or by a re-mapping.</p><p class=m>Hickson, P., &amp; Richardson, E. H. (1998). A curvature-compensated corrector for drift-scan observations. <i>Publications of the Astronomical Society of the Pacific</i> (in press). arXiv:astro-ph/9806303. https://arxiv.org/abs/astro-ph/9806303</p></div>
<div class=key><p><b>What this shows.</b> Each footage is shown as recorded, then laid out by declination using the one rotation the app found in it.
When the whole sky turns about one axis, every star keeps its distance from the pole, so every trail lies flat on its row in the declination layout.</p>
<p>The right-hand pictures are drawn from the same footage for a sky where the stars do not keep that distance: each star moves 0.25° away from the celestial equator for every degree it turns from the meridian (the app's "drifting sky" control). That is what diverging and converging that is real, and not from the lens, would look like after the same one rotation: chevrons that cross the yellow circles of fixed declination. Two separate rotations give the same kind of result, because no single rotation can lay both flat.</p>
<p>Yellow lines: circles of fixed declination every 10°. In the declination layout the visible pole is at −90° (bottom row) and the meridian is the centre column.</p></div>
{sdss_card()}
<nav class=legend><b>Jump to</b>{''.join(f'<span><a href="#m-{k}">{E(n.split(" (")[0])} montages</a> · <a href="#c-{k}">cards</a> <span class=m>({len(groups.get(n, []))})</span></span>' for k, n in REGIONS)}<span><a href="#all">All footage table</a></span></nav>
<div class="key notes"><p><b>Why some layouts are not perfectly flat.</b> The layout uses one rotation fitted to each footage and one lens model. Rows bend, break or tilt when the footage does not fit those two steps:</p>
<ul>
<li><b>Lens not known.</b> The fisheye type, field of view or lens centre is estimated from the stars. A small error bends rows near the edge of the image.</li>
<li><b>One image only.</b> Stacked photos have no frame-to-frame motion, so the pole comes from the streak directions alone. A narrow field (under 120°) leaves the latitude not measurable.</li>
<li><b>Edited images.</b> Crops, rotations, mirroring, composites and stitched 360 panoramas move pixels away from where the lens put them. Stitch seams show as breaks in the rows.</li>
<li><b>Camera moved.</b> A bumped tripod, a tracking mount, a panning time-lapse or a zoom adds motion that is not the sky's.</li>
<li><b>Sky and image problems.</b> Clouds, moonlight, burned-in text, aircraft and satellite streaks, low resolution and heavy compression add false trail pixels.</li>
<li><b>Near the horizon.</b> Refraction lifts stars by about 0.5° at the horizon, and terrain hides the ends of the trails.</li>
</ul>
<p>These faults bend or break rows in their own places. They do not make the matched chevrons of the drifting sky.</p>
<p><b>Ideal footage to transform.</b> A fixed tripod with no tracking mount. A time-lapse video or a frame sequence: dozens of frames at least, hundreds is better, at a known interval. An all-sky fisheye pointed straight up, or an unedited 360 frame, with a field of 120° or more and the pole in view. The original files at full resolution, with no crop, rotation or stitch, and the camera data (EXIF) kept. A clear, dark sky with no Moon.</p></div>

<h2>Montages</h2>{''.join(mont)}
<h2 id="all">All footage</h2><div style="overflow-x:auto"><table class=sum><tr><th>#</th><th>Footage</th><th>Region</th><th>Set</th><th>Listed lat.</th><th>Listed lon.</th><th>Lat. from stars</th><th>Rotation miss, footage (px)</th><th>Rotation miss, drifting sky (px)</th><th>Slope, footage (°/°)</th><th>Slope, drifting sky (°/°)</th><th>App verdict</th></tr>{''.join(srows)}</table></div>
<p class=m>{len(order)} footage. Rotation miss: median distance between where one rotation puts a star after the longest gap and where the star is. n.m.: not measurable.</p>
{''.join(cards)}
<h2>References</h2><ul>{''.join(f'<li>{E(s)}</li>' for s in refs)}
<li>Star Trails app, v0.2.7 (2026). Aether Cosmology Research Group. https://github.com/AlanSpaceAudits/star-trails</li></ul>
{('<p class=m>Drifting-sky pictures not drawn for: ' + E(', '.join(missing)) + '.</p>') if missing else ''}
</main>{LIGHTBOX}{ANCHOR_JS}</body></html>"""
    ids = [card_id(r) for r in order]
    assert len(set(ids)) == len(ids), "card ids not unique"
    assert "—" not in page and not re.search(r"load.bearing|honest", page, re.I)
    import starid_section; page = starid_section.inject(page, STARID_BASE, os.path.join(os.path.dirname(os.path.abspath(__file__)), STARID_BASE))
    open(f"{TMP}/gallery_build_linked.html", "w").write(page)  # build step only, never shared
    import make_standalone; make_standalone.main()  # the single-file page the user opens
    import local_player; print(local_player.write(page, order))  # local copy with the in-page source player
    import web_player; print(web_player.write(page, order, manifest))  # public copy: source player by licence
    if os.environ.get("GALLERY_REPO"):  # multi-file copy for the public repository
        import make_repo_site; print(make_repo_site.write(page, order, manifest, os.environ["GALLERY_REPO"], card_id))
    print(len(order), "footage; missing drift:", missing)
