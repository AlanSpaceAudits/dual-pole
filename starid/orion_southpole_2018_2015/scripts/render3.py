# usage: render3.py W t0 t1|0 out style
import subprocess
exec(open("data/base.py").read())
from PIL import Image, ImageDraw, ImageFont
ta, tb, out, INV = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4], sys.argv[5] == "inv"; p = np.array(json.load(open(f"data/{W}.json"))["p"]); META = {"b": dict(year="2018", url="vimeo.com/283200445", best=(21, 23), T=(1.6, 148.2)), "c": dict(year="May 2015", url="vimeo.com/128852321", best=(2, 4), T=(44.3, 132.9))}[W]; T0, T1 = META["T"]
c = cv2.VideoCapture(F); FPS = c.get(cv2.CAP_PROP_FPS); HR = p[7]/15.0411; ft = lambda s, b=True: ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans%s.ttf" % ("-Bold" if b else ""), s); F1, F2, F3, F4, F5 = ft(40), ft(26), ft(21, False), ft(20), ft(60)
ST = {n: (float(RA[HIP == h][0]), float(DEC[HIP == h][0])) for n, h in {"Rigel": 24436, "Saiph": 27366, "Alnitak": 26727, "Alnilam": 26311, "Sirius": 32349, "Canopus": 30438, "Achernar": 7588, "Acrux": 60718, "Rigil Kent": 71683}.items()}; ST.update({"Sword": (84.05, -5.65), "Cursa": (77.20, -5.06), "Eta Ori": (81.36, -2.38)})
GOLD, CY, OR = ((150, 95, 0), (0, 110, 150), (200, 50, 0)) if INV else ((255, 205, 90), (110, 220, 255), (255, 140, 80)); SK = (255, 255, 255) if INV else (0, 0, 0)
hx, hy, _ = P(p, 0, np.arange(0, 360, 2.), np.zeros(180)); HC = ((hx.min()+hx.max())/2, (hy.min()+hy.max())/2); ZS = 450/((hy.max()-hy.min())/2); xy = lambda x, y: ((np.asarray(x)-HC[0])*ZS+540, (np.asarray(y)-HC[1])*ZS+540); hor = list(zip(*[v.tolist() for v in xy(hx, hy)]))
yy, xx = np.mgrid[0:1080, 0:1080].astype(np.float32); sx, sy = (xx-540)/ZS+HC[0], (yy-540)/ZS+HC[1]; HW = {"b": 4, "c": 3}[W]
def unproj(x, y):
    dx, dy = x-p[0], y-p[1]; r = np.hypot(dx, dy)+1e-9; zz = np.linspace(0, 1.9, 4000); zt = np.interp(r, 2*p[2]*np.sin(zz/2)+p[3]*zz**3, zz); w = np.cos(zt); u, v = np.sin(zt)*dx/r, np.sin(zt)*dy/r
    ex, ey = p[4], p[5]; v, w = v*np.cos(ey)-w*np.sin(ey), v*np.sin(ey)+w*np.cos(ey); u, w = u*np.cos(ex)-w*np.sin(ex), u*np.sin(ex)+w*np.cos(ex); return u, v, w
U, VV, WW = unproj(sx, sy); MAP = {}
for dk in range(-HW, HW+1):
    q = p[7]*D*dk/FPS; x, y, w = U*np.cos(q)-VV*np.sin(q), U*np.sin(q)+VV*np.cos(q), WW; ex, ey = p[4], p[5]; x, w = x*np.cos(ex)+w*np.sin(ex), -x*np.sin(ex)+w*np.cos(ex); y, w = y*np.cos(ey)+w*np.sin(ey), -y*np.sin(ey)+w*np.cos(ey); zz = np.arccos(np.clip(w, -1, 1)); r = 2*p[2]*np.sin(zz/2)+p[3]*zz**3; n = np.hypot(x, y)+1e-12; MAP[dk] = ((p[0]+r*x/n).astype(np.float32), (p[1]+r*y/n).astype(np.float32))
