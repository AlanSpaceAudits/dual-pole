# usage: relay.py k0 k1 out ; frame k is 11.2 h + k*0.8 min
import sys, json, math, subprocess, os, numpy as np, cv2, datetime as dt
from PIL import Image, ImageDraw, ImageFont
from cam import gmst, RA, DE, HIP, EP, azel
k0, k1, out = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]; D = np.pi/180; T0 = 11.2
CAM = [("mortlake", "Mortlake, Australia", (255, 205, 90), -38.07, 142.68), ("mtburnett", "Mount Burnett, Australia", (255, 160, 70), -37.97, 145.49), ("ankara", "Ankara, Türkiye", (255, 120, 120), 40.17, 31.92), ("lipje", "Malo Lipje, Slovenia", (240, 130, 200), 45.80, 14.92), ("serramanna", "Serramanna, Sardinia", (200, 150, 255), 39.42, 8.92), ("sth", "Sutherland, South Africa", (150, 160, 255), -32.38, 20.81), ("teide", "Tenerife, Spain", (110, 190, 255), 28.25, -16.83), ("chl", "El Sauce, Chile", (90, 225, 235), -30.47, -70.77), ("hobbs", "Wisconsin, USA", (100, 235, 170), 44.82, -91.27), ("landers", "California, USA", (150, 235, 100), 34.29, -116.38), ("hko", "Haleakala, Hawaii", (215, 235, 90), 20.71, -156.26), ("mlo", "Mauna Loa, Hawaii", (240, 240, 170), 19.54, -155.58)]
ft = lambda s, b=True: ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans%s.ttf" % ("-Bold" if b else ""), s); BG = (9, 13, 20); SUB = (185, 196, 210)
TW, TH = 310, 214; MX, MY, MW, MH = 14, 92, 1160, 580
CR = {}; ME = {}
for n, *_ in CAM: z = np.load(f"crop_{n}.npz"); I_ = z["im"]; I_ = np.array([np.clip((cv2.GaussianBlur(q, (0, 0), 1.5).astype(np.float32)-62)*2.1, 0, 255).astype(np.uint8) for q in I_]) if n == "lipje" else I_; CR[n] = (I_, z["t"]); ME[n] = sorted((q[0], q[6], q[7], q[9]) for q in json.load(open(f"meas_{n}.json"))["stars"]["Alnilam"])
z = np.load("crop_mortlake16.npz"); CR["mortlake"] = (np.concatenate([CR["mortlake"][0], z["im"]]), np.r_[CR["mortlake"][1], z["t"]]); ME["mortlake"] += sorted((q[0], q[6], q[7], q[9]) for q in json.load(open("meas_mortlake16.json"))["stars"]["Alnilam"])
TZ = dict(mortlake=11, mtburnett=11, ankara=3, lipje=1, serramanna=1, sth=2, teide=0, chl=-3, hobbs=-6, landers=-8, hko=-10, mlo=-10)
def local(n, h): q = EP+dt.timedelta(hours=h+TZ[n]); return f"{(q.hour-1)%12+1}:{q.minute:02d} {'am' if q.hour < 12 else 'pm'}", q.strftime("%a %-d Dec")
DA = json.load(open("dense_alnilam.json")); ME = {n: [tuple(q) for q in DA[n]] for n in ME}; BELT_T = {c["id"]: np.array(c["seen"]) for c in json.loads(__import__("re").search(r"window\.CAMS=(\[.*?\]);\nwindow", open("../../../orion-circuit/data.js").read(), 16)[1])}
ALL = sorted((q[0], n, q[1], q[2]) for n in ME for q in ME[n] if q[0] >= T0)
L0 = 160.  # left edge of the map: Orion runs west, so the seam is in the Pacific
mx = lambda lo: MX+((np.asarray(lo, float)+180) % 360)/360*MW; my = lambda la: MY+(90-np.asarray(la, float))/180*MH
base = Image.new("RGB", (1920, 1080), BG); d = ImageDraw.Draw(base); d.rectangle([MX, MY, MX+MW, MY+MH], fill=(18, 38, 60))
for f in json.load(open("data/land.json"))["features"]:
    g = f["geometry"]
    for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]): c = np.array(poly[0]); d.polygon([(MX+(x+180)/360*MW, MY+(90-y)/180*MH) for x, y in c[:, :2]], fill=(58, 80, 70))
