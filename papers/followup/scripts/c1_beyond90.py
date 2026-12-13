"""Claim 1: every footage-gallery card whose site lies more than 90 deg east or west of the 0 deg meridian.
Longitudes: pool manifest and equator photo catalogue (as listed there), blind-test key, or an OpenStreetMap Nominatim
lookup saved in data/raw/c1 (Delicate Arch, Crater Lake, La Silla). Photos with only a country listed are placed by the
Natural Earth 1:110m country outline (all of the country lies on one side of 90 deg). Writes data/c1_beyond90.json."""
import csv, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); FU = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from gallery_load import load
G = load(); runs, facts, region = G["runs"], G["facts"], G["region"]
TL = os.path.expanduser("~/Videos/time_laps")
man = {os.path.splitext(os.path.basename(r["file"]))[0]: r for r in csv.DictReader(open(f"{TL}/pool/manifest.csv"))}
cat = {os.path.splitext(r["file"])[0]: r for r in csv.DictReader(open(f"{TL}/equator/hq/catalog.csv"))}
blind = {r["id"]: r for r in csv.DictReader(open(f"{TL}/blind10/manifest_blind10.csv"))}
key = {r[0]: r for r in csv.reader(open(f"{TL}/blind10/final_answer_key.csv"))}
RAW = os.path.join(FU, "data", "raw", "c1")
nom = lambda f: (lambda j: (float(j[0]["lat"]), float(j[0]["lon"]), j[0]["display_name"]))(json.load(open(os.path.join(RAW, f))))
NOM = {"ARCHES_203_1110": "nominatim_Delicate_Arch__Utah_.json", "CraterLake_Brummel_2020": "nominatim_Crater_Lake__Oregon_.json",
       "ESO4K": "nominatim_La_Silla_Observatory_.json"}
NE = json.load(open(os.path.join(RAW, "ne_110m_admin_0_countries.geojson")))


def country_lon_range(name):
    for f in NE["features"]:
        if f["properties"]["NAME"] == name:
            g = f["geometry"]; polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
            lons = [p[0] for poly in polys for ring in poly for p in ring]
            return min(lons), max(lons)


out = []
for clip, r in sorted(runs.items()):
    lon, src = None, None
    if clip in man and man[clip]["lon"]:
        lon, src = float(man[clip]["lon"]), "pool manifest (coordinate source: " + man[clip]["coord_source_url"] + ")"
    elif clip in cat and cat[clip]["lon"]:
        lon, src = float(cat[clip]["lon"]), "equator photo catalogue (" + cat[clip]["lat_source"] + ")"
    elif clip.split("_")[0] in blind:
        b = blind[clip.split("_")[0]]; lon, src = float(b["lon"]), "blind-test key (" + b["coord_source_url"] + ")"
    elif clip in key:
        lon, src = float(key[clip][4]), "blind-test key (" + key[clip][5] + ")"
    elif clip in NOM:
        la, lon, dn = nom(NOM[clip]); src = "OpenStreetMap Nominatim: " + dn
    elif clip in cat and "latunknown" in clip:
        country = cat[clip]["country"]; lo, hi = country_lon_range(country)
        src = f"country only; Natural Earth outline of {country} spans {lo:.1f} to {hi:.1f} deg"
        lon = (lo, hi)
    f = facts(r)
    rec = dict(clip=clip, display=r["display"], group=r["group"].split(" (")[0], site=r.get("site"), listed_lat=r.get("lat"),
               lon=lon, lon_source=src, verdict=r.get("verdict"), lat_from_stars=f.get("lat"), lat_sd=f.get("lat_sd"),
               lat_not_measurable=f.get("lat_nm"), kind=f.get("kind"), lens=f.get("lens"),
               slope=f.get("slope"), rot=f.get("rot"), pole_name=f.get("pole_name"), credit=(cat.get(clip) or {}).get("author") or (man.get(clip) or {}).get("source") or r.get("src"),
               license=(cat.get(clip) or {}).get("license") or (man.get(clip) or {}).get("license") or (blind.get(clip.split("_")[0]) or {}).get("license_terms") or r.get("lic"),
               source_url=(cat.get(clip) or {}).get("source_url") or (man.get(clip) or {}).get("coord_source_url"))
    out.append(rec)

