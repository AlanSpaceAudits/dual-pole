"""Globalping mtr from Pacific probes to Tarawa and Nauru hosts. Raw JSON to data/traces/."""
import json, time, urllib.request, urllib.error
API = "https://api.globalping.io/v1/measurements"
TARGETS = {"[address removed]": "ATH Kiribati, South Tarawa", "[address removed]": "Ocean Link Kiribati, South Tarawa",
           "[address removed]": "ATH Kiribati, South Tarawa", "[address removed]": "Cenpac Net, Yaren (Nauru)"}
LOCS = [{"country": "GU", "limit": 1}, {"country": "SB", "limit": 1}, {"country": "NC", "limit": 1}, {"country": "PF", "limit": 1},
        {"magic": "Honolulu", "limit": 1}, {"magic": "Auckland", "limit": 1}, {"magic": "Sydney", "limit": 1}, {"magic": "Brisbane", "limit": 1}]
ids = {}
for ip in TARGETS:
    body = {"type": "mtr", "target": ip, "locations": LOCS, "measurementOptions": {"packets": 6, "protocol": "ICMP"}}
    req = urllib.request.Request(API, json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        r = urllib.request.urlopen(req); ids[ip] = json.load(r)["id"]; print(ip, ids[ip], r.headers.get("X-RateLimit-Remaining"), flush=True)
    except urllib.error.HTTPError as e:
        print(ip, "HTTP", e.code, e.read().decode()[:200])
    time.sleep(2)
time.sleep(40)
for ip, mid in ids.items():
    for _ in range(60):
        d = json.load(urllib.request.urlopen(f"{API}/{mid}"))
        if d["status"] != "in-progress":
            break
        time.sleep(4)
    json.dump(d, open(f"data/traces/mtr_{ip}.json", "w"), indent=1)
    print(ip, d["status"], len(d["results"]), flush=True)
