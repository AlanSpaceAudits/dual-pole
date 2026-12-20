import numpy as np, cv2, sys
from scipy.ndimage import median_filter; from PIL import Image, ImageDraw, ImageFont
ft = lambda s, b=True: ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans%s.ttf" % ("-Bold" if b else ""), s); W, H = 620, 372
def pole(w, b0, b1, hr, sc):
    Z = np.load(f"data/{w}_live.npz"); h = (Z["t"]-Z["t"][0])*hr; m = cv2.GaussianBlur(Z["L"][(h >= b0) & (h < b1)].astype(np.float32).mean(0), (0, 0), 1.); m -= np.median(m, 1, keepdims=True); m -= median_filter(m, size=(1, 35), mode="nearest"); return (np.clip((cv2.resize(m, (W, H), interpolation=cv2.INTER_CUBIC)-.35)/sc, 0, 1)**.55*255).astype(np.uint8)[::-1, ::-1]
def las(d): m = cv2.imread(f"data/o_{d}.png", 0); k = 640/28.; x0, x1 = 320-(95-84.05)*k, 320+(84.05-70)*k; y0, y1 = 320-3.2*k, 320+11.8*k; A = cv2.getAffineTransform(np.float32([[x0, y0], [x1, y0], [x0, y1]]), np.float32([[0, 0], [W, 0], [0, H]])); return cv2.warpAffine(m, A, (W, H), flags=cv2.INTER_CUBIC)
P = [("About 11 July 2018", pole("b", 21, 23, 2.7243/15.0411, 8), las("2018-07-11"), "09:10 to 10:52 UT, before dawn"), ("17 to 18 May 2015", pole("c", 2, 4, 4.0924/15.0411, 3.6), las("2015-05-18"), "22:37 to 23:57 UT, after dusk")]
im = Image.new("RGB", (1920, 1080), (9, 13, 20)); d = ImageDraw.Draw(im); d.text((40, 26), "Same dates, two places: Orion from the South Pole and from Chile", font=ft(40), fill="white"); d.text((40, 84), "Belt, sword, Rigel and Saiph hold the same shape 60° of latitude apart.", font=ft(22, False), fill=(190, 200, 212)); k = W/25.; S = {"Rigel": (78.9, -8.18, 60, -26), "Saiph": (87.2, -9.66, -60, 26), "Alnitak": (85.45, -1.93, -70, 22), "Alnilam": (84.35, -1.19, 40, -38), "Mintaka": (83.25, -.29, 90, 22), "Sword": (84.1, -5.4, 80, 14)}; X0 = 330
for c, (t, a, b, u) in enumerate(P):
    x = X0+c*(W+60)+40; d.text((x+W/2, 150), t, font=ft(30), fill=(110, 220, 255), anchor="mm")
    for r, g in enumerate((a, b)):
        y = 186+r*(H+46); im.paste(Image.fromarray(g).convert("RGB"), (x, y)); d.rectangle([x, y, x+W, y+H], outline=(70, 90, 115), width=2)
        for n, (ra, de, dx, dy) in S.items():
            if n == "Mintaka" and r == 0: continue
            px, py = x+(95-ra)*k, y+(2-de)*k; v = np.array([dx, dy])/np.hypot(dx, dy); col = (255, 150, 90) if n in ("Alnitak", "Alnilam", "Mintaka") else (255, 205, 90); d.line([(px+v[0]*13, py+v[1]*13), (px+dx, py+dy)], fill=col, width=2); d.text((px+dx+(5 if dx > 0 else -5), py+dy), n, font=ft(17), fill=col, anchor="lm" if dx > 0 else "rm", stroke_width=3, stroke_fill=(0, 0, 0))
        if r: d.text((x+W/2, y+H+18), u, font=ft(18, False), fill=(190, 200, 212), anchor="mm")
for r, (a, b) in enumerate((("South Pole", "90° S"), ("La Silla, Chile", "29.3° S"))): y = 186+r*(H+46)+H/2; d.text((40, y-18), a, font=ft(30), fill="white", anchor="lm"); d.text((40, y+20), b, font=ft(24, False), fill=(110, 220, 255), anchor="lm")
d.text((40, 1050), "Both turned so that north is up. South Pole: Robert Schwarz, vimeo.com/283200445 and 128852321. La Silla: all-sky camera of the Danish 1.54 m telescope, allsky-dk154.asu.cas.cz.", font=ft(16, False), fill=(150, 162, 176)); im.save("data/same.png")
