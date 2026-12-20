# usage: rv.py k0 k1 out ; output frame k is minute k of the run
import sys, subprocess, math
from track import *
from PIL import Image, ImageDraw, ImageFont
H0 = os.getcwd(); sys.path.insert(0, "presenter_proj_folder"); os.chdir(sys.path[0]); from presenter_proj import proj; os.chdir(H0)
k0, k1, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; INV = len(sys.argv) > 4 and sys.argv[4] == "inv"; ST = json.load(open("track.json"))["stars"]; T00 = dt.datetime(2017, 12, 20, 20, 0, 30); cv2.setNumThreads(1)
Pt = np.array(sum([s["pts"] for s in ST.values()], [])); F3 = lambda a, b: np.stack([a**i*b**j for i in range(4) for j in range(4-i)], -1); tu, tv = uv(Pt[:, 1], Pt[:, 2]); X, Y = Pt[:, 7], Pt[:, 8]
bx, by = ph(tu, tv)@cx, ph(tu, tv)@cy; ax_ = np.linalg.lstsq(F3(tu/90, tv/90), X-bx, rcond=None)[0]; ay_ = np.linalg.lstsq(F3(tu/90, tv/90), Y-by, rcond=None)[0]
def fwd(a, e): p, q = uv(np.asarray(a, float), np.asarray(e, float)); f = F3(p/90, q/90); b = ph(p, q); return b@cx+f@ax_, b@cy+f@ay_
bu, bv = qh(X, Y)@iu, qh(X, Y)@iv; au = np.linalg.lstsq(F3(bu/90, bv/90), tu-bu, rcond=None)[0]; av = np.linalg.lstsq(F3(bu/90, bv/90), tv-bv, rcond=None)[0]
def inv(x, y): b = qh(x, y); p, q = b@iu, b@iv; f = F3(p/90, q/90); return back(p+f@au, q+f@av)
Z = 2.0; gy, gx = np.mgrid[0:1080, 0:1080].astype(np.float32); hx, hy = fwd(np.arange(0, 360, 3.), np.full(120, 0.5)); HC = ((hx.min()+hx.max())/2, (hy.min()+hy.max())/2); Z = 505/((hx.max()-hx.min())/2); sc = lambda x, y: ((np.asarray(x)-HC[0])*Z+540, (np.asarray(y)-HC[1])*Z+540)
sx, sy = (gx-540)/Z+HC[0], (gy-540)/Z+HC[1]; AZ, EL = inv(sx.ravel()[::1].astype(float), sy.ravel().astype(float)); rr = np.hypot(gx-540, gy-540).ravel(); inside = rr < 520
sd_ = np.sin(LAT*R)*np.sin(EL*R)+np.cos(LAT*R)*np.cos(EL*R)*np.cos(AZ*R); dec_ = np.degrees(np.arcsin(np.clip(sd_, -1, 1))); ha = np.degrees(np.arctan2(-np.sin(AZ*R)*np.cos(EL*R), np.sin(EL*R)*np.cos(LAT*R)-np.cos(EL*R)*np.sin(LAT*R)*np.cos(AZ*R)))
MAP = {}
for d in range(-4, 5):
    h = (ha+d*.250684)*R; e = np.degrees(np.arcsin(np.clip(np.sin(LAT*R)*sd_+np.cos(LAT*R)*np.cos(dec_*R)*np.cos(h), -1, 1))); a = np.degrees(np.arctan2(-np.cos(dec_*R)*np.sin(h), sd_*np.cos(LAT*R)-np.cos(dec_*R)*np.cos(h)*np.sin(LAT*R))); x, y = fwd(a, np.clip(e, -.5, 90)); x[~inside] = -9; y[~inside] = -9; MAP[d] = (x.reshape(1080, 1080).astype(np.float32), y.reshape(1080, 1080).astype(np.float32))
