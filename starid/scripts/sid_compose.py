"""Comparison figures (annotated frame next to the Stellarium render) and starid.json.
Usage: python3 sid_compose.py"""
import csv, json, math, os, shutil, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sid_core as C
from sid_cards import CARDS, WORK
from sid_annotate import OUT, IMG, FONT, FONTB

CATALOG = "/home/alan/Videos/time_laps/equator/hq/catalog.csv"
SOLVED = ["MaunaKea_Hawaii_N19.8_Gemini_2006_fulldome", "MaunaKea_Hawaii_N19.8_NOIRLab_2024", "MaunaKea_Hawaii_N19.8_Dunens_2013",
          "MaunaKea_Hawaii_N19.8_Gemini_2004_Leonid", "MaunaKea_Hawaii_N19.8_Gemini_2010_fisheye", "MaunaLoa_Hawaii_N19.5_ATLAS_2026_blind14"]
# footage that is not in the equator catalogue (catalog.csv): source fields as in the blind-test manifest and the follow-up review
EXTRA_SOURCES = {
    "MaunaLoa_Hawaii_N19.5_ATLAS_2026_blind14": dict(
        title="ATLAS MLO all-sky colour frames, night 61371 (frame 01k61371o0168w)", author="ATLAS project, University of Hawaii",
        license="not stated (public weather pages); used for non-commercial scientific review",
        source_url="https://fallingstar.com/weather/mlo/nn.html?nn=61371",
        place="Mauna Loa Observatory, Hawaii (ATLAS unit MLO, MPC T08)", lat="19.5362", lon="-155.5763",
        exposure="frame time 2026-11-27 05:36:44 UTC; exposure 32 s, f/4, ISO 500", camera="Canon EOS 5D Mark III", lens="10.0 mm",
        site_source="blind-test answer key (ATLAS weather pages, https://fallingstar.com/weather/)"),
}
NOT_SOLVED = {
    "MaunaKea_Hawaii_N19.8_NOIRLab_2016_Subaru": "long straight trails in a moonlit sky; the trail ends gave no catalogue match above the chance level (best 11 stars within 0.5 degrees, no solution with a level horizon)",
    "MaunaKea_Hawaii_N19.8_Gemini_2016_PV": "dense, overlapping trails around the north celestial pole; no separate star images or trail ends could be found",
    "MaunaKea_Hawaii_N19.8_NOIRLab_2025": "dense, overlapping trails around the north celestial pole; no separate star images or trail ends could be found",
    "MaunaKea_Hawaii_N19.8_NOIRLab_2025_swirl": "short trails (about 4 to 6 degrees of the turn) of thousands of stars of nearly equal brightness in the frame; no search gave a catalogue match above the chance level: the start search near the pole scored 0.275 against 0.327 (mean) and 0.465 (largest) for 30 catalogues with shuffled right ascensions, and the trail mid points with the pole held gave 4 matches, against up to 4 with the sky turned by a wrong LST",
    "KaenaPoint_Oahu_Hawaii_N21.6_Nishioka_2012": "dense, overlapping trails over the whole sky region; no separate star images or trail ends could be found",
    "Mokuleia_Oahu_Hawaii_N21.6_Nishioka_2013": "dense trails of nearly equal, saturated brightness, each broken into short pieces; no search gave a catalogue match above the chance level: the start search near the pole scored 0.430 against up to 0.485 for 30 catalogues with shuffled right ascensions, and the trail ends with the pole held gave 36 matches, against 21.6 (mean) and 38 (largest) with the sky turned by a wrong LST",
}


def anchor(card):
    return "starid-" + card.replace(".", "p")


def star_anchor(card, name):
    return "star-" + card.replace(".", "p") + "-" + name.lower().replace(" ", "-").replace(".", "")


def sep(alt1, az1, alt2, az2):
    a1, z1, a2, z2 = map(math.radians, (alt1, az1, alt2, az2))
    c = math.sin(a1) * math.sin(a2) + math.cos(a1) * math.cos(a2) * math.cos(z1 - z2)
    return math.degrees(math.acos(max(-1, min(1, c))))


def compare_fig(card, rec):
    a = Image.open(os.path.join(OUT, rec["annotated_image"])).convert("RGB")
    b = Image.open(os.path.join(WORK, f"{card}_stellarium.png")).convert("RGB")
    H = 1100
    a = a.resize((round(a.width * H / a.height), H), Image.LANCZOS)
    b = b.resize((round(b.width * H / b.height), H), Image.LANCZOS)
    top = 56
    im = Image.new("RGB", (a.width + b.width + 20, H + top), (14, 18, 26))
    im.paste(a, (0, top)); im.paste(b, (a.width + 20, top))
    d = ImageDraw.Draw(im); f = ImageFont.truetype(FONTB, 26)
    d.text((14, 14), "Photograph, with the identified catalogue stars (measured and computed places)", font=f, fill=(235, 235, 235))
    d.text((a.width + 34, 14), "Stellarium 26.2: same site, sidereal time, view direction, field and projection", font=f, fill=(235, 235, 235))
    p = os.path.join(IMG, f"{card}_compare.jpg"); im.save(p, quality=88)
    b0 = Image.open(os.path.join(WORK, f"{card}_stellarium.png")).convert("RGB")
    b0.save(os.path.join(IMG, f"{card}_stellarium.jpg"), quality=90)
    return os.path.relpath(p, OUT)


