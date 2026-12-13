"""Claim 4: flights over both geographic poles. Pan Am Flight 50 (Boeing 747SP, 28-30 Oct 1977) and One More Orbit
(Gulfstream G650ER, 9-11 Jul 2019), plus the FAI records in the polar categories. Every sourced figure is a quoted excerpt
from a page saved unchanged in data/raw/c4; the script checks each excerpt against the saved page text before use.
Computes per leg: WGS84 geodesic distance (pyproj.Geod, ellps WGS84; legs via a pole = sum of the two geodesics through
the pole point), the presenter's sheet distance (doris_sim/scripts/presenter_proj.py, straight line between projected
points; via a pole = sum through the projected pole point), the speeds each distance needs over the sourced time, and the
equator crossing longitude of each geodesic. Writes data/c4_polar.json, data/c4_sources.json, figs/c4_polar_routes.png
and figs/c4_leg_speeds.png.
Run with: python3 -I scripts/c4_polar.py"""
import csv, html, json, pathlib, re, site, sys
sys.path.append(site.getusersitepackages())
HERE = pathlib.Path(__file__).resolve().parent.parent            # claim_tests/followup
DOSS = HERE.parent.parent                                        # dualpole_dossier
sys.path.insert(0, str(DOSS / "doris_sim" / "scripts"))
from presenter_proj import proj  # noqa: E402
from pyproj import Geod  # noqa: E402
import numpy as np  # noqa: E402
import matplotlib  # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAW = HERE / "data" / "raw" / "c4"
OUT_JSON = HERE / "data" / "c4_polar.json"
OUT_SRC = HERE / "data" / "c4_sources.json"
FIG_ROUTES = HERE / "figs" / "c4_polar_routes.png"
FIG_SPEEDS = HERE / "figs" / "c4_leg_speeds.png"
LAND_JS = DOSS / "doris_sim" / "data" / "land.js"
G = Geod(ellps="WGS84")
ACCESSED = "2026-12-13"
MI = 1.609344   # km per statute mile
NM = 1.852      # km per nautical mile


