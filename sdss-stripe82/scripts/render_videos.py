"""Render the Stripe 82 drift-scan videos from the raw idR strip (run 3384, r, fields 362-377, six camcols).

Video 1 (real data): ACRG intro, title, the raw TDI strip played as a time-lapse of the fixed camera with trails, the same
stars in five filters, the two divergence models as a split screen, end card, support card.
Video 2 (if the dual pole were true): the same strip with every star moved by the presenter-sheet divergence and then by
the drifting-sky rule, then real and models stacked, end card, support card.
Also writes short muted loops (timelapse sections only) and poster frames for the HTML pages.

TDI geometry: row index = time (26.322 ms per row). One binned display pixel = 16 raw pixels = 6.34 arcsec = 0.4212 s.
A star read at binned row k is drawn at panel x = n - k at strip time n: stars enter at the left (east) and move right (west).
"""
import json, os, subprocess, sys
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from astropy.io import fits

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
RAW, DER, VID = f"{ROOT}/data/raw", f"{ROOT}/data/derived", f"{ROOT}/video"
TMP = "WORK/sdss_video"
INTRO = "TOOLS/acrg_intro/ACRG intro.mp4"
SUPPORT = "TOOLS/gauss_egregium/videos/montage/cards/support.png"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measure  # noqa: E402
os.makedirs(VID, exist_ok=True); os.makedirs(TMP, exist_ok=True)

R = json.load(open(f"{DER}/results.json"))
RUNS = {r["run"]: r for r in R["runs"]}
KAPPA = RUNS[3384]["rel_rate"]                 # presenter sheet, ground point of run 3384
RUN, FIELDS, BIN = 3384, list(range(362, 378)), 16
C_OBS = 0.026322
DT = BIN * C_OBS                               # seconds per binned pixel
OMEGA = 360.98564736629 / 86400.0              # degrees turned per second
SIDS = 1.00273790935                           # sidereal seconds per SI second
FPS, WV, HV = 30, 1920, 1080
X0, PW = 205, 1690                             # panel left edge and width (px)
FB = ImageFont.truetype("/usr/share/fonts/TTF/Roboto-Bold.ttf", 40)
FM = ImageFont.truetype("/usr/share/fonts/TTF/Roboto-Bold.ttf", 28)
FR = ImageFont.truetype("/usr/share/fonts/TTF/Roboto-Regular.ttf", 25)
FS = ImageFont.truetype("/usr/share/fonts/TTF/Roboto-Regular.ttf", 21)
FT = ImageFont.truetype("/usr/share/fonts/TTF/Roboto-Bold.ttf", 58)
BG = (13, 16, 22); FG = (221, 227, 236); YEL = (255, 211, 107); ORA = (255, 179, 71); RED = (255, 92, 92); GRN = (95, 224, 138); GRY = (154, 166, 184)
TRAIL = np.array([120, 175, 255], float); STAR = np.array([255, 255, 255], float)


# ------------------------------------------------------------------ strip: six camcols, binned
def load_strip():
    cache = f"{TMP}/strip.npz"
    if os.path.exists(cache):
        z = np.load(cache)
        return z["D"], z["dec"], z["raw"]
    D, raw = [], []
    for cc in range(1, 7):
        rows = []
        for fld in FIELDS:
            p = f"{RAW}/{'idR' if fld == 369 else 'idR_video'}/idR-{RUN:06d}-r{cc}-{fld:04d}.fit.Z"
            _, d = measure.read_idr(p)
            img, _, _ = measure.calibrate(d)
            rows.append(img.astype(np.float32))
        s = np.vstack(rows)
        noise = 1.4826 * np.median(np.abs(s - np.median(s)))
        sm = ndi.gaussian_filter(s, 1.0)
        K = s.shape[0] // BIN
        pool = sm[:K * BIN].reshape(K, BIN, 128, BIN).max(axis=(1, 3))
        raw.append(pool)
        med = np.median(pool); mad = 1.4826 * np.median(np.abs(pool - med))   # background of the pooled image
        v = np.clip((pool - med - 10 * mad) / (120 * mad), 0, None)
        D.append(np.clip(v ** 0.5, 0, 1).astype(np.float32))  # rows = time, cols = CCD column (dec rises with column)
    h = fits.open(f"{RAW}/astrom/asTrans-{RUN:06d}.fit")
    dec = []
    for cc in range(1, 7):
        t = h[1 + (cc - 1) * 5].data
        t = t[t["field"] == 369][0]
        dec.append((t["d"] + t["f"] * 0.0, t["d"] + t["f"] * 2048.0))
    D, dec, raw = np.array(D), np.array(dec), np.array(raw)
    np.savez(cache, D=D, dec=dec, raw=raw)
    return D, dec, raw