disk = cv2.GaussianBlur((np.hypot(gx-540, gy-540) < 507).astype(np.float32), (0, 0), 2)
ft = lambda s, b=True: ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans%s.ttf" % ("-Bold" if b else ""), s); F40, F24, F20, F16, F14 = ft(37), ft(24), ft(19), ft(16), ft(15, False)
G, B_, O_, V_, N_, W_ = ((150, 95, 0), (0, 100, 150), (200, 50, 0), (90, 40, 170), (0, 120, 60), (40, 40, 40)) if INV else ((255, 205, 90), (110, 215, 255), (255, 140, 80), (200, 165, 255), (125, 230, 150), (255, 255, 255)); COL = {**{n: G for n in ("Dubhe", "Merak", "Phecda", "Megrez", "Alioth", "Mizar", "Alkaid")}, **{n: B_ for n in ("Schedar", "Caph", "Gamma Cas", "Ruchbah")}, "Capella": O_, "Vega": V_, "Deneb": N_, "Polaris": W_}
BG = (247, 247, 244) if INV else (9, 13, 20); TX = (25, 25, 25) if INV else (255, 255, 255); SUB = (90, 95, 105) if INV else (190, 200, 212); AC = (0, 100, 150) if INV else (110, 220, 255); SK = (255, 255, 255) if INV else (0, 0, 0)
CH = [["Dubhe", "Merak", "Phecda", "Megrez", "Alioth", "Mizar", "Alkaid"], ["Caph", "Schedar", "Gamma Cas", "Ruchbah"]]; SD = {n: (float(RA[HIP == N[n]][0]), float(DE[HIP == N[n]][0])) for n in COL}
land = json.load(open("land.json"))["features"]; MX, MY, MR = 1335, 415, 215
def ortho(la, lo): la, lo = np.asarray(la, float)*R, (np.asarray(lo, float)+94.9)*R; return MX+MR*np.cos(la)*np.sin(lo), MY+MR*np.cos(la)*np.cos(lo), np.sin(la)
base = Image.new("RGB", (1920, 1080), BG); d0_ = ImageDraw.Draw(base); d0_.ellipse([MX-MR, MY-MR, MX+MR, MY+MR], fill=(214, 226, 236) if INV else (16, 34, 54), outline=SUB)
for f in land:
    g_ = f["geometry"]
    for poly in ([g_["coordinates"]] if g_["type"] == "Polygon" else g_["coordinates"]):
        c = np.array(poly[0]); c = c[c[:, 1] > -1]
        if len(c) > 2: x, y, _ = ortho(np.maximum(c[:, 1], 0), c[:, 0]); d0_.polygon(list(zip(x.tolist(), y.tolist())), fill=(176, 188, 168) if INV else (48, 66, 60))
for la in (0, 30, 60): r = MR*math.cos(la*R); d0_.ellipse([MX-r, MY-r, MX+r, MY+r], outline=(150, 160, 170) if INV else (60, 80, 100))
PW, PH = 365, 268; PY = 728; PXS = (1130, 1535); XM = 14000
def pxy(i, km, h): return PXS[i]+km/XM*PW, PY+PH-h/90*PH
for i, t_ in enumerate(("Globe: one height, one distance", "Presenter's map: many distances")):
    d0_.rectangle([PXS[i], PY, PXS[i]+PW, PY+PH], outline=SUB); d0_.text((PXS[i], PY-27), t_, font=F16, fill=TX)
    for h in (30, 60): d0_.line([pxy(i, 0, h), pxy(i, XM, h)], fill=(215, 215, 210) if INV else (32, 42, 56)); d0_.text((PXS[i]-5, pxy(i, 0, h)[1]), f"{h}°", font=F14, fill=SUB, anchor="rm")
    for km in (0, 5000, 10000): d0_.text((pxy(i, km, 0)[0], PY+PH+4), f"{km:,}", font=F14, fill=SUB, anchor="ma" if km else "la")
    d0_.text((PXS[i]+PW, PY+PH+4), "km to star's ground point", font=F14, fill=SUB, anchor="ra") if False else None