# ---------------- page text and excerpt check ----------------------------------------------------------------------
def norm(s):
    s = html.unescape(s)
    for a, b in (("\u2019", "'"), ("\u2018", "'"), ("\u201c", '"'), ("\u201d", '"'), ("\u2013", "-"), ("\u2014", "-"),
                 ("\u00a0", " "), ("\u200b", ""), ("&#039;", "'")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


_TEXT = {}


def page_text(fn):
    if fn not in _TEXT:
        t = (RAW / fn).read_text(encoding="utf-8", errors="replace")
        t = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", t)
        t = re.sub(r"(?s)<[^>]+>", " ", t)
        _TEXT[fn] = norm(t)
    return _TEXT[fn]


# ---------------- sources: key -> reference, url, saved file, quoted excerpts --------------------------------------
def fai(rid, name, extra=None):
    return dict(apa=f"Fédération Aéronautique Internationale. (n.d.). {name} ({rid}) [Record entry]. FAI Records Database. "
                    f"Retrieved {ACCESSED}, from https://www.fai.org/record/{rid}",
                url=f"https://www.fai.org/record/{rid}", fetched_from=f"https://www-2025.fai.org/record/{rid}",
                file=f"fai2025_record_{rid}.html", type="primary (FAI record database entry)", excerpts=extra or [])


SOURCES = {
    "fai_3796": fai(3796, "Walter H. Mullikin (USA)", [
        "Type of record Speed around the world over both the Earth's poles Performance 784,31 km/h Date 28 Oct 1977",
        "San Francisco, CA (USA) and return (via Geographical North Pole, London, Cape Town, South Geographic Pole, Auckland)",
        "Crew Albert A. FRINK (Co-Captain), W. BECKETT, Jr (First Officer)", "Aircraft 747 SP"]),
    "fai_3797": fai(3797, "Walter H. Mullikin (USA)", [
        "Type of record Speed between the Earth's Poles Performance 732,77 km/h Date 29 Oct 1977 Course / Location North Pole - South Pole",
        "ratified - retired by changes of the sporting code"]),
    "fai_3798": fai(3798, "Walter H. Mullikin (USA)", [
        "Type of record Speed between two points of the Equator over a Pole Performance 762,71 km/h Date 29 Oct 1977 Course / Location Dachau (Germany) - Reichelsheim (Germany)"]),
    "fai_16236": fai(16236, "Walter H. Mullikin (USA)", [
        "Type of record Speed over a recognised course Performance 898,26 km/h Date 29 Oct 1977 Course / Location San Francisco, USA - London,UK via North Pole"]),
    "fai_1280": fai(1280, "Walter H. Mullikin (USA)", [
        "Type of record Speed over a Commercial Airline Route Performance 873,10 km/h Date 29 Oct 1977 Course / Location London (United Kingdom) - Cape Town (South Africa)"]),
    "fai_16237": fai(16237, "Walter H. Mullikin (USA)", [
        "Type of record Speed over a recognised course Performance 860,09 km/h Date 30 Oct 1977 Course / Location Capetown, South Africa - Auckland, New Zealand via South Pole"]),
    "fai_5608": fai(5608, "Walter H. Mullikin (USA)", [
        "Type of record Speed over a Commercial Airline Route Performance 907,69 km/h Date 31 Oct 1977 Course / Location Auckland (New Zealand) - San Francisco, CA (USA)"]),
    "fai_18990": fai(18990, "Hamish Harding (GBR)", [
        "Type of record Speed around the world over both the Earth's poles Performance 860,73 km/h Date 11 Jul 2019 Course / Location Titusville, FL (USA)",
        "Crew Jeremy Ascough (United Kingdom), Jacob Bech (United Kingdom), Yevgen Vasylenko (United Kingdom)", "Aircraft G-650 ER"]),
    "fai_18991": fai(18991, "Hamish Harding (GBR)", ["Performance 894,58 km/h Date 09 Jul 2019 Course / Location Titusville, FL (USA) - North Pole"]),
    "fai_18992": fai(18992, "Jacob Bech (GBR)", ["Performance 879,0 km/h Date 10 Jul 2019 Course / Location Titusville, FL (USA) - Astana (KAZ)"]),
    "fai_18993": fai(18993, "Hamish Harding (GBR)", ["Performance 942,58 km/h Date 10 Jul 2019 Course / Location North Pole - Astana (KAZ)"]),
    "fai_18994": fai(18994, "Jeremy Ascough (GBR)", ["Performance 872,94 km/h Date 10 Jul 2019 Course / Location North Pole - Port Louis (MRI)"]),
    "fai_18995": fai(18995, "Hamish Harding (GBR)", ["Performance 851,15 km/h Date 10 Jul 2019 Course / Location North Pole - South Pole"]),
    "fai_18996": fai(18996, "Yevgen Vasylenko (GBR)", ["Performance 923,97 km/h Date 10 Jul 2019 Course / Location Astana (KAZ) - Port Louis (Maurice)"]),
    "fai_18997": fai(18997, "Jacob Bech (GBR)", ["Performance 862,84 km/h Date 10 Jul 2019 Course / Location Astana (KAZ) - South Pole"]),
    "fai_18998": fai(18998, "Yevgen Vasylenko (GBR)", ["Performance 890,25 km/h Date 10 Jul 2019 Course / Location Port Louis (Maurice) - South Pole"]),
    "fai_18999": fai(18999, "Jacob Bech (GBR)", ["Performance 785,29 km/h Date 11 Jul 2019 Course / Location Port Louis (Maurice) - Punta Arenas (Chile)"]),
    "fai_19000": fai(19000, "Jeremy Ascough (GBR)", ["Performance 885,90 km/h Date 11 Jul 2019 Course / Location South Pole - Punta Arenas (Chile)"]),
    "fai_19001": fai(19001, "Jeremy Ascough (GBR)", ["Performance 847,96 km/h Date 11 Jul 2019 Course / Location South Pole - Titusville, FL (USA)"]),
    "fai_19002": fai(19002, "Yevgen Vasylenko (GBR)", ["Performance 900,41 km/h Date 11 Jul 2019 Course / Location Punta Arenas (Chile) - Titusville, FL (USA)"]),
    "fai_15200": fai(15200, "Aziz Ojjeh (SUI)", [
        "Speed around the world over both the Earth's poles Performance 822,8 km/h Date 23 Nov 2008 Course / Location Farnborough (United Kingdom) - North Pole - South Pole - Farnborough (United Kingdom)",
        "Aircraft BD 700 Global Express"]),
    "fai_15717": fai(15717, "Brooke Knapp (USA)", [
        "Speed around the world over both the Earth's poles Performance 538,83 km/h Date 18 Nov 1983 Course / Location Los Angeles-Honolulu-Pago Pago-Christchurch-Punta Arenas-Recife-Tenerife-Trondheim-Fairbanks-Los Angeles",
        "Aircraft G-III"]),
    "fai_15837": fai(15837, "Jack L. Martin (USA)", [
        "Speed around the world over both the Earth's poles Performance 677,15 km Date 17 Nov 1965 Course / Location Honolulu - London - Lisboa - Buenos Aires - Christ Church - Honolulu",
        "Crew Fred L. Austin (USA), Robert N. Buck (USA), Harrison Finch (USA), James R. Gannett (USA)", "Aircraft 707"]),
    "fai_2186": fai(2186, "Elgen M. Long (USA)", [
        "Speed around the world over both the Earth's poles Performance 93,05 km/h Date 03 Dec 1971",
        "San Francisco, CA (USA) and return (via Fairbanks, Pt. Barrow, North Pole, Tromso, Stockholm, London, Accra, Equator, Recife, Rio de Janeiro, Punta Arenas, South Pole, McMurdo, Sydney, Nandi, Equator, Wake Island, Tokyo, Wake Island, Honolulu)",
        "Aircraft PA-31 Navajo"]),
    "fai_17087": fai(17087, "Elgen M. Long (USA)", ["Speed between the Earth's Poles Performance 59,709 km/h Date 22 Nov 1971"]),
    "fai_17088": fai(17088, "Elgen M. Long (USA)", ["Speed between two points of the Equator over a Pole Performance 65,328 km/h Date 28 Nov 1971"]),
    "fai_2006": fai(2006, "Richard Norton (USA)", [
        "Speed around the world over both the Earth's poles Performance 14,04 km/h Date 15 Jun 1987",
        "Paris (France) and return (via Dakar, Rio de Janeiro, Comodoro Rivadavia, Rio Grande, Marambio, South Pole, Teniente Marsh, Rio Grande, Santiago, Easter Island, Tahiti, Honolulu, Fairbanks, Mould Bay, North Pole, Spitzbergen, Oslo)",
        "Crew Calin ROSETTI", "Aircraft PA-46 Malibu Mirage"]),
    "fai_14671": fai(14671, "Jennifer Murray (GBR)", [
        "Speed around the world over both the Earth's poles Performance 13,51 km/h Date 23 May 2007 Course / Location Fort Worth, TX (USA) - Sout Pole - American Continents - North Pole - Fort Worth, TX (USA)",
        "Crew Colin BODILL (UK)", "Aircraft 407"]),
    "fai_17406": fai(17406, "William C. Harrelson (USA)", [
        "Speed around the world over both the Earth's poles Performance 70,29 km/h Date 21 Jan 2015 Course / Location Kinston, NC (USA)",
        "Aircraft Lancair IV"]),
    "fai_18103": fai(18103, "Miguel Angel Gordillo Urquia (ESP)", [
        "Speed around the world over both the Earth's poles Performance 9,6 km/h Date 15 Dec 2016 Course / Location Madrid (Spain)",
        "Aircraft RV-8"]),
    "fai_list_376": dict(
        apa="Fédération Aéronautique Internationale. (n.d.). Records: type of record \"Speed around the world over both the Earth's poles\" "
            f"[Database listing]. FAI Records Database. Retrieved {ACCESSED}, from https://www.fai.org/records?f%5B0%5D=field_type_of_record%3A376",
        url="https://www.fai.org/records?f%5B0%5D=field_type_of_record%3A376",
        fetched_from="https://www-2025.fai.org/records?f%5B0%5D=field_type_of_record%3A376",
        file="fai2025_records_type376.html", type="primary (FAI record database listing)",
        excerpts=["Speed around the world over both the Earth's poles (10)", "Speed between the Earth's Poles (2)",
                  "Speed between two points of the Equator over a Pole (2)"]),
    "fai_news_2019": dict(
        apa="Fédération Aéronautique Internationale. (2019, July 12). One More Orbit team circle the globe in under 47 hours. "
            f"World Air Sports Federation. Retrieved {ACCESSED}, from https://www.fai.org/news/one-more-orbit-team-circle-globe-under-47-hours",
        url="https://www.fai.org/node/183069", fetched_from="https://www-2025.fai.org/node/183069",
        file="fai2025_news_183069.html", type="primary (FAI news, contemporary)",
        excerpts=["landed at the NASA Kennedy Space Center in Florida at 8.12am on 11 July, after a round trip that took in both the North and South Poles and took 46 hours, 39 minutes and 38 seconds.",
                  "Held by Switzerland's Aziz Ojjeh, it was set in 2008 on a flight that took 49 hours and 36 minutes, translating into an average ground speed of 822.8km/h."]),
    "omo_press": dict(
        apa="One More Orbit. (2019-2020). Press release [Releases dated 8 July 2019, 11 July 2019, 15 July 2019 and 9 March 2020]. "
            f"Retrieved {ACCESSED}, from https://www.onemoreorbit.com/press-release",
        url="https://www.onemoreorbit.com/press-release", fetched_from="https://www.onemoreorbit.com/press-release",
        file="onemoreorbit_press-release_2026-12-13.html", type="primary (organiser press releases)",
        excerpts=["At 12:12:23 UTC today, Action Aviation Chairman Hamish Harding, Astronaut Terry Virts and crew made history by beating the world record for any aircraft flying over the North and South poles in a Qatar Executive Gulfstream G650ER aircraft. The mission's record flight time is 46 hours, 39 minutes and 38 seconds.",
                  "We launched on July 9, 2019 at 9:32 a.m. and landed on July 11, 2019 at 8:12 a.m.",
                  "in a time of 46 hours and 40 minutes, at an average speed of 465 knots (or 535 mph or 861 km/h).",
                  "Speed refuels were achieved in Nur-sultan, Kazakhstan, Mauritius and Punta Arenas, Chile. The total distance covered was 24,962 miles (or 40,172 km).",
                  "including the fastest time ever achieved from the North Pole to South Pole, which took 23 hours and 30 minutes.",
                  "Nursultan to Mauritius (fastest sector at an average speed of 574 mph, over 8 hours, 41 minutes)",
                  "The record, set on July 11, now stands at 860.73km/hr (464.76 knots, 534.83mph).",
                  "Ojjeh completed the polar circumnavigation in 52 hours and 32 minutes, at an average ground speed of 444 knots (or 511 mph or 822 km/h).",
                  "According to GUINNESS WORLD RECORDS™, the fastest aerial circumnavigation of the Earth via both geographical poles was achieved by Captain Walter Mullikin 42 years ago in a Pan Am Boeing 747SP in 1977 in 54 hours and 7 minutes, at an average speed of 423 knots (or 486 mph or 783 km/h).",
                  "registered A7-CGD"]),
    "omo_home": dict(
        apa=f"One More Orbit. (n.d.). One More Orbit [Home page and mission statistics]. Retrieved {ACCESSED}, from https://www.onemoreorbit.com/",
        url="https://www.onemoreorbit.com/", fetched_from="https://www.onemoreorbit.com/",
        file="onemoreorbit_home_2026-12-13.html", type="primary (organiser web site)",
        excerpts=["Leg One (North Pole) : Kennedy Space Center, FL, USA -> Nur-Sultan, Kazakhstan",
                  "Leg two (Equator) : Nur-Sultan, Kazakhstan -> Mauritius",
                  "Leg Three (South Pole) : Mauritius -> Punta Arenas, Chile.",
                  "Leg Four (Equator) : Punta-Arenas, Chile -> Kennedy Space Center, FL, USA.",
                  "The fastest circumnavigation of Earth via both the geographic poles by aeroplane is 46 hrs 40 mins 22 secs",
                  "Total Distance Traveled: 22 422 NM (40 172 KM)", "Time To Beat: 52hrs, 31min, 48sec"]),
    "omo_stats": dict(
        apa=f"One More Orbit. (n.d.). Mission statistics. Retrieved {ACCESSED}, from https://www.onemoreorbit.com/mission-statistics",
        url="https://www.onemoreorbit.com/mission-statistics", fetched_from="https://www.onemoreorbit.com/mission-statistics",
        file="onemoreorbit_mission-statistics_2026-12-13.html", type="primary (organiser web site)",
        excerpts=["Official World Record Time: 46hrs, 40min, 22sec", "Total Distance Traveled: 22 422 NM (40 172 KM)",
                  "One More Orbit Average Speed: 465 KTS (861 KM/HR)"]),
    "omo_wayback_2019": dict(
        apa="One More Orbit. (2019). One More Orbit [Home page, archived 15 July 2019]. Internet Archive Wayback Machine. "
            f"Retrieved {ACCESSED}, from https://web.archive.org/web/20190715181515/https://www.onemoreorbit.com/",
        url="https://web.archive.org/web/20190715181515/https://www.onemoreorbit.com/",
        fetched_from="https://web.archive.org/web/20190715181515id_/https://www.onemoreorbit.com/",
        file="wayback_onemoreorbit_20190715181515.html", type="primary (organiser web site, contemporary capture)",
        excerpts=["Final Flight Time: 46:40:22", "Total Distance: 22,422 NM (40,172 KM)",
                  "Speed to Beat: 444 KTS (822 KM/HR)", "Margin: 5hrs 51min. 26 sec."]),
    "collectspace_2019": dict(
        apa="Pearlman, R. (2019, July 10-11). One More Orbit release [Forum thread with quoted Twitter updates]. collectSPACE. "
            f"Retrieved {ACCESSED}, from https://www.collectspace.com/ubb/Forum3/HTML/005379.html",
        url="https://www.collectspace.com/ubb/Forum3/HTML/005379.html",
        fetched_from="https://www.collectspace.com/ubb/Forum3/HTML/005379.html",
        file="collectspace_omo.html", type="contemporary (forum post quoting the mission's Twitter updates during the flight)",
        excerpts=["One of the two longest legs on our flight: KSC to North Pole to Nur-Sultan was 12 hours, 12 minutes over water, North Pole and vast Russian territory. We did it 18 minutes faster than planned!",
                  "Provisionally it's a new world record for circumnavigation of the Earth via both poles at 46 hours, 39 minutes and 38 seconds; landed at 12:12:23 GMT at an average speed of 860.95 km or 534.97 mph!"]),
    "ain_2019": dict(
        apa="Epstein, C. (2019, July 11). G650ER crew sets new polar circumnavigation record. AIN Online. "
            f"Retrieved {ACCESSED}, from https://www.ainonline.com/aviation-news/business-aviation/2019-07-11/g650er-crew-sets-new-polar-circumnavigation-record",
        url="https://www.ainonline.com/aviation-news/business-aviation/2019-07-11/g650er-crew-sets-new-polar-circumnavigation-record",
        fetched_from="https://www.ainonline.com/aviation-news/business-aviation/2019-07-11/g650er-crew-sets-new-polar-circumnavigation-record",
        file="ainonline_2019-07-11_omo_record.html", type="contemporary (trade press)",
        excerpts=["The Qatar Executive G650ER covered the 21,691 nm route in 46 hours and 40 minutes",
                  "accomplishing the flight in 46 hours, 39 minutes, and 38 seconds."]),
    "avweb_2019": dict(
        apa="O'Connor, K. (2019, July 12). Team sets global circumnavigation speed record. AVweb. "
            f"Retrieved {ACCESSED}, from https://avweb.com/air-shows-events/team-sets-global-circumnavigation-speed-record/",
        url="https://avweb.com/air-shows-events/team-sets-global-circumnavigation-speed-record/",
        fetched_from="https://avweb.com/air-shows-events/team-sets-global-circumnavigation-speed-record/",
        file="avweb_omo.html", type="contemporary (trade press)",
        excerpts=["they completed the 22,422-NM trip in 46 hours 39 minutes and 38 seconds",
                  "The requirements for the record included starting and finishing at the same point on the earth, crossing directly over the north and south poles, and passing over the equator twice at between 120 and 180 degrees of longitude apart."]),
    "australianaviation_2019": dict(
        apa="Australian Aviation. (2019, July 16). Gulfstream G650ER smashes world circumnavigation record. "
            f"Retrieved {ACCESSED}, from https://australianaviation.com.au/2019/07/gulfstream-g650er-smashes-world-circumnavigation-record/",
        url="https://australianaviation.com.au/2019/07/gulfstream-g650er-smashes-world-circumnavigation-record/",
        fetched_from="https://australianaviation.com.au/2019/07/gulfstream-g650er-smashes-world-circumnavigation-record/",
        file="australianaviation_omo.html", type="contemporary (trade press)",
        excerpts=["The 46 hour, 39 minute and 38 second record for the 22,422nm journey eclipsed the old polar navigation record of 53 hours and 32 minutes",
                  "including the fastest time ever achieved flying from the North Pole to the South Pole of 23 hours and 30 minutes."]),
    "sps_2019": dict(
        apa="SP's Aviation. (n.d.). Coming full circle: Pole to pole in less than 48 hours. SP's BizAv India supplement. "
            f"Retrieved {ACCESSED}, from https://sps-aviation.com/bizavindiasupplement/story/?id=255",
        url="https://sps-aviation.com/bizavindiasupplement/story/?id=255",
        fetched_from="https://sps-aviation.com/bizavindiasupplement/story/?id=255",
        file="sps_aviation_omo.html", type="trade press (quotes the organiser's statement)",
        excerpts=["Having covered a total of 21,691 nautical miles (40,172 km), the flight completed the circumnavigation in 46 hours, 40 minutes and 22 seconds",
                  "the average speed over the course is calculated based on the Great Circle distance of our route which is 21,691 nautical miles (40,172 km).",
                  "However, real flight planned routes are never quite as direct as Great Circles and ours is currently 22,328 nautical miles (41,351 km)."]),
    "cnn_2018": dict(
        apa="Patterson, T. (2018, July 6). How Pan Am Flight 50 flew from pole to pole. CNN Travel. "
            f"Retrieved {ACCESSED}, from https://edition.cnn.com/travel/article/pole-to-pole-pan-am-flight-50/index.html",
        url="https://edition.cnn.com/travel/article/pole-to-pole-pan-am-flight-50/index.html",
        fetched_from="https://edition.cnn.com/travel/article/pole-to-pole-pan-am-flight-50/index.html",
        file="cnn_2018_pole_to_pole_panam50.html", type="secondary (retrospective, passenger account)",
        excerpts=["Total time: 54 hours, seven minutes and 12 seconds. The record-setting average speed, according to the Fédération Aéronautique Internationale: 487 mph (784 km/hr).",
                  "The first pole-to-pole circumnavigation flight took place in 1965 by a modified Flying Tiger Line Boeing 707-349C"]),
    "aussieairliners": dict(
        apa=f"Aussie Airliners. (n.d.). N533PA Boeing 747SP-21. Retrieved {ACCESSED}, from https://www.aussieairliners.org/b-747sp/21025-273/n533pa.html",
        url="https://www.aussieairliners.org/b-747sp/21025-273/n533pa.html",
        fetched_from="https://www.aussieairliners.org/b-747sp/21025-273/n533pa.html",
        file="aussieairliners_n533pa.html", type="secondary (airframe history)",
        excerpts=["On October 28, 1977 'Clipper New Horizons' departed San Francisco for London via the North Pole",
                  "The last sector was Auckland - San Francisco where it landed on October 30th. The elapsed time was 54 hours, 7 minutes and 12 seconds",
                  "'Clipper New Horizons' had flown the 26,230 mile route in the actual flying time of 48 hours 3 minutes establishing six world records in the process."]),
    "jpb_panam": dict(
        apa="JPB Trans Consulting. (n.d.). The Pan Am series, Part XII: The Boeing 747SP. "
            f"Retrieved {ACCESSED}, from https://jpbtransconsulting.com/tag/pole-to-pole-round-the-world/",
        url="https://jpbtransconsulting.com/tag/pole-to-pole-round-the-world/",
        fetched_from="https://jpbtransconsulting.com/tag/pole-to-pole-round-the-world/",
        file="jpbtransconsulting_panam747sp.html", type="secondary (Pan Am history series)",
        excerpts=["The flight took 54 hours, 7 minutes and 12 seconds and covered 26,706 miles."]),
    "thisdayinaviation": dict(
        apa=f"This Day in Aviation. (n.d.). N533PA [Tag archive]. Retrieved {ACCESSED}, from https://www.thisdayinaviation.com/tag/n533pa/",
        url="https://www.thisdayinaviation.com/tag/n533pa/", fetched_from="https://www.thisdayinaviation.com/tag/n533pa/",
        file="thisdayinaviation_tag_n533pa.html", type="secondary (aviation history)",
        excerpts=["In 1977, Captain Mullikin flew the same 747SP on another circumnavigation, 29-31 October 1977, but this time it crossed both the North and South Poles.",
                  "set 7 world records on that flight, with a total flight time of 54 hours, 7 minutes, 12 seconds."]),
    "airways_2024": dict(
        apa="Villamizar, H. (2024, October 28). 10/28/1977: Pan Am begins its polar flight around the world. Airways Magazine. "
            f"Retrieved {ACCESSED}, from https://airwaysmag.com/new-post/pan-am-polar-flight-around-the-world",
        url="https://airwaysmag.com/new-post/pan-am-polar-flight-around-the-world",
        fetched_from="https://airwaysmag.com/new-post/pan-am-polar-flight-around-the-world",
        file="airwaysmag_panam_polar_flight.html", type="secondary (retrospective)",
        excerpts=["The aircraft departed San Francisco International Airport (SFO), crossed the North Pole and stopped in London. It then continued to Cape Town, flew over the South Pole to Auckland, and returned to San Francisco."]),
    "ourairports": dict(
        apa=f"Megginson, D., & OurAirports contributors. (2026). airports.csv [Data set, public domain]. OurAirports. Retrieved {ACCESSED}, "
            "from https://davidmegginson.github.io/ourairports-data/airports.csv",
        url="https://davidmegginson.github.io/ourairports-data/airports.csv",
        fetched_from="https://davidmegginson.github.io/ourairports-data/airports.csv",
        file="ourairports_airports.csv", type="data (airport coordinates)", excerpts=[]),
}

missing_excerpts = []
for k, s in SOURCES.items():
    if not s["file"].endswith(".html"):
        continue
    t = page_text(s["file"])
    for e in s["excerpts"]:
        if norm(e) not in t:
            missing_excerpts.append((k, e))
if missing_excerpts:
    for k, e in missing_excerpts:
        print("EXCERPT NOT FOUND", k, e[:120])
    sys.exit(1)


def q(key, text):
    """A sourced value: key + exact excerpt (checked above)."""
    assert any(norm(text) in norm(e) for e in SOURCES[key]["excerpts"]), (key, text)
    return dict(source=key, quote=text)


# ---------------- coordinates ---------------------------------------------------------------------------------------
AP = {}
with open(RAW / "ourairports_airports.csv", newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        if r["ident"] in ("KSFO", "EGLL", "FACT", "NZAA", "KTTS", "UACC", "FIMP", "SCCI"):
            AP[r["ident"]] = dict(ident=r["ident"], iata=r["iata_code"] or r["local_code"], name=r["name"],
                                  lat=float(r["latitude_deg"]), lon=float(r["longitude_deg"]))
AP["NP"] = dict(ident="NP", iata="", name="Geographic North Pole", lat=90.0, lon=0.0)
AP["SP"] = dict(ident="SP", iata="", name="Geographic South Pole", lat=-90.0, lon=0.0)


def ll(k):
    return AP[k]["lat"], AP[k]["lon"]


def geod_km(a, b):
    (la1, lo1), (la2, lo2) = ll(a), ll(b)
    if abs(la2) == 90:
        lo2 = lo1
    if abs(la1) == 90:
        lo1 = lo2
    return G.inv(lo1, la1, lo2, la2)[2] / 1000.0


def sheet_km(a, b):
    x1, y1 = proj(*ll(a)); x2, y2 = proj(*ll(b))
    return float(np.hypot(x2 - x1, y2 - y1))


def track(a, b, n=720):
    (la1, lo1), (la2, lo2) = ll(a), ll(b)
    if abs(la2) == 90:
        lo2 = lo1
    if abs(la1) == 90:
        lo1 = lo2
    pts = G.npts(lo1, la1, lo2, la2, n)
    return [(la1, lo1)] + [(p[1], p[0]) for p in pts] + [(la2, lo2)]


def eq_cross(points):
    out = []
    for (a1, o1), (a2, o2) in zip(points[:-1], points[1:]):
        if a1 == 0 or (a1 > 0) != (a2 > 0):
            d = o2 - o1
            if d > 180: d -= 360
            if d < -180: d += 360
            f = a1 / (a1 - a2) if a1 != a2 else 0
            out.append(round(((o1 + f * d + 180) % 360) - 180, 2))
    return out


def in_zone(lon):
    return abs(lon) >= 90   # Pacific side, between 90 E and 90 W through 180


def hms(h, m=0, s=0):
    return h + m / 60 + s / 3600


# ---------------- flights -------------------------------------------------------------------------------------------
PANAM = dict(
    name="Pan Am Flight 50, Boeing 747SP-21 N533PA 'Clipper New Horizons'",
    dates="28-30 October 1977 (FAI record 3796 date 28 Oct 1977; thisdayinaviation gives 29-31 October 1977)",
    legs=[
        dict(id="PA1", frm="KSFO", to="EGLL", via="NP", fai=[("fai_16236", 898.26, "Performance 898,26 km/h")],
             time=None, dist=None),
        dict(id="PA2", frm="EGLL", to="FACT", via=None, fai=[("fai_1280", 873.10, "Performance 873,10 km/h")],
             time=None, dist=None),
        dict(id="PA3", frm="FACT", to="NZAA", via="SP", fai=[("fai_16237", 860.09, "Performance 860,09 km/h")],
             time=None, dist=None),
        dict(id="PA4", frm="NZAA", to="KSFO", via=None, fai=[("fai_5608", 907.69, "Performance 907,69 km/h")],
             time=None, dist=None),
    ],
    total_time=[dict(hours=hms(54, 7, 12), **q("cnn_2018", "Total time: 54 hours, seven minutes and 12 seconds.")),
                dict(hours=hms(54, 7, 12), **q("aussieairliners", "The elapsed time was 54 hours, 7 minutes and 12 seconds")),
                dict(hours=hms(54, 7, 12), **q("thisdayinaviation", "with a total flight time of 54 hours, 7 minutes, 12 seconds.")),
                dict(hours=hms(54, 7), **q("omo_press", "in 54 hours and 7 minutes, at an average speed of 423 knots (or 486 mph or 783 km/h)."))],
    flying_time=[dict(hours=hms(48, 3), **q("aussieairliners", "in the actual flying time of 48 hours 3 minutes"))],
    total_distance=[dict(km=26230 * MI, value="26,230 statute miles", **q("aussieairliners", "had flown the 26,230 mile route")),
                    dict(km=26706 * MI, value="26,706 statute miles", **q("jpb_panam", "covered 26,706 miles."))],
    fai_main=dict(record=3796, kmh=784.31, **q("fai_3796", "Speed around the world over both the Earth's poles Performance 784,31 km/h Date 28 Oct 1977")),
    sub_courses=[("NP", "SP", ["EGLL", "FACT"], "fai_3797", 732.77, "Performance 732,77 km/h", None)],
)
OMO = dict(
    name="One More Orbit, Gulfstream G650ER A7-CGD (Qatar Executive)",
    dates="9-11 July 2019 (departed 09:32 EDT 9 July, landed 12:12:23 UTC 11 July)",
    legs=[
        dict(id="OMO1", frm="KTTS", to="UACC", via="NP", fai=[("fai_18992", 879.0, "Performance 879,0 km/h")],
             time=dict(hours=hms(12, 12), **q("collectspace_2019", "KSC to North Pole to Nur-Sultan was 12 hours, 12 minutes")), dist=None),
        dict(id="OMO2", frm="UACC", to="FIMP", via=None, fai=[("fai_18996", 923.97, "Performance 923,97 km/h")],
             time=dict(hours=hms(8, 41), note="source says 'over 8 hours, 41 minutes'",
                       **q("omo_press", "Nursultan to Mauritius (fastest sector at an average speed of 574 mph, over 8 hours, 41 minutes)")),
             dist=None, other_speed=dict(kmh=574 * MI, **q("omo_press", "average speed of 574 mph"))),
        dict(id="OMO3", frm="FIMP", to="SCCI", via="SP", fai=[("fai_18999", 785.29, "Performance 785,29 km/h")],
             time=None, dist=None),
        dict(id="OMO4", frm="SCCI", to="KTTS", via=None, fai=[("fai_19002", 900.41, "Performance 900,41 km/h")],
             time=None, dist=None),
    ],
    total_time=[dict(hours=hms(46, 39, 38), **q("omo_press", "The mission's record flight time is 46 hours, 39 minutes and 38 seconds.")),
                dict(hours=hms(46, 39, 38), **q("fai_news_2019", "took 46 hours, 39 minutes and 38 seconds.")),
                dict(hours=hms(46, 39, 38), **q("ain_2019", "accomplishing the flight in 46 hours, 39 minutes, and 38 seconds.")),
                dict(hours=hms(46, 39, 38), **q("avweb_2019", "they completed the 22,422-NM trip in 46 hours 39 minutes and 38 seconds")),
                dict(hours=hms(46, 40, 22), **q("omo_home", "The fastest circumnavigation of Earth via both the geographic poles by aeroplane is 46 hrs 40 mins 22 secs")),
                dict(hours=hms(46, 40, 22), **q("omo_wayback_2019", "Final Flight Time: 46:40:22")),
                dict(hours=hms(46, 40, 22), **q("sps_2019", "the flight completed the circumnavigation in 46 hours, 40 minutes and 22 seconds"))],
    total_distance=[dict(km=40172, value="40,172 km; 21,691 nm (great circle)",
                         **q("sps_2019", "the average speed over the course is calculated based on the Great Circle distance of our route which is 21,691 nautical miles (40,172 km).")),
                    dict(km=40172, value="21,691 nm", **q("ain_2019", "The Qatar Executive G650ER covered the 21,691 nm route in 46 hours and 40 minutes")),
                    dict(km=40172, value="24,962 miles (40,172 km)", **q("omo_press", "The total distance covered was 24,962 miles (or 40,172 km).")),
                    dict(km=22422 * NM, value="22,422 NM (stated with 40,172 km; 22,422 nm = 41,526 km)",
                         **q("omo_stats", "Total Distance Traveled: 22 422 NM (40 172 KM)")),
                    dict(km=41351, value="22,328 nm (41,351 km), flight-planned route before departure",
                         **q("sps_2019", "ours is currently 22,328 nautical miles (41,351 km)."))],
    fai_main=dict(record=18990, kmh=860.73, **q("fai_18990", "Speed around the world over both the Earth's poles Performance 860,73 km/h Date 11 Jul 2019 Course / Location Titusville, FL (USA)")),
    sub_courses=[
        ("KTTS", "NP", [], "fai_18991", 894.58, "Performance 894,58 km/h", None),
        ("NP", "UACC", [], "fai_18993", 942.58, "Performance 942,58 km/h", None),
        ("NP", "FIMP", ["UACC"], "fai_18994", 872.94, "Performance 872,94 km/h", None),
        ("NP", "SP", ["UACC", "FIMP"], "fai_18995", 851.15, "Performance 851,15 km/h",
         dict(hours=hms(23, 30), **q("omo_press", "including the fastest time ever achieved from the North Pole to South Pole, which took 23 hours and 30 minutes."))),
        ("UACC", "SP", ["FIMP"], "fai_18997", 862.84, "Performance 862,84 km/h", None),
        ("FIMP", "SP", [], "fai_18998", 890.25, "Performance 890,25 km/h", None),
        ("SP", "SCCI", [], "fai_19000", 885.90, "Performance 885,90 km/h", None),
        ("SP", "KTTS", ["SCCI"], "fai_19001", 847.96, "Performance 847,96 km/h", None),
    ],
)


def path_pts(seq):
    pts = []
    for a, b in zip(seq[:-1], seq[1:]):
        pts += track(a, b)
    return pts


def path_km(seq, fn):
    return sum(fn(a, b) for a, b in zip(seq[:-1], seq[1:]))


def build(F):
    legs = []
    for L in F["legs"]:
        seq = [L["frm"]] + ([L["via"]] if L["via"] else []) + [L["to"]]
        g = path_km(seq, geod_km); s = path_km(seq, sheet_km)
        cross = eq_cross(path_pts(seq))
        fid, fkmh, ftxt = L["fai"][0]
        row = dict(
            id=L["id"], frm=AP[L["frm"]], to=AP[L["to"]], via=L["via"],
            sourced_time=L["time"] if L["time"] else dict(hours=None, status="missing: no fetched source gives this leg time"),
            sourced_distance=L["dist"] if L["dist"] else dict(km=None, status="missing: no fetched source gives this leg distance"),
            fai_leg_speed=dict(kmh=fkmh, record=int(fid.split("_")[1]), **q(fid, ftxt)),
            geodesic_km=round(g, 1), sheet_km=round(s, 1), sheet_over_geodesic=round(s / g, 3),
            equator_crossing_lon=cross, in_zone=any(in_zone(c) for c in cross),
            implied_time_h_from_fai_speed=round(g / fkmh, 3),
            sheet_speed_at_fai_implied_time_kmh=round(s / (g / fkmh), 1),
        )
        if L.get("other_speed"):
            row["other_sourced_speed"] = dict(kmh=round(L["other_speed"]["kmh"], 1), source=L["other_speed"]["source"],
                                              quote=L["other_speed"]["quote"])
        if L["time"]:
            h = L["time"]["hours"]
            row["speed_geodesic_over_sourced_time_kmh"] = round(g / h, 1)
            row["speed_sheet_over_sourced_time_kmh"] = round(s / h, 1)
        legs.append(row)
    route = [F["legs"][0]["frm"]]
    for L in F["legs"]:
        route += ([L["via"]] if L["via"] else []) + [L["to"]]
    g_tot = sum(r["geodesic_km"] for r in legs); s_tot = sum(r["sheet_km"] for r in legs)
    totals = dict(route=route, geodesic_km=round(g_tot, 1), sheet_km=round(s_tot, 1),
                  sourced_total_time=F["total_time"], sourced_total_distance=F["total_distance"],
                  fai_record=F["fai_main"],
                  fai_speed_times_total_time_km=round(F["fai_main"]["kmh"] * F["total_time"][0]["hours"], 1))
    xs_ = [c for r in legs for c in r["equator_crossing_lon"]]
    if len(xs_) == 2:
        d = abs(xs_[0] - xs_[1]) % 360
        totals["equator_crossings_lon"] = xs_
        totals["equator_crossings_separation_deg"] = round(min(d, 360 - d), 2)
    if F.get("flying_time"):
        totals["sourced_flying_time"] = F["flying_time"]
    for t in sorted({round(x["hours"], 6) for x in F["total_time"]}):
        totals.setdefault("speeds_over_total_time", []).append(dict(
            hours=round(t, 4), geodesic_kmh=round(g_tot / t, 2), sheet_kmh=round(s_tot / t, 2),
            sourced_distance_kmh={x["value"]: round(x["km"] / t, 2) for x in F["total_distance"]}))
    subs = []
    for a, b, mid, fid, kmh, ftxt, tm in F["sub_courses"]:
        seq = [a] + mid + [b]
        g = path_km(seq, geod_km); s = path_km(seq, sheet_km)
        r = dict(course=f"{a}-{b}", via_stops=mid, fai_speed=dict(kmh=kmh, record=int(fid.split("_")[1]), **q(fid, ftxt)),
                 geodesic_km=round(g, 1), sheet_km=round(s, 1), implied_time_h_from_fai_speed=round(g / kmh, 3),
                 sheet_speed_at_fai_implied_time_kmh=round(s / (g / kmh), 1))
        if tm:
            r["sourced_time"] = tm
            r["speed_geodesic_over_sourced_time_kmh"] = round(g / tm["hours"], 1)
            r["speed_sheet_over_sourced_time_kmh"] = round(s / tm["hours"], 1)
        subs.append(r)
    return dict(name=F["name"], dates=F["dates"], legs=legs, totals=totals, fai_sub_course_records=subs,
                route_points=path_pts(route))


panam = build(PANAM); omo = build(OMO)
routes = {"panam50": panam.pop("route_points"), "omo": omo.pop("route_points")}

FAI_POLAR = []
for key, cat in (("fai_3796", 1), ("fai_15200", 1), ("fai_18990", 1), ("fai_15717", 1), ("fai_15837", 1), ("fai_2186", 1),
                 ("fai_2006", 1), ("fai_14671", 1), ("fai_17406", 1), ("fai_18103", 1),
                 ("fai_3797", 2), ("fai_17087", 2), ("fai_3798", 3), ("fai_17088", 3)):
    t = page_text(SOURCES[key]["file"])
    rid = key.split("_")[1]
    t = t[t.index(f"({rid}) Record "):]
    t = t[:t.index("FAI Global partners")]

    def fld(a, b):
        m = re.search(re.escape(a) + r" (.*?) " + re.escape(b), t)
        return m.group(1) if m else None
    FAI_POLAR.append(dict(
        record=int(key.split("_")[1]), source=key, status=fld("Status", "Zone"), sub_class=fld("Sub-Class", "Group") or fld("Sub-Class", "Category"),
        type_of_record=fld("Type of record", "Performance"), performance=fld("Performance", "Date"), date=fld("Date", "Course / Location"),
        course=fld("Course / Location", "Claimant"), claimant=fld("Claimant", "Crew") or fld("Claimant", "Type of engine"),
        crew=fld("Crew", "Type of engine"), aircraft=fld("Aircraft", "Aircraft manufacturer"),
        engine=fld("Type of engine", "Aircraft"),
        manufacturer=fld("Aircraft manufacturer", "Aircraft engine manufacturer")))

pole_xy = dict(north=[round(float(v), 1) for v in proj(90, 0)], south=[round(float(v), 1) for v in proj(-90, 0)],
               note="presenter_proj returns the same point for every longitude at lat +90 and at lat -90")

out = dict(
    description="Claim 4: flights over both geographic poles. Per-leg sourced figures (quoted, with source keys), WGS84 geodesic "
                "distance, presenter's sheet distance, speeds, equator crossings. Sourced values carry the exact quoted text; "
                "values not found in any fetched source are marked missing.",
    method=dict(
        geodesic="pyproj.Geod(ellps='WGS84').inv; a leg via a pole is the sum of the geodesic to the pole point and the geodesic from it",
        sheet="doris_sim/scripts/presenter_proj.py proj(lat, lon) -> (x, y) km; straight line between projected end points; "
              "a leg via a pole is the sum through the projected pole point",
        pole_points_on_sheet_km=pole_xy,
        equator_crossing="longitude where the sampled geodesic (pyproj Geod.npts, 720 points per geodesic) changes sign in latitude",
        in_zone="equator crossing at |lon| >= 90 (Pacific, between 90 E and 90 W through 180)",
        implied_time="geodesic km / FAI leg speed; a derived value, not a sourced time",
        coordinates="OurAirports airports.csv (KSFO, EGLL, FACT, NZAA, KTTS, UACC, FIMP, SCCI); poles at +/-90",
        units=f"1 statute mile = {MI} km; 1 nautical mile = {NM} km"),
    airports=AP,
    flights=dict(panam50=panam, omo=omo),
    fai_polar_records=FAI_POLAR,
    fai_category_counts=q("fai_list_376", "Speed around the world over both the Earth's poles (10)"),
    fai_route_rule=q("avweb_2019", "The requirements for the record included starting and finishing at the same point on the earth, crossing directly over the north and south poles, and passing over the equator twice at between 120 and 180 degrees of longitude apart."),
    disagreements=[
        "Pan Am 50 dates: 28-30 October 1977 (aussieairliners, airways_2024, FAI 3796 date 28 Oct 1977) and 29-31 October 1977 (thisdayinaviation).",
        "Pan Am 50 total distance: 26,230 statute miles (aussieairliners) and 26,706 statute miles (jpb_panam).",
        "Pan Am 50 total time: 54 h 7 min 12 s (cnn_2018, aussieairliners, thisdayinaviation); 54 h 7 min (omo_press, citing Guinness).",
        "One More Orbit total time: 46 h 39 min 38 s (omo_press 11 Jul 2019, fai_news_2019, ain_2019, avweb_2019, australianaviation_2019) "
        "and 46 h 40 min 22 s (omo_home quoting Guinness, omo_wayback_2019, sps_2019).",
        "One More Orbit total distance: 21,691 nm = 40,172 km (sps_2019, ain_2019, omo_press) and '22,422 NM (40,172 KM)' (omo_home, omo_stats, "
        "omo_wayback_2019, avweb_2019, australianaviation_2019); 22,422 nm is 41,526 km.",
        "Previous record (Ojjeh 2008) elapsed time: 49 h 36 min (fai_news_2019), 52 h 32 min (omo_press, sps_2019), 52 h 31 min 48 s (omo_home), "
        "53 h 32 min (australianaviation_2019).",
    ],
    missing=[
        "Pan Am 50 leg times (SFO-NP-LHR, LHR-CPT, CPT-SP-AKL, AKL-SFO): not in any fetched source.",
        "Pan Am 50 leg distances: not in any fetched source.",
        "One More Orbit leg times for Mauritius-SP-Punta Arenas and Punta Arenas-Kennedy: not in any fetched source.",
        "One More Orbit leg distances: not in any fetched source.",
        "FAI record pages give speeds only (no times or distances) for the per-leg recognised-course records.",
    ],
)
OUT_JSON.write_text(json.dumps(out, indent=1, ensure_ascii=False))
OUT_SRC.write_text(json.dumps({k: dict(apa=v["apa"], url=v["url"], fetched_from=v["fetched_from"], accessed=ACCESSED,
                                       saved_as="data/raw/c4/" + v["file"], type=v["type"], excerpts=v["excerpts"])
                               for k, v in SOURCES.items()}, indent=1, ensure_ascii=False))

# ---------------- figure 1: routes on two polar orthographic hemispheres -------------------------------------------
land = json.loads(LAND_JS.read_text().split("=", 1)[1].strip().rstrip(";"))


def ortho(lat, lon, lat0):
    la, lo = np.radians(lat), np.radians(lon)
    s = 1 if lat0 > 0 else -1
    x = np.cos(la) * np.sin(lo)
    y = -s * np.cos(la) * np.cos(lo)
    vis = s * np.asarray(lat) >= 0
    return x, y, vis


def draw_line(ax, lat, lon, lat0, **kw):
    lat = np.asarray(lat); lon = np.asarray(lon)
    x, y, v = ortho(lat, lon, lat0)
    x = np.where(v, x, np.nan); y = np.where(v, y, np.nan)
    ax.plot(x, y, **kw)


COL = {"panam50": "#1f5fbf", "omo": "#c2410c"}
LAB = {"panam50": "Pan Am Flight 50 (1977)", "omo": "One More Orbit (2019)"}
fig, axs = plt.subplots(1, 2, figsize=(18, 9.3), dpi=100, facecolor="white")
for ax, lat0, title in ((axs[0], 90, "Northern hemisphere, centred on the North Pole"),
                        (axs[1], -90, "Southern hemisphere, centred on the South Pole")):
    ax.set_facecolor("white"); ax.set_aspect("equal"); ax.axis("off")
    th = np.linspace(0, 2 * np.pi, 400)
    ax.plot(np.cos(th), np.sin(th), color="#191919", lw=1.2)
    for poly in land:
        p = np.array(poly)
        draw_line(ax, p[:, 1], p[:, 0], lat0, color="#9a9a9a", lw=0.5)
    for la in (30, 60):
        lo = np.linspace(-180, 180, 361)
        draw_line(ax, np.full_like(lo, la if lat0 > 0 else -la), lo, lat0, color="#d0d0d0", lw=0.6)
    for lo in range(-180, 180, 30):
        la = np.linspace(0, 90, 50) * (1 if lat0 > 0 else -1)
        draw_line(ax, la, np.full_like(la, lo), lat0, color="#d0d0d0", lw=0.6)
        x, y, _ = ortho(0, lo, lat0)
        ax.text(1.06 * x, 1.06 * y, f"{abs(lo)}°{'E' if lo > 0 else ('W' if lo < 0 else '')}" if lo not in (0, -180) else ("0°" if lo == 0 else "180°"),
                ha="center", va="center", fontsize=9, color="#555555")
    ax.text(0, -1.17, "outer circle: equator", ha="center", fontsize=10, color="#191919")
    ax.plot(0, 0, marker="+", ms=14, color="#191919", mew=2)
    ax.text(0.03, 0.03, "North Pole" if lat0 > 0 else "South Pole", fontsize=11, color="#191919")
    for k, pts in routes.items():
        p = np.array(pts)
        draw_line(ax, p[:, 0], p[:, 1], lat0, color=COL[k], lw=2.4, label=LAB[k])
    for code, a in AP.items():
        if code in ("NP", "SP"):
            continue
        x, y, v = ortho(a["lat"], a["lon"], lat0)
        if v:
            ax.plot(x, y, "o", color="#191919", ms=5, zorder=5)
            dx = -0.11 if code == "FIMP" else 0.025
            ax.text(x + dx, y + 0.03, a["iata"], fontsize=11, color="#191919", zorder=6)
    for k, F in (("panam50", panam), ("omo", omo)):
        for L in F["legs"]:
            seq = [L["frm"]["ident"]] + ([L["via"]] if L["via"] else []) + [L["to"]["ident"]]
            segs = [[(a, o) for a, o in track(s1, s2) if (a >= 0) == (lat0 > 0)] for s1, s2 in zip(seq[:-1], seq[1:])]
            vis = max(segs, key=len)
            if len(vis) < 40:
                continue
            a, o = vis[len(vis) // 2]
            x, y, _ = ortho(a, o, lat0)
            ax.text(x, y, L["id"], fontsize=10, color=COL[k], fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec=COL[k], lw=0.8), zorder=7)
    ax.set_title(title, fontsize=14, color="#191919")
    ax.set_xlim(-1.25, 1.25); ax.set_ylim(-1.25, 1.25)
axs[0].legend(loc="lower left", fontsize=11, frameon=False, bbox_to_anchor=(-0.02, -0.04))
fig.suptitle("Routes over both geographic poles: geodesics between the airports and through each pole", fontsize=16, color="#191919")
fig.text(0.5, 0.012, "PA1 SFO-North Pole-LHR, PA2 LHR-CPT, PA3 CPT-South Pole-AKL, PA4 AKL-SFO\n"
         "OMO1 TTS (Kennedy)-North Pole-NQZ (Nur-Sultan), OMO2 NQZ-MRU (Mauritius), OMO3 MRU-South Pole-PUQ (Punta Arenas), OMO4 PUQ-TTS\n"
         "Orthographic views, WGS84 geodesics (pyproj).", ha="center", fontsize=10, color="#333333")
fig.subplots_adjust(left=0.02, right=0.98, top=0.9, bottom=0.09, wspace=0.05)
fig.savefig(FIG_ROUTES, dpi=100, facecolor="white"); plt.close(fig)

# ---------------- figure 2: per-leg speeds ---------------------------------------------------------------------------
rows = []
for k, F in (("panam50", panam), ("omo", omo)):
    for L in F["legs"]:
        sourced = L["sourced_time"]["hours"] is not None
        rows.append((L["id"], k, L["fai_leg_speed"]["kmh"],
                     L.get("speed_geodesic_over_sourced_time_kmh"), L.get("speed_sheet_over_sourced_time_kmh"),
                     L["sheet_speed_at_fai_implied_time_kmh"], sourced, L["in_zone"]))
fig, ax = plt.subplots(figsize=(18, 8), dpi=100, facecolor="white")
xs = np.arange(len(rows)); w = 0.26
for i, (lid, k, fkmh, gs, ss, s_imp, sourced, zone) in enumerate(rows):
    ax.bar(i - w, fkmh, w, color="#5a8fd8" if k == "panam50" else "#f08a4b", edgecolor="#191919", lw=0.6)
    if sourced:
        ax.bar(i, gs, w, color="#2e7d32", edgecolor="#191919", lw=0.6)
        ax.bar(i + w, ss, w, color="#8e24aa", edgecolor="#191919", lw=0.6)
        ax.text(i + w, ss + 40, f"{ss:.0f}", ha="center", fontsize=9, color="#191919")
        ax.text(i, gs + 40, f"{gs:.0f}", ha="center", fontsize=9, color="#191919")
    else:
        ax.bar(i + w, s_imp, w, color="white", edgecolor="#8e24aa", hatch="///", lw=1.0)
        ax.text(i + w, s_imp + 40, f"{s_imp:.0f}", ha="center", fontsize=9, color="#191919")
        ax.text(i, 40, "no\nsourced\nleg\ntime", ha="center", fontsize=8, color="#555555")
    ax.text(i - w, fkmh + 40, f"{fkmh:.0f}", ha="center", fontsize=9, color="#191919")
    if zone:
        ax.text(i, -260, "crosses equator\nin 90E-90W Pacific zone", ha="center", fontsize=8, color="#b00020")
ax.set_xticks(xs); ax.set_xticklabels([f"{r[0]}\n{panam['legs'][int(r[0][2:]) - 1]['frm']['iata'] + '-' + panam['legs'][int(r[0][2:]) - 1]['to']['iata'] if r[1] == 'panam50' else omo['legs'][int(r[0][3:]) - 1]['frm']['iata'] + '-' + omo['legs'][int(r[0][3:]) - 1]['to']['iata']}" for r in rows], fontsize=11)
ax.set_ylabel("km/h", fontsize=12); ax.set_ylim(-320, max(max(r[5] for r in rows), max((r[4] or 0) for r in rows)) * 1.12)
ax.axhline(0, color="#191919", lw=0.8)
ax.grid(axis="y", color="#e3e3e3"); ax.set_axisbelow(True)
from matplotlib.patches import Patch  # noqa: E402
ax.legend(handles=[Patch(fc="#5a8fd8", ec="#191919", label="FAI ratified leg speed, Pan Am 50"),
                   Patch(fc="#f08a4b", ec="#191919", label="FAI ratified leg speed, One More Orbit"),
                   Patch(fc="#2e7d32", ec="#191919", label="WGS84 geodesic / sourced leg time"),
                   Patch(fc="#8e24aa", ec="#191919", label="sheet distance / sourced leg time"),
                   Patch(fc="white", ec="#8e24aa", hatch="///", label="sheet distance / (geodesic / FAI speed), no sourced leg time")],
          loc="upper left", fontsize=10, frameon=False, ncol=2)
ax.set_title("Per-leg speeds: FAI leg speed, geodesic and presenter's sheet distance over the leg time", fontsize=14, color="#191919")
for sp in ("top", "right"):
    ax.spines[sp].set_visible(False)
fig.tight_layout(); fig.savefig(FIG_SPEEDS, dpi=100, facecolor="white"); plt.close(fig)

for k, F in (("panam50", panam), ("omo", omo)):
    print(F["name"])
    for L in F["legs"]:
        print(f"  {L['id']:5s} {L['frm']['iata']}-{(L['via'] or '')}-{L['to']['iata']}: geod {L['geodesic_km']:9.1f} sheet {L['sheet_km']:9.1f} "
              f"FAI {L['fai_leg_speed']['kmh']} t_src {L['sourced_time']['hours']} implied_t {L['implied_time_h_from_fai_speed']} "
              f"v_geod {L.get('speed_geodesic_over_sourced_time_kmh')} v_sheet {L.get('speed_sheet_over_sourced_time_kmh')} "
              f"v_sheet_imp {L['sheet_speed_at_fai_implied_time_kmh']} eq {L['equator_crossing_lon']} zone {L['in_zone']}")
    print("  totals", json.dumps({k2: v for k2, v in F["totals"].items() if k2 in ("geodesic_km", "sheet_km", "fai_speed_times_total_time_km", "speeds_over_total_time")}))
    for s in F["fai_sub_course_records"]:
        print("  sub", s["course"], s["via_stops"], s["geodesic_km"], s["sheet_km"], s["fai_speed"]["kmh"], s["implied_time_h_from_fai_speed"],
              s.get("speed_geodesic_over_sourced_time_kmh"), s.get("speed_sheet_over_sourced_time_kmh"), s["sheet_speed_at_fai_implied_time_kmh"])
print("poles on sheet", pole_xy)
