"""Download the raw inputs into ../data/raw/ (skips files already present) and log every URL with its access date.
  ne/     Natural Earth 1:10m admin-0 countries (shapefile zip)
  ngl/    Nevada Geodetic Laboratory IGS20 daily station positions (txyz2) and the station list llh.out
  rinex/  1 November 2026 daily 30 s RINEX 3 observation files (Geoscience Australia archive; BKG IGS mirror for stations
          GA does not hold) and the GPS broadcast navigation file
Output: ../data/raw/sources.json"""
import json, os, sys, time, urllib.request, urllib.parse
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); RAW = os.path.join(HERE, "data", "raw")
ACC = "2026-12-11"
log = json.load(open(os.path.join(RAW, "sources.json"))) if os.path.exists(os.path.join(RAW, "sources.json")) else {}


def get(url, out):
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if not os.path.exists(out) or os.path.getsize(out) == 0:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (research data client)"})
            open(out, "wb").write(urllib.request.urlopen(req, timeout=180).read()); time.sleep(0.3)
        except Exception as e:
            print("FAIL", url, e, file=sys.stderr); return False
    log[os.path.relpath(out, RAW)] = dict(url=url.split("?X-Amz")[0].split("&X-Amz")[0], accessed=ACC)
    return True


get("https://naciscdn.org/naturalearth/10m/cultural/ne_10m_admin_0_countries.zip", os.path.join(RAW, "ne", "ne_10m_admin_0_countries.zip"))
get("https://geodesy.unr.edu/NGLStationPages/llh.out", os.path.join(RAW, "ngl", "llh.out"))
AU = ["DARW", "KAT1", "KARR", "NNOR", "PERT", "YAR2", "CEDU", "ALIC", "HOB2", "STR1", "SYDN", "MCHL", "TOW2"]
AF = ["RABT", "DAKR", "YKRO", "ULAG", "NKLG", "WIND", "SUTH", "HRAO", "HARB", "RBAY", "ZAMB", "MAL2", "MBAR", "ADIS", "DJIG", "ALX2", "TAMP"]
for s in AU + AF:
    ok = get(f"https://geodesy.unr.edu/gps_timeseries/IGS20/txyz/{s}.txyz2", os.path.join(RAW, "ngl", f"{s}.txyz2"))
    print("NGL", s, ok, flush=True)

# raw RINEX, 1 November 2026 (day 305)
GA = "https://data.gnss.ga.gov.au/api/v1/rinexFiles?"
q = dict(rinexVersion="3", filePeriod="01D", startDate="2026-11-01T00:00:00Z", endDate="2026-11-01T23:59:59Z")
BKG = "https://igs.bkg.bund.de/root_ftp/IGS/obs/2026/305/"
RX = ["PERT", "SYDN", "KARR", "TOW2", "DARW", "HOB2", "YAR2", "STR1", "ALIC", "YKRO", "DJIG", "NKLG", "MAL2", "HARB", "ZAMB", "WIND", "SUTM", "DAKR", "RABT", "ADIS"]
bkg_list = None
for s in RX:
    done = False
    try:
        lst = json.loads(urllib.request.urlopen(GA + urllib.parse.urlencode(dict(q, stationId=s, fileType="obs")), timeout=60).read())
    except Exception:
        lst = []
    for it in lst:
        loc = it["fileLocation"]
        name = urllib.parse.unquote(loc.split("filename%3D%22")[-1].split("%22")[0]).split('"')[0] if "filename" in loc else loc.split("/")[-1].split("?")[0]
        if name.endswith((".crx.gz", ".rnx.gz")):
            done = get(loc, os.path.join(RAW, "rinex", name))
            if done:
                log[os.path.join("rinex", name)]["url"] = "https://data.gnss.ga.gov.au/api/v1/rinexFiles (stationId=%s, 2026-11-01, RINEX 3, 01D)" % s
            break
    if not done:
        if bkg_list is None:
            bkg_list = urllib.request.urlopen(BKG, timeout=60).read().decode()
        import re
        m = re.search(rf"({s}00[A-Z]{{3}}_R_20263050000_01D_30S_MO\.crx\.gz)", bkg_list)
        if m:
            done = get(BKG + m.group(1), os.path.join(RAW, "rinex", m.group(1)))
    print("RINEX", s, done, flush=True)
    if not done:
        log.setdefault("_not_fetched", {})[f"rinex {s} 2026-11-01"] = "not in the Geoscience Australia archive or the BKG IGS mirror for that day"
# broadcast navigation, copied from the same archive query
for s in ("PERT", "SYDN"):
    try:
        lst = json.loads(urllib.request.urlopen(GA + urllib.parse.urlencode(dict(q, stationId=s, fileType="nav")), timeout=60).read())
    except Exception:
        lst = []
    for it in lst:
        loc = it["fileLocation"]; name = urllib.parse.unquote(loc.split("filename%3D%22")[-1].split("%22")[0]).split('"')[0]
        if "_GN" in name or "_MN" in name:
            if get(loc, os.path.join(RAW, "rinex", name)):
                log[os.path.join("rinex", name)]["url"] = "https://data.gnss.ga.gov.au/api/v1/rinexFiles (stationId=%s, 2026-11-01, fileType nav)" % s
            break
json.dump(log, open(os.path.join(RAW, "sources.json"), "w"), indent=1)
print(len(log), "entries")