def main():
    cat = {r["file"].rsplit(".", 1)[0]: r for r in csv.DictReader(open(CATALOG))}
    cat.update(EXTRA_SOURCES)
    frames = []
    for card in SOLVED:
        rec = json.load(open(os.path.join(WORK, f"{card}_record.json")))
        c = cat[card]
        rec["anchor"] = anchor(card)
        rec["source"] = dict(title=c["title"], author_credit=c["author"], licence=c["license"], url=c["source_url"],
                             place=c["place"], gallery_site_lat=float(c["lat"]), gallery_site_lon=float(c["lon"]),
                             file_metadata=c["exposure"] or None, camera=c["camera"] or None, lens=c["lens"] or None)
        if c.get("site_source"):
            rec["source"]["site_source"] = c["site_source"]
        st = rec["stellarium"]
        def same(o, s):  # the object Stellarium returned for "HR n" is the catalogue star (J2000 place within 0.1 deg)
            return o and sep(o["dec_j2000"], o["ra_j2000"], s["dec_j2000_deg"], s["ra_j2000_deg"]) < 0.1
        for s in rec["stars"]:
            s["anchor"] = star_anchor(card, s["name"])
            o = st["objects"].get(f"HR {s['hr']}")
            o = o if same(o, s) else None
            if o:
                s["stellarium_alt_deg"] = o["alt"]; s["stellarium_az_deg"] = o["az"]
                s["stellarium_minus_computed_deg"] = sep(o["alt"], o["az"], s["alt_computed_deg"], s["az_computed_deg"])
                s["stellarium_minus_measured_deg"] = sep(o["alt"], o["az"], s["alt_measured_deg"], s["az_measured_deg"])
        for t in rec["table7"]:
            t["anchor"] = star_anchor(card, t["name"])
            o = st["objects"].get(f"HR {t['hr']}")
            o = o if (o and abs(o["dec_j2000"] - t["dec_j2000_deg"]) < 0.1) else None
            if o:
                t["stellarium_alt_deg"] = o["alt"]; t["stellarium_az_deg"] = o["az"]
                if t.get("targeted"):
                    t["stellarium_minus_measured_deg"] = sep(o["alt"], o["az"], t["targeted"]["alt_measured_deg"], t["targeted"]["az_measured_deg"])
        sv = [s for s in rec["stars"] if "stellarium_alt_deg" in s]
        st["stars_compared"] = len(sv)
        if sv:
            st["max_stellarium_minus_computed_deg"] = max(s["stellarium_minus_computed_deg"] for s in sv)
            st["rms_stellarium_minus_measured_deg"] = math.sqrt(np.mean([s["stellarium_minus_measured_deg"] ** 2 for s in sv]))
        st.pop("objects", None)
        js = json.load(open(os.path.join(WORK, f"{card}_solution.json")))
        rec["detections"] = len(js["det"]); rec["triangle_hypothesis_matches"] = js["triangle_matches"]
        v = json.load(open(os.path.join(WORK, f"{card}_views.json")))
        v["images"] = {k: f"img/{card}_{k}.webp" for k in ("stellarium_labelled", "linked_photo", "linked_stellarium",
                                                          "photo_in_view", "stellarium_trails", "field")}
        rec["views"] = v
        cp = os.path.join(WORK, f"{card}_chance.json")
        if os.path.exists(cp):
            rec["chance_check"] = json.load(open(cp))
        dp = os.path.join(WORK, f"{card}_dense.json")
        if os.path.exists(dp):
            dj = json.load(open(dp))
            rec["dense_solution"] = {k: dj[k] for k in ("pole_px", "trails", "start_score", "start_k_px_per_deg", "span_deg",
                                                          "shuffled_max", "shuffled_mean", "shuffles") if k in dj}
        frames.append(rec)
    out = dict(
        title="Hawaii star-trail footage: catalogue identification of the stars, checked against Stellarium",
        claim=dict(text="In Hawaii you would only see the northern stars", stream="https://www.youtube.com/watch?v=foIN7Sh8Lvc"),
        conventions=dict(
            measured="read from the frame: the centre of a star image, the mid point of a short streak, or the end of a trail",
            computed="from the catalogue position, the site, the local sidereal time (LST) and the fitted camera",
            alt_az="apparent altitude and azimuth (azimuth from north toward east), refraction for 615 hPa and 0 C",
            residual_px="distance between measured and computed place in full-resolution pixels of the source image",
            residual_deg="angle on the sky between the direction of the measured pixel (through the fitted camera) and the computed direction",
            lst_when_time_unknown="camera roll held at 0 (image horizon level); the LST is fitted",
            catalogue="Yale Bright Star Catalogue, 5th revised edition, stars to V 5.5; proper motion, precession-nutation (IAU 2006/2000A) and annual aberration applied for the date",
            stellarium="Stellarium 26.2, headless; apparent alt/az from core.getObjectInfo for the same site, UTC time, view and field"),
        frames=frames,
        not_solved=[dict(card=k, anchor=anchor(k), source=dict(title=cat[k]["title"], author_credit=cat[k]["author"],
                                                              licence=cat[k]["license"], url=cat[k]["source_url"]), reason=v)
                    for k, v in NOT_SOLVED.items()])
    json.dump(out, open(os.path.join(OUT, "starid.json"), "w"), indent=1)
    for f in frames:
        st = f["stellarium"]
        print(f["card"], f["fit"]["matched"], round(f["fit"]["rms_px"], 2), st.get("stars_compared"),
              round(st.get("max_stellarium_minus_computed_deg", -1), 4), round(st.get("rms_stellarium_minus_measured_deg", -1), 4))


if __name__ == "__main__":
    main()
