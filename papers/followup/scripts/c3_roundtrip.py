"""Claim 3, island round trips from Honolulu: one aircraft's last ADS-B report going out and its first report coming back
(adsb.lol, as written in data/c3_flights.json). Between those reports the aircraft flew to the island and back, with its ground
stop there. The distance out and back (report to island airport to report) divided by the time between the reports is a lower
bound on the speed flown. Writes data/c3_roundtrip.json."""
import json, math, os, sys
from datetime import datetime
from pyproj import Geod
HERE = os.path.dirname(os.path.abspath(__file__)); FU = os.path.dirname(HERE); DOS = os.path.dirname(os.path.dirname(FU))
sys.path.insert(0, os.path.join(DOS, "doris_sim", "scripts"))
from presenter_proj import proj
G = Geod(ellps="WGS84")
AP = {"PPG": (-14.331, -170.710007), "PPT": (-17.553472, -149.606936)}  # dossier flights table (OurAirports)
T = [("PPG", "ASA865/ASA866", "a45233", ("2026-12-01T03:18:43", 18.2538, -159.3608), ("2026-12-01T15:13:38", 18.2422, -159.7604)),
     ("PPT", "ASA881/ASA882", "a4470e", ("2026-11-29T02:11:33", 18.0899, -155.7107), ("2026-11-29T14:17:30", 16.5631, -157.7954))]
d = json.load(open(os.path.join(FU, "data", "c3_flights.json")))
txt = json.dumps(d["missing"])
out = []
for isl, cs, hx, a, b in T:
    assert a[0][11:19] in txt and b[0][11:19] in txt, (isl, "report times must be the ones in c3_flights.json")
    h = (datetime.fromisoformat(b[0]) - datetime.fromisoformat(a[0])).total_seconds() / 3600
    p = AP[isl]
    geo = (G.inv(a[2], a[1], p[1], p[0])[2] + G.inv(p[1], p[0], b[2], b[1])[2]) / 1000
    sh = math.dist(proj(a[1], a[2]), proj(*p)) + math.dist(proj(*p), proj(b[1], b[2]))
    out.append(dict(island=isl, callsigns=cs, hex=hx, out_last=a, back_first=b, hours=round(h, 3), globe_km=round(geo, 1), sheet_km=round(sh, 1),
                    globe_kmh_lower_bound=round(geo / h, 1), sheet_kmh_lower_bound=round(sh / h, 1)))
json.dump(out, open(os.path.join(FU, "data", "c3_roundtrip.json"), "w"), indent=1)
for o in out:
    print(o)
