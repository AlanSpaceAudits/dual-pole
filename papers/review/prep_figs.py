"""Copies, crops and resizes the figures used by Dual_Pole_Claims_Review.tex into ./figs.
Doppler Kit renders are cropped to the plot panel (x >= 548 of 1400) so the input panel is not shown.
Screenshots are cropped to the panels the captions describe."""
import os
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); CT = os.path.dirname(HERE); DOS = os.path.dirname(CT)
GAL = os.path.join(os.path.dirname(DOS), "footage_gallery", "img")
LOGO = os.path.join(os.path.dirname(os.path.dirname(DOS)), "gauss_egregium", "videos", "montage", "assets", "ac_logo.png")
OUT = os.path.join(HERE, "figs"); os.makedirs(OUT, exist_ok=True)
CT_F = lambda n: os.path.join(CT, "figs", n)
TN = lambda n: os.path.join(DOS, "tarawa_nauru", "figs", n)
PE = lambda n: os.path.join(DOS, "pair_explorer", "shots", n)
DK = lambda n: os.path.join(DOS, "measurements", "gnss_doppler", "doppler_kit", "png", "featured", n)
M = lambda n: os.path.join(DOS, "measurements", n)
DF = lambda n: os.path.join(DOS, "figs", n)
GI = lambda n: os.path.join(GAL, n)


def put(src, name, crop=None, w=None, jpg=True, q=90):
    im = Image.open(src)
    im = im.convert("RGBA") if im.mode in ("P", "LA") else im
    if crop:
        im = im.crop(crop)
    if w and im.width > w:
        im = im.resize((w, round(im.height * w / im.width)), Image.LANCZOS)
    if jpg:
        bg = Image.new("RGB", im.size, (255, 255, 255))
        bg.paste(im, mask=im.split()[3] if im.mode == "RGBA" else None)
        bg.save(os.path.join(OUT, name + ".jpg"), "JPEG", quality=q)
    else:
        im.save(os.path.join(OUT, name + ".png"), optimize=True)


# plots from the claim-test scripts and the measurement folders (kept as PNG)
for n in ("sat_pseudoranges", "sat_gps_direction", "sat_doris_day", "sun_year", "sun_crossings", "compass_dip", "compass_needles", "pairs_zone"):
    put(CT_F(n + ".png"), n, jpg=False)
for n in ("G29_KIRI_range_doppler", "gnss_baseline", "gnss_doppler", "nauru_solar_noon"):
    put(TN(n + ".png"), "tn_" + n, jpg=False)
put(M("gnss_doppler/gps_doppler_chain.png"), "gps_doppler_chain", jpg=False)
put(M("doppler/doppler_chain.png"), "doris_doppler_chain", jpg=False)
put(M("ground_raw/figs/pressure_time_vs_distance.png"), "pressure_time_vs_distance", jpg=False)
put(M("ground_raw/figs/seismic_time_vs_distance.png"), "seismic_time_vs_distance", jpg=False)
# presenter's sheet, station photos (Lal et al., CC BY 4.0), simulator shots
put(TN("presenter_sheet.jpg"), "presenter_sheet", w=1400)
for n in ("KIRI_GNSS_pillar_Betio_2019", "NAUR_GNSS_pillar_Yaren_2019", "NAUR_reference_marks_sketch"):
    put(TN("station_photos/" + n + ".png"), n, w=800)
put(TN("shots/doris_betb.png"), "doris_betb", w=1920)
put(TN("shots/doris_laser.png"), "doris_laser", w=1920)
# Doppler Kit renders: plot panel only
for n in ("G29_KIRI_range", "G28_KIRI_scurve", "G06_KIRI_waterfall"):
    im = Image.open(DK(n + ".png")); put(DK(n + ".png"), "dk_" + n, crop=(548, 0, im.width, im.height))
