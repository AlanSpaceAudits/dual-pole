"""Claim 5: measured links across the equator in the presenter's named zone (Tonga, French Polynesia, Jarvis, Kiribati), with
the distance on the presenter's sheet from the digitised grid (doris_sim/scripts/presenter_proj.py, proj(lat, lon) -> sheet km).
Globe distances: WGS84 geodesic for survey stations (NGL baselines.csv); sphere R = 6371 km elsewhere, as in the source tables.
Writes ../data/pairs.json."""
import csv, json, math, os, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); DOS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(DOS, "doris_sim", "scripts"))
from presenter_proj import proj
M = os.path.join(DOS, "measurements")
C_VAC = 299792.458


def sheet(a, b):
    p, q = proj(*a), proj(*b); return float(math.dist(p, q))


def gc(a, b):
    f1, f2, dl = map(math.radians, (a[0], b[0], b[1] - a[1]))
    return 6371.0 * math.acos(max(-1, min(1, math.sin(f1) * math.sin(f2) + math.cos(f1) * math.cos(f2) * math.cos(dl))))


out = {}
out["dateline"] = dict(globe_km=gc((1, 180), (-1, 180)), sheet_km=sheet((1, 180), (-1, 180)), globe_km_0=gc((1, 0), (-1, 0)), sheet_km_0=sheet((1, 0), (-1, 0)))
st = {r["code"]: r for r in csv.DictReader(open(f"{M}/gnss/stations.csv"))}
bl = {frozenset((r["a"], r["b"])): r for r in csv.DictReader(open(f"{M}/gnss/baselines.csv"))}
NORTH = ["KIRI", "KRTM", "MAJB"]; SOUTH = ["NAUR", "TUVA", "FTNA", "SAMO", "ASPA", "TONG", "NIUM", "CKIS", "THTI"]
gn = []
for a in NORTH:
    for b in SOUTH:
        r = bl.get(frozenset((a, b)))
        if not r:
            continue
        A, B = st[a], st[b]
        sk = sheet((float(A["lat"]), float(A["lon"])), (float(B["lat"]), float(B["lon"])))
        gn.append(dict(a=a, b=b, an=A["name"], bn=B["name"], geod=float(r["geodesic_wgs84_km"]), chord=float(r["chord_km"]), sheet=sk,
                       epoch_a=A["source_url"] if "(" in A["source_url"] else "", cross180=r["crosses_180_at_lat"]))
out["gnss"] = gn
J = (-0.3744, -159.9967)  # Jarvis Island (USGS GNIS / NOAA chart position, 0 22' S, 159 59' W)
out["jarvis"] = dict(lat=J[0], lon=J[1], nearest="KRTM", km_to_krtm=gc(J, (float(st["KRTM"]["lat"]), float(st["KRTM"]["lon"]))),
                     km_to_thti=gc(J, (float(st["THTI"]["lat"]), float(st["THTI"]["lon"]))))
# GPS Doppler segments across the equator near 180 (measured closest-approach times; sub-points from the broadcast orbit)
segs = json.load(open(f"{M}/gnss_doppler/segments.json"))
acr = []
for g in segs:
    if g["crosses_equator_near_180"]:
        sk = sheet(g["sub_from"], g["sub_to"])
        acr.append(dict(sat=g["sat"], a=g["from_station"], b=g["to_station"], dt=g["dt_s"], sig=g["sigma_dt_s"], globe_km=g["globe_km"], globe_kms=g["globe_kms"],
                        sheet_km=sk, sheet_kms=sk / g["dt_s"]))
