"""Claim 2: catalogue declinations of bright southern stars (Yale Bright Star Catalogue, 5th rev., J2000, as shipped with the
Star Trails app) and the highest altitude each can reach from Maunakea (computed: h_max = 90 - |phi - delta|).
The zenith declination equals the site latitude, and the southern horizon point has declination phi - 90 (computed).
Writes data/c2_southern_stars.json."""
import csv, json, os
HERE = os.path.dirname(os.path.abspath(__file__)); FU = os.path.dirname(HERE)
BSC = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(FU)))), "star_trails_app_starid", "data", "bsc5_v55.csv")
PHI = 19.8238  # Gemini North, Maunakea, as the equator photo catalogue lists it
STARS = {"Del Ori": "Mintaka (Orion's belt)", "Eps Ori": "Alnilam (Orion's belt)", "Zet Ori": "Alnitak (Orion's belt)",
         "Bet Ori": "Rigel", "Alp CMa": "Sirius", "Alp Sco": "Antares", "Alp PsA": "Fomalhaut", "Alp Car": "Canopus",
         "Alp Eri": "Achernar", "Gam Cru": "Gacrux (Crux)", "Bet Cru": "Mimosa (Crux)", "Bet Cen": "Hadar (Beta Centauri)",
         "Alp1 Cen": "Alpha Centauri A", "Alp1 Cru": "Acrux (Crux)"}
rows = [r for r in csv.reader(l for l in open(BSC) if not l.startswith("#"))]
out = []
for r in rows:
    if r[6] in STARS:
        d = float(r[2])
        out.append(dict(bsc=r[6], name=STARS[r[6]], hr=int(r[0]), dec_j2000=d, vmag=float(r[5]), h_max_maunakea=90 - abs(PHI - d)))
best = {}
for o in out:  # one entry per star: the brighter component where the catalogue lists two
    if o["name"] not in best or o["vmag"] < best[o["name"]]["vmag"]:
        best[o["name"]] = o
out = sorted(best.values(), key=lambda o: -o["dec_j2000"])
res = dict(phi=PHI, zenith_dec=PHI, south_horizon_dec=PHI - 90, stars=out)
json.dump(res, open(os.path.join(FU, "data", "c2_southern_stars.json"), "w"), indent=1)
for o in out:
    print(f"{o['name']:28s} dec {o['dec_j2000']:8.3f}  V {o['vmag']:5.2f}  h_max {o['h_max_maunakea']:6.2f}")
print("zenith", PHI, "south horizon", PHI - 90)
