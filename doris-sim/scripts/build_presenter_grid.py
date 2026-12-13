"""The presenter's projection as a lookup table (lat, lon) -> sheet (x, y) in km.

Latitude: the digitised rings (presenter_rings.json), 15 deg apart, around each pole.
Longitude: the drawn meridians, 15 deg apart (12 each side of the centre line; read on the meridian scan).
On each ring the meridian crossings are found as dark peaks along the ring on the meridian scan; for the two
0 deg rings the part that lies on the drawn equator line takes the meridian crossings of that line (rows just
above and below it). East and west are pooled (the drawing is close to symmetric). The pole-side ring (75 deg) and the
0 deg rings, where the crossings are clean, show the drawn meridians close to evenly spaced in angle about the pole;
on every ring the crossing nearest each 15 deg step (within 9 deg) is taken, and steps with no crossing (coastlines
crowd some rings) are filled from the rings on either side. 0 deg is the centre line toward the equator, 180 deg the
centre line away from it, where the 180 deg line runs on the presenter's sheet.
Between rings a point moves in a straight line from ring to ring at the same longitude; above 75 deg toward the pole.
Scale: the map's own 0 deg side scale, 9.41 px per degree of latitude = 111.195 km (map_dateline.json)."""
import json, math
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates
from scipy.interpolate import PchipInterpolator

R = json.load(open("../data/presenter_rings.json"))
md = json.load(open("../../measurements/map_dateline.json"))
KM_PX = 111.195 / md["px_per_deg_0side"]
CX, CY = 2258.0, 1649.0
im = np.asarray(Image.open("../../sources/website/assets/normal_68f2fe07a5751.jpg").convert("L"), float)
H, W = im.shape
dark = gaussian_filter(im, 30) - gaussian_filter(im, 1.5)
DX, DY = -2.0, 1.0

# meridian crossings of the drawn equator line (rows 90 to 100 px above and below it)
eqx = []
for y in (1560, 1600, 1720, 1760):
    p = dark[y - 3:y + 4, :].max(0)
    eqx.append([x for x in range(10, W - 10) if p[x] > 12 and p[x] == p[x - 10:x + 11].max()])
allx = np.array(sorted(sum(eqx, [])), float)
groups, cur = [], [allx[0]]
for x in allx[1:]:
    if x - cur[-1] < 25: cur.append(x)
    else: groups.append(cur); cur = [x]
groups.append(cur)
EQ_MERID = [float(np.median(g)) - DX for g in groups if len(g) >= 3]  # seen in at least 3 of 4 rows


def ring_xy(lobe, k, th):
    L = R["lobes"][lobe]; P = L["pole"]; sgn = 1 if lobe == "N" else -1
    th0 = np.radians(L["theta_deg"]); rr = L["rings"][k]["r_px"]
    r = np.interp(th, np.concatenate([th0 - 2 * np.pi, th0, th0 + 2 * np.pi]), np.concatenate([rr] * 3))
    return P[0] + r * np.sin(th), P[1] + r * np.cos(th) * sgn


def ring_peaks(lobe, k):
    th = np.radians(np.arange(-180, 180, 0.05))
    x, y = ring_xy(lobe, k, th); x = x + DX; y = y + DY
    ins = (x > 3) & (x < W - 3) & (y > 3) & (y < H - 3)
    nx, ny = np.gradient(y), -np.gradient(x); nn = np.hypot(nx, ny) + 1e-9; nx, ny = nx / nn, ny / nn
    v = np.max([map_coordinates(dark, [y + o * ny, x + o * nx], order=1, mode="nearest") for o in range(-4, 5)], 0)
    v[~ins] = np.nan
    lat = R["lobes"][lobe]["rings"][k]["lat"]
    if lat == 0:  # on the drawn equator line the line itself is dark: use the equator-row crossings there
        on_eq = np.abs(y - DY - CY) < 12
        v[on_eq] = np.nan
    ds = np.hypot(np.gradient(x), np.gradient(y)); win = np.maximum(3, (12 / np.maximum(ds, 1e-3)).astype(int))
    pk = [float(np.degrees(th[i])) for i in range(len(v)) if np.isfinite(v[i]) and v[i] >= 10 and v[i] >= np.nanmax(v[max(0, i - win[i]):i + win[i] + 1])]
    if lat == 0:
        P = R["lobes"][lobe]["pole"]; sgn = 1 if lobe == "N" else -1
        for xm in EQ_MERID:
            t = math.degrees(math.atan2(xm - P[0], (CY - P[1]) * sgn))
            xr, yr = ring_xy(lobe, k, np.radians([t]))
            if abs(yr[0] - CY) < 15: pk.append(t)
    return pk


