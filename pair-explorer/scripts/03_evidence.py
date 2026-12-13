"""Places and per-pair evidence for the pair explorer. Reads the dossier's public data (pings, scheduled and flown flights,
cables, GNSS station surveys), the DORIS Sentinel-6A data and the GPS Doppler station list. Points within 40 km are one place.
Writes ../data/evidence.json and ../data/doris.json."""
import json, math, os
DOS = "DOSSIER"
OUTD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
P = json.load(open(f"{DOS}/doris_sim/data/public_data.json"))
s = open(f"{DOS}/doris_sim/data/doris_data.js").read(); D = json.loads(s[s.index("{"):s.rindex("}") + 1])
G = json.load(open(os.path.join(OUTD, "gnss.json")))


def gc(a, b):
    f1, f2, dl = math.radians(a[0]), math.radians(b[0]), math.radians(b[1] - a[1])
    return 6371.0 * math.acos(max(-1, min(1, math.sin(f1) * math.sin(f2) + math.cos(f1) * math.cos(f2) * math.cos(dl))))


places = []  # dict(name, lat, lon, tags, rank)


def place(lat, lon, name, tag, rank):
    best = min(places, key=lambda q: gc((lat, lon), (q["lat"], q["lon"])) - (1000 if q["name"] == name else 0), default=None)
    if best and gc((lat, lon), (best["lat"], best["lon"])) < (150 if best["name"] == name else 40):
        if tag not in best["tags"]:
            best["tags"].append(tag)
        if rank < best["rank"]:
            best.update(name=name, rank=rank)
        return places.index(best)
    places.append(dict(name=name, lat=lat, lon=lon, tags=[tag], rank=rank)); return len(places) - 1


GNSS_NAMES = {r["code"]: r["name"] for r in D["gnss"]}
GNSS_NAMES.update(MAJU="Majuro, Marshall Islands", HNIS="Horn Island, Australia", LORD="Lord Howe Island, Australia", NORF="Norfolk Island, Australia",
                  PNGM="Manus, Papua New Guinea", POHN="Pohnpei, Micronesia", SOLO="Honiara, Solomon Islands", TOW2="Townsville, Australia",
                  XMIS="Christmas Island, Australia", GUAM="Guam", CKIS="Rarotonga, Cook Islands")
CITY = dict(AKL="Auckland, New Zealand", BNE="Brisbane, Australia", CHC="Christchurch, New Zealand", CPT="Cape Town, South Africa", DFW="Dallas, United States",
            EZE="Buenos Aires, Argentina", GRU="São Paulo, Brazil", HNL="Honolulu, Hawaii", IAH="Houston, United States", JFK="New York, United States",
            JNB="Johannesburg, South Africa", KOA="Kona, Hawaii", LAX="Los Angeles, United States", MEL="Melbourne, Australia", NRT="Tokyo, Japan",
            PER="Perth, Australia", SCL="Santiago, Chile", SFO="San Francisco, United States", SYD="Sydney, Australia", YVR="Vancouver, Canada",
            ZQN="Queenstown, New Zealand", APW="Apia, Samoa", CXI="Kiritimati, Kiribati", FUN="Funafuti, Tuvalu", INU="Nauru", MAJ="Majuro, Marshall Islands",
            NAN="Nadi, Fiji", PPG="Pago Pago, American Samoa", PPT="Tahiti, French Polynesia", SUV="Suva, Fiji", TBU="Nukuʻalofa, Tonga", TRW="Tarawa, Kiribati")
# rank: lower wins the place name
for code, st in G["stations"].items():
    place(st["lat"], st["lon"], GNSS_NAMES.get(code, code), "GNSS " + code, 1)
for r in D["gnss"]:
    place(r["lat"], r["lon"], r["name"], "GNSS " + r["code"], 1)
ev = {}


def add(i, j, kind, item):
    if i == j:
        return
    k = f"{min(i, j)}-{max(i, j)}"; ev.setdefault(k, {}).setdefault(kind, []).append(item)


for x in P["gnss"]["items"]:
    add(place(*x["a"], x["na"], "GNSS " + x["sa"], 1), place(*x["b"], x["nb"], "GNSS " + x["sb"], 1), "survey",
        dict(a=x["sa"], b=x["sb"], pa=x["a"], pb=x["b"], geod=x["geod"], chord=x["chord"]))
for x in P["cables"]["items"]:
    add(place(*x["a"], x["pa"], "Cable landing " + x["pa"], 2), place(*x["b"], x["pb"], "Cable landing " + x["pb"], 2), "cable",
        dict(name=x["cable"], pa=x["a"], pb=x["b"], na=x["pa"], nb=x["pb"], len=x["len_km"], ins=x["inservice"], url=x["url"]))
