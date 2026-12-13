"""Download BSRN 1-minute radiation (PANGAEA, open) for July to December 2018 at five stations: Alice Springs (ASP), Darwin (DAR),
Cocos Island (COC), Tamanrasset (TAM), De Aar (DAA). The PANGAEA search API gives each station-month DOI.
Writes ../data/raw/bsrn/<STN>_<YYYY-MM>.tab and logs them in ../data/raw/sources.json."""
import json, os, re, time, urllib.parse, urllib.request
from common import RAW
ACC = "2026-12-11"
ST = {"ASP": "Alice Springs", "DAR": "Darwin", "COC": "Cocos", "TAM": "Tamanrasset", "DAA": "De Aar"}
MONTHS = ["2018-07", "2018-08", "2018-09", "2018-10", "2018-11", "2018-12"]
log = json.load(open(os.path.join(RAW, "sources.json")))
os.makedirs(os.path.join(RAW, "bsrn"), exist_ok=True)
for code, name in ST.items():
    u = "https://www.pangaea.de/advanced/search.php?" + urllib.parse.urlencode({"q": f'title:"Basic measurements of radiation at station {name}"', "count": 500})
    res = json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={"Accept": "application/json"}), timeout=60).read())["results"]
    doi = {}
    for r in res:
        m = re.search(r"\((\d{4}-\d\d)\)", r.get("html", "") or "")
        if m and "Basic measurements" in r.get("html", ""):
            doi[m.group(1)] = r["URI"].replace("doi:", "")
    for mo in MONTHS:
        out = os.path.join(RAW, "bsrn", f"{code}_{mo}.tab")
        if mo not in doi:
            log.setdefault("_not_fetched", {})[f"BSRN {code} {mo}"] = "no PANGAEA dataset"; continue
        url = f"https://doi.pangaea.de/{doi[mo]}?format=textfile"
        if not os.path.exists(out) or os.path.getsize(out) < 1000:
            open(out, "wb").write(urllib.request.urlopen(url, timeout=300).read()); time.sleep(1)
        log[os.path.relpath(out, RAW)] = dict(url=f"https://doi.org/{doi[mo]}", accessed=ACC)
        print(code, mo, os.path.getsize(out), flush=True)
json.dump(log, open(os.path.join(RAW, "sources.json"), "w"), indent=1)