del U, VV, WW; disk = cv2.GaussianBlur(((sx-K["cx"])**2+(sy-K["cy"])**2 < (K["R"]*1.035)**2).astype(np.float32), (0, 0), 3)[..., None]
def sky(fr):
    m = np.zeros((1080, 1080, 3), np.float32)
    for dk, f in fr.items(): m += cv2.remap(f, *MAP[dk], cv2.INTER_LINEAR)
    m /= len(fr); sm = cv2.resize(m, (360, 360), interpolation=cv2.INTER_AREA); bg = cv2.resize(cv2.GaussianBlur(sm, (0, 0), 4), (1080, 1080)); h = cv2.GaussianBlur(m-bg, (0, 0), 0.9); s = np.clip((h-1.0)/26, 0, 1)**0.62; s = np.clip(.55*s+.45*s.max(-1, keepdims=True), 0, 1); g = np.clip(bg, 0, 160)*(0.62 if W == "b" else 0.5)
    o = 242*(1-s.max(-1, keepdims=True).repeat(3, -1))-np.clip(bg.mean(-1, keepdims=True), 0, 80)*.5 if INV else g+(255-g)*s
    return np.clip(o*disk+(235 if INV else 6)*(1-disk), 0, 255).astype(np.uint8)
Z = np.load(f"data/{W}_live.npz"); hh = (Z["t"]-Z["t"][0])*HR; b0, b1 = META["best"]; _m = Z["L"][(hh >= b0) & (hh < b1)].astype(np.float32).mean(0); del Z; _g = cv2.GaussianBlur(_m, (0, 0), 1.0); _g = _g-np.median(_g, 1, keepdims=True); BEST = _g-median_filter(_g, size=(1, 35), mode="nearest")
EDGE = lambda de: np.interp(de, [-10, -8, -1.9, -1.2], {"b": [.07, .1, .24, .2], "c": [.17, .22, .4, .4]}[W]); PX, ZW, ZH = 1110, 775, 377; POFF = {"Rigel": (-58, -32), "Saiph": (56, -26), "Sword": (74, -14), "Alnitak": (70, -20), "Alnilam": (74, 8), "Eta Ori": (-56, -8), "Cursa": (-52, 14)}; zr, zd = np.meshgrid(np.linspace(70, 95, ZW//6), np.linspace(-13, 2.1, ZH//6))
def lead(d, x, y, ex, ey, name, col, a, gap=9):
    u = np.array([ex-x, ey-y]); u = u/np.hypot(*u); p0 = (x+u[0]*gap, y+u[1]*gap); d.line([p0, (ex, ey)], fill=SK, width=5); d.line([p0, (ex, ey)], fill=col, width=2)
    if name: d.text((ex+(5 if a == "lm" else -5), ey), name, font=F4, fill=col, anchor=a, stroke_width=3, stroke_fill=SK)
def zoom(fr, t):
    m = np.zeros((ZH, ZW, 3), np.float32)
    for dk, f in fr.items():
        X, Y, _ = P(p, t+dk/FPS, zr, zd); X, Y = [cv2.resize(v.astype(np.float32), (ZW, ZH)) for v in (X, Y)]; m += cv2.remap(f, X, Y, cv2.INTER_CUBIC)
    m /= len(fr); bg = cv2.resize(cv2.GaussianBlur(cv2.resize(m, (194, 94), interpolation=cv2.INTER_AREA), (0, 0), 11), (ZW, ZH)); h = cv2.GaussianBlur(m-bg, (0, 0), 2.5); h = h*.2+h.mean(-1, keepdims=True)*.8; s = np.clip((h-.8)/18, 0, 1)**.7; g = cv2.GaussianBlur(m, (0, 0), 4); g = g if INV else np.clip(g, 0, 160)*.5; o = 238*(1-s.max(-1, keepdims=True).repeat(3, -1))-np.clip(60-g.mean(-1, keepdims=True), 0, 60)*.5 if INV else g+(255-g)*s
    return cv2.cvtColor(np.clip(o, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)
def panel(im, d, I, y0, title, stars):
    im.paste(Image.fromarray(I).convert("RGB"), (PX, y0)); kx, ky = ZW/25., ZH/15.1; d.rectangle([PX, y0, PX+ZW, y0+ZH], outline=(60, 75, 95)); d.text((PX, y0-30), title, font=F4, fill="white"); yh = y0+13*ky; d.line([(PX, yh), (PX+ZW, yh)], fill=(70, 130, 150), width=2); d.text((PX+8, yh+3), "horizon", font=F3, fill=(0, 100, 130) if INV else (110, 170, 190))
    for n in stars: ra, de = ST[n]; x, y = PX+(ra-70)*kx, y0+(de+float(EDGE(de))+13)*ky; o = POFF[n]; lead(d, x, y, x+o[0], y+o[1], n, OR if n[:2] == "Al" else GOLD, "lm" if o[0] > 0 else "rm")
BI = (np.clip((cv2.resize(BEST, (ZW, ZH), interpolation=cv2.INTER_CUBIC)-.35)/({"b": 8, "c": 3.6}[W]), 0, 1)**.55*255).astype(np.uint8); BI = 255-BI if INV else BI
def draw(fr, t):
    im = Image.new("RGB", (1920, 1080), (9, 13, 20)); im.paste(Image.fromarray(cv2.cvtColor(sky(fr), cv2.COLOR_BGR2RGB)), (0, 0)); d = ImageDraw.Draw(im); d.line(hor+hor[:1], fill=CY, width=2); pos = {}
    for n, (ra, de) in ST.items(): X, Y, _ = P(p, t, ra, de); pos[n] = [float(v) for v in xy(X, Y)]
    tt = np.arange(max(T0, t-359/p[7]), t, .3)
    if len(tt) > 3: X, Y, _ = P(p, tt, *ST["Rigel"]); x, y = xy(X, Y); d.line(list(zip(x.tolist(), y.tolist())), fill=(150, 118, 48), width=1)
    w = np.array(pos["Saiph"])-np.array(pos["Rigel"]); w = w/np.hypot(*w)
    for n, q, side in (("Rigel", 46, -1), ("Saiph", 46, 1), ("Sword", 92, 0), ("Sirius", 46, 0), ("Canopus", 46, 0), ("Achernar", 46, 0), ("Acrux", 46, 0), ("Rigil Kent", 46, 0)):
        x, y = pos[n]; u = np.array([540-x, 540-y]); u = u/np.hypot(*u); u = -u if n in ("Achernar", "Acrux", "Rigil Kent") else u; e = np.array([x, y])+u*q+w*side*20; tw = d.textlength(n, font=F4); cc = e+u*(abs(u[0])*(tw/2+4)+abs(u[1])*13); lead(d, x, y, e[0], e[1], "", GOLD, "mm", 8); d.text(tuple(cc), n, font=F4, fill=GOLD, anchor="mm", stroke_width=3, stroke_fill=SK)
    x, y = pos["Alnilam"]; u = np.array([x-540, y-540]); u = u/np.hypot(*u); e = np.array([x, y])+u*36; cc = e+u*(abs(u[0])*26+abs(u[1])*13); lead(d, x, y, e[0], e[1], "", OR, "mm", 7); d.text((min(1048, max(30, cc[0])), cc[1]), "Belt", font=F4, fill=OR, anchor="mm", stroke_width=3, stroke_fill=SK)
    h = HR*(t-T0); d.text((1110, 22), f"Orion for {int(HR*(T1-T0))} hours, {META['year']}", font=F1, fill="white"); d.text((1110, 74), "Geographic South Pole, fixed fisheye, straight up", font=F3, fill=(190, 200, 212)); d.text((1110, 106), f"{int(h):02d}:{int(h%1*60):02d}", font=F5, fill=(110, 220, 255)); d.text((1310, 112), "hours elapsed", font=F3, fill=(190, 200, 212)); d.text((1310, 140), f"sky turned {p[7]*(t-T0):.0f}°", font=F2, fill=(110, 220, 255))
    panel(im, d, BI, 226, f"Orion at its clearest: hours {b0} to {b1} averaged", ("Rigel", "Saiph", "Sword", "Alnitak", "Alnilam", "Eta Ori", "Cursa")); panel(im, d, zoom(fr, t), 644, "Orion live: zoomed in, playing with the video", ("Rigel", "Saiph", "Sword", "Alnitak", "Alnilam")); d.text((1110, 1032), f"Footage: Robert Schwarz, {META['url']}. Noise averaged, stars sharpened.", font=ft(17, False), fill=(150, 162, 176)); return im
N0, N1 = round(T0*FPS), round(T1*FPS)-1
def gen(k0, k1):
    s = max(N0, k0-HW); c.set(cv2.CAP_PROP_POS_FRAMES, s); buf = {}; nxt = s
    for k in range(k0, k1):
        while nxt <= min(N1, k+HW):
            ok, f = c.read()
            if ok: buf[nxt] = f
            nxt += 1
        for q in [q for q in buf if q < k-HW]: del buf[q]
        yield draw({q-k: f for q, f in buf.items()}, k/FPS)
if out.endswith(".png"): next(gen(round(ta*FPS), round(ta*FPS)+1)).save(out); sys.exit()
w_ = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "30000/1001", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-threads", "2", "-crf", "25", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for im in gen(round(ta*FPS), round(tb*FPS)): w_.stdin.write(im.tobytes())
w_.stdin.close(); w_.wait()
