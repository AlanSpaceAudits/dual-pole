"""Stellarium renders of the solved frames (headless, under Xvfb) and the star-by-star alt/az from Stellarium.
For each card: site, time (UTC) giving the solved LST, view centre = direction of the frame centre pixel from the fitted
camera, projection = the fitted lens rule, field of view = the frame height through the fitted focal length.
Usage: python3 sid_stellarium.py CARD [CARD ...]. Needs xvfb-run and stellarium."""
import json, math, os, shutil, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sid_core as C, sid_fit as F
from sid_cards import CARDS, WORK
from sid_annotate import pix_to_hor, OUT, IMG

TMP = "/home/alan/tmp/starid"
USER = f"{TMP}/stel_user"
SHOTS = f"{TMP}/stel_shots"
PROJ = {"rectilinear": "ProjectionPerspective", "equisolid": "ProjectionEqualArea", "equidistant": "ProjectionFisheye",
        "stereographic": "ProjectionStereographic"}
ELEV = 4200


def fov_for(lens, f, half_h):
    """Full vertical field in degrees for a frame half-height half_h px under the lens rule of focal length f px."""
    x = half_h / f
    th = {"rectilinear": math.atan(x), "equisolid": 2 * math.asin(min(x / 2, 1)), "equidistant": x,
          "stereographic": 2 * math.atan(x / 2)}[lens]
    return 2 * math.degrees(th)


def utc_for_lst(lst_deg, lon, y, m, d, hst_hint_hour=21):
    """UTC time on the local (HST, UTC-10) night of y-m-d nearest to hst_hint_hour with the given LST."""
    jd0 = C.jd_of(y, m, d, 0, 0, 0) + (hst_hint_hour + 10) / 24
    best = None
    for k in range(-720, 720):
        jd = jd0 + k / 1440
        l = (C.gast_deg(jd) + lon) % 360
        dl = abs((l - lst_deg + 180) % 360 - 180)
        if best is None or dl < best[0]:
            best = (dl, jd)
    jd = best[1]
    for _ in range(4):  # fine step: sidereal rate 360.9856 deg/day
        l = (C.gast_deg(jd) + lon) % 360
        jd -= ((l - lst_deg + 180) % 360 - 180) / 360.9856
    return jd


def jd_to_iso(jd):
    y, mo, d, f = erfa_d(jd)
    return f"{y:04d}-{mo:02d}-{d:02d}T{f[0]:02d}:{f[1]:02d}:{f[2]:02d}"


def erfa_d(jd):
    import erfa
    y, mo, d, f = erfa.d2dtf("UTC", 0, jd, 0.0)
    return int(y), int(mo), int(d), (int(f[0]), int(f[1]), int(f[2]))


def set_config(w, h):
    subprocess.run([sys.executable, f"{TMP}/stelcfg.py", f"{USER}/config.ini", str(w), str(h)], check=True)


def script(rec, iso, view_alt, view_az, fov, proj, labels, planets, names, shot):
    lat, lon = rec["site"]["lat_deg"], rec["site"]["lon_deg"]
    L = ['core.setGuiVisible(false);',
         f'core.setObserverLocation({lon}, {lat}, {rec["site"].get("elev_m", ELEV)}, 0, "site", "Earth");',
         f'core.setDate("{iso}", "utc");', 'core.setTimeRate(0);',
         'LandscapeMgr.setFlagLandscape(false);', 'LandscapeMgr.setFlagAtmosphere(false);', 'LandscapeMgr.setFlagFog(false);',
         f'LandscapeMgr.setFlagCardinalPoints({str(labels).lower()});',
         f'GridLinesMgr.setFlagEquatorLine({str(labels).lower()});', f'GridLinesMgr.setFlagHorizonLine({str(labels).lower()});',
         f'StarMgr.setFlagLabels({str(labels).lower()});', 'StarMgr.setLabelsAmount(3.5);',
         f'SolarSystem.setFlagPlanets({str(planets).lower()});', 'SolarSystem.setFlagLabels(false);',
         f'MilkyWay.setFlagShow({str(labels).lower()});', 'ConstellationMgr.setFlagLines(false);',
         'ConstellationMgr.setFlagLabels(false);', 'NebulaMgr.setFlagHints(false);',
         f'core.setProjectionMode("{proj}");', 'StelMovementMgr.setFlagEnableMouseNavigation(false);',
         f'core.moveToAltAzi({view_alt}, {view_az}, 0);', f'StelMovementMgr.zoomTo({fov}, 0);', 'core.wait(2);']
    for n in names:
        L.append(f'var o = core.getObjectInfo("{n}"); core.output("OBJ|{n}|" + o["found"] + "|" + o["altitude"] + "|" + o["azimuth"] + "|" + o["altitude-geometric"] + "|" + o["azimuth-geometric"] + "|" + o["vmag"] + "|" + o["raJ2000"] + "|" + o["decJ2000"]);')
    L.append('core.output("FOV|" + StelMovementMgr.getCurrentFov());')
    L.append(f'core.screenshot("{shot}", false, "", true);')
    L += ['core.wait(1);', 'core.quitStellarium();']
    return "\n".join(L)