D, DEC, RAWP = load_strip()                      # D: (6 camcols, K, 128)
K = D.shape[1]


def run_max(a, w):
    """Max over the trailing window of w rows (rows = time)."""
    return ndi.maximum_filter1d(a, w, axis=1, origin=(w - 1) // 2, mode="constant")


NTRAIL = 120


def bright_only(D, n=NTRAIL):
    """Trails are drawn for the n brightest sources of each CCD column; every source is still shown as a dot."""
    out = np.zeros_like(D)
    for c in range(6):
        lab, nl = ndi.label(D[c] > 0.3)
        pk = ndi.maximum(RAWP[c], lab, index=np.arange(1, nl + 1))
        keep = np.argsort(pk)[::-1][:n] + 1
        out[c] = np.where(np.isin(lab, keep), D[c], 0)
    return out


DT_ = bright_only(D)
R1, R2, CM = run_max(DT_, 40), run_max(DT_, 220), np.maximum.accumulate(DT_, axis=1)


# ------------------------------------------------------------------ panel geometry
class Layout:
    """Six bands (camcol 6 at top), band height H, gap G, starting at y0."""

    def __init__(self, y0, H, G):
        self.y0, self.H, self.G = y0, H, G
        self.tops = [y0 + i * (H + G) for i in range(6)]        # band i shows camcol 6 - i
        self.height = 6 * H + 5 * G

    def band_dec(self, i, j):
        cc = 6 - i
        lo, hi = DEC[cc - 1]
        return hi - (j + 0.5) / self.H * (hi - lo)

    def locate(self, dec):
        """(band, row) as floats for a declination, or (-1, -1) if it falls between or outside the CCDs."""
        b = np.full(np.shape(dec), -1.0); r = np.full(np.shape(dec), -1.0)
        for i in range(6):
            lo, hi = DEC[6 - i - 1]
            k = (dec >= lo) & (dec <= hi)
            b[k] = i; r[k] = (hi - dec[k]) / (hi - lo) * self.H - 0.5
        return b, r


def real_bands(n, H):
    """Panel arrays (6, H, PW) for strip position n (float): current stars and trail layers, real sky."""
    out = []
    for A in (D, R1, R2, CM):
        f = []
        for fr_n, w in ((int(np.floor(n)), 1 - (n - np.floor(n))), (int(np.floor(n)) + 1, n - np.floor(n))):
            idx = fr_n - np.arange(PW)
            ok = (idx >= 0) & (idx < K)
            a = np.zeros((6, 128, PW), np.float32)
            a[:, :, ok] = A[:, idx[ok], :].transpose(0, 2, 1)
            f.append(w * a)
        a = (f[0] + f[1])[:, ::-1, :]                         # row 0 = highest dec
        if H != 128:
            a = a.reshape(6, H, 128 // H, PW).max(axis=2)
        out.append(a)
    return out


def combine(cur, r1, r2, cm):
    tr = np.maximum(np.maximum(0.85 * r1, 0.55 * r2), 0.30 * cm)
    return cur, tr


def model_maps(lay, model):
    """For each output (band, row, x): source (band, row) in the real panel, for a divergence model."""
    x = np.arange(PW)
    dl = x * DT * OMEGA                                        # degrees turned since the star entered at the left edge
    sb = np.full((6, lay.H, PW), -1.0, np.float32); sr = np.full((6, lay.H, PW), -1.0, np.float32)
    for i in range(6):
        dec_out = np.array([lay.band_dec(i, j) for j in range(lay.H)])[:, None] * np.ones(PW)
        if model == "sheet":
            dec_src = dec_out / (1 + KAPPA * dl[None, :])
        else:
            s = np.sign(dec_out)
            dec_src = dec_out - s * 0.25 * dl[None, :]
            dec_src[np.sign(dec_src) != s] = 99
        b, r = lay.locate(dec_src)
        sb[i], sr[i] = b, r
    return sb, sr


def warp(a, sb, sr):
    ok = sb >= 0
    out = np.zeros_like(a)
    xx = np.broadcast_to(np.arange(a.shape[2]), sb.shape)
    out[ok] = ndi.map_coordinates(a, [sb[ok], sr[ok], xx[ok]], order=1, mode="constant")
    return out


def smear_rows(a, L):
    return ndi.uniform_filter1d(a, max(int(round(L)), 1), axis=1, mode="constant") if L >= 2 else a


def to_rgb(cur, tr):
    rgb = TRAIL[None, None, :] * tr[..., None] + STAR[None, None, :] * cur[..., None]
    return np.clip(rgb, 0, 255).astype(np.uint8)


def paste_panel(canvas, lay, cur, tr):
    for i in range(6):
        canvas[lay.tops[i]:lay.tops[i] + lay.H, X0:X0 + PW] = to_rgb(cur[i], tr[i])


def static_layer(lay, title, sub=None, color=FG, scale_note=True):
    im = Image.new("RGB", (WV, HV), BG)
    d = ImageDraw.Draw(im)
    d.text((40, 22), title, font=FM, fill=color)
    if sub:
        d.text((40, 60), sub, font=FS, fill=GRY)
    for i in range(6):
        cc = 6 - i
        lo, hi = DEC[cc - 1]
        t = lay.tops[i]
        d.rectangle([X0 - 1, t - 1, X0 + PW, t + lay.H], outline=(60, 72, 92))
        if lay.H >= 60:
            d.text((14, t + lay.H / 2 - 26), f"camcol {cc}", font=FS, fill=FG)
            d.text((14, t + lay.H / 2 + 2), f"{lo:+.2f}° to {hi:+.2f}°", font=FS, fill=YEL)
        else:
            d.text((10, t + lay.H / 2 - 12), f"{(lo + hi) / 2:+.2f}°", font=FS, fill=YEL)
    # celestial equator: dec 0 inside camcol 3 (run 3384, north strip)
    b, r = lay.locate(np.array([0.0]))
    if b[0] >= 0:
        y = lay.tops[int(b[0])] + r[0]
        d.line([X0, y, X0 + PW, y], fill=YEL, width=1)
        d.text((X0 + PW - 290, y + 3), "celestial equator, Dec 0°", font=FS, fill=YEL)
    if scale_note:
        d.text((X0, lay.y0 + lay.height + 8), "North at top. Gaps between CCD columns (0.19° on the sky) not to scale. 1 screen pixel = 6.3″. Trails drawn for the 120 brightest stars per column.",
               font=FS, fill=GRY)
    return np.asarray(im).copy()


def clock_text(n, speed):
    t = n * DT
    return f"{speed}x speed-up   |   elapsed {t:6.1f} s ({t * SIDS:6.1f} sidereal s)   |   the sky turned {t * OMEGA:4.2f}°"


def overlay(base, texts):
    im = Image.fromarray(base)
    d = ImageDraw.Draw(im)
    for xy, s, f, c in texts:
        d.text(xy, s, font=f, fill=c)
    return np.asarray(im)


def card(lines, bg=BG):
    im = Image.new("RGB", (WV, HV), bg)
    d = ImageDraw.Draw(im)
    for xy, s, f, c in lines:
        if xy[0] == "c":
            w = d.textlength(s, font=f); d.text(((WV - w) / 2, xy[1]), s, font=f, fill=c)
        else:
            d.text(xy, s, font=f, fill=c)
    return np.asarray(im)


def wrap(s, font, width):
    d = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    out, cur = [], ""
    for w in s.split():
        if d.textlength((cur + " " + w).strip(), font=font) > width:
            out.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    return out + [cur]


# ------------------------------------------------------------------ star pair for the separation counter
def pick_pair():
    ks = slice(60, 260)
    a6 = RAWP[5, ks]; a1 = RAWP[0, ks]
    k6, c6 = np.unravel_index(np.argmax(a6[:, 10:118]), a6[:, 10:118].shape); c6 += 10; k6 += 60
    k1, c1 = np.unravel_index(np.argmax(a1[:, 10:118]), a1[:, 10:118].shape); c1 += 10; k1 += 60
    dec6 = DEC[5][0] + (c6 + 0.5) / 128 * (DEC[5][1] - DEC[5][0])
    dec1 = DEC[0][0] + (c1 + 0.5) / 128 * (DEC[0][1] - DEC[0][0])
    return (k6, c6, dec6), (k1, c1, dec1)


PAIR = pick_pair()
SEP0 = PAIR[0][2] - PAIR[1][2]


def pair_marks(lay, n, model=None):
    """Circle positions (x, y) of the pair in a layout, for strip position n and a model."""
    pts = []
    for (k, c, dec) in PAIR:
        x = n - k
        if not 0 <= x < PW:
            pts.append(None); continue
        dl = x * DT * OMEGA
        if model == "sheet":
            dec = dec * (1 + KAPPA * dl)
        elif model == "drift":
            dec = dec + np.sign(dec) * 0.25 * dl
        b, r = lay.locate(np.array([dec]))
        pts.append((X0 + x, lay.tops[int(b[0])] + r[0]) if b[0] >= 0 else (X0 + x, None))
    return pts


def draw_marks(frame, pts, color, ref=None):
    im = Image.fromarray(frame); d = ImageDraw.Draw(im)
    for r in (ref or []):
        if r and r[1] is not None:
            d.line([X0, r[1], r[0], r[1]], fill=GRN, width=2)
    for p in pts:
        if p and p[1] is not None:
            d.ellipse([p[0] - 11, p[1] - 11, p[0] + 11, p[1] + 11], outline=color, width=2)
    return np.asarray(im)


def separation(n, model=None):
    x = n - max(PAIR[0][0], PAIR[1][0])
    dl = max(x, 0) * DT * OMEGA
    if model == "sheet":
        return SEP0 * (1 + KAPPA * dl)
    if model == "drift":
        return SEP0 + 0.5 * dl
    return SEP0


# ------------------------------------------------------------------ writer
class Writer:
    def __init__(self, path):
        self.p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WV}x{HV}", "-r", str(FPS),
                                   "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
        self.n = 0
        self.marks = {}

    def put(self, f, k=1):
        b = np.ascontiguousarray(f, np.uint8).tobytes()
        for _ in range(k):
            self.p.stdin.write(b); self.n += 1

    def mark(self, name):
        self.marks[name] = self.n / FPS

    def close(self):
        self.p.stdin.close(); self.p.wait()


def fade_in(w, f, sec=0.4):
    n = int(sec * FPS)
    for i in range(n):
        w.put((f.astype(float) * (i + 1) / n).astype(np.uint8))


FULL = Layout(126, 128, 12)
HALF_A = Layout(118, 64, 6)
HALF_B = Layout(118 + 6 * 64 + 5 * 6 + 50, 64, 6)


def scroll(w, lay, static, speed, model=None, label=None, counter=None, marks_color=YEL, n_end=None, hold=1.5, extra=None):
    """Play the strip at a speed-up; model None (real), 'sheet' or 'drift'."""
    maps = model_maps(lay, model) if model else None
    step = speed / FPS / DT
    n_end = n_end or (K + 20)
    L_drift = 0.25 * (2048 * C_OBS) * OMEGA * 3600 / 0.396 / BIN * (lay.H / 128)   # model smear during one 54 s crossing, screen px
    n = 0.0
    while n <= n_end:
        cur, r1, r2, cm = real_bands(n, lay.H)
        cur, tr = combine(cur, r1, r2, cm)
        if model:
            cur, tr = warp(cur, *maps), warp(tr, *maps)
            if model == "drift":
                cur = smear_rows(cur, L_drift)
        fr = static.copy()
        paste_panel(fr, lay, cur, tr)
        texts = [((40, HV - 48), clock_text(n, speed), FR, FG)]
        if counter:
            texts += counter(n)
        fr = overlay(fr, texts)
        fr = draw_marks(fr, pair_marks(lay, n, model), marks_color, ref=pair_marks(lay, n) if model else None)
        if extra:
            fr = extra(fr, n)
        w.put(fr)
        n += step
    w.put(fr, int(hold * FPS))


def scroll_two(w, static, speed, models, n_end=None, hold=1.5, counter=None):
    """Two (or more) layouts at once: list of (layout, model)."""
    maps = {m: model_maps(l, m) for l, m in models if m}
    step = speed / FPS / DT
    n_end = n_end or (K + 20)
    n = 0.0
    while n <= n_end:
        fr = static.copy()
        for lay, m in models:
            cur, r1, r2, cm = real_bands(n, lay.H)
            cur, tr = combine(cur, r1, r2, cm)
            if m:
                cur, tr = warp(cur, *maps[m]), warp(tr, *maps[m])
                if m == "drift":
                    cur = smear_rows(cur, 32 * lay.H / 128)
            paste_panel(fr, lay, cur, tr)
        texts = [((40, HV - 48), clock_text(n, speed), FR, FG)] + (counter(n) if counter else [])
        fr = overlay(fr, texts)
        for lay, m in models:
            fr = draw_marks(fr, pair_marks(lay, n, m), YEL, ref=pair_marks(lay, n) if m else None)
        w.put(fr)
        n += step
    w.put(fr, int(hold * FPS))


# ------------------------------------------------------------------ section 3: five filters
def five_filter_section(w, seconds=11):
    M = pd.read_csv(f"{DER}/matches.csv")
    OFF = pd.read_csv(f"{DER}/filter_offsets.csv")
    tb = {"r": 0.0, **R["dt_bands"]}
    med = {cc: [0.0] + [float(M[(M.camcol == cc) & (M.band == b)].dx.median()) for b in "iuzg"] for cc in (6, 1)}
    stars = []
    for cc in (6, 1):
        g = M[(M.run == 3384) & (M.field == 369) & (M.camcol == cc)]
        full = g.groupby(["x_r", "y_r"]).band.nunique()
        keys = full[full == 4].index
        g = g.set_index(["x_r", "y_r"]).loc[keys].reset_index()
        best = g.groupby(["x_r", "y_r"]).snr.min().sort_values(ascending=False).index[0]
        s = g[(g.x_r == best[0]) & (g.y_r == best[1])].set_index("band")
        stars.append((cc, best, s))
    imgs = {}
    for cc, (xr, yr), s in stars:
        row = []
        for b in "riuzg":
            _, d = measure.read_idr(f"{RAW}/idR/idR-003384-{b}{cc}-0369.fit.Z")
            img, _, _ = measure.calibrate(d)
            if b == "r":
                x, y, dx = xr, yr, 0.0
            else:
                o = OFF[(OFF.run == 3384) & (OFF.field == 369) & (OFF.camcol == cc) & (OFF.band == b)].iloc[0]
                x, y, dx = xr + o.ox, s.loc[b].y_b, s.loc[b].x_b - xr - o.ox
            xi, yi = int(round(x)), int(round(y))
            st = img[yi - 15:yi + 16, xi - 15:xi + 16]
            pk = max(st[13:18, 13:18].max(), 1)
            st = np.clip(np.arcsinh(np.clip(st, 0, pk) / (0.03 * pk)) / np.arcsinh(1 / 0.03), 0, 1)
            # stamp: across the scan = horizontal on screen here, so the column offset is a sideways shift
            tile = Image.fromarray((st.T[::-1] * 255).astype(np.uint8)).resize((124, 124), Image.NEAREST)
            row.append((b, tile, dx))
        imgs[cc] = row
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    nfr = int(seconds * FPS)
    for i in range(nfr):
        tnow = min(1.0, (i + 1) / (0.75 * nfr)) * R["dt_rg"]
        im = Image.new("RGB", (WV, HV), BG); d = ImageDraw.Draw(im)
        d.text((40, 22), "The same stars in five filters: r, i, u, z, g (287 s from first to last)", font=FM, fill=FG)
        d.text((40, 60), "Each stamp is cut where the star would be if it had not moved sideways. The white line marks that cross-scan position. North is up.", font=FS, fill=GRY)
        for rI, (cc, _, _) in enumerate(stars):
            y0 = 120 + rI * 250
            d.text((40, y0 + 50), f"camcol {cc}", font=FM, fill=FG)
            d.text((40, y0 + 86), "north edge" if cc == 6 else "south edge", font=FS, fill=YEL)
            for j, (b, tile, dx) in enumerate(imgs[cc]):
                x0 = 215 + j * 160
                if tb[b] <= tnow + 1e-6:
                    im.paste(tile, (x0, y0))
                    d.line([x0 - 4, y0 + 62, x0 + 128, y0 + 62], fill=(255, 255, 255), width=1)
                    d.text((x0, y0 + 130), f"{b}  {tb[b]:.0f} s", font=FS, fill=FG); d.text((x0, y0 + 156), f"{dx:+.2f} px", font=FS, fill=GRN)
                else:
                    d.rectangle([x0, y0, x0 + 124, y0 + 124], outline=(50, 60, 75))
        fig, ax = plt.subplots(figsize=(8.2, 6.2), dpi=100)
        fig.patch.set_facecolor("#0d1016"); ax.set_facecolor("#121722")
        tt = np.linspace(0, tnow, 60)
        for cc, c, dec in ((6, "#ff9e64", 1.11), (1, "#7fb6ff", -1.00)):
            pts = [(t, v) for t, v in zip([tb[b] for b in "riuzg"], med[cc]) if t <= tnow + 1e-6]
            ax.plot([p[0] for p in pts], [p[1] for p in pts], "o-", color=c, lw=2.5, ms=7, label=f"measured, camcol {cc} (median of all matched stars)")
            ax.plot(tt, dec * KAPPA * tt * OMEGA * 3600 / 0.396, color="#ffb347", lw=2, ls="-" if cc == 6 else "--",
                    label=f"presenter sheet, camcol {cc} (Dec {dec:+.2f}°)")
        ax.text(10, 66, "drifting sky: +2724 px (north) and -2724 px (south) by g: off the sensor", color="#ff5c5c", fontsize=11)
        ax.set_xlim(0, 300); ax.set_ylim(-75, 75); ax.grid(color="#2a3344")
        ax.set_xlabel("seconds after the r filter", color="#dde3ec", fontsize=13); ax.set_ylabel("sideways (cross-scan) shift, px", color="#dde3ec", fontsize=13)
        ax.tick_params(colors="#dde3ec", labelsize=11)
        for s_ in ax.spines.values():
            s_.set_color("#4a5263")
        ax.legend(fontsize=9.5, facecolor="#161c27", edgecolor="#33405a", labelcolor="#dde3ec", loc="lower left")
        fig.tight_layout(); fig.canvas.draw()
        pl = Image.fromarray(np.asarray(fig.canvas.buffer_rgba())[..., :3]); plt.close(fig)
        im.paste(pl, (WV - pl.width - 30, 110))
        A = {x["camcol"]: x["A_mean"] for x in R["rg_by_camcol"]}
        diff = A[6] - A[1]
        d.text((40, 650), f"Measured at g (287 s): north edge {med[6][4]:+.2f} px, south edge {med[1][4]:+.2f} px.", font=FR, fill=FG)
        d.text((40, 688), f"Mean over 4 fields, north edge minus south edge: {diff:+.1f} px (fixed CCD placement).", font=FR, fill=FG)
        d.text((40, 740), f"Presenter sheet: {(R['rg_by_camcol'][5]['dec'] - R['rg_by_camcol'][0]['dec']) * KAPPA * R['dt_rg'] * OMEGA * 3600 / 0.396:+.0f} px between the two edges.", font=FR, fill=ORA)
        d.text((40, 778), "Drifting sky: the stars leave the sensor before the g filter.", font=FR, fill=RED)
        d.text((40, 840), "1 px = 0.396″. The same stars arrive at the same column in every filter.", font=FR, fill=GRN)
        w.put(np.asarray(im))
    w.put(np.asarray(im), int(1.5 * FPS))


# ------------------------------------------------------------------ cards
def title_card(lines_main, sub):
    L = []
    y = 380
    for s in lines_main:
        L.append((("c", y), s, FT, FG)); y += 76
    y += 20
    for s in sub:
        L.append((("c", y), s, FR, GRY)); y += 36
    return card(L)


def support_card():
    im = Image.open(SUPPORT).convert("RGB").resize((WV, HV))
    return np.asarray(im)


def end_card_real():
    L = [(("c", 120), "Result from the raw SDSS Stripe 82 data", FB, FG),
         (("c", 210), "Stars north and south of the celestial equator cross a fixed telescope", FR, FG),
         (("c", 248), "in parallel straight lines at one rate.", FR, FG),
         ((260, 340), "Divergence per degree turned, κ", FR, GRY),
         ((1000, 340), "measured (−1.0 ± 2.6) × 10⁻⁵", FR, GRN), ((1000, 378), "presenter sheet 507 × 10⁻⁵", FR, ORA),
         ((260, 450), "Sideways shift r to g, north edge minus south edge", FR, GRY),
         ((1000, 450), "measured +0.7 px", FR, GRN), ((1000, 488), "presenter sheet +116 px", FR, ORA),
         ((1000, 526), "drifting sky: off the sensor (±2724 px)", FR, RED),
         ((260, 600), "Streak length in one 54 s crossing at ±1.25°", FR, GRY),
         ((1000, 600), "measured: at most 2.2 px (round stars)", FR, GRN), ((1000, 638), "presenter sheet 9 to 46 px", FR, ORA),
         ((1000, 676), "drifting sky 512 px", FR, RED),
         (("c", 790), "Data: Sloan Digital Sky Survey (SDSS DR17), raw idR frames, run 3384 and others", FR, FG),
         (("c", 838), "Full analysis: SDSS Stripe 82: drift-scan test of parallel star trails at the celestial equator", FR, YEL),
         (("c", 880), "(SDSS_Stripe82_Parallel_Trails_Test.html)", FS, GRY)]
    return card(L)


def end_card_dual():
    L = [(("c", 140), "The simulation and the real data", FB, FG),
         (("c", 230), "Every star in these frames came from the raw data. Only the model moved them.", FR, FG),
         ((260, 330), "Presenter sheet (κ = 507 × 10⁻⁵ per degree turned)", FR, ORA),
         ((330, 370), "north and south stars move apart; the gap grows 116 px from r to g", FS, FG),
         ((260, 440), "Drifting sky (0.25° per degree turned)", FR, RED),
         ((330, 480), "every star becomes a 512 px streak and leaves its CCD", FS, FG),
         ((260, 550), "Real data", FR, GRN),
         ((330, 590), "round stars, straight parallel paths, κ = (−1.0 ± 2.6) × 10⁻⁵, shift +0.7 px", FS, FG),
         (("c", 720), "The real frames do not show the dual-pole prediction.", FB, FG),
         (("c", 820), "Data: Sloan Digital Sky Survey (SDSS DR17). Simulation: our models applied to the real star positions.", FR, FG),
         (("c", 866), "Full analysis: SDSS_Stripe82_Parallel_Trails_Test.html", FR, YEL)]
    return card(L)


def counter_real(n):
    return [((40, 92), f"Separation of the two circled stars (north edge to south edge): {separation(n):.4f}°  (the same at every moment)", FR, YEL)]


def counter_split(n):
    s0, s1, s2 = separation(n), separation(n, "sheet"), separation(n, "drift")
    return [((40, 92), f"Circled pair, separation:  real {s0:.4f}°   |   presenter sheet {s1:.4f}°   |   drifting sky {s2:.4f}°", FR, YEL)]


def mux(body, out, with_intro=True):
    """Intro (with its sound) + body (silent), H.264 CRF 20, yuv420p, AAC."""
    if with_intro:
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", INTRO, "-i", body, "-f", "lavfi", "-t", "600", "-i", "anullsrc=r=48000:cl=stereo",
               "-filter_complex", "[0:v]fps=30,format=yuv420p,setsar=1[v0];[1:v]format=yuv420p,setsar=1[v1];[0:a]aresample=48000[a0];"
               "[2:a]atrim=0:%f[a1];[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]" % body_len(body),
               "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
               "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)


def body_len(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)


def loop(body, start, end, out, crf=30):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{start:.2f}", "-to", f"{end:.2f}", "-i", body, "-an", "-vf", "scale=1280:720",
                    "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)


def poster(body, t, out):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", body, "-frames:v", "1", "-vf", "scale=1280:720", "-q:v", "4", out], check=True)


# ------------------------------------------------------------------ video 1: real data
def video_real():
    body = f"{TMP}/real_body.mp4"
    w = Writer(body)
    tc = title_card(["SDSS Stripe 82: the sky drifting through", "a fixed telescope at the celestial equator"],
                    ["Raw data from the Sloan Digital Sky Survey (SDSS DR17), run 3384, 10 October 2002, filter r"])
    fade_in(w, tc); w.put(tc, int(1.6 * FPS))
    st = static_layer(FULL, "What a fixed camera with an open shutter would draw over the same time",
                      "Raw TDI strip: six CCD columns from −1.06° to +1.27°. Each row of the strip is 26.3 ms of time, so the strip is a time record.")
    w.mark("scroll_start")
    scroll(w, FULL, st, 20, counter=counter_real)
    w.mark("scroll_end")
    five_filter_section(w)
    st2 = static_layer(HALF_A, "If the claimed divergence were present: the same strip, every star moved by the model", None, scale_note=False)
    im = Image.fromarray(st2); d = ImageDraw.Draw(im)
    d.text((X0, HALF_A.y0 + HALF_A.height + 6), f"(a) presenter-sheet divergence, κ = {KAPPA:.5f} per degree turned (ground point 129.3° W)", font=FR, fill=ORA)
    for i in range(6):
        cc = 6 - i; lo, hi = DEC[cc - 1]; t = HALF_B.tops[i]
        d.rectangle([X0 - 1, t - 1, X0 + PW, t + HALF_B.H], outline=(60, 72, 92))
        d.text((10, t + HALF_B.H / 2 - 12), f"{(lo + hi) / 2:+.2f}°", font=FS, fill=YEL)
    d.text((X0, HALF_B.y0 + HALF_B.height + 6), "(b) drifting sky, 0.25° of declination per degree turned (the gallery's contrast rule)", font=FR, fill=RED)
    d.text((40, 60), "Simulation from the real star positions and brightnesses. Stars enter at the left with their real declinations.", font=FS, fill=GRY)
    st2 = np.asarray(im).copy()
    w.mark("split_start")
    scroll_two(w, st2, 40, [(HALF_A, "sheet"), (HALF_B, "drift")], counter=counter_split)
    w.mark("split_end")
    ec = end_card_real(); fade_in(w, ec); w.put(ec, int(6.5 * FPS))
    sc = support_card(); fade_in(w, sc); w.put(sc, int(3.6 * FPS))
    w.close()
    return body, w.marks


# ------------------------------------------------------------------ video 2: if the dual pole were true
def video_dual():
    body = f"{TMP}/dual_body.mp4"
    w = Writer(body)
    tc = title_card(["What the same data would look like", "if the dual-pole model were true"],
                    ["SIMULATION from the real star positions and brightnesses of SDSS Stripe 82 (run 3384, filter r)",
                     "Model 1: presenter-sheet divergence. Model 2: drifting sky. Real data at the end."])
    fade_in(w, tc); w.put(tc, int(2.8 * FPS))
    st = static_layer(FULL, f"SIMULATION: presenter-sheet divergence, κ = {KAPPA:.5f} per degree turned (507 × 10⁻⁵)",
                      "Dec grows by (1 + κ × degrees turned) from the real value at the left edge. Green line: the real straight path of each circled star. Shift at the right edge: up to 11 screen px (68″).",
                      color=ORA)
    w.mark("sheet_start")
    scroll(w, FULL, st, 20, model="sheet",
           counter=lambda n: [((40, 92), f"Circled pair, separation: real {separation(n):.4f}°   |   this model {separation(n, 'sheet'):.4f}°", FR, ORA)])
    w.mark("sheet_end")
    st = static_layer(FULL, "SIMULATION: drifting sky, 0.25° of declination per degree turned, away from the equator",
                      "Each star also smears 512 raw px (32 screen px) across the scan in every 54 s crossing, and leaves its CCD.", color=RED)
    w.mark("drift_start")
    scroll(w, FULL, st, 30, model="drift",
           counter=lambda n: [((40, 92), f"Circled pair, separation: real {separation(n):.4f}°   |   this model {separation(n, 'drift'):.4f}°", FR, RED)])
    w.mark("drift_end")
    L3 = [Layout(118 + i * 290, 32, 4) for i in range(3)]
    im = Image.new("RGB", (WV, HV), BG); d = ImageDraw.Draw(im)
    d.text((40, 22), "Side by side: the real data and the two simulations", font=FM, fill=FG)
    d.text((40, 60), "Same strip, same stars, same speed. Only the model moves them.", font=FS, fill=GRY)
    for lay, lab, c in zip(L3, ["REAL DATA (raw SDSS frames)", f"SIMULATION: presenter sheet, κ = {KAPPA:.5f} per degree", "SIMULATION: drifting sky, 0.25° per degree"], [GRN, ORA, RED]):
        for i in range(6):
            t = lay.tops[i]
            d.rectangle([X0 - 1, t - 1, X0 + PW, t + lay.H], outline=(60, 72, 92))
        d.text((X0, lay.y0 + lay.height + 4), lab, font=FR, fill=c)
        d.text((10, lay.y0 + 4), "north", font=FS, fill=YEL); d.text((10, lay.y0 + lay.height - 26), "south", font=FS, fill=YEL)
    st3 = np.asarray(im).copy()
    w.mark("cmp_start")
    scroll_two(w, st3, 40, [(L3[0], None), (L3[1], "sheet"), (L3[2], "drift")])
    w.mark("cmp_end")
    ec = end_card_dual(); fade_in(w, ec); w.put(ec, int(6.0 * FPS))
    sc = support_card(); fade_in(w, sc); w.put(sc, int(3.6 * FPS))
    w.close()
    return body, w.marks


if __name__ == "__main__":
    which = sys.argv[1:] or ["real", "dual"]
    meta = json.load(open(f"{VID}/video_meta.json")) if os.path.exists(f"{VID}/video_meta.json") else {}
    intro = body_len(INTRO)
    if "real" in which:
        body, mk = video_real()
        out = f"{VID}/SDSS_Stripe82_Drift_Scan_Raw_Data.mp4"
        mux(body, out)
        loop(body, mk["scroll_start"], mk["scroll_end"], f"{VID}/SDSS_Stripe82_Timelapse_Real_loop.mp4")
        poster(body, mk["scroll_end"] - 0.2, f"{VID}/SDSS_Stripe82_Timelapse_Real_poster.jpg")
        meta["real"] = dict(marks={k: v + intro for k, v in mk.items()}, duration=body_len(out), size=os.path.getsize(out))
    if "dual" in which:
        body, mk = video_dual()
        out = f"{VID}/SDSS_Stripe82_If_Dual_Pole_Were_True.mp4"
        mux(body, out)
        loop(body, mk["sheet_start"], mk["drift_end"], f"{VID}/SDSS_Stripe82_Timelapse_DualPole_loop.mp4")
        poster(body, mk["drift_end"] - 0.2, f"{VID}/SDSS_Stripe82_Timelapse_DualPole_poster.jpg")
        meta["dual"] = dict(marks={k: v + intro for k, v in mk.items()}, duration=body_len(out), size=os.path.getsize(out))
    json.dump(meta, open(f"{VID}/video_meta.json", "w"), indent=1)
    print(json.dumps(meta, indent=1))