# pair explorer screenshots (1920 x 1080 unless named 1366)
put(PE("shared_zoom_globe_1366.png"), "pe_shared_satellites")
put(PE("deriv_G10_card_1920.png"), "pe_deriv_G10_card", crop=(1478, 62, 1920, 1080))
put(PE("deriv_G28_proj_1920.png"), "pe_deriv_G28_proj", crop=(1478, 62, 1920, 1080))
put(PE("doppler_baseline_1920.png"), "pe_doppler_baseline", crop=(240, 62, 1478, 1000))
put(PE("rxtable_big_1920.png"), "pe_rinex_table", crop=(90, 70, 1843, 840))
put(PE("links_presenter_1920.png"), "pe_links_presenter", crop=(240, 62, 1920, 1080))
put(PE("rc_featured_G29_1920.png"), "pe_range_change_G29", crop=(240, 62, 1478, 1080))
# footage gallery (all-sky camera images used with credit for non-commercial scientific review, as on the claim-tests page)
for base, kinds in (("ESO4K", ("orig", "dec_real", "dec_drift")), ("ESO-PARANAL_vltfisheyetimelapse", ("orig", "dec_real", "dec_drift")),
                    ("Quilotoa_Ecuador_S0.9_Patrier_2013", ("before", "dec_real", "dec_drift")),
                    ("Equator_Ecuador_0.0_Guisard_2010_TWAN_poletopole_allsky", ("before", "dec_real", "dec_drift")),
                    ("Paranal_Chile_S24.6_Heyer_ESO_twopole", ("before", "dec_real", "dec_drift")), ("ARCHES_203_1110", ("orig", "dec_real", "dec_drift")),
                    ("ASK056_20261128", ("orig", "dec_real", "dec_drift")), ("VERITAS_20261127", ("orig", "dec_real", "dec_drift"))):
    for k in kinds:
        put(GI(f"{base}_{k}.jpg"), f"gal_{base}_{k}".replace(".", "p"), w=1000)
# sky-sphere views from the Star Trails app (off-screen render of the Sky sphere tab, 3D view only), saved in ../figs/sphere
for f in sorted(os.listdir(CT_F("sphere"))):
    if f.endswith(".png"):
        put(CT_F("sphere/" + f), "sph_" + f[:-4].replace("_sphere_", "_"), w=1000)
# hemisphere split: one axis for both hemispheres, and a second axis 5 and 20 deg off (Star Trails app test hemisphere_split)
for n in ("split_guisard", "split_quilotoa"):
    put(CT_F("split/" + n + ".png"), n, w=1600, jpg=False)
for n in ("t1_crater_side_by_side", "t1_crater_declination", "apod_arches"):
    put(DF(n + ".jpg"), n, w=1600)
im = Image.open(DF("arches_run_77.jpg")); put(DF("arches_run_77.jpg"), "arches_run_77", crop=(0, 22, im.width, im.height))
# A8: laser figures from claim-test script 06; Doppler Kit laser renders cropped to the plot panel (x >= 548 of 1400)
for n in ("slr_min_range", "slr_map"):
    put(CT_F(n + ".png"), n, jpg=False)
for n in ("slr_dk_stella_yarragadee", "slr_dk_sentinel6a_tahiti"):
    im = Image.open(CT_F(n + ".png")); put(CT_F(n + ".png"), n, crop=(548, 0, im.width, im.height))
# SDSS Stripe 82: figures of the drift-scan test and frames from our two videos (ffmpeg, fixed times)
S82 = os.path.join(DOS, "sdss_stripe82")
for n in ("f01_drift_scan", "f03_real_stamps", "f04_strips_real_vs_predicted", "f05_star_real_vs_predicted", "f06_elongation_vs_dec",
          "f07_crossscan_drift", "f08_along_scan_time", "f09_whole_run_dec", "f10_presenter_sheet"):
    put(os.path.join(S82, "figs", n + ".png"), "sdss_" + n, jpg=False)
for n in ("sdss_camera_faceplate_annotated", "sdss_telescope_observing_gaulme"):  # CC BY 4.0, credits in the captions (figs/site/README.txt)
    put(os.path.join(S82, "figs", "site", n + ".jpg"), "site_" + n, w=1300)
import subprocess
for vid, tag, ts in (("SDSS_Stripe82_Drift_Scan_Raw_Data.mp4", "real", (30, 46, 62)), ("SDSS_Stripe82_If_Dual_Pole_Were_True.mp4", "dual", (34, 58, 74))):
    for s in ts:
        subprocess.run(["nice", "-n", "19", "ffmpeg", "-v", "error", "-y", "-ss", str(s), "-i", os.path.join(S82, "video", vid), "-frames:v", "1", "-update", "1",
                        "-vf", "scale=1600:-2", "-q:v", "3", os.path.join(OUT, f"sdss_frame_{tag}_{s}.jpg")], check=True)
# magnetic field globe screenshots (figs/mag_*.png) are written by shots_magnetic.py
put(LOGO, "ac_logo", w=700, jpg=False)
print(len(os.listdir(OUT)), "files in figs")