d.line([(MX, my(0)), (MX+MW, my(0))], fill=(70, 100, 130)); d.text((MX+6, float(my(0))+4), "equator", font=ft(13, False), fill=(130, 155, 180)); BASE = np.asarray(base).copy()
d.text((14, 12), "Orion never sets on the world: one belt star, 12 cameras, 25 hours", font=ft(37), fill="white"); d.text((14, 60), "15 to 16 December 2026. Each dot on the equator is where one camera puts the belt, from its picture and its clock.", font=ft(19, False), fill=SUB)
lg, lt = np.meshgrid(np.linspace(-180, 180, MW//4), np.linspace(90, -90, MH//4))
def sun(h): n = (EP-dt.datetime(2000, 1, 1, 12)).total_seconds()/86400+h/24; L = (280.46+.9856474*n)*D; g = (357.528+.9856003*n)*D; l = L+(1.915*np.sin(g)+.02*np.sin(2*g))*D; return np.degrees(np.arctan2(np.cos(23.437*D)*np.sin(l), np.cos(l))), np.degrees(np.arcsin(np.sin(23.437*D)*np.sin(l)))
base = np.asarray(base).astype(np.float32); ra0, de0 = float(RA[HIP == 26311][0]), float(DE[HIP == 26311][0])
def draw(k):
    h = T0+k*.8/60; im = base.copy(); r, de = sun(h); H = (gmst(h)+lg-r)*D; s = np.degrees(np.arcsin(np.sin(lt*D)*np.sin(de*D)+np.cos(lt*D)*np.cos(de*D)*np.cos(H))); sh = cv2.resize(np.clip((s+9)/12, 0, 1).astype(np.float32), (MW, MH))[..., None]; im[MY:MY+MH, MX:MX+MW] = im[MY:MY+MH, MX:MX+MW]*(.62+.95*sh); im = Image.fromarray(np.clip(im, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im); lo = (ra0-gmst(h)+180) % 360-180; gx, gy = float(mx(lo)), float(my(de0)); now = []
    for t, n, la, l in ALL:
        if t > h: break
        c = next(q[2] for q in CAM if q[0] == n); x, y = float(mx(l)), float(my(la)); d.ellipse([x-2.6, y-2.6, x+2.6, y+2.6], fill=c)
    for i, (n, name, c, la, lo_) in enumerate(CAM):
        ims, ts = CR[n]; j = int(np.argmin(abs(ts-h))); near = [q for q in ME[n] if abs(q[0]-h) < .13]; on = abs(ts[j]-h) < .07 and abs(BELT_T[n]-h).min() < .05 and bool(near); tx, ty = 14+(i % 6)*(TW+6), 690+(i//6)*(TH-22)
        if on: t_ = Image.fromarray(cv2.cvtColor(ims[j][11:-11], cv2.COLOR_BGR2RGB)); im.paste(t_, (tx, ty)); now.append((name, c, azel(h, np.array([ra0]), np.array([de0]), la, lo_)[1][0], local(n, h)[0]))
        else: d.rectangle([tx, ty, tx+TW-1, ty+TH-23], fill=(14, 19, 28))
        d = ImageDraw.Draw(im); d.rectangle([tx, ty, tx+TW-1, ty+TH-23], outline=c if on else (45, 55, 70), width=2); d.text((tx+8, ty+6), name, font=ft(15), fill=c if on else (95, 105, 120), stroke_width=2, stroke_fill=(0, 0, 0))
        lt_, ld_ = local(n, h); d.text((tx+8, ty+TH-49), lt_, font=ft(19), fill="white" if on else (120, 130, 145), stroke_width=3, stroke_fill=(0, 0, 0)); d.text((tx+TW-9, ty+TH-46), ld_, font=ft(15, False), fill=(215, 222, 230) if on else (105, 115, 130), anchor="ra", stroke_width=3, stroke_fill=(0, 0, 0))
        if not on: r_, dd = sun(h); e = azel(h, np.array([r_]), np.array([dd]), la, lo_)[1][0]; eo = azel(h, np.array([ra0]), np.array([de0]), la, lo_)[1][0]; d.text((tx+TW/2, ty+TH/2-8), "daylight" if e > -7 else "twilight" if e > -12 else "second night not used" if n in ("mtburnett", "ankara") and h > 30 else "Orion low or down" if eo < 12 else "cloud or trees", font=ft(17, False), fill=(95, 105, 120), anchor="mm")
        x, y = float(mx(lo_)), float(my(la))
        if on:
            dx = gx-x; dx = dx-MW if dx > MW/2 else dx+MW if dx < -MW/2 else dx
            for o in (0, MW, -MW):
                a, b = (x+o, y), (x+o+dx, gy)
                if max(a[0], b[0]) > MX and min(a[0], b[0]) < MX+MW:
                    u0 = max(0, min(1, (MX-a[0])/(b[0]-a[0]) if b[0] != a[0] else 0)); u1 = max(0, min(1, (MX+MW-a[0])/(b[0]-a[0]) if b[0] != a[0] else 1)); lo1, hi1 = sorted((u0, u1)) if not (MX <= a[0] <= MX+MW and MX <= b[0] <= MX+MW) else (0, 1); d.line([(a[0]+(b[0]-a[0])*lo1, a[1]+(b[1]-a[1])*lo1), (a[0]+(b[0]-a[0])*hi1, a[1]+(b[1]-a[1])*hi1)], fill=c, width=2)
        d.ellipse([x-5, y-5, x+5, y+5], fill=c if on else (110, 120, 135), outline=(0, 0, 0))
    d.ellipse([gx-9, gy-9, gx+9, gy+9], outline="white", width=3); d.text((min(MX+MW-70, max(MX+70, gx)), gy-24), "Orion's belt", font=ft(17), fill="white", anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0))
    X = 1196; t = EP+dt.timedelta(hours=h); d.text((X, 92), t.strftime("%d Dec  %H:%M UT"), font=ft(40), fill=(110, 220, 255)); e = h-T0; d.text((X, 146), f"{int(e):02d} h {int(e*60%60):02d} min in view", font=ft(27), fill="white"); d.text((X, 182), f"sky turned {e*15.0411:.0f}°", font=ft(21), fill=(110, 220, 255)); d.text((X, 228), "Watching the belt right now", font=ft(21), fill="white"); d.text((1770, 234), "local time", font=ft(15, False), fill=SUB, anchor="ra"); d.text((1906, 234), "belt height", font=ft(15, False), fill=SUB, anchor="ra")
    for i, (name, c, km, lt_) in enumerate(now): d.ellipse([X+1, 264+i*31, X+13, 276+i*31], fill=c); d.text((X+24, 258+i*31), name, font=ft(20), fill=c); d.text((1770, 258+i*31), lt_, font=ft(20), fill="white", anchor="ra"); d.text((1906, 258+i*31), f"{km:.0f}°", font=ft(20), fill=c, anchor="ra")
    if e*15.0411 >= 360: d.text((X, 540), "Full circuit: back over the start, and the first", font=ft(21), fill=(125, 230, 150)); d.text((X, 566), "camera in Australia has Orion again.", font=ft(21), fill=(125, 230, 150))
    d.text((X, 608), "Below: the same patch of sky, with each local time.", font=ft(17, False), fill=SUB); d.text((X, 632), "Each camera is aimed with other stars, not Orion.", font=ft(17, False), fill=SUB); d.text((X, 656), "Belt on camera all the way: frames never over 95 s apart.", font=ft(17, False), fill=SUB)
    return im
if out.endswith(".png"): draw(k0).save(out); sys.exit()
w = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", "30", "-i", "-", "-c:v", "libx264", "-preset", "medium", "-threads", "2", "-crf", "20", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
for k in range(k0, k1): w.stdin.write(draw(k).tobytes())
w.stdin.close(); w.wait()
