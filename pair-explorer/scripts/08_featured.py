"""Featured Doppler Kit passes (G06, G09, G28, G29 at KIRI and NAUR): every tab render, cropped to the app's right panel
(x >= 548 px on full-window renders; Math pages are already the panel), WebP quality 88, plus the Results numbers from featured.json.
Writes ../data/featured.json."""
import base64, glob, io, json, os
from PIL import Image
FD = "DOSSIER/measurements/gnss_doppler/doppler_kit/png/featured"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "featured.json")
img = {}
for f in sorted(glob.glob(f"{FD}/*.png")):
    im = Image.open(f).convert("RGB")
    if im.width == 1400:
        im = im.crop((548, 0, 1400, im.height))
    b = io.BytesIO(); im.save(b, "WEBP", quality=88, method=6); img[os.path.basename(f)[:-4]] = base64.b64encode(b.getvalue()).decode()
    if os.path.basename(f).startswith("G06_KIRI"):
        im.save(f"WORK/feat_{os.path.basename(f)[:-4]}.png")
P = json.load(open(f"{FD}/featured.json"))["passes"]
nums = {f'{p["sat"]}_{p["station"]}': dict(span=[p["pass_start_utc"][11:19], p["pass_end_utc"][11:19]], pts=p["points"], src=p["doppler_source"],
        v=p["D_full_fit"]["v_km_s"], ve=p["D_full_fit"]["v_err_km_s"], d=p["D_full_fit"]["d_km"], de=p["D_full_fit"]["d_err_km"],
        t0=p["D_full_fit"]["t0_utc"][11:23], f0=p["D_full_fit"]["f0_Hz"], dt=p.get("dt_s"), fp=p.get("plateau_f_plus_Hz"), fm=p.get("plateau_f_minus_Hz")) for p in P}
json.dump(dict(img=img, nums=nums), open(OUT, "w"), separators=(",", ":"))
print(len(img), "images", len(nums), "passes", round(os.path.getsize(OUT) / 1e6, 2), "MB")
