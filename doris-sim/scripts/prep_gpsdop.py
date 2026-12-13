"""GPS Doppler (ground stations) tab data, 1 November 2026. Adds PUB["gpsdop"] to data/public_data.json and the method/result
tables to data/rawfiles.json. Embeds only extracts of the raw RINEX: per pass the Doppler series (+-12 min) and the RINEX
lines +-90 s around the TCA, per station the header; per satellite the broadcast-orbit sub-points every 60 s."""
import base64, gzip, json, pathlib, urllib.parse
import datetime as dt
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
SIM = HERE.parent; OUT = SIM / "data"
GD = SIM.parent / "measurements" / "gnss_doppler"
SRCF = GD / "scripts" / "03_tca.py"
NS = {"__file__": str(SRCF)}
exec(SRCF.read_text().split("nav = sorted(")[0], NS)  # reuse the TCA script's RINEX/orbit functions, not its main run
TMP = pathlib.Path(NS["TMP"]); LAM1 = NS["LAM1"]; DAY0 = NS["DAY0"]

full = json.load(open(GD / "tca_full.json")); src = json.load(open(GD / "raw" / "sources.json"))
segs = json.load(open(GD / "segments.json")); pairs = json.load(open(GD / "pairs.json")); summ = json.load(open(GD / "summary.json"))
API = "https://data.gnss.ga.gov.au/api/v1/rinexFiles?"
Q = dict(rinexVersion="3", filePeriod="01D", startDate="2026-11-01T00:00:00Z", endDate="2026-11-01T23:59:59Z")


def intervals(T, gap=90):
    out = [[T[0], T[0]]]
    for t in T[1:]:
        if t - out[-1][1] > gap:
            out.append([t, t])
        else:
            out[-1][1] = t
    return out


def url(sid, ft="obs"):
    return API + urllib.parse.urlencode(dict(Q, stationId=sid, fileType=ft))


nav = sorted(TMP.glob("*_MN.rnx"))[0]; eph = NS["read_nav"](str(nav))
# broadcast-orbit sub-points every 60 s (ECEF from IS-GPS-200 formulae, then WGS84 geodetic)
orb = {}
for sv in sorted(eph):
    pts = []
    for k in range(1441):
        t = DAY0 + dt.timedelta(seconds=60 * k); v = NS["eph_at"](eph, sv, t)
        la, lo, h = NS["geodetic"](NS["sat_pos"](v, NS["gps_sow"](t))); pts.append([round(la, 3), round(lo, 3)])
    orb[sv] = pts

stations, passes, track, hdrs = [], [], {}, {}
okp = [r for r in full["tcas"] if r["ok"]]
for f in sorted(TMP.glob("*_30S_MO.rnx")):
    code = f.name[:4]; S = full["stations"][code]
    marker, xyz, series, dsrc = NS["read_doppler"](str(f))
    L = f.read_text().splitlines(); he = next(i for i, l in enumerate(L) if "END OF HEADER" in l)
    hdrs[code] = L[:he + 1]
    ty = []; cur = None
    for l in L[:he]:
        if "SYS / # / OBS TYPES" in l and (l[0] == "G" or (l[0] == " " and cur == "G")):
            cur = "G"; ty += l[7:58].split()
        elif "SYS / # / OBS TYPES" in l:
            cur = l[0]
    obs = "D1C" if "D1C" in ty else "L1C"; kcol = ty.index(obs)
    # epoch index: time -> (line of the epoch record, number of satellites)
    ep = []
    i = he + 1
    while i < len(L):
        if L[i][:1] == ">":
            fl = L[i][2:].split(); t = (dt.datetime(*map(int, fl[:5])) + dt.timedelta(seconds=float(fl[5])) - DAY0).total_seconds(); n = int(fl[7]); ep.append((t, i, n)); i += n + 1
        else:
            i += 1
    et = np.array([e[0] for e in ep])
    # tracking intervals per satellite (epochs with a GPS record; gaps over 90 s split)
    seen = {}
    for t, i0, n in ep:
        for s in L[i0 + 1:i0 + 1 + n]:
            if s[:1] == "G":
                seen.setdefault(s[:3], []).append(t)
    track[code] = {sv: intervals(ts) for sv, ts in seen.items()}
    stations.append(dict(code=code, lat=round(S["lat"], 5), lon=round(S["lon"], 5), doppler=dsrc, obs=obs, col=3 + 16 * kcol, position=S["position_source"],
                         file=S["file"], url=url(code)))
    for r in okp:
        if r["station"] != code:
            continue
        s = series[r["sat"]]; T0 = r["tca_s"]
        t = np.array([x[0] for x in s]); rr = -LAM1 * np.array([x[1] for x in s])
        m = (t >= T0 - 720) & (t <= T0 + 720); w = (t >= T0 - 600) & (t <= T0 + 600)
        cf = np.polyfit(t[w] - T0, rr[w], 3)  # the cubic over +-10 min, in time from the TCA
        k0 = int(np.searchsorted(et, T0 - 90)); rin = []
        for tt, i0, n in ep[k0:]:
            if tt > T0 + 90:
                break
            rin.append(L[i0]); rin += [s2 for s2 in L[i0 + 1:i0 + 1 + n] if s2[:3] == r["sat"]]
        passes.append(dict(st=code, sv=r["sat"], t=T0, sig=r["sigma_s"], pred=r["tca_pred_s"], mp=r["meas_minus_pred_s"], el=r["max_elev_deg"], sub=[r["sub_lat"], r["sub_lon"]],
                           n=r["n"], rms=r["fit_rms_mps"], slope=r["slope_mps2"], ser=[[round(a - T0, 1), round(b, 3)] for a, b in zip(t[m], rr[m])],
                           cf=[float(f"{c:.6g}") for c in cf], rin=rin))
    print(code, obs, sum(1 for p in passes if p["st"] == code), "passes", flush=True)