for x in P["pings"]["items"]:
    if not x["ok"]:
        continue
    add(place(*x["a"], x["probe"], "Ping probe " + x["probe"], 3), place(*x["b"], x["tsite"], "Ping target " + x["tsite"], 3), "ping",
        dict(probe=x["probe"], asn=x["asn"], tnet=x["tnet"], tsite=x["tsite"], pa=x["a"], pb=x["b"], rtt=x["rtt"], pk=x["packets"], sat=x["sat"], note=x.get("note", "")))
for x in P["flights"]["items"]:
    add(place(*x["a"], CITY[x["frm"]], "Airport " + x["frm_name"], 4), place(*x["b"], CITY[x["to"]], "Airport " + x["to_name"], 4), "flight",
        dict(kind="scheduled", frm=x["frm"], to=x["to"], pa=x["a"], pb=x["b"], airline=x["airline"], fn=x["fn"], block=x["block"], url=x["url"]))
for x in P["flown"]["items"]:
    r = x["r"]; a, b = x["a"], x["b"]
    pts = x["pts"][::max(1, len(x["pts"]) // 120)] + [x["pts"][-1]]
    add(place(*a, CITY[r["route"].split("-")[0]], "Airport " + r["route"].split("-")[0], 4), place(*b, CITY[r["route"].split("-")[-1]], "Airport " + r["route"].split("-")[-1], 4), "flight",
        dict(kind="flown", route=r["route"], cs=r["callsigns"], reg=r.get("registration"), type=r.get("type"), day=r["day"], pa=a, pb=b, air=r["airborne_min"],
             trk=r["track_km"], gs=r["broadcast_gs_cruise_median_kmh"], pts=[[p[0], p[1]] for p in pts], src=r["source"]))
# DORIS: segments between beacons on one orbit; lap verdict = every segment within 5% of the lap median speed on that map (laps >= 4 segments)
laps = {}
for sg in D["segments"]:
    laps.setdefault(sg["orbit"], []).append(sg)
lapfit = {}
for o, L in laps.items():
    lapfit[o] = {}
    for m in ("globe", "disc", "dualpole", "presenter"):
        v = sorted(x[m + "_kms"] if m != "globe" else x["globe_kms"] for x in L); med = v[len(v) // 2]
        lapfit[o][m] = None if len(L) < 4 else all(abs(x / med - 1) <= 0.05 for x in v)
for sg in D["segments"]:
    A, B = D["beacons"][sg["a"]], D["beacons"][sg["b"]]
    add(place(A["lat"], A["lon"], A["name"], "DORIS " + sg["a"], 5), place(B["lat"], B["lon"], B["name"], "DORIS " + sg["b"], 5), "doris",
        dict(a=sg["a"], b=sg["b"], ta=sg["ta"], tb=sg["tb"], dt=sg["dt"], orbit=sg["orbit"], fit=lapfit[sg["orbit"]], nlap=len(laps[sg["orbit"]]),
             kms={m: sg[m + "_kms"] for m in ("globe", "disc", "dualpole", "presenter")}, km={m: sg[m + "_km"] for m in ("globe", "disc", "dualpole", "presenter")}))
stp = {code: place(st["lat"], st["lon"], GNSS_NAMES.get(code, code), "GNSS " + code, 1) for code, st in G["stations"].items()}
gpsp = {}
for sv, a, b, *_ in G["pairs"]:
    i, j = stp[a], stp[b]
    if i != j:
        gpsp[f"{min(i, j)}-{max(i, j)}"] = gpsp.get(f"{min(i, j)}-{max(i, j)}", 0) + 1
for k, n in gpsp.items():
    ev.setdefault(k, {})["gps"] = n
for p in places:
    p["lat"], p["lon"] = round(p["lat"], 4), round(p["lon"], 4); p.pop("rank")
json.dump(dict(places=places, ev=ev, stplace=stp, flown_rule=P["flown_speed_rule"]), open(os.path.join(OUTD, "evidence.json"), "w"), separators=(",", ":"))
keep = {k: D[k] for k in ("satellite", "norad", "date", "f1_hz", "lambda1_m", "beacons", "passes", "period", "track", "tle")}
json.dump(keep, open(os.path.join(OUTD, "doris.json"), "w"), separators=(",", ":"))
print(len(places), "places", len(ev), "pairs", round(os.path.getsize(os.path.join(OUTD, "evidence.json")) / 1e6, 2), "MB; doris",
      round(os.path.getsize(os.path.join(OUTD, "doris.json")) / 1e6, 2))
nm = {p["name"]: i for i, p in enumerate(places)}
for a, b in [("Tarawa, Kiribati", "Nauru"), ("Tarawa, Kiribati", "Funafuti, Tuvalu"), ("Nauru", "Majuro, Marshall Islands"), ("Auckland, New Zealand", "Tarawa, Kiribati"), ("Guam", "Nauru")]:
    i, j = nm.get(a), nm.get(b); print(a, b, i, j, ev.get(f"{min(i, j)}-{max(i, j)}", {}).keys() if i is not None and j is not None else "missing")
print([p["name"] for p in places][:80])
