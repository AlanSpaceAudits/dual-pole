"""Per-footage settings: source image, site (gallery catalogue values), sky region, detection and lens start values.
Sky polygons are in full-resolution pixels (taken from the frame: the sky above the ground, domes and clouds)."""
import os
SRC = "/home/alan/Videos/time_laps/equator/hq"
WORK = "/home/alan/tmp/starid/work"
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
        det=dict(sigma_bg=8, thresh=4, close=2, min_len=14),
        lens_f=[("rectilinear", 2600), ("equisolid", 2600), ("equidistant", 2600), ("stereographic", 2600)], scale_range=(0.5, 2.0),
        # pole pixel: centre of curvature of the trails within 600 px (sid_dense.pole_from_normals on the frame at half size)
        alt_hint=30, end_margin=6, kind_traced=True, order="pole", pole_px=(3813.5, 2996.0), full_w=5000, sense=1,
        use_end="B", ndet=22, tol_match=0.6, tol_p=1.0, solver="pole"),
    "MaunaKea_Hawaii_N19.8_Gemini_2006_fulldome": dict(
        path=f"{SRC}/MaunaKea_Hawaii_N19.8_Gemini_2006_fulldome.jpg", lat=19.8238, lon=-155.469, kind="trails", maxside=3326,
        date_cat=(2006, 10, 11, 5, 0, 0),
        sky_poly=poly([(150, 330), (300, 170), (700, 120), (1100, 170), (1300, 420), (1385, 690), (1250, 760), (1000, 850),
                       (800, 850), (800, 760), (660, 770), (640, 850), (200, 820), (60, 760), (40, 600)], 3326 / 1400),
        masks=[(690 * 3326 / 1400, 140 * 3326 / 1400, 760 * 3326 / 1400, 780 * 3326 / 1400)],
        det=dict(sigma_bg=8, thresh=4, close=5, min_len=14), lens_f=[("equisolid", 1176)],
        alt_hint=45, end_margin=4, maxside_tri=60, scale_range=(0.8, 1.25), tol_match=0.5, ndet=20),
    # ATLAS all-sky unit MLO, night MJD 61371: one 32 s frame; the burned-in time (UTC, "Z") equals the file DateTime.
    # Site: blind-test answer key (ATLAS unit MLO, MPC T08). Sky circle, excluded regions and text overlays: screening/blind14_cfg.json.
    "MaunaLoa_Hawaii_N19.5_ATLAS_2026_blind14": dict(
        path="/home/alan/Videos/time_laps/blind10/blind14_atlas_maunaloa_frames/01k61371o0168w_clr.jpg",
        det_path=f"{WORK}/b14_f112_clean.png",  # the frame minus the per-pixel median of 77 high-passed frames of the night (fixed hot pixels)
        lat=19.5362, lon=-155.5763, elev=3397, kind="points", maxside=None, date_cat=(2026, 11, 27, 5, 36, 44),
        time_utc=(2026, 11, 27, 5, 36, 44), circle=(375.3, 468.2, 440.0),
        excl_polys=[[(0, 580), (100, 680), (100, 830), (0, 830)], [(640, 590), (768, 590), (768, 890), (560, 890), (640, 760)]],
        masks=[(0, 855, 243, 883), (0, 895, 250, 927), (340, 895, 430, 927), (455, 895, 768, 927)],
        det=dict(sigma_bg=4, thresh=5, fwhm=1.5, nmax=250, min_sep=3, ap=2), lens_f=[("equisolid", 330), ("equidistant", 297)],
        alt_hint=89, ndet=20, maxside_tri=60, tol_match=0.6, scale_range=(0.8, 1.25), gates=(12, 8, 5, 3.5, 2.5),
        display_gain=8, annotate_scale=2.0, legend="top", trail_frames=dict(dir="/home/alan/Videos/time_laps/blind10/blind14_atlas_maunaloa_frames", first=96, last=125,
                                          times="/home/alan/Videos/time_laps/blind10/screening/blind14_times.json",
                                          clean=f"{WORK}/b14_static.npy", gain=3)),
    # Dense concentric trails: solved with sid_dense.py (trail centre, trails followed one by one, start pairs near the pole).
    "MaunaKea_Hawaii_N19.8_Gemini_2010_fisheye": dict(
        path=f"{SRC}/MaunaKea_Hawaii_N19.8_Gemini_2010_fisheye.jpg", lat=19.8238, lon=-155.469, kind_traced=True, maxside=None,
        date_cat=(2010, 12, 1, 12, 0, 0), channel=2,
        sky_poly=poly([(170, 80), (400, 30), (700, 10), (1000, 40), (1200, 150), (1330, 330), (1375, 520), (1370, 660), (1110, 660),
                       (1100, 560), (1040, 505), (960, 495), (900, 540), (870, 600), (850, 665), (450, 680), (220, 670), (170, 650)], 3291 / 1400),
        colour_mask=dict(r_over_b=1.3, offset=15, open=8, grow=8),
        dense=dict(pole_start=(1792, 1184), pole_rad=150, k_range=(8, 40), lenses=["equidistant", "equisolid", "stereographic"],
                   f_range=(500, 3000), rho_max=30.0, tol_rho=0.4, tol_phi=3.0, end_margin=12, span=133.0),
        use_end="B", alt_hint=40),
    "MaunaKea_Hawaii_N19.8_NOIRLab_2025_swirl": dict(
        path=f"{SRC}/MaunaKea_Hawaii_N19.8_NOIRLab_2025_swirl.jpg", lat=19.8238, lon=-155.469, kind_traced=True, maxside=None,
        date_cat=(2025, 9, 11, 10, 0, 0),
        sky_poly=poly([(0, 0), (1400, 0), (1400, 640), (1310, 560), (1300, 480), (1230, 440), (1150, 415), (1050, 410), (960, 440),
                       (905, 500), (905, 560), (780, 650), (0, 650)], 3840 / 1400),
        dense=dict(pole_start=(2229, 1247), pole_rad=500, k_range=(12, 50), lenses=["rectilinear", "equisolid", "stereographic"],
                   rho_max=30.0, tol_rho=0.3, tol_phi=3.0, end_margin=12, spans=[2, 3, 4, 5, 6, 8], zseed=5.0, nseed=1500,
                   alt_start=(10, 20, 30)),
        use_end="B", alt_hint=20),
    "Mokuleia_Oahu_Hawaii_N21.6_Nishioka_2013": dict(
        path=f"{SRC}/Mokuleia_Oahu_Hawaii_N21.6_Nishioka_2013.jpg", lat=21.579798, lon=-158.237248, kind_traced=True, maxside=None,
        date_cat=(2013, 2, 10, 10, 0, 0),
        sky_poly=poly([(60, 280), (130, 120), (250, 60), (600, 50), (1100, 50), (1250, 110), (1340, 330), (1345, 690), (60, 690)], 1728 / 1400),
        dense=dict(pole_start=(1114, 619), pole_rad=300, k_range=(6, 30), lenses=["equidistant", "equisolid", "stereographic", "rectilinear"],
                   rho_max=30.0, tol_rho=0.3, tol_phi=3.0, end_margin=8, spans=[15, 20, 25, 30, 35, 40, 50], zseed=3.0, k_stop=1.5,
                   nseed=3000, min_len=20, alt_start=(0, 15, 30, 45)),
        use_end="B", alt_hint=20),
}

for _k, _c in CARDS.items():
    if _c.pop("kind_traced", False):
        _c["kind"] = "traced"
        _c["traced_cache"] = f"{WORK}/{_k}_traced.npy"