out["gps_segments"] = sorted(acr, key=lambda g: -g["sheet_kms"])
allk = [g["globe_kms"] for g in segs]
out["gps_segments_all"] = dict(n=len(segs), med=sorted(allk)[len(allk) // 2])
# DORIS chains (measured TCAs; foot points from the element set)
ch = list(csv.DictReader(open(f"{M}/doppler/chain.csv")))
dor = []
for i, r in enumerate(ch):
    if not r["segment_from"]:
        continue
    p = ch[i - 1]
    a, b = (float(p["foot_lat"]), float(p["foot_lon"])), (float(r["foot_lat"]), float(r["foot_lon"]))
    sk = sheet(a, b); dtt = float(r["segment_dt_s"])
    dor.append(dict(chain=r["chain"], a=p["beacon"], an=p["beacon_name"], b=r["beacon"], bn=r["beacon_name"], dt=dtt, globe_km=float(r["globe_km"]),
                    globe_kms=float(r["ground_speed_kms"]), sheet_km=sk, sheet_kms=sk / dtt, cross=(a[0] > 0) != (b[0] > 0)))
out["doris"] = dor
# flights in the zone
zone = {"TRW", "INU", "CXI", "NAN", "SUV", "APW", "PPG", "TBU", "PPT", "FUN", "HNL", "MAJ"}
fl = []
for r in csv.DictReader(open(f"{M}/flights.csv")):
    if r["status"] != "operating" or r["from_iata"] not in zone or r["to_iata"] not in zone or not r["crosses_equator"].startswith("yes"):
        continue
    a, b = (float(r["from_lat"]), float(r["from_lon"])), (float(r["to_lat"]), float(r["to_lon"]))
    blk = float(r["fastest_block_min"]); sk = sheet(a, b)
    fl.append(dict(frm=r["from_iata"], to=r["to_iata"], fn=r["from_name"], tn=r["to_name"], airline=r["airline"], flights=r["flight_numbers"], block=blk,
                   globe_km=float(r["globe_km"]), globe_kmh=float(r["globe_km"]) / (blk / 60), sheet_km=sk, sheet_kmh=sk / (blk / 60), accessed=r["accessed"]))
out["flights"] = sorted(fl, key=lambda f: -f["sheet_kmh"])
# pings across the equator near 180
pg = []
for r in csv.DictReader(open(f"{M}/pings/pings_summary.csv")):
    if r["crosses_equator_near_180"] == "True" and r["target_site_ok"] == "True":
        a, b = (float(r["probe_lat"]), float(r["probe_lon"])), (float(r["target_lat"]), float(r["target_lon"]))
        rtt = float(r["rtt_min_ms"]); sk = sheet(a, b)
        pg.append(dict(probe=r["probe_city"], target=r["target_site"], net=r["target_network"], rtt=rtt, globe_km=float(r["globe_km"]), dmax_vac=rtt / 2 / 1000 * C_VAC,
                       sheet_km=sk, need_ms=2 * sk / C_VAC * 1000, sat=r["satellite_like"]))
out["pings"] = sorted(pg, key=lambda p: p["rtt"])
# cables across the equator in the zone
cb = []
ZW = ("Kiribati", "Nauru", "Tonga", "Polynesia", "Samoa", "Tokelau", "Tuvalu", "Wallis", "Fiji", "Cook")
for r in csv.DictReader(open(f"{M}/cable_pairs_across.csv")):
    if "equator" in r["crosses"] and any(w in r["a"] + r["b"] for w in ZW):
        a, b = (float(r["a_lat"]), float(r["a_lon"])), (float(r["b_lat"]), float(r["b_lon"]))
        cb.append(dict(cable=r["cable"], a=r["a"], b=r["b"], globe_km=float(r["globe_km"]), max_km=float(r["cable_path_at_most_km"]), sheet_km=sheet(a, b)))
out["cables"] = cb
json.dump(out, open(os.path.join(HERE, "data", "pairs.json"), "w"), indent=1)
print(json.dumps(out["dateline"]), json.dumps(out["jarvis"]))
for g in gn: print("GNSS", g["a"], g["b"], round(g["geod"], 1), round(g["sheet"]), g["epoch_a"])
for g in out["gps_segments"]: print("GPS", g["sat"], g["a"], g["b"], g["dt"], g["globe_km"], g["globe_kms"], round(g["sheet_km"]), round(g["sheet_kms"], 1))
for d in dor: print("DORIS", d["chain"], d["a"], d["b"], d["dt"], d["globe_km"], d["globe_kms"], round(d["sheet_km"]), round(d["sheet_kms"], 2), d["cross"])
for f in out["flights"]: print("FL", f["frm"], f["to"], f["block"], round(f["globe_km"]), round(f["globe_kmh"]), round(f["sheet_km"]), round(f["sheet_kmh"]))
for p in out["pings"]: print("PING", p["probe"], p["target"], p["rtt"], round(p["globe_km"]), round(p["dmax_vac"]), round(p["sheet_km"]), p["sat"])
for c in cb: print("CABLE", c["cable"], c["a"], c["b"], c["globe_km"], c["max_km"], round(c["sheet_km"]))

# figure: measured (or bounded) distance against the sheet, pairs across the equator in the zone
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
import importlib.util as iu
_s = iu.spec_from_file_location("st", os.path.join(HERE, "scripts", "style.py")); ST = iu.module_from_spec(_s); _s.loader.exec_module(ST)
ST.apply()
items = [(f"{g['a']}–{g['b']} survey", g["geod"], g["sheet"]) for g in gn if (g["a"], g["b"]) in {("KIRI", "NAUR"), ("KIRI", "TUVA"), ("KIRI", "TONG"), ("KRTM", "THTI"), ("KRTM", "SAMO"), ("KRTM", "TONG")}]
items += [("Honotua cable THT–HI (whole system)", 4805.0, next(c["sheet_km"] for c in cb if c["cable"] == "Honotua" and c["a"].startswith("Papenoo"))),
          ("EMCS cable Tarawa–Nauru (whole system)", 2250.0, next(c["sheet_km"] for c in cb if c["cable"].startswith("East") and c["a"].startswith("Tarawa"))),
          ("Guam ping Yaren (bound)", out["pings"][0]["dmax_vac"], out["pings"][0]["sheet_km"])]
fig, ax = plt.subplots(figsize=(12, 5.4))
y = range(len(items))
ax.barh([i + 0.2 for i in y], [a for _, a, _ in items], height=0.38, color=ST.C[2], label="Measured, or the most the measurement allows")
ax.barh([i - 0.2 for i in y], [b for _, _, b in items], height=0.38, color=ST.C[3], label="Presenter's sheet")
ax.set_yticks(list(y)); ax.set_yticklabels([n for n, _, _ in items]); ax.invert_yaxis(); ax.set_xlabel("km")
ax.set_title("Pairs across the equator in the presenter's zone"); ax.legend(loc="lower right")
fig.tight_layout(); fig.savefig(os.path.join(HERE, "figs", "pairs_zone.png"), dpi=110); plt.close(fig)