d0_.text((1130, PY+PH+23), "Across: km from camera to the star's ground point. Up: height, lens axis as straight up.", font=F14, fill=SUB)
BARE = json.load(open("bare.json")); BARE = {(a, b): c for a, b, c in BARE}; P0 = proj(LAT, LON); DOT = []
for n in COL:
    if n not in ST: continue
    for p in ST[n]["pts"]: DOT.append(((p[0]-T00.timestamp())/60, n, BARE[(n, round(p[5], 3))], p[3], p[4], float(gc(LAT, LON, SD[n][1], p[5]))*111.195, math.dist(P0, proj(SD[n][1], p[5]))))
DOT.sort(); CA = {}
def frame(i):
    if i not in CA:
        z = load("data/"+(T00+dt.timedelta(minutes=3*i)).strftime("%Y%m%d_%H%M.npz")) if 0 <= i <= 500 and os.path.exists("data/"+(T00+dt.timedelta(minutes=3*i)).strftime("%Y%m%d_%H%M.npz")) else None; CA[i] = None if z is None else z[1]-cv2.medianBlur(np.clip(z[1], 0, 65535).astype(np.uint16), 5).astype(np.float32)*.0-np.median(z[1])
        for q in [q for q in CA if q < i-4]: del CA[q]
    return CA[i]
def lab(d, x, y, n, col, u, dist=40, font=F20):
    ex, ey = x+u[0]*dist, y+u[1]*dist; d.line([(x+u[0]*9, y+u[1]*9), (ex, ey)], fill=SK, width=4); d.line([(x+u[0]*9, y+u[1]*9), (ex, ey)], fill=col, width=2); w = d.textlength(n, font=font); d.text((ex+u[0]*(w/2+4), ey+u[1]*12), n, font=font, fill=col, anchor="mm", stroke_width=3, stroke_fill=SK)
