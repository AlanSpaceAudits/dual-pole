"""Claim 3, island routes from Honolulu: scheduled block time (FlightConnections, as saved in the dossier flights table),
WGS84 geodesic between the airports, the distance on the presenter's sheet, and the speed each needs over the block time.
Writes data/c3_island_sheet.json."""
import csv, json, math, os, sys
from pyproj import Geod
HERE = os.path.dirname(os.path.abspath(__file__)); FU = os.path.dirname(HERE); DOS = os.path.dirname(os.path.dirname(FU))
sys.path.insert(0, os.path.join(DOS, "doris_sim", "scripts"))
from presenter_proj import proj
G = Geod(ellps="WGS84")
want = {("HNL", "PPG"), ("PPG", "HNL"), ("HNL", "NAN"), ("NAN", "HNL"), ("HNL", "PPT"), ("PPT", "HNL"), ("HNL", "AKL"), ("AKL", "HNL")}
out = []
for r in csv.DictReader(open(os.path.join(DOS, "measurements", "flights.csv"))):
    if (r["from_iata"], r["to_iata"]) in want:
        a = (float(r["from_lat"]), float(r["from_lon"])); b = (float(r["to_lat"]), float(r["to_lon"]))
        geo = G.inv(a[1], a[0], b[1], b[0])[2] / 1000
        sh = math.dist(proj(*a), proj(*b))
        t = float(r["fastest_block_min"]) / 60
        out.append(dict(route=f"{r['from_iata']}-{r['to_iata']}", airline=r["airline"], flight=r["flight_numbers"], block_min=float(r["fastest_block_min"]),
                        geodesic_km=round(geo, 1), sheet_km=round(sh, 1), globe_kmh=round(geo / t, 1), sheet_kmh=round(sh / t, 1), source=r["source_url"], accessed=r["accessed"]))
json.dump(out, open(os.path.join(FU, "data", "c3_island_sheet.json"), "w"), indent=1)
for o in out:
    print(o)
