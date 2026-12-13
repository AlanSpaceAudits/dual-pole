"""Save what GitHub publishes for the four adsb.lol globe_history_2026 daily releases used: release URL, publication time,
and for each tar part its name, size, sha256 digest and download URL. Writes ../data/archive_release_assets.json.
Run with: python3 -I fetch_release_meta.py"""
import json, pathlib, urllib.request, datetime as dt
OUT = pathlib.Path(__file__).resolve().parent.parent / "data" / "archive_release_assets.json"
DAYS = ["2026-11-29", "2026-11-30", "2026-12-01", "2026-12-02"]
rel = []
for d in DAYS:
    tag = f"v{d.replace('-', '.')}-planes-readsb-prod-0"
    req = urllib.request.Request(f"https://api.github.com/repos/adsblol/globe_history_2026/releases/tags/{tag}",
                                 headers={"User-Agent": "archive-check", "Accept": "application/vnd.github+json"})
    r = json.load(urllib.request.urlopen(req))
    rel.append(dict(day=d, tag=tag, release_url=r["html_url"], published_at=r["published_at"],
                    assets=[dict(name=a["name"], size_bytes=a["size"], sha256=(a.get("digest") or "").replace("sha256:", ""),
                                 download_url=a["browser_download_url"]) for a in r["assets"]]))
json.dump(dict(retrieved_utc=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"), api="https://api.github.com/repos/adsblol/globe_history_2026/releases/tags/<tag>",
               releases=rel), open(OUT, "w"), indent=1)
print(OUT.name, len(rel))