acc_i = 0; layer = base.copy(); dl = ImageDraw.Draw(layer)
def draw(k):
    global acc_i
    t = T00+dt.timedelta(minutes=k); m = np.zeros((1080, 1080), np.float32); w = 0
    for i in range((k-4+2)//3, (k+4)//3+1):
        f = frame(i)
        if f is None or abs(3*i-k) > 4: continue
        m += cv2.remap(f, *MAP[3*i-k], cv2.INTER_CUBIC); w += 1
    m /= max(w, 1); sm = cv2.resize(m, (270, 270), interpolation=cv2.INTER_AREA); bg = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 3.5), (1080, 1080)); s = np.clip((m-bg-2.0)/34, 0, 1)**.6; gl = np.clip(bg, 0, 120)*.28; I = (238*(1-s)-gl*.6)*disk+(1-disk)*BG[0] if INV else (10+gl+(245-gl)*s)*disk+BG[0]*(1-disk); I = np.clip(I, 0, 255).astype(np.uint8)
    while acc_i < len(DOT) and DOT[acc_i][0] <= k:
        _, n, h, la, lo, kg, ks = DOT[acc_i]; acc_i += 1; c = COL[n]; x, y, _ = ortho(la, lo); dl.ellipse([x-1.3, y-1.3, x+1.3, y+1.3], fill=c)
        for i, km in enumerate((kg, ks)): x, y = pxy(i, km, h); dl.ellipse([x-1.5, y-1.5, x+1.5, y+1.5], fill=c)
    im = layer.copy(); sky_ = np.stack([I]*3, -1); sky_[disk < .01] = BG; im.paste(Image.fromarray(sky_), (0, 0)); d = ImageDraw.Draw(im); d.ellipse([35, 35, 1045, 1045], outline=AC, width=2); pos = {}; mp = {}
    for n, (ra, de) in SD.items(): a, e = azel(t, ra, de); pos[n] = [float(v) for v in sc(*[q[0] for q in fwd([a], [e])])]; mp[n] = [float(v) for v in ortho(de, (ra-gmst(t)+180) % 360-180)[:2]]
    for ch in CH:
        for q in (pos, mp): d.line([tuple(q[n]) for n in ch]+([tuple(q["Dubhe"])] if False else []), fill=COL[ch[0]], width=1)
        if ch[0] == "Dubhe": [d.line([tuple(q["Megrez"]), tuple(q["Dubhe"])], fill=G, width=1) for q in (pos, mp)]
    for n in pos:
        r = 11 if n in ("Capella", "Vega", "Deneb", "Polaris") else 8; x, y = pos[n]; d.ellipse([x-r, y-r, x+r, y+r], outline=COL[n], width=1); x, y = mp[n]; d.ellipse([x-4, y-4, x+4, y+4], fill=COL[n], outline=SK)
    pol = np.array(pos["Polaris"])
    for n, t_ in (("Capella", "Capella"), ("Vega", "Vega"), ("Deneb", "Deneb"), ("Alioth", "Big Dipper"), ("Schedar", "Cassiopeia")): u = np.array(pos[n])-pol; u = u/np.hypot(*u); lab(d, *pos[n], t_, COL[n], u if n in ("Alioth", "Vega") else u, 34)
    lab(d, *pos["Polaris"], "Polaris", W_, (0.0, -1.0), 28)
    for a, n in ((0, "N"), (90, "E"), (180, "S"), (270, "W")): x, y = sc(*[q[0] for q in fwd([a], [1.5])]); u = np.array([540-x, 540-y]); u = u/np.hypot(*u); d.text((x+u[0]*14, y+u[1]*14), n, font=F20, fill=AC, anchor="mm", stroke_width=3, stroke_fill=SK)
    x, y, _ = ortho(LAT, LON); d.line([(x-6, y), (x+6, y)], fill=(230, 40, 40), width=3); d.line([(x, y-6), (x, y+6)], fill=(230, 40, 40), width=3); d.text((1130, 14), "Stars that never set: 25 hours at 74.7° N", font=F40 if d.textlength("Stars that never set: 25 hours at 74.7° N", font=F40) < 780 else ft(33), fill=TX); d.text((1130, 66), "Resolute, Arctic Canada. Fixed all-sky camera, red filter.", font=ft(19, False), fill=SUB)
    d.text((1130, 98), t.strftime("%d Dec 2017  %H:%M UT"), font=ft(34), fill=AC); d.text((1130, 144), f"{k//60} h {k%60:02d} min", font=F24, fill=TX); d.text((1130, 172), f"sky turned {k*.250684:.0f}°", font=F20, fill=AC); tx = 1585
    for i, q in enumerate(("Ground point of each star,", "from the picture and clock.", "Camera aimed with other stars.", "", "Seen from above the North Pole.")): d.text((tx, 250+i*25), q, font=ft(18, i < 3), fill=TX if i < 3 else SUB)
    d.line([(tx, 407), (tx+12, 407)], fill=(230, 40, 40), width=3); d.line([(tx+6, 401), (tx+6, 413)], fill=(230, 40, 40), width=3); d.text((tx+22, 396), "the camera", font=ft(18, False), fill=SUB)
    for i, (n, c) in enumerate((("Big Dipper", G), ("Cassiopeia", B_), ("Capella", O_), ("Vega", V_), ("Deneb", N_))): d.ellipse([tx+1, 438+i*25, tx+11, 448+i*25], fill=c); d.text((tx+22, 432+i*25), n, font=ft(18), fill=c)
    d.text((1130, 1047), "Data: University of Calgary, REGO, doi.org/10.11575/Z7X6-5C42. Map: the presenter's sheet.", font=F14, fill=SUB); return im
if out.endswith(".png"):
    draw(k0).save(out); sys.exit()
w_ = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-threads", "2", "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for k in range(k0, k1): w_.stdin.write(draw(k).tobytes())
w_.stdin.close(); w_.wait()
