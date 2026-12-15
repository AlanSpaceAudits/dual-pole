/* Sky over the ground: the math behind Sky_Ground_Scaling_Sim.html.
   Runs in the browser (window.SGC) and in Node (module.exports) so scripts/check_core.py can test this exact code. */
(function (root) {
"use strict";
const DEG = Math.PI / 180, R_KM = 6371.0, KM_PER_DEG = R_KM * DEG;      // sphere: 111.195 km per degree of arc
const OMEGA = 360.98564736629 / 24;                                    // sky turn, degrees per hour of UT (one turn in 23 h 56 min 4.09 s)
const TT_UTC_S = 69.184;                                               // TT - UTC (32.184 s + 37 leap seconds), for the ephemeris time argument

const wrap180 = a => ((a + 180) % 360 + 360) % 360 - 180;
const wrap360 = a => (a % 360 + 360) % 360;
const jdUTC = ms => ms / 86400000 + 2440587.5;
const centuriesTT = ms => (jdUTC(ms) + TT_UTC_S / 86400 - 2451545.0) / 36525;
const vec = (ra, de) => [Math.cos(de * DEG) * Math.cos(ra * DEG), Math.cos(de * DEG) * Math.sin(ra * DEG), Math.sin(de * DEG)];
const radec = v => { const n = Math.hypot(v[0], v[1], v[2]); return [wrap360(Math.atan2(v[1], v[0]) / DEG), Math.asin(v[2] / n) / DEG]; };
const rotZ = (v, a) => [v[0] * Math.cos(a) - v[1] * Math.sin(a), v[0] * Math.sin(a) + v[1] * Math.cos(a), v[2]];
const toEcl = (v, e) => [v[0], v[1] * Math.cos(e) + v[2] * Math.sin(e), -v[1] * Math.sin(e) + v[2] * Math.cos(e)];
const fromEcl = (v, e) => [v[0], v[1] * Math.cos(e) - v[2] * Math.sin(e), v[1] * Math.sin(e) + v[2] * Math.cos(e)];

/* Greenwich mean sidereal time, degrees (Meeus 1998, eq. 12.4); UT1 taken as UTC (under 0.9 s) */
function gmst(ms) {
  const jd = jdUTC(ms), T = (jd - 2451545.0) / 36525;
  return wrap360(280.46061837 + 360.98564736629 * (jd - 2451545.0) + 0.000387933 * T * T - T * T * T / 38710000);
}
/* nutation in longitude and obliquity, mean obliquity (Meeus ch. 22, short series: 0.5" and 0.1") */
function nutation(T) {
  const L = (280.4665 + 36000.7698 * T) * DEG, Lm = (218.3165 + 481267.8813 * T) * DEG;
  const Om = (125.04452 - 1934.136261 * T + 0.0020708 * T * T + T * T * T / 450000) * DEG;
  const dpsi = (-17.20 * Math.sin(Om) - 1.32 * Math.sin(2 * L) - 0.23 * Math.sin(2 * Lm) + 0.21 * Math.sin(2 * Om)) / 3600;
  const deps = (9.20 * Math.cos(Om) + 0.57 * Math.cos(2 * L) + 0.10 * Math.cos(2 * Lm) - 0.09 * Math.cos(2 * Om)) / 3600;
  const eps0 = 23 + 26 / 60 + (21.448 - 46.8150 * T - 0.00059 * T * T + 0.001813 * T * T * T) / 3600;
  return {dpsi, deps, eps0, eps: eps0 + deps};
}
/* Greenwich apparent sidereal time, degrees: GMST + equation of the equinoxes */
function gast(ms) { const n = nutation(centuriesTT(ms)); return wrap360(gmst(ms) + n.dpsi * Math.cos(n.eps * DEG)); }

/* the Sun (Meeus ch. 25, low accuracy, 0.01 deg): true longitude, apparent RA and Dec */
function sun(ms) {
  const T = centuriesTT(ms);
  const L0 = 280.46646 + 36000.76983 * T + 0.0003032 * T * T, M = (357.52911 + 35999.05029 * T - 0.0001537 * T * T) * DEG;
  const C = (1.914602 - 0.004817 * T - 0.000014 * T * T) * Math.sin(M) + (0.019993 - 0.000101 * T) * Math.sin(2 * M) + 0.000289 * Math.sin(3 * M);
  const tl = L0 + C, Om = (125.04 - 1934.136 * T) * DEG, lam = (tl - 0.00569 - 0.00478 * Math.sin(Om)) * DEG;
  const eps = (nutation(T).eps0 + 0.00256 * Math.cos(Om)) * DEG;
  return {trueLon: tl, ra: wrap360(Math.atan2(Math.cos(eps) * Math.sin(lam), Math.cos(lam)) / DEG), dec: Math.asin(Math.sin(eps) * Math.sin(lam)) / DEG};
}

/* apparent place of date of a Hipparcos star [hip, ra, dec (ICRS, J1991.25), pmra*cos(dec), pmdec (mas/yr), V]:
   proper motion, precession from J2000 (Meeus eq. 21.3, IAU 1976), nutation (rotation by dpsi about the ecliptic pole),
   annual aberration (Meeus ch. 23, as the vector v/c added to the star's direction). Returns RA, Dec in degrees. */
function apparent(star, ms) {
  const T = centuriesTT(ms), yrs = (jdUTC(ms) + TT_UTC_S / 86400 - 2448349.0625) / 365.25;   // years since J1991.25
  const ra = star[1] * DEG, de = star[2] * DEG;
  const eA = [-Math.sin(ra), Math.cos(ra), 0], eD = [-Math.sin(de) * Math.cos(ra), -Math.sin(de) * Math.sin(ra), Math.cos(de)];
  const k = yrs / 3.6e6 * DEG;                                          // mas/yr * years -> radians
  let v = vec(star[1], star[2]).map((c, i) => c + k * (star[3] * eA[i] + star[4] * eD[i]));
  const zeta = (2306.2181 * T + 0.30188 * T * T + 0.017998 * T * T * T) / 3600 * DEG;
  const z = (2306.2181 * T + 1.09468 * T * T + 0.018203 * T * T * T) / 3600 * DEG;
  const th = (2004.3109 * T - 0.42665 * T * T - 0.041833 * T * T * T) / 3600 * DEG;
  v = rotZ(v, zeta);
  v = [Math.cos(th) * v[0] - Math.sin(th) * v[2], v[1], Math.sin(th) * v[0] + Math.cos(th) * v[2]];
  v = rotZ(v, z);
  const n = nutation(T);
  v = fromEcl(rotZ(toEcl(v, n.eps0 * DEG), n.dpsi * DEG), n.eps * DEG);
  const kap = 20.49552 / 3600 * DEG, e = 0.016708634 - 0.000042037 * T - 0.0000001267 * T * T;
  const pi = (102.93735 + 1.71946 * T + 0.00046 * T * T) * DEG, sl = sun(ms).trueLon * DEG;
  const ab = fromEcl([kap * (Math.sin(sl) - e * Math.sin(pi)), kap * (-Math.cos(sl) + e * Math.cos(pi)), 0], n.eps * DEG);
  const nv = Math.hypot(v[0], v[1], v[2]);
  return radec(v.map((c, i) => c / nv + ab[i]));
}

/* geographical position (GP): the ground point with the star in the zenith. lat = Dec, east longitude = -GHA */
const gp = (ra, dec, gastDeg) => ({lat: dec, lon: wrap180(ra - gastDeg)});

/* ---------- the two grounds ---------- */
/* sphere, radius R: great-circle angle (deg) and initial bearing (deg from north through east) */
function sphereAngle(p1, l1, p2, l2) {
  const a = Math.sin((p2 - p1) * DEG / 2) ** 2 + Math.cos(p1 * DEG) * Math.cos(p2 * DEG) * Math.sin((l2 - l1) * DEG / 2) ** 2;
  return 2 * Math.asin(Math.min(1, Math.sqrt(a))) / DEG;
}
function sphereBearing(p1, l1, p2, l2) {
  const dl = (l2 - l1) * DEG;
  return wrap360(Math.atan2(Math.sin(dl) * Math.cos(p2 * DEG), Math.cos(p1 * DEG) * Math.sin(p2 * DEG) - Math.sin(p1 * DEG) * Math.cos(p2 * DEG) * Math.cos(dl)) / DEG);
}
/* flat disc centred on the north pole, same km per degree along every meridian:
   rho = R (90 deg - lat) in radians, X = rho sin(lon), Y = -rho cos(lon)  (km) */
function discXY(lat, lon) { const r = R_KM * (90 - lat) * DEG; return [r * Math.sin(lon * DEG), -r * Math.cos(lon * DEG)]; }
function discLatLon(X, Y) { const r = Math.hypot(X, Y); return {lat: 90 - r / KM_PER_DEG, lon: wrap180(Math.atan2(X, -Y) / DEG)}; }
function discKm(p1, l1, p2, l2) { const a = discXY(p1, l1), b = discXY(p2, l2); return Math.hypot(b[0] - a[0], b[1] - a[1]); }
/* bearing on the disc: local north points to the centre (the pole), east is the direction of increasing longitude */
function discBearing(p1, l1, p2, l2) {
  const a = discXY(p1, l1), b = discXY(p2, l2), d = [b[0] - a[0], b[1] - a[1]], r = Math.hypot(a[0], a[1]);
  // longitude grows anticlockwise seen from above, so east is north turned 90 deg clockwise.
  // At the pole, north is taken toward longitude 180, as the sphere formula does there.
  const nth = r < 1e-9 ? [0, 1] : [-a[0] / r, -a[1] / r], est = [nth[1], -nth[0]];
  return wrap360(Math.atan2(d[0] * est[0] + d[1] * est[1], d[0] * nth[0] + d[1] * nth[1]) / DEG);
}
/* the observer's dome: zenith angle = ground distance to the GP / 111.195 km per degree (sphere scaling), in every mode.
   On the sphere this is the great-circle angle itself. On the disc it is the straight-line disc distance / 111.195 km. */
function dome(flat, oLat, oLon, gLat, gLon) {
  const z = flat ? discKm(oLat, oLon, gLat, gLon) / KM_PER_DEG : sphereAngle(oLat, oLon, gLat, gLon);
  return {alt: 90 - z, az: flat ? discBearing(oLat, oLon, gLat, gLon) : sphereBearing(oLat, oLon, gLat, gLon), z};
}
/* the observed sky: altitude and azimuth from the almanac formula (Meeus eq. 13.5, 13.6), H = LHA */
function observed(oLat, oLon, ra, dec, gastDeg) {
  const H = (gastDeg + oLon - ra) * DEG, p = oLat * DEG, d = dec * DEG;
  const alt = Math.asin(Math.sin(p) * Math.sin(d) + Math.cos(p) * Math.cos(d) * Math.cos(H)) / DEG;
  const az = wrap360(Math.atan2(-Math.cos(d) * Math.sin(H), Math.sin(d) * Math.cos(p) - Math.cos(d) * Math.cos(H) * Math.sin(p)) / DEG);
  return {alt, az, lha: wrap360(H / DEG)};
}

/* ---------- ground speed of a GP ---------- */
const vSphere = lat => OMEGA * DEG * R_KM * Math.cos(lat * DEG);                 // km/h, along the parallel of the sphere
const vDisc = lat => OMEGA * DEG * R_KM * (90 - lat) * DEG;                       // km/h, along the circle of the disc
/* the four cases. rate factor = turn rate of the GP about the pole / the observed sky rate */
const MODES = {
  A: {flat: false, name: "Globe ground, one turning sky (sphere scaling)", rate: () => 1},
  B: {flat: false, name: "Globe ground, disc ground speeds (sky flattened)", rate: lat => { const c = Math.cos(lat * DEG); return c < 1e-12 ? 1 : (90 - lat) * DEG / c; }},
  C: {flat: true, name: "Flat disc ground, one turning star disc (disc scaling)", rate: () => 1},
  D: {flat: true, name: "Flat disc ground, globe ground speeds (sphere scaling on a disc)", rate: lat => lat > 89.999999 ? 1 : Math.cos(lat * DEG) / ((90 - lat) * DEG)},
};
/* the GP longitude of a case: equal to the observed GP at tRef, then turning at its own rate */
const modelLon = (mode, lat, lonAtRef, hoursSinceRef, omega = OMEGA) => wrap180(lonAtRef - omega * MODES[mode].rate(lat) * hoursSinceRef);
const groundSpeed = (mode, lat) => (MODES[mode].flat ? vDisc(lat) * (mode === "D" ? MODES.D.rate(lat) : 1) : vSphere(lat) * (mode === "B" ? MODES.B.rate(lat) : 1));

/* ---------- solar eclipses from Besselian elements ---------- */
const WGS_F = 1 / 298.257223563, E2 = WGS_F * (2 - WGS_F), BA = 1 - WGS_F, A_M = 6378137;
const poly = (c, t) => c.reduce((s, v, i) => s + v * t ** i, 0);
/* 0 h UT of the eclipse date (from the element key, e.g. "1973 Jun 30"), and Besselian time t (TDT hours from t0) at a UTC instant */
const eclDay = E => E.day ?? (E.day = Date.parse(E.key + " 00:00:00 UTC"));
const besT = (E, ms) => (ms - eclDay(E)) / 3.6e6 + E.dT / 3600 - E.t0;
/* fundamental-plane coordinates (Earth radii) of a ground point, height h in metres (Meeus 1989) */
function fundamental(E, t, lat, lon, h = 0) {
  const d = poly(E.d, t) * DEG, H = (poly(E.mu, t) + lon - 0.00417807 * E.dT) * DEG, u = Math.atan(BA * Math.tan(lat * DEG));
  const rs = BA * Math.sin(u) + h / A_M * Math.sin(lat * DEG), rc = Math.cos(u) + h / A_M * Math.cos(lat * DEG);
  return [rc * Math.sin(H), rs * Math.cos(d) - rc * Math.cos(H) * Math.sin(d), rs * Math.sin(d) + rc * Math.cos(H) * Math.cos(d)];
}
/* distance of a ground point from the shadow axis minus the umbra radius there (Earth radii); < 0 means inside the umbra */
function umbraMiss(E, t, lat, lon, h = 0) {
  const [xi, eta, zeta] = fundamental(E, t, lat, lon, h);
  if (zeta < 0) return 1;
  return Math.hypot(poly(E.x, t) - xi, poly(E.y, t) - eta) - Math.abs(poly(E.l2, t) - zeta * E.tanf2);
}
/* ground point (WGS84) where a line parallel to the shadow axis, offset (ox, oy) in the fundamental plane, meets the Earth.
   (0, 0) gives the centre of the shadow. Closed form after Meeus (1989): the ellipsoid is scaled to a sphere along the polar axis. */
function axisPoint(E, t, ox = 0, oy = 0) {
  const x = poly(E.x, t) + ox, y = poly(E.y, t) + oy, d = poly(E.d, t) * DEG;
  const rho1 = Math.sqrt(1 - E2 * Math.cos(d) ** 2), sd1 = Math.sin(d) / rho1, cd1 = Math.sqrt(1 - E2) * Math.cos(d) / rho1;
  const y1 = y / rho1, b2 = 1 - x * x - y1 * y1;
  if (b2 < 0) return null;
  const z1 = Math.sqrt(b2), sp1 = y1 * cd1 + z1 * sd1, cp1 = Math.sqrt(Math.max(0, 1 - sp1 * sp1));
  const theta = Math.atan2(x, z1 * cd1 - y1 * sd1) / DEG;
  return {lat: Math.atan2(sp1, Math.sqrt(1 - E2) * cp1) / DEG, lon: wrap180(theta - poly(E.mu, t) + 0.00417807 * E.dT)};
}
/* outline of the umbra (k = 2) or penumbra (k = 1) on the ground at time t, as lat/lon points */
function shadowOutline(E, t, k = 2, n = 72) {
  const out = [], c = axisPoint(E, t);
  for (let i = 0; i <= n; i++) {
    const a = i / n * 2 * Math.PI; let L = Math.abs(poly(k === 2 ? E.l2 : E.l1, t)), p = null;
    for (let it = 0; it < 3; it++) {
      p = axisPoint(E, t, L * Math.cos(a), L * Math.sin(a)); if (!p) break;
      const zeta = fundamental(E, t, p.lat, p.lon)[2];
      L = Math.abs(poly(k === 2 ? E.l2 : E.l1, t) - zeta * (k === 2 ? E.tanf2 : E.tanf1));
    }
    out.push(p);
  }
  return c ? out : out;
}
/* contact times (Besselian t, hours) at a fixed point: the two roots of umbraMiss around tc */
function contacts(E, lat, lon, h, tc) {
  if (umbraMiss(E, tc, lat, lon, h) >= 0) return null;
  const root = (a, b) => { let fa = umbraMiss(E, a, lat, lon, h); for (let i = 0; i < 60; i++) { const m = (a + b) / 2, fm = umbraMiss(E, m, lat, lon, h); if ((fm < 0) === (fa < 0)) { a = m; fa = fm; } else b = m; } return (a + b) / 2; };
  let a = tc, b = tc; while (umbraMiss(E, a, lat, lon, h) < 0 && tc - a < 0.5) a -= 1 / 120;
  while (umbraMiss(E, b, lat, lon, h) < 0 && b - tc < 0.5) b += 1 / 120;
  return [root(a, a + 1 / 120), root(b - 1 / 120, b)];
}
/* the shadow centre every step seconds over the valid range of the elements, with running distance on each ground */
function track(E, step = 20) {
  const day = eclDay(E), out = [];
  for (let t = -3; t <= 3 + 1e-9; t += step / 3600) {
    const p = axisPoint(E, t); if (!p) continue;
    const ms = day + (t + E.t0 - E.dT / 3600) * 3.6e6;
    const prev = out[out.length - 1];
    const G = prev ? prev.G + sphereAngle(prev.lat, prev.lon, p.lat, p.lon) * KM_PER_DEG : 0;
    const D = prev ? prev.D + discKm(prev.lat, prev.lon, p.lat, p.lon) : 0;
    out.push({t, ms, lat: p.lat, lon: p.lon, G, D});
  }
  return out;
}
/* interpolate a track field at a value of another (monotonic) field */
function interp(tr, key, val, outKey) {
  if (!tr.length || val < tr[0][key] || val > tr[tr.length - 1][key]) return null;
  let lo = 0, hi = tr.length - 1;
  while (hi - lo > 1) { const m = (lo + hi) >> 1; if (tr[m][key] <= val) lo = m; else hi = m; }
  const a = tr[lo], b = tr[hi], f = b[key] === a[key] ? 0 : (val - a[key]) / (b[key] - a[key]);
  return a[outKey] + f * (b[outKey] - a[outKey]);
}
/* where (as a time on the observed track) the shadow of each case is at time ms, all cases agreeing at msSync.
   A, C: the observed time. B: moves along the track at the disc speed over globe ground. D: at the globe speed over the disc. */
function shadowTime(mode, tr, ms, msSync) {
  if (mode === "A" || mode === "C") return ms;
  const [run, place] = mode === "B" ? ["D", "G"] : ["G", "D"];
  const r0 = interp(tr, "ms", msSync, run), r1 = interp(tr, "ms", ms, run), p0 = interp(tr, "ms", msSync, place);
  if (r0 === null || r1 === null || p0 === null) return null;
  return interp(tr, place, p0 + (r1 - r0), "ms");
}
/* inverse: the time at which the shadow of a case reaches the place the observed shadow had at msObs */
function caseTimeAt(mode, tr, msObs, msSync) {
  if (mode === "A" || mode === "C") return msObs;
  const [run, place] = mode === "B" ? ["D", "G"] : ["G", "D"];
  const p0 = interp(tr, "ms", msSync, place), p1 = interp(tr, "ms", msObs, place), r0 = interp(tr, "ms", msSync, run);
  if (p0 === null || p1 === null || r0 === null) return null;
  return interp(tr, run, r0 + (p1 - p0), "ms");
}

/* a point a fraction f of the way along the shortest route from a to b: great circle on the globe, straight line on the disc.
   f outside 0..1 continues the same route. */
function routePoint(flat, a, b, f) {
  if (flat) { const A = discXY(a.lat, a.lon), B = discXY(b.lat, b.lon); return discLatLon(A[0] + f * (B[0] - A[0]), A[1] + f * (B[1] - A[1])); }
  const va = vec(a.lon, a.lat), vb = vec(b.lon, b.lat), d = sphereAngle(a.lat, a.lon, b.lat, b.lon) * DEG, s = Math.sin(d);
  const [lo, la] = radec(va.map((c, i) => c * Math.sin((1 - f) * d) / s + vb[i] * Math.sin(f * d) / s));
  return {lat: la, lon: wrap180(lo)};
}
const routeKm = (flat, a, b) => flat ? discKm(a.lat, a.lon, b.lat, b.lon) : sphereAngle(a.lat, a.lon, b.lat, b.lon) * KM_PER_DEG;
/* an aircraft leaves a (lat, lon, h, ms) at speed v (m/s over the case's ground) on the shortest route to b.
   Returns its place at ms and whether it is inside the umbra of the case (the observed umbra at shadowTime). */
function aircraft(E, tr, mode, a, b, v, msSync, ms) {
  const flat = MODES[mode].flat, f = (ms - a.ms) / 1000 * v / 1000 / routeKm(flat, a, b), p = routePoint(flat, a, b, f);
  const h = a.h + (b.h - a.h) * Math.min(1, Math.max(0, f)), ts = shadowTime(mode, tr, ms, msSync);
  return {lat: p.lat, lon: p.lon, h, f, inside: ts !== null && umbraMiss(E, besT(E, ts), p.lat, p.lon, h) < 0};
}
/* seconds the aircraft spends inside the case's umbra between ms0 and ms1, and the first and last moment */
function timeInUmbra(E, tr, mode, a, b, v, msSync, ms0, ms1, step = 1) {
  let s = 0, first = null, last = null;
  for (let ms = ms0; ms <= ms1; ms += step * 1000) if (aircraft(E, tr, mode, a, b, v, msSync, ms).inside) { s += step; if (first === null) first = ms; last = ms; }
  return {s, first, last};
}

const api = {eclDay, routePoint, routeKm, aircraft, timeInUmbra, DEG, R_KM, KM_PER_DEG, OMEGA, wrap180, wrap360, jdUTC, gmst, gast, nutation, sun, apparent, gp, sphereAngle, sphereBearing,
  discXY, discLatLon, discKm, discBearing, dome, observed, vSphere, vDisc, MODES, modelLon, groundSpeed,
  poly, besT, fundamental, umbraMiss, axisPoint, shadowOutline, contacts, track, interp, shadowTime, caseTimeAt};
root.SGC = api;
if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