def beyond(l):
    if l is None:
        return None
    if isinstance(l, tuple):
        return True if (min(l) > 90 or max(l) < -90) else None
    return abs(l) > 90
for o in out:
    o["beyond90"] = beyond(o["lon"])
    if isinstance(o["lon"], tuple):
        o["lon"] = list(o["lon"])
sel = [o for o in out if o["beyond90"]]
nolon = [o["clip"] for o in out if o["beyond90"] is None]
res = dict(n_cards=len(out), n_beyond90=len(sel), no_longitude=nolon, cards=sel)
json.dump(res, open(os.path.join(FU, "data", "c1_beyond90.json"), "w"), indent=1, default=str)
print(len(out), "cards;", len(sel), "beyond 90 deg; no longitude:", nolon)
for o in sel:
    v = (o["verdict"] or "")[:60]
    print(f"{o['clip'][:48]:48s} {str(o['lon'])[:14]:>14s} lat {o['listed_lat']} stars {o['lat_from_stars']} | {v}")


# ---------------------------------------------------------------- summary by site and verdict
def vcat(v):
    v = v or ""
    if v.startswith("The trails measure like the fixed sky"):
        return "fixed"
    if v.startswith("The trail slope is closer to the fixed sky"):
        return "closer_fixed"
    if v.startswith("The trail slope is closer to the drifting sky"):
        return "closer_drift"
    return "no_verdict"


SITE = [("Maunakea, Hawaii", lambda c: "MaunaKea" in c or "GEMINI-N" in c), ("Mauna Loa, Hawaii (ATLAS)", lambda c: c == "blind14"),
        ("Haleakala, Maui (ATLAS)", lambda c: c == "blind05"), ("Oahu, Hawaii", lambda c: "Oahu" in c),
        ("Eagle River, Alaska", lambda c: "ASK046" in c), ("Greendale, New Zealand", lambda c: "ASK056" in c),
        ("Christchurch, New Zealand", lambda c: "ASK070" in c), ("Newberg, Oregon", lambda c: c == "blind07"),
        ("Crater Lake, Oregon", lambda c: "CraterLake" in c), ("Lockwood Valley, California", lambda c: "LOCKWOOD" in c),
        ("Delicate Arch, Utah", lambda c: "ARCHES" in c), ("VERITAS, Arizona", lambda c: "VERITAS" in c),
        ("Kitt Peak, Arizona", lambda c: "KPNO" in c), ("Cuchara, Colorado", lambda c: "ASK092" in c),
        ("Black Forest, Colorado", lambda c: "ASK077" in c), ("Golden, Colorado", lambda c: c == "S31_try2"),
        ("Lincoln, Nebraska", lambda c: "ASK084" in c), ("Indonesia", lambda c: "Indonesia" in c),
        ("Thailand", lambda c: "Thailand" in c), ("Malaysia", lambda c: "Malaysia" in c), ("Philippines", lambda c: "Philippines" in c)]
summ = []
for name, f in SITE:
    cs = [o for o in sel if f(o["clip"])]
    if not cs:
        continue
    lons = [o["lon"] for o in cs]
    lats = [o["lat_from_stars"] for o in cs if o["lat_from_stars"] is not None]
    k = {c: sum(vcat(o["verdict"]) == c for o in cs) for c in ("fixed", "closer_fixed", "closer_drift", "no_verdict")}
    summ.append(dict(site=name, n=len(cs), lon=lons[0], listed_lat=cs[0]["listed_lat"], lat_from_stars=lats, **k,
                     clips=[o["clip"] for o in cs]))
assert sum(s["n"] for s in summ) == len(sel), (sum(s["n"] for s in summ), len(sel))
res["by_site"] = summ
res["totals"] = {c: sum(s[c] for s in summ) for c in ("fixed", "closer_fixed", "closer_drift", "no_verdict")}
json.dump(res, open(os.path.join(FU, "data", "c1_beyond90.json"), "w"), indent=1, default=str)
for s in summ:
    print(s["site"], s["n"], s["lon"], s["fixed"], s["closer_fixed"], s["closer_drift"], s["no_verdict"], [round(x, 2) for x in s["lat_from_stars"]])
print(res["totals"])