def pick(cands):
    """Smoothest increasing 11-value sequence between 0 and 180 from the pooled |theta| candidates."""
    c = np.array(sorted(set(round(abs(t), 1) for t in cands if 3 < abs(t) < 177)))
    n = len(c); K = 11
    if n < K:
        return None
    INF = 1e18
    # dp[j][a][b]: best cost with j chosen, last two indices a < b (a = -1 means the 0 deg anchor)
    best = {}
    for b in range(n):
        best[(1, -1, b)] = (0.0, None)
    for j in range(1, K):
        nxt = {}
        for (jj, a, b), (cost, _) in best.items():
            if jj != j: continue
            pa = 0.0 if a == -1 else c[a]
            for cidx in range(b + 1, n):
                s = cost + (c[cidx] - 2 * c[b] + pa) ** 2
                key = (j + 1, b, cidx)
                if key not in nxt or s < nxt[key][0]:
                    nxt[key] = (s, (jj, a, b))
        best.update(nxt)
    fin = [(cost + (180 - 2 * c[b] + c[a]) ** 2, key) for key, (cost, _) in best.items() if key[0] == K for a, b in [key[1:]]]
    cost, key = min(fin)
    seq = []
    while key:
        seq.append(c[key[2]]); prev = best[key][1]; key = prev if prev and prev[0] >= 1 else None
    return sorted(seq)[:K], cost


LONS = list(range(0, 181, 15))
table, report = {}, {}
for lobe in "NS":
    rings = R["lobes"][lobe]["rings"]
    raw = np.full((len(rings), len(LONS)), np.nan); raw[:, 0] = 0.0; raw[:, -1] = 180.0
    for k, rg in enumerate(rings):
        c = np.array(sorted(set(round(abs(t), 1) for t in ring_peaks(lobe, k) if 3 < abs(t) < 177)))
        prev = 0.0
        for j, L in enumerate(LONS[1:-1], 1):
            ok = c[(np.abs(c - L) <= 9) & (c > prev + 3)]
            if len(ok):
                raw[k, j] = ok[np.argmin(np.abs(ok - L))]; prev = raw[k, j]
        report[f"{lobe}{rg['lat']}"] = dict(candidates=int(len(c)), found=int(np.isfinite(raw[k, 1:-1]).sum()))
    # fill missing steps from the rings on either side (linear in ring index), then force increasing
    full = raw.copy()
    for j in range(1, len(LONS) - 1):
        col = raw[:, j]; ok = np.isfinite(col); idx = np.arange(len(col))
        full[:, j] = np.interp(idx, idx[ok], col[ok]) if ok.any() else LONS[j]
    for k in range(len(rings)):
        for j in range(1, len(LONS)):
            full[k, j] = max(full[k, j], full[k, j - 1] + 1.0)
        report[f"{lobe}{rings[k]['lat']}"]["theta_for_lon"] = dict(zip(LONS, [round(float(t), 1) for t in full[k]]))
        print(lobe, rings[k]["lat"], report[f"{lobe}{rings[k]['lat']}"]["found"], [round(float(t), 1) for t in full[k]])
    table[lobe] = full.tolist()


def xy(lat, lon):
    """Sheet position in px for lat (deg) and lon (deg, -180..180)."""
    lobe = "N" if lat >= 0 else "S"; a = abs(lat); s = 1 if lon >= 0 else -1; L = abs(lon)
    lats = [rg["lat"] for rg in R["lobes"][lobe]["rings"]]  # 75 .. 0
    P = R["lobes"][lobe]["pole"]
    def ring_point(k):
        th = float(PchipInterpolator(LONS, table[lobe][k])(L)) * s
        x, y = ring_xy(lobe, k, np.radians([th])); return np.array([x[0], y[0]])
    if a >= 75:
        p75 = ring_point(0); f = (90 - a) / 15
        return np.array(P) + f * (p75 - np.array(P))
    k = int((75 - a) // 15); k = min(k, len(lats) - 2)
    lo, hi = lats[k], lats[k + 1]
    f = (lo - a) / (lo - hi)
    return ring_point(k) + f * (ring_point(k + 1) - ring_point(k))


LAT = np.arange(-90, 91, 1.0); LON = np.arange(-180, 181, 1.0)
X = np.zeros((len(LAT), len(LON))); Y = np.zeros_like(X)
for i, la in enumerate(LAT):
    for j, lo in enumerate(LON):
        p = xy(la, lo); X[i, j] = (p[0] - CX) * KM_PX; Y[i, j] = -(p[1] - CY) * KM_PX
# the 0 deg row on the south side (the sheet tears along the equator)
X0S = np.array([(xy(-1e-6, lo)[0] - CX) * KM_PX for lo in LON]); Y0S = np.array([-(xy(-1e-6, lo)[1] - CY) * KM_PX for lo in LON])
out = dict(method=__doc__, km_per_px=KM_PX, centre_px=[CX, CY], lat=LAT.tolist(), lon=LON.tolist(),
           x_km=np.round(X, 2).tolist(), y_km=np.round(Y, 2).tolist(), x0s_km=np.round(X0S, 2).tolist(), y0s_km=np.round(Y0S, 2).tolist(),
           meridian_spacing_deg=15, meridians_each_side=12, equator_line_meridians_px=EQ_MERID, rings_theta_for_lon=report,
           rings_fit={l: [dict(lat=r["lat"], rms_px=r["rms_px"], n_points=r["n_points"], method=r.get("method", "ray crossings, robust Fourier fit")) for r in R["lobes"][l]["rings"]] for l in "NS"})
json.dump(out, open("../data/presenter_grid.json", "w"))
# checks against the map_dateline measurement (1 N and 1 S on the 180 line)
p1 = xy(1, 180); p2 = xy(-1, 180)
print("1N 180", p1, "1S 180", p2, "gap km", abs(p1[1] - p2[1]) * KM_PX, "vs map_dateline", md["gap_km_0side_scale"])
print("1N 0", xy(1, 0), "1S 0", xy(-1, 0))
