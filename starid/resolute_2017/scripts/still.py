from rb import *
from PIL import Image, ImageDraw, ImageFont
import glob, json
ft = lambda s, b=True: ImageFont.truetype("/usr/share/fonts/TTF/DejaVuSans%s.ttf" % ("-Bold" if b else ""), s)
mx = np.zeros((512, 512), np.float32)
for f in files():
    z = load(f); g = np.clip(z[2], 0, None); mx = np.maximum(mx, g)
u, v, ok = sky("20170301"); D2 = cv2.resize(mx, (940, 940), interpolation=cv2.INTER_CUBIC); n = np.clip((D2-9)/75, 0, 1)**.6; yy, xx = np.mgrid[0:940, 0:940]; n *= cv2.GaussianBlur((np.hypot(xx-470, yy-478) < 455).astype(np.float32), (0, 0), 2); n = (n*255).astype(np.uint8)
F = glob.glob("data/283200445_*.mp4")[0]; c = cv2.VideoCapture(F); s = np.zeros((1080, 1080, 3), np.float32); c.set(cv2.CAP_PROP_POS_FRAMES, 60); k = 0
while k < 132.15*29.97:  # one full turn at 2.7243 degrees a second
    r, f = c.read(); k += 1
    if not r: break
    if k % 4: continue
    f = f[:, 951-540:951+540].astype(np.float32); s = np.maximum(s, f-cv2.GaussianBlur(f, (0, 0), 5))
s = cv2.GaussianBlur(s, (0, 0), .7); yy, xx = np.mgrid[0:1080, 0:1080]; m = cv2.GaussianBlur((np.hypot(xx-540, yy-521) < 512).astype(np.float32), (0, 0), 2)[..., None]; s = np.clip((s-62)/150, 0, 1)**.8*m; s = cv2.resize((s*255).astype(np.uint8), (940, 940), interpolation=cv2.INTER_AREA)
im = Image.new("RGB", (1920, 1080), (9, 13, 20)); im.paste(Image.fromarray(np.stack([n]*3, -1)), (10, 110)); im.paste(Image.fromarray(cv2.cvtColor(s, cv2.COLOR_BGR2RGB)), (970, 110)); d = ImageDraw.Draw(im)
for x, t, q in ((480, "Resolute, Canada, 74.7° N", "25 hours, December 2017. Sky turns counterclockwise round Polaris."), (1440, "South Pole, 90° S", "One full turn, 2018. Sky turns clockwise round the zenith.")): d.text((x, 34), t, font=ft(34), fill="white", anchor="mm"); d.text((x, 78), q, font=ft(20, False), fill=(190, 200, 212), anchor="mm")
d.text((960, 1064), "Looking straight up. University of Calgary, REGO (left); Robert Schwarz, vimeo.com/283200445 (right).", font=ft(16, False), fill=(150, 162, 176), anchor="mm"); im.save("data/poles.png")