def pidx(st, sv, t):
    k = min((k for k, p in enumerate(passes) if p["st"] == st and p["sv"] == sv), key=lambda k: abs(passes[k]["t"] - t), default=None)
    return k if k is not None and abs(passes[k]["t"] - t) < 0.01 else None
pr = {(p["sat"], p["a"], p["b"]): p for p in pairs}


def tsec(s):
    return (dt.datetime.fromisoformat(s) - DAY0).total_seconds()


out = []
for s in segs:
    ta, tb = tsec(s["tca_from_utc"]), tsec(s["tca_to_utc"]); q = pr.get((s["sat"], s["from_station"], s["to_station"]))
    if q is None and (s["sat"], s["to_station"], s["from_station"]) in pr:  # pairs.json holds each pair once: reverse its sign
        r0 = pr[(s["sat"], s["to_station"], s["from_station"])]; q = dict(dt_pred_s=-r0["dt_pred_s"], resid_s=-r0["resid_s"])
    q = q or {}
    out.append(dict(sv=s["sat"], a=s["from_station"], b=s["to_station"], ta=ta, tb=tb, dt=s["dt_s"], sig=s["sigma_dt_s"], fa=s["sub_from"], fb=s["sub_to"],
                    fals=s["crosses_equator_near_180"], pa=pidx(s["from_station"], s["sat"], ta), pb=pidx(s["to_station"], s["sat"], tb),
                    dtp=q.get("dt_pred_s"), res=q.get("resid_s")))
assert all(x["pa"] is not None and x["pb"] is not None for x in out), "segment ends not matched to passes"
P = json.load(open(OUT / "public_data.json"))
P["gpsdop"] = dict(day="2026-11-01", stations=stations, passes=passes, segments=out, orbits=orb, orbit_step_s=60, track=track, headers=hdrs,
                   failed=sum(1 for r in full["tcas"] if not r["ok"]), summary={k: summ[k] for k in ("pair_resid", "pair_resid_across", "station_tca_resid", "station_tca_resid_corr")},
                   pairs_n=len(pairs), nav=dict(file=src["NAV"]["file"], url=url("KIRI", "nav")), accessed="2026-12-11")
json.dump(P, open(OUT / "public_data.json", "w"), separators=(",", ":"))
F = json.load(open(OUT / "rawfiles.json")); F = [f for f in F if not f["name"].startswith("gps_doppler/")]
for n, lic in (("README.txt", "Method description (this page's method)."), ("tca.csv", "Results table (this page's method) from Geoscience Australia RINEX data."),
               ("segments.csv", "Results table (this page's method)."), ("pairs.csv", "Results table (this page's method).")):
    b = (GD / n).read_bytes().replace(b"IS-GPS-200 orbit formulae, Earth rotation during signal travel", b"IS-GPS-200 orbit formulae")
    F.append(dict(name=f"gps_doppler/{n}", url="", accessed="2026-12-11", license=lic, kind="text", size=len(b), scrubbed=0, b64=base64.b64encode(gzip.compress(b, 9)).decode()))
F = [f for f in F if not f["name"].startswith("gnss_live/")]
LIC = "Geoscience Australia GNSS data archive; free data, cite Geoscience Australia."
for code in ("KIRI", "NAUR"):
    f = next(TMP.glob(f"{code}*_30S_MO.rnx")); L = f.read_text().splitlines(); he = next(i for i, l in enumerate(L) if "END OF HEADER" in l)
    b = ("\n".join(L[:he + 1] + [l for l in L[he + 1:] if l[:1] in (">", "G")]) + "\n").encode()
    F.append(dict(name=f"gnss_live/{f.name.replace('.rnx', '_GPS.rnx')}", url=url(code), accessed="2026-12-11", kind="text", size=len(b), scrubbed=0, b64=base64.b64encode(gzip.compress(b, 9)).decode(),
                  license=LIC + f" Extract of {stations[[x['code'] for x in stations].index(code)]['file']} (Hatanaka-decompressed): full header, every epoch record and every GPS line; other systems' lines left out."))
b = nav.read_bytes()
F.append(dict(name=f"gnss_live/{nav.name}", url=url("KIRI", "nav"), accessed="2026-12-11", kind="text", size=len(b), scrubbed=0, b64=base64.b64encode(gzip.compress(b, 9)).decode(),
              license=LIC + f" {src['NAV']['file']}, decompressed."))
json.dump(F, open(OUT / "rawfiles.json", "w"), separators=(",", ":"))
print("gpsdop:", len(stations), "stations,", len(passes), "passes,", len(out), "segments; json", round(len(json.dumps(P["gpsdop"])) / 1e6, 2), "MB")
