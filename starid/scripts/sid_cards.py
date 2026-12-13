"""Per-footage settings: source image, site (gallery catalogue values), sky region, detection and lens start values.
Sky polygons are in full-resolution pixels (taken from the frame: the sky above the ground, domes and clouds)."""
import os
SRC = os.path.join(os.environ.get("FOOTAGE", "FOOTAGE"), "equator/hq")
WORK = os.path.join(os.environ.get("WORK", "WORK"), "starid/work")
os.makedirs(WORK, exist_ok=True)


def poly(pts, k):
    return [(x * k, y * k) for x, y in pts]


CARDS = {
    "MaunaKea_Hawaii_N19.8_Dunens_2013": dict(
        path=f"{SRC}/MaunaKea_Hawaii_N19.8_Dunens_2013.jpg", lat=19.823578, lon=-155.469481, kind="trails", maxside=2880,
        date_cat=(2013, 10, 5, 5, 31, 0), sky_poly=poly([(0, 0), (1400, 0), (1400, 545), (0, 560)], 5760 / 1400),
        det=dict(sigma_bg=8, thresh=4, close=0, min_len=8), lens_f=[("rectilinear", 3840)], alt_hint=10),
    "MaunaKea_Hawaii_N19.8_NOIRLab_2024": dict(
        path=f"{SRC}/MaunaKea_Hawaii_N19.8_NOIRLab_2024.jpg", lat=19.8238, lon=-155.469, kind="trails", maxside=2464,
        date_cat=(2021, 3, 6, 12, 0, 0),
        sky_poly=poly([(0, 0), (1400, 0), (1400, 590), (1240, 605), (1000, 700), (0, 590)], 4928 / 1400),
        det=dict(sigma_bg=8, thresh=4, close=2, min_len=20), lens_f=[("rectilinear", 3341)],
        alt_hint=20, end_margin=6, kind_traced=True, order=(1, 0), use_end="B", ndet=22,
        scale_range=(0.8, 1.25), tol_match=0.35),
    "MaunaKea_Hawaii_N19.8_NOIRLab_2016_Subaru": dict(
        path=f"{SRC}/MaunaKea_Hawaii_N19.8_NOIRLab_2016_Subaru.jpg", lat=19.8238, lon=-155.469, kind="trails", maxside=2128,
        date_cat=(2016, 1, 17, 12, 0, 0),
        sky_poly=poly([(0, 0), (1400, 0), (1400, 640), (1050, 585), (800, 555), (450, 505), (250, 512), (0, 535)], 4256 / 1400),
        det=dict(sigma_bg=10, thresh=4, close=2, min_len=20), lens_f=[("rectilinear", 2800)],
        alt_hint=20, end_margin=6, kind_traced=True, order=(1, 0), use_end="B", ndet=20, tol_match=0.5,
        scale_range=(0.7, 1.5)),
    "MaunaKea_Hawaii_N19.8_Gemini_2004_Leonid": dict(
        path=f"{SRC}/MaunaKea_Hawaii_N19.8_Gemini_2004_Leonid.jpg", lat=19.8238, lon=-155.469, kind="trails", maxside=2500,
        date_cat=(2001, 11, 18, 12, 0, 0),
        sky_poly=poly([(0, 0), (1400, 0), (1400, 1250), (1100, 1170), (1030, 1150), (900, 1060), (640, 1000), (380, 870),
                       (360, 800), (130, 800), (0, 880)], 5000 / 1400),
        det=dict(sigma_bg=8, thresh=4, close=2, min_len=14), lens_f=[("rectilinear", 2600), ("equisolid", 2600)],
        alt_hint=30, end_margin=6, kind_traced=True, order="pole", pole_px=(3763.6, 3016.9), full_w=5000, sense=1,
        use_end="B", ndet=22, tol_match=0.6, tol_p=1.0, solver="pole"),
    "MaunaKea_Hawaii_N19.8_Gemini_2006_fulldome": dict(
        path=f"{SRC}/MaunaKea_Hawaii_N19.8_Gemini_2006_fulldome.jpg", lat=19.8238, lon=-155.469, kind="trails", maxside=3326,
        date_cat=(2006, 10, 11, 5, 0, 0),
        sky_poly=poly([(150, 330), (300, 170), (700, 120), (1100, 170), (1300, 420), (1385, 690), (1250, 760), (1000, 850),
                       (800, 850), (800, 760), (660, 770), (640, 850), (200, 820), (60, 760), (40, 600)], 3326 / 1400),
        masks=[(690 * 3326 / 1400, 140 * 3326 / 1400, 760 * 3326 / 1400, 780 * 3326 / 1400)],
        det=dict(sigma_bg=8, thresh=4, close=5, min_len=14), lens_f=[("equisolid", 1176)],
        alt_hint=45, end_margin=4, maxside_tri=60, scale_range=(0.8, 1.25), tol_match=0.5, ndet=20),
}

for _k, _c in CARDS.items():
    if _c.pop("kind_traced", False):
        _c["kind"] = "traced"
        _c["traced_cache"] = f"{WORK}/{_k}_traced.npy"
