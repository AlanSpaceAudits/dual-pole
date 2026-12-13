"""Copies, crops and resizes the figures used by Dual_Pole_Claims_Followup.tex into ./figs (the claim scripts write their own
plots into ./figs directly). Gallery images: the Star Trails before-and-after gallery (img/), used with the credits in the captions.
Before-and-after pairs are joined side by side at one height."""
import os
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); CT = os.path.dirname(HERE); DOS = os.path.dirname(CT)
GAL = os.path.join(os.path.dirname(DOS), "footage_gallery", "img")
LOGO = os.path.join(os.path.dirname(os.path.dirname(DOS)), "gauss_egregium", "videos", "montage", "assets", "ac_logo.png")
OUT = os.path.join(HERE, "figs"); os.makedirs(OUT, exist_ok=True)
safe = lambda s: s.replace(".", "p")


def put(src, name, w=None, q=88):
    im = Image.open(src).convert("RGB")
    if w and im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    im.save(os.path.join(OUT, name), "JPEG", quality=q)


def pair(a, b, name, h=600, gap=14):
    A, B = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    A = A.resize((round(A.width * h / A.height), h), Image.LANCZOS); B = B.resize((round(B.width * h / B.height), h), Image.LANCZOS)
    im = Image.new("RGB", (A.width + gap + B.width, h), (255, 255, 255)); im.paste(A, (0, 0)); im.paste(B, (A.width + gap, 0))
    im.save(os.path.join(OUT, name), "JPEG", quality=86)


TRIPLES = {"blind14": "orig", "MaunaKea_Hawaii_N19.8_Gemini_2006_fulldome": "before", "MaunaKea_Hawaii_N19.8_Gemini_2004_Leonid": "before",
           "Mokuleia_Oahu_Hawaii_N21.6_Nishioka_2013": "before"}
for k, first in TRIPLES.items():
    for kind in (first, "dec_real", "dec_drift"):
        put(os.path.join(GAL, f"{k}_{kind}.jpg"), f"gal_{safe(k)}_{kind}.jpg", w=1000)
PAIRS = {"MaunaKea_Hawaii_N19.8_Gemini_2010_fisheye": "before", "MaunaKea_Hawaii_N19.8_Gemini_2016_PV": "before",
         "MaunaKea_Hawaii_N19.8_NOIRLab_2025": "before", "MaunaKea_Hawaii_N19.8_NOIRLab_2025_swirl": "before",
         "MaunaKea_Hawaii_N19.8_NOIRLab_2024": "before", "MaunaKea_Hawaii_N19.8_Dunens_2013": "before",
         "MaunaKea_Hawaii_N19.8_NOIRLab_2016_Subaru": "before", "KaenaPoint_Oahu_Hawaii_N21.6_Nishioka_2012": "before",
         "blind05": "orig", "NOIRLAB-GEMINI-N-WEST_20261127": "orig"}
for k, first in PAIRS.items():
    pair(os.path.join(GAL, f"{k}_{first}.jpg"), os.path.join(GAL, f"{k}_dec_real.jpg"), f"pair_{safe(k)}.jpg")
Image.open(LOGO).save(os.path.join(OUT, "ac_logo.png"))
print(len(os.listdir(OUT)), "files in figs")
