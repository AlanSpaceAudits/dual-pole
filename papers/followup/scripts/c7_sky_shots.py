"""Renders six views from the one-sky, two-rotations sim (two-rotations/One_Sky_Two_Rotations_Sim.html, screenshot mode) with
headless Chromium and joins them into figs/c7_two_rotations.jpg. Same sky time for all six (sidereal angle 84°), trails 3 h, pinhole perspective 120° across.
Run with: python3 -I scripts/c7_sky_shots.py"""
import pathlib, shutil, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
HERE = pathlib.Path(__file__).resolve().parent.parent
SIM = HERE.parent.parent / "two-rotations" / "One_Sky_Two_Rotations_Sim.html"
CH = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome-stable")
WI, HI = 900, 620
# every view is the pinhole (straight-line perspective) mode, 120° across: no mapping other than perspective
VIEWS = [("a", "North Pole, looking up", "lat=90&alt=90"),
         ("b", "South Pole, looking up", "lat=-90&alt=90"),
         ("c", "Equator, looking up", "lat=0&alt=90"),
         ("d", "Equator, looking north", "lat=0&az=0&alt=25"),
         ("e", "Equator, looking east", "lat=0&az=90&alt=25"),
         ("f", "Equator, looking south", "lat=0&az=180&alt=25")]
tmp = pathlib.Path(tempfile.mkdtemp()); tiles = []
for k, title, h in VIEWS:
    out = tmp / f"{k}.png"
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--allow-file-access-from-files", "--hide-scrollbars", f"--window-size={WI},{HI}",
                    "--virtual-time-budget=3000", f"--screenshot={out}", f"file://{SIM}#{h}&lens=rect&fov=120&pause=1&theta=84&trail=3&shot={WI}x{HI}"],
                   check=True, capture_output=True)
    sky = Image.open(out).convert("RGB").crop((0, 0, WI, HI)); im = Image.new("RGB", (WI, HI + 44), (10, 14, 22)); im.paste(sky, (0, 44))
    ImageDraw.Draw(im).text((14, 8), f"({k}) {title}", fill=(240, 240, 240), font=ImageFont.load_default(size=26))
    tiles.append(im)
gap = 10; fig = Image.new("RGB", (3 * WI + 2 * gap, 2 * (HI + 44) + gap), (255, 255, 255))
for i, im in enumerate(tiles):
    fig.paste(im, ((i % 3) * (WI + gap), (i // 3) * (HI + 44 + gap)))
fig.save(HERE / "figs" / "c7_two_rotations.jpg", "JPEG", quality=86)
print("wrote figs/c7_two_rotations.jpg", fig.size)