def run_stel(ssc_text, w, h):
    open(f"{USER}/scripts/sid.ssc", "w").write(ssc_text)
    if os.path.exists(f"{USER}/output.txt"):
        os.remove(f"{USER}/output.txt")
    set_config(w, h)
    subprocess.run(["xvfb-run", "-a", "-s", f"-screen 0 {w + 100}x{h + 100}x24", "nice", "-n", "19", "stellarium",
                    "--user-dir", USER, "--startup-script", "sid.ssc"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   timeout=300)
    return open(f"{USER}/output.txt").read() if os.path.exists(f"{USER}/output.txt") else ""


def run(card, date_mode):
    rec = json.load(open(os.path.join(WORK, f"{card}_record.json")))
    W, H = rec["image_size"]; lens = rec["lens_rule"]
    cm = rec["camera"]
    cam = dict(az=cm["axis_azimuth_deg"], alt=cm["axis_altitude_deg"], roll=cm["roll_deg"], lst=rec["lst_deg"], f=cm["focal_px"],
               cx=cm["centre_px"][0], cy=cm["centre_px"][1], k1=cm["k1"])
    # view centre: direction of the frame centre pixel
    hc = pix_to_hor(cam, lens, np.array([[(W - 1) / 2, (H - 1) / 2]]))[0]
    valt, vaz = [float(x) for x in C.hor_altaz(hc)]
    w = 1600; h = int(round(w * H / W / 2) * 2)
    # focal length at the frame centre in render pixels; field from the frame height
    fov = fov_for(lens, cam["f"] * w / W, h / 2)
    y, mo, d, hint, planets, note = date_mode
    jd = utc_for_lst(rec["lst_deg"], rec["site"]["lon_deg"], y, mo, d, hint)
    iso = jd_to_iso(jd)
    names = [f"HR {s['hr']}" for s in rec["stars"] if s["southern"] or s["vmag"] <= 3.5][:45]
    names += [f"HR {t['hr']}" for t in rec["table7"] if t["in_frame"] and f"HR {t['hr']}" not in names]
    out = {}
    for labels, shot in ((True, f"{card}_stellarium"), (False, f"{card}_stellarium_plain")):
        # Stellarium's field of view spans the smaller side of the window (the height for a landscape frame)
        zoom = fov_for(lens, cam["f"] * w / W, min(w, h) / 2)
        txt = run_stel(script(rec, iso, valt, vaz, zoom, PROJ[lens], labels, planets, names if labels else [], shot), w, h)
        if labels:
            for line in txt.splitlines():
                p = line.split("|")
                if p[0] == "OBJ" and p[2] == "true":
                    out[p[1]] = dict(alt=float(p[3]), az=float(p[4]), alt_geometric=float(p[5]), az_geometric=float(p[6]),
                                     vmag=float(p[7]), ra_j2000=float(p[8]) % 360, dec_j2000=float(p[9]))
                if p[0] == "FOV":
                    rec_fov = float(p[1])
    for shot in (f"{card}_stellarium", f"{card}_stellarium_plain"):
        shutil.copy(f"{SHOTS}/{shot}.png", os.path.join(WORK, f"{shot}.png"))
    st = dict(utc=iso, lst_deg=rec["lst_deg"], date_note=note, planets_shown=planets, view_alt_deg=valt, view_az_deg=vaz,
              fov_vertical_deg=fov, projection=PROJ[lens], render_size=[w, h], elevation_m=rec["site"].get("elev_m", ELEV), objects=out)
    rec["stellarium"] = st
    json.dump(rec, open(os.path.join(WORK, f"{card}_record.json"), "w"), indent=1)
    print(card, iso, "view", round(valt, 2), round(vaz, 2), "fov", round(fov, 2), "objects", len(out))


DATES = {
    # (local date of the night, hint HST hour, planets shown, note)
    "MaunaKea_Hawaii_N19.8_Dunens_2013": (2013, 10, 4, 19.5, True,
        "file date 2013-10-04 (camera clock 19:31:03, no time zone); the render uses the UTC time on that local night that gives the solved LST"),
    "MaunaKea_Hawaii_N19.8_NOIRLab_2024": (2021, 3, 6, 4, False,
        "capture date not recorded with the frame; the render uses a date with the solved LST (planets and Moon off)"),
    "MaunaKea_Hawaii_N19.8_Gemini_2006_fulldome": (2006, 10, 10, 19.2, True,
        "file date 2006-10-10 (camera clock 19:10:04, no time zone); the render uses the UTC time on that local night that gives the solved LST"),
    "MaunaKea_Hawaii_N19.8_Gemini_2004_Leonid": (2001, 11, 17, 0, False,
        "capture date not recorded with the frame; the render uses a date with the solved LST (planets and Moon off)"),
    "MaunaKea_Hawaii_N19.8_Gemini_2010_fisheye": (2010, 12, 1, 22, False,
        "capture date not recorded with the frame; the render uses a date with the solved LST (planets and Moon off)"),
    "MaunaLoa_Hawaii_N19.5_ATLAS_2026_blind14": (2026, 11, 26, 19.6, True,
        "frame time 2026-11-27 05:36:44 UTC (burned into the frame and in the file metadata); the solved LST is the LST of that time"),
}

if __name__ == "__main__":
    for c in sys.argv[1:]:
        run(c, DATES[c])
