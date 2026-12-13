(() => {
"use strict";
const D = window.DORIS, LANDR = window.LAND || [], PG = window.PGRID, INFO = window.SIMINFO || {};
let COR = Array.isArray(window.CORROBORATION) ? window.CORROBORATION : [];
const R = 6371.0, DEG = Math.PI / 180, C = 299792458;
const $ = s => document.querySelector(s);
const fmt = (x, n = 1) => (x == null || !isFinite(x)) ? "" : Number(x).toLocaleString("en-US", {minimumFractionDigits: n, maximumFractionDigits: n});
const hms = s => { s = ((s % 86400) + 86400) % 86400; const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, x = s - h * 3600 - m * 60; return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${x.toFixed(x % 1 ? 3 : 0).padStart(x % 1 ? 6 : 2, "0")}`; };
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));

/* ---------------- projections (km) ---------------- */
const PROJ = {
  globe: {name: "Globe", note: "Sphere, R = 6,371 km, seen from space (orthographic). Drag to turn it."},
  disc: {name: "Flat disc", note: "Azimuthal equidistant about the North Pole: the usual one-pole flat map. Distance from the North Pole is true; the South Pole is the rim."},
  dualpole: {name: "Dual-pole (AE about 0°, 0°)", note: "Azimuthal equidistant about latitude 0°, longitude 0°: two poles on one flat sheet. The point 0°, 180° becomes the whole rim."},
  presenter: {name: "Presenter's map", note: "The presenter's own drawn grid, digitised: rings every 15° about each pole and the drawn meridians every 15°, at the map's own scale (9.41 px per degree on the 0° side)."}
};
const view = {proj: "globe", prev: null, t0: 0, morph: 1, lam0: 175, phi0: 5, zoom: {globe: 1, disc: 1, dualpole: 1, presenter: 1}, pan: {globe: [0, 0], disc: [0, 0], dualpole: [0, 0], presenter: [0, 0]}};
const ext = {globe: R * 1.05, disc: Math.PI * R * 1.02, dualpole: Math.PI * R * 1.02, presenter: 0};
(() => { let m = 0; for (const row of PG.x_km) for (const v of row) m = Math.max(m, Math.abs(v)); for (const row of PG.y_km) for (const v of row) m = Math.max(m, Math.abs(v)); ext.presenter = m * 1.02; })();

function presKm(lat, lon) {
  lon = ((lon + 180) % 360 + 360) % 360 - 180;
  const i = lat + 90, j = lon + 180;
  const i0 = Math.min(Math.max(Math.floor(i), 0), 179), j0 = Math.min(Math.max(Math.floor(j), 0), 359), fi = i - i0, fj = j - j0;
  const X = PG.x_km, Y = PG.y_km;
  if (lat > -1 && lat < 0) {
    const x0 = (1 - fj) * X[i0][j0] + fj * X[i0][j0 + 1], y0 = (1 - fj) * Y[i0][j0] + fj * Y[i0][j0 + 1];
    const x1 = (1 - fj) * PG.x0s_km[j0] + fj * PG.x0s_km[j0 + 1], y1 = (1 - fj) * PG.y0s_km[j0] + fj * PG.y0s_km[j0 + 1];
    return [(1 - fi) * x0 + fi * x1, (1 - fi) * y0 + fi * y1];
  }
  const a = (1 - fj) * X[i0][j0] + fj * X[i0][j0 + 1], b = (1 - fj) * X[i0 + 1][j0] + fj * X[i0 + 1][j0 + 1];
  const c = (1 - fj) * Y[i0][j0] + fj * Y[i0][j0 + 1], d = (1 - fj) * Y[i0 + 1][j0] + fj * Y[i0 + 1][j0 + 1];
  return [(1 - fi) * a + fi * b, (1 - fi) * c + fi * d];
}
function projKm(p, lat, lon) {
  const la = lat * DEG, lo = lon * DEG;
  if (p === "globe") {
    const l0 = view.lam0 * DEG, f0 = view.phi0 * DEG, dl = lo - l0;
    const cosc = Math.sin(f0) * Math.sin(la) + Math.cos(f0) * Math.cos(la) * Math.cos(dl);
    return [R * Math.cos(la) * Math.sin(dl), R * (Math.cos(f0) * Math.sin(la) - Math.sin(f0) * Math.cos(la) * Math.cos(dl)), cosc > 0];
  }
  if (p === "disc") { const rho = R * (Math.PI / 2 - la); return [rho * Math.sin(lo), -rho * Math.cos(lo), true]; }
  if (p === "dualpole") {
    const c = Math.acos(Math.max(-1, Math.min(1, Math.cos(la) * Math.cos(lo)))), k = c > 1e-9 ? c / Math.sin(c) : 1;
    return [R * k * Math.cos(la) * Math.sin(lo), R * k * Math.sin(la), c < Math.PI - 1e-6];
  }
  const q = presKm(lat, lon); return [q[0], q[1], true];
}
let W = 800, H = 600;
function scaleOf(p) { return Math.min(W, H) * 0.46 / ext[p] * view.zoom[p]; }
function scr1(p, lat, lon) {
  const q = projKm(p, lat, lon), s = scaleOf(p), pan = view.pan[p];
  return [W / 2 + pan[0] + q[0] * s, H / 2 + pan[1] - q[1] * s, q[2]];
}
// globe view of a point given in Earth-fixed km (X, Y, Z); vis false when hidden behind the Earth
function scr3(X, Y, Z) {
  const l0 = view.lam0 * DEG, f0 = view.phi0 * DEG, sl = Math.sin(l0), cl = Math.cos(l0), sf = Math.sin(f0), cf = Math.cos(f0);
  const x = -sl * X + cl * Y, y = -sf * cl * X - sf * sl * Y + cf * Z, d = cf * cl * X + cf * sl * Y + sf * Z;
  const s = scaleOf("globe"), pan = view.pan.globe; return [W / 2 + pan[0] + x * s, H / 2 + pan[1] - y * s, d > 0 || x * x + y * y > R * R, d];
}
function ease(t) { return t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }
function scr(lat, lon) {
  if (view.morph >= 1 || !view.prev) return scr1(view.proj, lat, lon);
  const a = scr1(view.prev, lat, lon), b = scr1(view.proj, lat, lon), t = ease(view.morph);
  return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, t < .5 ? a[2] : b[2]];
}
function curProj() { return view.morph >= 1 ? view.proj : null; }

/* ---------------- canvas ---------------- */
const cv = $("#map"), ctx = cv.getContext("2d");
let DPR = 1;
function resize() { const r = cv.getBoundingClientRect(); DPR = window.devicePixelRatio || 1; W = r.width; H = r.height; cv.width = W * DPR; cv.height = H * DPR; ctx.setTransform(DPR, 0, 0, DPR, 0, 0); dirty = true; }
window.addEventListener("resize", resize);

// polyline with tear detection: geographic points [[lat,lon],...]
const tearsNow = [];
function path(pts, style, opts = {}) {
  ctx.beginPath(); let pen = false, prev = null, prevG = null;
  const tearPx = Math.max(W, H) * 0.12;
  for (const g of pts) {
    const s = scr(g[0], g[1]);
    if (!s[2]) { pen = false; prev = null; prevG = g; continue; }
    if (prev) {
      const jump = Math.hypot(s[0] - prev[0], s[1] - prev[1]);
      const geo = prevG ? Math.abs(g[0] - prevG[0]) + Math.min(Math.abs(g[1] - prevG[1]), 360 - Math.abs(g[1] - prevG[1])) : 0;
      if (!opts.noTear && jump > tearPx && geo < 8) { pen = false; if (opts.tears) tearsNow.push([prev, s]); }
    }
    if (pen) ctx.lineTo(s[0], s[1]); else { ctx.moveTo(s[0], s[1]); pen = true; }
    prev = s; prevG = g;
  }
  Object.assign(ctx, style); ctx.stroke();
}
function gc(a, b, n = 32) { // great-circle points between [lat,lon] a and b
  const v = p => [Math.cos(p[0] * DEG) * Math.cos(p[1] * DEG), Math.cos(p[0] * DEG) * Math.sin(p[1] * DEG), Math.sin(p[0] * DEG)];
  const A = v(a), B = v(b); const w = Math.acos(Math.max(-1, Math.min(1, A[0] * B[0] + A[1] * B[1] + A[2] * B[2]))); const out = [];
  for (let i = 0; i <= n; i++) { const t = i / n; const s1 = w > 1e-9 ? Math.sin((1 - t) * w) / Math.sin(w) : 1 - t, s2 = w > 1e-9 ? Math.sin(t * w) / Math.sin(w) : t;
    const x = s1 * A[0] + s2 * B[0], y = s1 * A[1] + s2 * B[1], z = s1 * A[2] + s2 * B[2]; out.push([Math.atan2(z, Math.hypot(x, y)) / DEG, Math.atan2(y, x) / DEG]); }
  return out;
}
const scanImg = new Image(); scanImg.src = "img/scan_rings.jpg";
const scanImg2 = new Image(); scanImg2.src = "img/scan_meridians.jpg";
const MATCHED = window.MATCHED || {windows: [], laser_stations: {}, slr_min: []};
const L = {event: false, pings: false, flights: false, flown: false, cables: false, fals: false, match: false, beacons: true, gnss: false, airports: false, slr: true, land: true, grat: true, track: true, links: true, scan: false, scan2: false, labels: true, wholeday: false};

/* ---------------- time and satellite ---------------- */
let lastWin = null;
let T = 17 * 3600 + 5 * 60, playing = false, speed = 60, lastFrame = 0, dirty = true;
function satAt(t) {
  const tr = D.track, i = Math.min(Math.max(Math.floor(t / 20), 0), tr.length - 2), a = tr[i], b = tr[i + 1], f = (t - a[0]) / (b[0] - a[0]);
  let dl = b[2] - a[2]; if (dl > 180) dl -= 360; if (dl < -180) dl += 360;
  let lon = a[2] + f * dl; lon = ((lon + 180) % 360 + 360) % 360 - 180;
  return [a[1] + f * (b[1] - a[1]), lon, a[3] + f * (b[3] - a[3])];
}
function tracking(t) {
  const out = [];
  for (const [code, ws] of Object.entries(D.track_windows)) for (const w of ws) if (t >= w[0] - 5 && t <= w[1] + 5) { out.push(code); break; }
  return out;
}

/* ---------------- stations ---------------- */
const STA = [];
for (const b of Object.values(D.beacons)) STA.push({kind: "beacon", code: b.code, name: b.name, lat: b.lat, lon: b.lon, h: b.h, ref: b});
for (const g of D.gnss) STA.push({kind: "gnss", code: g.code, name: g.name, lat: g.lat, lon: g.lon, h: g.h, ref: g});
for (const a of D.airports) STA.push({kind: "airport", code: a.code, name: a.name, lat: a.lat, lon: a.lon, ref: a});
function slrStations() {
  const m = {};
  for (const e of COR) if (isFinite(e.lat) && isFinite(e.lon)) { const k = e.station; (m[k] = m[k] || {kind: "slr", code: k.split(" ")[0], name: k, lat: e.lat, lon: e.lon, items: []}).items.push(e); }
  return Object.values(m);
}
let SLR = slrStations();
const sel = {a: null, b: null, pass: null};
const KCOL = {beacon: "#ffc428", gnss: "#4fd18b", airport: "#38d6e0", slr: "#b48cff"};
let MB = new Set(), ML = new Set();
for (const w of MATCHED.windows) { w.beacons.forEach(b => MB.add(b)); w.stations.forEach(x => ML.add(x)); }
function curWin() { return MATCHED.windows.find(w => T >= w.start - 15 && T <= w.end + 15) || null; }
const hiddenSta = new Set();
function visibleSta() {
  const st = !(window.SIM && SIM.satTab) || SIM.satTab();
  return visibleSta0().filter(s => !(s.kind === "beacon" && (hiddenSta.has(s.code) || (window.SIM && SIM.focusOn && SIM.focusOn() && s.code !== "BETB"))) && (st || (s.kind !== "beacon" && s.kind !== "slr")));
}
function visibleSta0() {
  if (L.match) return STA.concat(SLR).filter(s => (s.kind === "beacon" && MB.has(s.code)) || (s.kind === "slr" && ML.has(s.code)));
  return STA.concat(SLR).filter(s => (s.kind === "beacon" && L.beacons) || (s.kind === "gnss" && L.gnss) || (s.kind === "airport" && L.airports) || (s.kind === "slr" && L.slr)); }

/* ---------------- draw ---------------- */
function draw() {
  tearsNow.length = 0;
  ctx.clearRect(0, 0, W, H);
  const p = curProj();
  if (p === "globe" || (!p && (view.proj === "globe" || view.prev === "globe"))) {
    const s = scaleOf("globe"), pan = view.pan.globe; const g = ctx.createRadialGradient(W / 2 + pan[0] - R * s * .3, H / 2 + pan[1] - R * s * .3, R * s * .1, W / 2 + pan[0], H / 2 + pan[1], R * s);
    g.addColorStop(0, "#16304f"); g.addColorStop(1, "#0b1626");
    if (p === "globe") { ctx.beginPath(); ctx.arc(W / 2 + pan[0], H / 2 + pan[1], R * s, 0, 2 * Math.PI); ctx.fillStyle = g; ctx.fill(); ctx.strokeStyle = "#2f4a70"; ctx.lineWidth = 1.2; ctx.stroke(); }
  }
  if (p === "presenter" && (L.scan || L.scan2)) {
    const s = scaleOf("presenter"), k = PG.km_per_px, pan = view.pan.presenter;
    const x0 = W / 2 + pan[0] - PG.centre_px[0] * k * s, y0 = H / 2 + pan[1] - PG.centre_px[1] * k * s;
    ctx.globalAlpha = .55;
    if (L.scan && scanImg.complete) ctx.drawImage(scanImg, x0, y0, 4608 * k * s, 3456 * k * s);
    if (L.scan2 && scanImg2.complete) ctx.drawImage(scanImg2, x0, y0, 4608 * k * s, 3456 * k * s);
    ctx.globalAlpha = 1;
  }
  if ((p === "disc" || p === "dualpole")) { const s = scaleOf(p), pan = view.pan[p]; ctx.beginPath(); ctx.arc(W / 2 + pan[0], H / 2 + pan[1], Math.PI * R * s, 0, 2 * Math.PI); ctx.fillStyle = "#0d1626"; ctx.fill(); ctx.strokeStyle = "#2f4a70"; ctx.stroke(); }
  ctx.globalAlpha = L.match ? 0.35 : 1;
  if (L.grat) {
    for (let lat = -75; lat <= 75; lat += 15) { const pts = []; for (let lon = -180; lon <= 180; lon += 2) pts.push([lat, lon]); path(pts, {strokeStyle: lat === 0 ? "#3d5a86" : "#1f2c42", lineWidth: lat === 0 ? 1.3 : 0.8}); }
    for (let lon = -180; lon < 180; lon += 15) { const pts = []; for (let lat = -89.5; lat <= 89.5; lat += 1.5) pts.push([lat, lon]); path(pts, {strokeStyle: lon === 0 || lon === -180 ? "#3d5a86" : "#1f2c42", lineWidth: lon === 0 || lon === -180 ? 1.3 : 0.8}); }
  }
  if (L.land) for (const ring of LANDR) path(ring.map(q => [q[1], q[0]]), {strokeStyle: "#7f93ad", lineWidth: 1.0});
  ctx.globalAlpha = 1;
  // track
  const sat = satAt(T);
  const satOn = !(window.SIM && SIM.satTab) || SIM.satTab(); SIM.satDrawn = false;
  if (L.event) { if (window.SIM && SIM.drawLayers) SIM.drawLayers(); finishEvent(); return; }
  if (L.track && satOn) {
    const span = L.wholeday ? [0, 86400] : [T - 56 * 60, T + 56 * 60];
    const pts = []; for (let t = Math.max(0, span[0]); t <= Math.min(86400, span[1]); t += 20) { const q = satAt(t); pts.push([q[0], q[1]]); }
    path(pts, {strokeStyle: "rgba(255,196,40,.85)", lineWidth: 2}, {tears: true});
  }
  if (window.SIM && SIM.drawLayers) SIM.drawLayers();
  // tracking links
  const trk = satOn ? tracking(T) : [];
  const cw = L.match ? curWin() : null;
  const lt = window.SIM && SIM.tab && SIM.tab() === "laser" && SIM.laserActive && SIM.laserActive();
  if ((L.links || L.match) && !lt) for (const c of trk) { if (L.match && !MB.has(c)) continue; const b = D.beacons[c]; if (b) path(gc([sat[0], sat[1]], [b.lat, b.lon], 24), {strokeStyle: "rgba(56,214,224,.9)", lineWidth: L.match ? 2 : 1.3}); }
  if (cw && !lt && satOn) for (const code of cw.stations) { const ls = MATCHED.laser_stations[code]; const near = cw.points.some(p => p.station === code && Math.abs(p.t - T) <= 90) || (T >= cw.start && T <= cw.end);
    if (ls && near) path(gc([sat[0], sat[1]], [ls[1], ls[2]], 24), {strokeStyle: "rgba(180,140,255,.95)", lineWidth: 2.4}); }
  if (L.match && window.SIM && SIM.tab && SIM.tab() !== "laser") { if (cw !== lastWin) { lastWin = cw; if (cw) showMatch(cw); } }
  // tears
  for (const [a, b] of tearsNow) {
    ctx.save(); ctx.setLineDash([5, 5]); ctx.strokeStyle = "#ff6b6b"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke(); ctx.restore();
    for (const q of [a, b]) { ctx.strokeStyle = "#ff6b6b"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(q[0] - 5, q[1] - 5); ctx.lineTo(q[0] + 5, q[1] + 5); ctx.moveTo(q[0] + 5, q[1] - 5); ctx.lineTo(q[0] - 5, q[1] + 5); ctx.stroke(); }
  }
  // stations
  const trkSet = new Set(trk);
  for (const s of visibleSta()) {
    const q = scr(s.lat, s.lon); if (!q[2]) continue;
    const on = trkSet.has(s.code) && s.kind === "beacon", isSel = sel.a === s || sel.b === s;
    const dim = window.SIM && SIM.staDim ? SIM.staDim(s) : false; ctx.globalAlpha = dim ? 0.22 : 1;
    ctx.fillStyle = KCOL[s.kind]; ctx.strokeStyle = isSel ? "#fff" : "#000"; ctx.lineWidth = isSel ? 2.5 : 1;
    const r = (on ? 5.5 : 3.6) + (isSel ? 2 : 0);
    ctx.beginPath();
    if (s.kind === "beacon") ctx.arc(q[0], q[1], r, 0, 2 * Math.PI);
    else if (s.kind === "gnss") { ctx.moveTo(q[0], q[1] - r - 1); ctx.lineTo(q[0] + r, q[1] + r); ctx.lineTo(q[0] - r, q[1] + r); ctx.closePath(); }
    else if (s.kind === "airport") ctx.rect(q[0] - r + .5, q[1] - r + .5, 2 * r - 1, 2 * r - 1);
    else { ctx.moveTo(q[0], q[1] - r - 1); ctx.lineTo(q[0] + r + 1, q[1]); ctx.lineTo(q[0], q[1] + r + 1); ctx.lineTo(q[0] - r - 1, q[1]); ctx.closePath(); }
    ctx.fill(); ctx.stroke();
    if (!dim && (L.labels || L.match) && (L.match || on || isSel || (s.kind === "beacon" && view.zoom[view.proj] > 1.6))) { ctx.font = "12px system-ui"; ctx.fillStyle = isSel ? "#fff" : "#cfe7ff"; ctx.fillText(s.code, q[0] + 7, q[1] - 6); }
    ctx.globalAlpha = 1;
  }
  // distance line A-B
  const dsOn = window.SIM && SIM.dsActive && SIM.dsActive();
  if (sel.a && sel.b && !dsOn) path(gc([sel.a.lat, sel.a.lon], [sel.b.lat, sel.b.lon], 64), {strokeStyle: "#ffffff", lineWidth: 2}, {tears: false});
  if (sel.a && sel.b && !dsOn && view.proj !== "globe" && view.morph >= 1) { const a = scr(sel.a.lat, sel.a.lon), b = scr(sel.b.lat, sel.b.lon); ctx.save(); ctx.setLineDash([3, 4]); ctx.strokeStyle = "#ffc428"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke(); ctx.restore(); }
  // satellite
  const q = scr(sat[0], sat[1]);
  if (satOn) SIM.satDrawn = true;
  if (q[2] && satOn) { ctx.fillStyle = "#fff"; ctx.strokeStyle = "#ffc428"; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(q[0], q[1], 6, 0, 2 * Math.PI); ctx.fill(); ctx.stroke(); ctx.font = "bold 12px system-ui"; ctx.fillStyle = "#ffe9a6"; ctx.fillText("Sentinel-6A", q[0] + 9, q[1] + 4); }
  $("#clock").textContent = (SIM.clockDay ? SIM.clockDay() : "1 Dec 2026") + "  " + hms(Math.floor(T)) + " UTC";
  if (!satOn) { $("#satread").textContent = SIM.altRead ? SIM.altRead() : ""; $("#tearnote").style.display = tearsNow.length ? "block" : "none"; return; }
  $("#satread").textContent = `Sentinel-6A (element set, SGP4): ${fmt(sat[0], 2)}°, ${fmt(sat[1], 2)}°, ${fmt(sat[2], 0)} km up. Beacons heard now: ${trk.length ? trk.join(", ") : "none"}`;
  $("#tearnote").style.display = tearsNow.length ? "block" : "none";
}
function finishEvent() {
  for (const [a, b] of tearsNow) { ctx.save(); ctx.setLineDash([5, 5]); ctx.strokeStyle = "#ff6b6b"; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke(); ctx.restore(); }
  const ev = SIM.eventClock(); const t = Math.max(0, ev.t);
  $("#clock").textContent = "15 Jan 2022  " + hms(Math.floor(4 * 3600 + 14 * 60 + 45 + t)).slice(0, 8) + " UTC  (+" + Math.floor(t / 3600) + " h " + String(Math.floor(t / 60) % 60).padStart(2, "0") + " min)";
  $("#satread").textContent = "Hunga Tonga-Hunga Ha'apai eruption. Red circle: a wave at 312.5 m/s from the source, drawn on the sphere and carried into the current map. Stations turn colour when their measured arrival has passed.";
  $("#tearnote").style.display = tearsNow.length ? "block" : "none";
}
function loop(ts) {
  if (playing) { const dt = Math.min(0.1, (ts - lastFrame) / 1000);
    if (L.event) { const ev = SIM.eventClock(); ev.t += dt * speed; if (ev.t > 43200) ev.t = 0; $("#slider").value = ev.t; }
    else { T += dt * speed; if (T > 86399) T = 0; $("#slider").value = T; } dirty = true; }
  lastFrame = ts;
  if (view.morph < 1) { view.morph = Math.min(1, (ts - view.t0) / 900); dirty = true; }
  if (window.SIM && SIM.animating && SIM.animating()) dirty = true;
  if (dirty) { draw(); dirty = false; }
  requestAnimationFrame(loop);
}

/* ---------------- interaction ---------------- */
let drag = null;
cv.addEventListener("mousedown", e => { drag = {x: e.clientX, y: e.clientY, moved: false, lam0: view.lam0, phi0: view.phi0, pan: view.pan[view.proj].slice()}; cv.classList.add("drag"); });
window.addEventListener("mouseup", e => {
  cv.classList.remove("drag");
  if (drag && !drag.moved) pick(e);
  drag = null;
});
window.addEventListener("mousemove", e => {
  if (!drag) { if (e.target === cv && window.SIM && SIM.hover) { const r = cv.getBoundingClientRect(); SIM.hover(e.clientX - r.left, e.clientY - r.top); } return; } const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (Math.abs(dx) + Math.abs(dy) > 3) drag.moved = true;
  if (view.proj === "globe") { const s = scaleOf("globe"); view.lam0 = drag.lam0 - dx / (R * s) / DEG; view.phi0 = Math.max(-89, Math.min(89, drag.phi0 + dy / (R * s) / DEG)); }
  else view.pan[view.proj] = [drag.pan[0] + dx, drag.pan[1] + dy];
  dirty = true;
});
cv.addEventListener("wheel", e => { e.preventDefault(); const f = Math.exp(-e.deltaY * 0.0012), p = view.proj, z0 = view.zoom[p], z1 = Math.max(p === "globe" ? .12 : .4, Math.min(40, z0 * f));
  const r = cv.getBoundingClientRect(), mx = e.clientX - r.left - W / 2, my = e.clientY - r.top - H / 2, pan = view.pan[p];
  if (p !== "globe") view.pan[p] = [mx - (mx - pan[0]) * z1 / z0, my - (my - pan[1]) * z1 / z0];
  view.zoom[p] = z1; dirty = true; }, {passive: false});
function pick(e) {
  const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let best = null, bd = 14;
  for (const s of visibleSta()) { const q = scr(s.lat, s.lon); if (!q[2]) continue; const d = Math.hypot(q[0] - x, q[1] - y); if (d < bd) { bd = d; best = s; } }
  if (window.SIM && SIM.dsActive && SIM.dsActive()) { if (best) { SIM.stationClicked(best); return; } if (!SIM.pickLine(x, y)) SIM.clearSel(); return; }
  if (!best) return;
  if (e.shiftKey || (sel.a && !sel.b && sel.a !== best)) sel.b = best;
  else if (sel.a === best) { sel.a = sel.b; sel.b = null; }
  else if (sel.b === best) sel.b = null;
  else { sel.a = best; sel.b = null; }
  showStation(); showDist(); dirty = true;
}
function setProj(p) {
  if (p === view.proj) return; view.prev = view.proj; view.proj = p; view.morph = 0; view.t0 = performance.now();
  document.querySelectorAll("#projbtns button").forEach(b => b.classList.toggle("on", b.dataset.p === p));
  $("#projnote").innerHTML = `<b>${PROJ[p].name}.</b> ${PROJ[p].note}`; $("#scanrow").style.display = p === "presenter" ? "block" : "none";
  showDist(); dirty = true; if (window.SIM && SIM.onProj) SIM.onProj();
}

/* ---------------- station panel ---------------- */
function passesOf(code) { return D.passes.filter(p => p.code === code); }
function showStation() {
  const s = sel.a, box = $("#station");
  if (!s) { box.innerHTML = `<h2>Station: DORIS beacons and the satellite</h2><p>The satellite is <b>Sentinel-6A (sea-level satellite, 1,345 km up)</b>. It is used here because its DORIS receiver logged the island beacons on 1 December 2026: every beacon it heard, with the time, from the raw data.</p><p class="muted">Click a beacon on the map for its passes, its measured closest approaches and its raw records. Click a second station (or shift-click) to measure the distance between them on every map.</p>`; return; }
  let h = `<h2>${esc(s.name)} <span class="pill a">${esc(s.code)}</span></h2><div class="kv">`;
  h += `<span>Kind</span><span>${{beacon: "DORIS ground beacon", gnss: "GNSS survey station", airport: "Airport (flight end point)", slr: "Laser ranging station (ILRS)"}[s.kind]}</span>`;
  h += `<span>Latitude</span><span>${fmt(s.lat, 5)}°</span><span>Longitude</span><span>${fmt(s.lon, 5)}°</span>`;
  if (s.h != null) h += `<span>Height</span><span>${fmt(s.h, 1)} m</span>`;
  if (s.kind === "beacon") h += `<span>DOMES</span><span>${esc(s.ref.domes)}</span><span>Source</span><span>${esc(s.ref.source)}</span>`;
  if (s.kind === "gnss") h += `<span>Epoch</span><span>${esc(s.ref.epoch)}</span><span>Source</span><span><a href="${esc(s.ref.source)}">${esc(s.ref.source)}</a></span>`;
  h += `</div>`;
  if (s.kind === "beacon") {
    const ps = passesOf(s.code);
    h += `<h3>Passes on 1 December 2026 (${ps.length})</h3><div class="tw"><table><tr><th>Heard (UTC)</th><th>Measured TCA</th><th class="n">σ (s)</th><th>Result</th></tr>`;
    ps.forEach((p, i) => { h += `<tr class="click${sel.pass === p ? " sel" : ""}" data-i="${D.passes.indexOf(p)}"><td>${hms(p.start).slice(0, 8)} to ${hms(p.end).slice(0, 8)}</td><td>${p.tca != null ? hms(p.tca) : ""}</td><td class="n">${p.sigma_s != null ? fmt(p.sigma_s, 3) : ""}</td><td>${p.status === "ok" ? "TCA measured" : esc(p.status)}</td></tr>`; });
    h += `</table></div><h3>Range rate for the selected pass</h3><canvas class="plot" id="rrplot"></canvas><div class="muted" id="rrnote">Pick a pass. Click a point on the plot to see its raw RINEX lines.</div><h3>Raw RINEX lines</h3><div id="rawsta" class="muted">Pick a pass.</div>`;
  }
  if (s.kind === "slr") {
    const it = s.items.slice().sort((a, b) => a.time_utc < b.time_utc ? -1 : 1);
    const dd = it.map(e => e.diff_km).filter(isFinite); const rms = Math.sqrt(dd.reduce((a, b) => a + b * b, 0) / Math.max(1, dd.length));
    h += `<h3>Laser ranges to Sentinel-6A (${it.length})</h3><p class="muted">Measured minus predicted range: rms ${fmt(rms, 2)} km.</p><div class="tw"><table><tr><th>UTC</th><th class="n">Range (km)</th><th class="n">Predicted</th><th class="n">Diff</th></tr>` +
      it.slice(0, 400).map(e => `<tr class="click" data-crd="${esc(crdKey(s.code, e.time_utc))}"><td>${esc(e.time_utc.slice(0, 19).replace("T", " "))}</td><td class="n">${fmt(e.value, 3)}</td><td class="n">${fmt(e.tle_range_km, 3)}</td><td class="n">${fmt(e.diff_km, 3)}</td></tr>`).join("") + `</table></div>`;
  }
  box.innerHTML = h;
  box.querySelectorAll("tr.click[data-crd]").forEach(tr => tr.addEventListener("click", () => { const k = window.PUB && PUB.laser_crd_index && PUB.laser_crd_index[tr.dataset.crd]; if (k && SIM.openFile) SIM.openFile(k[0], {line: k[1]}); }));
  box.querySelectorAll("tr.click[data-i]").forEach(tr => tr.addEventListener("click", () => { sel.pass = D.passes[+tr.dataset.i]; showStation(); if (sel.pass.tca != null) { T = sel.pass.tca; $("#slider").value = T; dirty = true; } }));
  if (s.kind === "beacon" && sel.pass && sel.pass.code === s.code) plotPass(sel.pass);
}
function crdKey(code, iso) { const d = new Date(iso); const sod = d.getUTCHours() * 3600 + d.getUTCMinutes() * 60 + d.getUTCSeconds() + (+(iso.match(/\.(\d+)/) || [0, "0"])[1].padEnd(6, "0").slice(0, 6)) / 1e6;
  return `${code}|${iso.slice(0, 10).replace(/-/g, "")}|${(Math.round(sod * 1000) / 1000)}`; }
function plotPass(p) {
  const c = $("#rrplot"); if (!c || !p.t) return; const r = c.getBoundingClientRect(), dpr = window.devicePixelRatio || 1; c.width = r.width * dpr; c.height = r.height * dpr;
  const g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0); const w = r.width, hh = r.height, m = {l: 44, r: 10, t: 10, b: 24};
  const t0 = p.t[0], t1 = p.t[p.t.length - 1]; let ymax = 0; for (const v of p.rr) ymax = Math.max(ymax, Math.abs(v)); ymax = Math.max(ymax, 1000) * 1.08;
  const X = t => m.l + (t - t0) / (t1 - t0) * (w - m.l - m.r), Y = v => m.t + (1 - (v + ymax) / (2 * ymax)) * (hh - m.t - m.b);
  g.strokeStyle = "#263043"; g.lineWidth = 1; g.beginPath(); g.moveTo(m.l, Y(0)); g.lineTo(w - m.r, Y(0)); g.stroke();
  g.fillStyle = "#8f9bb0"; g.font = "10.5px system-ui"; for (const v of [-6000, -3000, 0, 3000, 6000]) if (Math.abs(v) < ymax) g.fillText((v / 1000) + " km/s", 2, Y(v) + 3);
  g.fillText(hms(t0).slice(0, 8), m.l, hh - 6); g.fillText(hms(t1).slice(0, 8), w - m.r - 48, hh - 6);
  g.strokeStyle = "rgba(180,140,255,.8)"; g.setLineDash([4, 3]); g.beginPath(); p.model.forEach((v, i) => { const x = X(p.t[i]), y = Y(v); i ? g.lineTo(x, y) : g.moveTo(x, y); }); g.stroke(); g.setLineDash([]);
  g.fillStyle = "#38d6e0"; p.t.forEach((t, i) => { g.fillRect(X(t) - 1.2, Y(p.rr[i]) - 1.2, 2.4, 2.4); });
  if (p.tca != null) { g.strokeStyle = "#ffc428"; g.lineWidth = 1.5; g.beginPath(); g.moveTo(X(p.tca), m.t); g.lineTo(X(p.tca), hh - m.b); g.stroke(); g.fillStyle = "#ffc428"; g.fillText("TCA " + hms(p.tca), Math.min(X(p.tca) + 4, w - 110), m.t + 10); }
  $("#rrnote").innerHTML = `Cyan: measured range rate, λ1 × ΔL1 / Δt from the raw phase (λ1 = ${fmt(D.lambda1_m * 100, 4)} cm), with the sign and a constant ${fmt(p.const_ms, 1)} m/s fitted. Violet dashes: element-set model. Gold: measured TCA, where the measured curve crosses zero (straight-line fit within ±40 s). ${p.tle_minus_meas_s != null ? `Element set minus measured TCA: ${fmt(p.tle_minus_meas_s, 3)} s.` : ""}`;
  c.onclick = ev => { const rr = c.getBoundingClientRect(); const x = ev.clientX - rr.left; let bi = 0, bd = 1e9; p.t.forEach((t, i) => { const d = Math.abs(X(t) - x); if (d < bd) { bd = d; bi = i; } }); showRawFor(p.code, p.t[bi], "#rawsta"); };
  showRawFor(p.code, p.tca != null ? p.tca : p.t[Math.floor(p.t.length / 2)], "#rawsta");
}

/* ---------------- raw RINEX ---------------- */
let RL = null, EP = null, D2C = D.dmap, C2D = {};
for (const [k, v] of Object.entries(D2C)) C2D[v] = k;
async function rawIndex() {
  if (RL) return; const txt = window.RINEX_RAW || (window.SIM && SIM.textOf ? await SIM.textOf("doris/s6arx26335.001") : ""); if (RL) return; RL = txt.split("\n"); EP = [];
  for (let i = 0; i < RL.length; i++) { const l = RL[i]; if (l[0] !== ">") continue; const p = l.slice(1).trim().split(/\s+/);
    const s = (+p[3]) * 3600 + (+p[4]) * 60 + parseFloat(p[5]) + parseFloat(p[8]) - D.tai_utc_s; EP.push([s, i]); }
}
function epochAt(s) { let lo = 0, hi = EP.length - 1; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (EP[m][0] < s) lo = m; else hi = m; } return Math.abs(EP[lo][0] - s) < Math.abs(EP[hi][0] - s) ? lo : hi; }
function epochBlock(ei, code) {
  const i = EP[ei][1], j = ei + 1 < EP.length ? EP[ei + 1][1] : RL.length; const id = C2D[code]; const out = []; let inB = false, L1 = null;
  for (let k = i; k < j; k++) { const l = RL[k]; if (k === i) { out.push(esc(l)); continue; }
    if (/^D\d\d/.test(l)) inB = l.slice(0, 3) === id; const line = inB ? `<span class="hl">${esc(l)}</span>` : esc(l); out.push(line);
    if (inB && /^D\d\d/.test(l)) L1 = parseFloat(l.slice(3, 17)); }
  return {html: out.join("\n"), L1};
}
async function showRawFor(code, s, target) {
  await rawIndex(); if (!RL || !RL.length) { $(target).innerHTML = "Raw file not loaded."; return; }
  const ei = epochAt(s), b = epochBlock(ei, code), b0 = ei > 0 ? epochBlock(ei - 1, code) : null;
  let deriv = "";
  if (b.L1 != null && b0 && b0.L1 != null) { const dt = EP[ei][0] - EP[ei - 1][0], rr = D.lambda1_m * (b.L1 - b0.L1) / dt;
    deriv = `<div class="formula">range rate = λ1 × (L1₂ − L1₁) / (t₂ − t₁)\n           = ${fmt(D.lambda1_m, 6)} m × (${fmt(b.L1, 3)} − ${fmt(b0.L1, 3)}) / ${fmt(dt, 3)} s\n           = ${fmt(rr, 1)} m/s (before the pass's sign and constant)</div>`; }
  $(target).innerHTML = `<div class="muted">Epoch at ${hms(EP[ei][0])} UTC (receiver time on the &gt; line; UTC = receiver time + clock offset − ${D.tai_utc_s} s). Highlighted: ${esc(code)} (${esc(C2D[code] || "")}). Observation types: L1 L2 C1 C2 W1 W2 F P T H.</div><pre class="raw">${b.html}</pre>${deriv}`;
}

/* ---------------- distances ---------------- */
function vincenty(f1, l1, f2, l2) {
  const a = 6378137, f = 1 / 298.257223563, b = (1 - f) * a, L = (l2 - l1) * DEG, U1 = Math.atan((1 - f) * Math.tan(f1 * DEG)), U2 = Math.atan((1 - f) * Math.tan(f2 * DEG));
  const sU1 = Math.sin(U1), cU1 = Math.cos(U1), sU2 = Math.sin(U2), cU2 = Math.cos(U2); let lam = L, it = 0, sl, cl, ss, cs, sig, sa, c2a, c2m;
  do { sl = Math.sin(lam); cl = Math.cos(lam); ss = Math.hypot(cU2 * sl, cU1 * sU2 - sU1 * cU2 * cl); if (ss === 0) return 0; cs = sU1 * sU2 + cU1 * cU2 * cl; sig = Math.atan2(ss, cs);
    sa = cU1 * cU2 * sl / ss; c2a = 1 - sa * sa; c2m = c2a ? cs - 2 * sU1 * sU2 / c2a : 0; const Cc = f / 16 * c2a * (4 + f * (4 - 3 * c2a)); const lp = lam;
    lam = L + (1 - Cc) * f * sa * (sig + Cc * ss * (c2m + Cc * cs * (-1 + 2 * c2m * c2m))); if (Math.abs(lam - lp) < 1e-12) break; } while (++it < 200);
  if (it >= 200) return NaN; const u2 = c2a * (a * a - b * b) / (b * b), A = 1 + u2 / 16384 * (4096 + u2 * (-768 + u2 * (320 - 175 * u2))), B = u2 / 1024 * (256 + u2 * (-128 + u2 * (74 - 47 * u2)));
  const ds = B * ss * (c2m + B / 4 * (cs * (-1 + 2 * c2m * c2m) - B / 6 * c2m * (-3 + 4 * ss * ss) * (-3 + 4 * c2m * c2m))); return b * A * (sig - ds) / 1000;
}
function flatKm(p, a, b) { const A = projKm(p, a.lat, a.lon), B = projKm(p, b.lat, b.lon); return Math.hypot(A[0] - B[0], A[1] - B[1]); }
function showDist() {
  const box = $("#dist"), a = sel.a, b = sel.b;
  if (!a || !b) { box.innerHTML = `<h2>Distance</h2><p class="muted">Select two stations.</p>`; return; }
  const f1 = a.lat * DEG, f2 = b.lat * DEG, dl = (b.lon - a.lon) * DEG;
  const t1 = Math.sin(f1) * Math.sin(f2), t2 = Math.cos(f1) * Math.cos(f2) * Math.cos(dl), cc = t1 + t2, c = Math.acos(Math.max(-1, Math.min(1, cc)));
  const cdeg = c / DEG, gkm = R * c, vk = vincenty(a.lat, a.lon, b.lat, b.lon);
  const rows = ["disc", "dualpole", "presenter"].map(p => { const k = flatKm(p, a, b); return `<tr><td class="c-${p}">${PROJ[p].name}</td><td class="n">${fmt(k, 0)}</td><td class="n">${fmt(k / 1.852, 0)}</td><td class="n">${fmt(k / gkm, 2)}×</td></tr>`; }).join("");
  box.innerHTML = `<h2>Distance <span class="pill a">${esc(a.code)}</span> to <span class="pill b">${esc(b.code)}</span></h2>
  <div class="formula">Central angle c:
cos c = sin φ1 sin φ2 + cos φ1 cos φ2 cos Δλ
      = sin(${fmt(a.lat, 4)}°) sin(${fmt(b.lat, 4)}°) + cos(${fmt(a.lat, 4)}°) cos(${fmt(b.lat, 4)}°) cos(${fmt(b.lon - a.lon, 4)}°)
      = ${fmt(t1, 6)} + ${fmt(t2, 6)} = ${fmt(cc, 6)}
c     = ${fmt(cdeg, 4)}° = ${fmt(c, 6)} rad

Globe:  R × c = 6,371 km × ${fmt(c, 6)} = ${fmt(gkm, 1)} km
WGS84 ellipsoid (Vincenty): ${fmt(vk, 1)} km
Navigator's rule (1′ of arc = 1 nmi): ${fmt(cdeg, 4)}° × 60 = ${fmt(cdeg * 60, 1)} nmi (${fmt(cdeg * 60 * 1.852, 1)} km)</div>
  <h3>Straight line on each flat map</h3><table><tr><th>Map</th><th class="n">km</th><th class="n">nmi</th><th class="n">vs globe</th></tr>${rows}</table>`;
}

/* ---------------- derivation section ---------------- */
const KEYS = [["globe", "Globe (R 6,371 km)"], ["disc", "Flat disc"], ["dualpole", "Dual-pole AE"], ["presenter", "Presenter's map"]];
const KC = {globe: "#4fd18b", disc: "#5aa9ff", dualpole: "#b48cff", presenter: "#ff6b6b"};
function orbitList() { const s = new Set(D.segments.map(x => x.orbit)); return [...s].sort((a, b) => a - b); }
function showLap(o) {
  const S = D.segments.filter(x => x.orbit === o);
  let h = `<table><tr><th>Segment</th><th>TCA from</th><th class="n">ΔTCA (s)</th>` + KEYS.map(([k, n]) => `<th class="n c-${k}">${n}: km</th><th class="n c-${k}">km/s</th>`).join("") + `</tr>`;
  for (const x of S) h += `<tr class="click" data-t="${x.ta}"><td>${x.a} → ${x.b}</td><td>${hms(x.ta)}</td><td class="n">${fmt(x.dt, 2)}</td>` + KEYS.map(([k]) => `<td class="n">${fmt(x[k + "_km"], 0)}</td><td class="n">${fmt(x[k + "_kms"], 3)}</td>`).join("") + `</tr>`;
  const tot = {}; KEYS.forEach(([k]) => tot[k] = S.reduce((a, x) => a + x[k + "_km"], 0)); const tt = S.reduce((a, x) => a + x.dt, 0);
  h += `<tr><th>Lap total</th><th></th><th class="n">${fmt(tt, 1)}</th>` + KEYS.map(([k]) => `<th class="n">${fmt(tot[k], 0)}</th><th class="n">${fmt(tot[k] / tt, 3)}</th>`).join("") + `</tr></table>`;
  $("#laptable").innerHTML = h;
  $("#laptable").querySelectorAll("tr.click").forEach(tr => tr.addEventListener("click", () => { T = +tr.dataset.t; $("#slider").value = T; dirty = true; window.scrollTo({top: 0, behavior: "smooth"}); }));
  // stats
  let st = `<table><tr><th>Map</th><th class="n">min km/s</th><th class="n">median</th><th class="n">max</th><th class="n">max / min</th></tr>`;
  for (const [k, n] of KEYS) { const v = S.map(x => x[k + "_kms"]).sort((a, b) => a - b); if (!v.length) continue; st += `<tr><td class="c-${k}">${n}</td><td class="n">${fmt(v[0], 3)}</td><td class="n">${fmt(v[v.length >> 1], 3)}</td><td class="n">${fmt(v[v.length - 1], 3)}</td><td class="n">${fmt(v[v.length - 1] / v[0], 2)}</td></tr>`; }
  $("#lapstats").innerHTML = st + "</table>";
  plotLap(S);
}
function plotLap(S) {
  const c = $("#lapplot"), r = c.getBoundingClientRect(), dpr = window.devicePixelRatio || 1; c.width = r.width * dpr; c.height = r.height * dpr; const g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0);
  const w = r.width, hh = r.height, m = {l: 54, r: 14, t: 14, b: 30}; if (!S.length) return;
  const t0 = S[0].ta, t1 = S[S.length - 1].tb; const lo = Math.log10(3), hi = Math.log10(150);
  const X = t => m.l + (t - t0) / (t1 - t0) * (w - m.l - m.r), Y = v => m.t + (1 - (Math.log10(Math.max(v, 3)) - lo) / (hi - lo)) * (hh - m.t - m.b);
  g.font = "11px system-ui"; g.fillStyle = "#8f9bb0"; g.strokeStyle = "#1f2a3d";
  for (const v of [3, 5, 7, 10, 20, 50, 100, 150]) { g.beginPath(); g.moveTo(m.l, Y(v)); g.lineTo(w - m.r, Y(v)); g.stroke(); g.fillText(v + " km/s", 4, Y(v) + 4); }
  g.fillText(hms(t0).slice(0, 8), m.l, hh - 8); g.fillText(hms(t1).slice(0, 8), w - m.r - 50, hh - 8); g.fillText("ground speed between consecutive measured TCAs (log scale)", m.l + 90, hh - 8);
  for (const [k] of KEYS) { g.strokeStyle = KC[k]; g.lineWidth = k === "globe" ? 2.6 : 1.8; g.beginPath(); S.forEach((x, i) => { const xa = X(x.ta), xb = X(x.tb), y = Y(x[k + "_kms"]); if (i === 0) g.moveTo(xa, y); else g.lineTo(xa, y); g.lineTo(xb, y); }); g.stroke(); }
}
function allDayStats() {
  let h = `<table><tr><th>Map</th><th class="n">segments</th><th class="n">min km/s</th><th class="n">median</th><th class="n">max</th><th class="n">max / min</th></tr>`;
  for (const [k, n] of KEYS) { const v = D.segments.map(x => x[k + "_kms"]).sort((a, b) => a - b); h += `<tr><td class="c-${k}">${n}</td><td class="n">${v.length}</td><td class="n">${fmt(v[0], 3)}</td><td class="n">${fmt(v[v.length >> 1], 3)}</td><td class="n">${fmt(v[v.length - 1], 3)}</td><td class="n">${fmt(v[v.length - 1] / v[0], 2)}</td></tr>`; }
  $("#daystats").innerHTML = h + "</table>";
  const P = D.period; $("#period").innerHTML = `<p>Ascending equator crossings found from the measured chain (foot-point latitude interpolated between consecutive measured TCAs): ${P.measured_crossings_s.length}. Periods between them (min): ${P.periods_min.map(x => fmt(x, 2)).join(", ")}.</p><p><b>Median ${fmt(P.median_min, 3)} min</b>. Element set (mean motion): ${fmt(P.element_set_min, 3)} min.</p>`;
  const ok = D.passes.filter(p => p.status === "ok").length; $("#passcount").textContent = `${ok} of ${D.passes.length} passes`;
  const st = {}; D.passes.forEach(p => st[p.status] = (st[p.status] || 0) + 1); $("#passstatus").innerHTML = Object.entries(st).map(([k, v]) => `<span class="pill">${esc(k === "ok" ? "TCA measured" : k)}: ${v}</span>`).join(" ");
}

/* ---------------- raw viewer section ---------------- */
function rawViewer() {
  const sb = $("#rv_beacon"); sb.innerHTML = Object.keys(D.beacons).sort().map(c => `<option>${c}</option>`).join(""); sb.value = "BETB";
  const go = () => { const p = $("#rv_time").value.split(":").map(Number); const s = (p[0] || 0) * 3600 + (p[1] || 0) * 60 + (p[2] || 0); showRawFor(sb.value, s, "#rv_out"); };
  $("#rv_go").onclick = go;
  $("#rv_prev").onclick = async () => { await rawIndex(); const p = $("#rv_time").value.split(":").map(Number); const s = p[0] * 3600 + p[1] * 60 + (p[2] || 0); const ei = Math.max(0, epochAt(s) - 1); $("#rv_time").value = hms(EP[ei][0]).slice(0, 8); go(); };
  $("#rv_next").onclick = async () => { await rawIndex(); const p = $("#rv_time").value.split(":").map(Number); const s = p[0] * 3600 + p[1] * 60 + (p[2] || 0); const ei = Math.min(EP.length - 1, epochAt(s) + 1); $("#rv_time").value = hms(EP[ei][0]).slice(0, 8); go(); };
  $("#rv_hdr").onclick = () => { $("#rv_out").innerHTML = `<pre class="raw">${esc(D.rinex_header)}</pre>`; };
}

/* ---------------- corroboration ---------------- */
function corroboration() {
  SLR = slrStations();
  const box = $("#cor");
  if (!COR.length) { box.innerHTML = `<p class="muted">No corroboration file loaded (data/corroboration.js or a JSON file chosen below).</p>`; return; }
  const by = {}; for (const e of COR) (by[e.station] = by[e.station] || []).push(e);
  let h = `<p>${COR.length} independent measurements from ${Object.keys(by).length} stations. Click a row to select the station on the map.</p><div class="tw" style="max-height:340px"><table><tr><th>Station</th><th>Type</th><th class="n">n</th><th>First (UTC)</th><th>Last</th><th class="n">rms measured − predicted (km)</th></tr>`;
  for (const [k, v] of Object.entries(by).sort()) { const d = v.map(e => e.diff_km).filter(isFinite); const rms = d.length ? Math.sqrt(d.reduce((a, b) => a + b * b, 0) / d.length) : NaN; const ts = v.map(e => e.time_utc).sort();
    h += `<tr class="click" data-k="${esc(k)}"><td>${esc(k)}</td><td>${esc(v[0].type)}</td><td class="n">${v.length}</td><td>${esc(ts[0].slice(0, 16).replace("T", " "))}</td><td>${esc(ts[ts.length - 1].slice(0, 16).replace("T", " "))}</td><td class="n">${fmt(rms, 3)}</td></tr>`; }
  box.innerHTML = h + `</table></div>`;
  box.querySelectorAll("tr.click").forEach(tr => tr.addEventListener("click", () => { const s = SLR.find(x => x.name === tr.dataset.k); if (s) { L.slr = true; $("#l_slr").checked = true; sel.a = s; sel.b = null; showStation(); showDist(); dirty = true; window.scrollTo({top: 0, behavior: "smooth"}); } }));
  const tk = $("#ticks"); tk.innerHTML = ""; for (const e of COR) if (e.time_utc && e.time_utc.startsWith("2026-12-01")) { const d = new Date(e.time_utc); const s = d.getUTCHours() * 3600 + d.getUTCMinutes() * 60 + d.getUTCSeconds(); const i = document.createElement("i"); i.style.left = (s / 86400 * 100) + "%"; i.title = e.station + " " + e.time_utc; tk.appendChild(i); }
  dirty = true;
}

/* ---------------- DORIS + laser ---------------- */
function showMatch(w) {
  const box = $("#station"), c = MATCHED.c || 299792458;
  let h = `<h2>Matched window ${hms(w.start).slice(0, 8)} to ${hms(w.end).slice(0, 8)} UTC</h2>
  <p>Laser: ${w.stations.map(x => `<span class="pill" style="border-color:#b48cff;color:#b48cff">${esc(x)}</span>`).join("")} DORIS: ${w.beacons.map(x => `<span class="pill b">${esc(x)}</span>`).join("")}</p>
  <p class="muted">${w.n_laser} laser normal points and ${w.n_doris_epochs} DORIS beacon epochs within 10 s of them.</p>
  <div class="warnbox">Two separate measurements of the same satellite at the same moments. The laser station on the ground times a light pulse out to the satellite and back (two-way, measured on the ground). The DORIS receiver on the satellite counts the Doppler of beacon tones (one-way, logged on board). Both agree with one orbit, the element set: the laser ranges to within ${fmt(w.max_abs_laser_diff_km, 2)} km, the DORIS range rates to within ${fmt(w.max_abs_rr_diff_ms, 1)} m/s after each pass's constant beacon offset.</div>
  <h3>Laser normal points</h3><div class="tw"><table><tr><th>UTC</th><th>Station</th><th class="n">tof (s)</th><th class="n">c × tof / 2 (km)</th><th class="n">element set (km)</th><th class="n">diff (m)</th><th class="n">elev.</th></tr>`;
  w.points.forEach((p, i) => { h += `<tr class="click" data-i="${i}"><td>${hms(p.t)}</td><td>${esc(p.station)}</td><td class="n">${p.tof.toFixed(12)}</td><td class="n">${fmt(p.range_km, 3)}</td><td class="n">${fmt(p.pred_km, 3)}</td><td class="n">${fmt(p.diff_km * 1000, 0)}</td><td class="n">${fmt(p.elev, 1)}°</td></tr>`; });
  h += `</table></div><h3>DORIS at the same epochs</h3><div class="tw"><table><tr><th>Laser UTC</th><th>Beacon</th><th>DORIS UTC</th><th class="n">measured (m/s)</th><th class="n">element set (m/s)</th><th class="n">diff (m/s)</th></tr>`;
  for (const r of w.doris) h += `<tr class="click" data-b="${esc(r.beacon)}" data-t="${r.t}"><td>${hms(r.laser_t).slice(0, 8)}</td><td>${esc(r.beacon)}</td><td>${hms(r.t)}</td><td class="n">${fmt(r.rr_ms, 1)}</td><td class="n">${fmt(r.model_ms, 1)}</td><td class="n">${fmt(r.diff_ms, 2)}</td></tr>`;
  h += `</table></div><p class="muted">Range rate = λ1 × ΔL1 / Δt from the raw phase, with the pass's sign and constant offset (beacon frequency) fitted. Laser: range = c × tof / 2, c = 299,792,458 m/s, no refraction correction (a few metres).</p>
  <h3>Raw laser record (CRD, file ${esc(MATCHED.np2)})</h3><pre class="raw" id="mcrd">Click a laser row.</pre><h3>Raw DORIS record</h3><div id="mrinex" class="muted">Click a DORIS row (or a laser row: its first beacon).</div>`;
  box.innerHTML = h;
  const showP = i => { const p = w.points[i]; $("#mcrd").innerHTML = p.raw.map(l => l.startsWith("11 ") ? `<span class="hl">${esc(l)}</span>` : esc(l)).join("\n") + `\n\n<span class="muted">11: time of day (s, UTC), two-way time of flight (s) ...  20: pressure, temperature, humidity  30: azimuth, elevation (deg)</span>`;
    const r = w.doris.find(x => x.laser_t === p.t); if (r) showRawFor(r.beacon, r.t, "#mrinex"); };
  box.querySelectorAll("tr.click[data-i]").forEach(tr => tr.addEventListener("click", () => { showP(+tr.dataset.i); T = w.points[+tr.dataset.i].t; $("#slider").value = T; dirty = true; }));
  box.querySelectorAll("tr.click[data-b]").forEach(tr => tr.addEventListener("click", () => showRawFor(tr.dataset.b, +tr.dataset.t, "#mrinex")));
  if (w.points.length) showP(0);
}
function jumpWin(dir) {
  const W2 = MATCHED.windows; if (!W2.length) return;
  let w = dir > 0 ? W2.find(x => x.start > T + 16) || W2[0] : [...W2].reverse().find(x => x.start < T - 16) || W2[W2.length - 1];
  T = w.start; $("#slider").value = T; lastWin = null; faceSat(); dirty = true;
}
function faceSat() { const q = satAt(T); view.lam0 = q[1]; view.phi0 = Math.max(-60, Math.min(60, q[0])); }
function setMatch(on) {
  if (L.match === on) return; L.match = on; if ($("#l_match")) $("#l_match").checked = on; if ($("#matchbtn")) $("#matchbtn").classList.toggle("on", on); $("#mnav").style.display = on ? "inline-flex" : "none";
  if (on) { L.slr = true; $("#l_slr").checked = true; lastWin = null; sel.a = sel.b = null; sel.pass = null; showDist(); faceSat(); } else { lastWin = null; }
  dirty = true;
}
function heightCheck() {
  const S = (MATCHED.slr_min || []).slice().sort((a, b) => a.min_range_km - b.min_range_km);
  if (!S.length) { $("#hcheck").innerHTML = "<p class='muted'>No data.</p>"; return; }
  const el = S.filter(x => x.measured_elevation_deg != null);
  let h = `<p>Shortest laser range in each of ${S.length} pass segments (23 November to 2 December 2026). The shortest of all: <b>${fmt(S[0].min_range_km, 1)} km</b> (${esc(S[0].station)}, ${esc(S[0].time_utc.slice(0, 16).replace("T", " "))} UTC). A height of 62 miles (100 km) has been put forward for satellites on the dual-pole map. A pulse to an object 100 km up and back takes about 0.00067 s; the shortest measured time of flight here is ${fmt(S[0].min_range_km * 2 / 299792.458, 5)} s.</p>
  <div class="formula">Height from a measured range ρ and the elevation e of the telescope:
globe (radius R = 6,371 km):  h = √(R² + ρ² + 2 R ρ sin e) − R
flat plane:                   h = ρ sin e</div><table><tr><th>Station</th><th>UTC</th><th class="n">range (km)</th><th class="n">elevation</th><th class="n">globe h (km)</th><th class="n">flat-plane h (km)</th></tr>`;
  for (const x of el) h += `<tr><td>${esc(x.station)}</td><td>${esc(x.time_utc.slice(0, 19).replace("T", " "))}</td><td class="n">${fmt(x.min_range_km, 1)}</td><td class="n">${fmt(x.measured_elevation_deg, 2)}°</td><td class="n"><b>${fmt(x.height_globe_km, 1)}</b></td><td class="n">${fmt(x.height_flat_plane_km, 1)}</td></tr>`;
  h += `</table><p class="muted">Three passes measured at three elevations: on the globe they give one height (${el.map(x => fmt(x.height_globe_km, 1)).join(", ")} km); on a flat plane three different heights (${el.map(x => fmt(x.height_flat_plane_km, 1)).join(", ")} km).</p>
  <h3>All pass segments</h3><div class="tw"><table><tr><th>Station</th><th>UTC</th><th class="n">points</th><th class="n">shortest range (km)</th></tr>` + S.map(x => `<tr><td>${esc(x.station)}</td><td>${esc(x.time_utc.slice(0, 19).replace("T", " "))}</td><td class="n">${x.points}</td><td class="n">${fmt(x.min_range_km, 1)}</td></tr>`).join("") + `</table></div>`;
  $("#hcheck").innerHTML = h;
}

/* ---------------- init ---------------- */
window.SIM = Object.assign(window.SIM || {}, {esc, fmt, hms, L, projKm, path, gc, scr, get ctx() { return ctx; }, view, redraw: () => { dirty = true; },
  setProjNow: p => { view.prev = null; view.proj = p; view.morph = 1; document.querySelectorAll("#projbtns button").forEach(b => b.classList.toggle("on", b.dataset.p === p)); dirty = true; if (SIM.onProj) SIM.onProj(); },
  drawNow: () => draw(), scr3, scale3: () => scaleOf("globe"), satAt, stationSelected: () => sel.a || sel.b, pause: () => { playing = false; $("#play").textContent = "Play"; }, time: () => T, tracking: t => tracking(t),
  play: sp => { speed = sp; $("#speed").value = String(sp); playing = true; $("#play").textContent = "Pause"; }, hiddenSta, showRawFor: (c, t, el) => showRawFor(c, t, el),
  setTime: t => { if (!L.event) { T = t; $("#slider").value = T; } dirty = true; }, setMatch: on => setMatch(on),
  setEventMode: on => { const sl = $("#slider"); if (on) { sl.max = 43200; sl.value = SIM.eventClock().t; L.match && setMatch(false); } else { sl.max = 86399; sl.value = T; } dirty = true; }});
function init() {
  resize();
  document.querySelectorAll("#projbtns button").forEach(b => b.addEventListener("click", () => setProj(b.dataset.p)));
  $("#projnote").innerHTML = `<b>${PROJ.globe.name}.</b> ${PROJ.globe.note}`;
  for (const k of Object.keys(L)) { const el = $("#l_" + k); if (el) { el.checked = L[k]; el.addEventListener("change", () => { L[k] = el.checked; dirty = true; }); } }
  const sl = $("#slider"); sl.max = 86399; sl.value = T; sl.addEventListener("input", () => { if (L.event) SIM.eventClock().t = +sl.value; else T = +sl.value; dirty = true; });
  $("#play").addEventListener("click", () => { playing = !playing; $("#play").textContent = playing ? "Pause" : "Play"; });
  $("#speed").addEventListener("change", e => speed = +e.target.value);
  $("#clear").addEventListener("click", () => { sel.a = sel.b = null; sel.pass = null; showStation(); showDist(); dirty = true; });
  $("#cor_file").addEventListener("change", e => { const f = e.target.files[0]; if (!f) return; const r = new FileReader(); r.onload = () => { try { const j = JSON.parse(r.result); COR = Array.isArray(j) ? j : (j.items || []); corroboration(); } catch (err) { alert("Not a JSON list: " + err); } }; r.readAsText(f); });
  const ol = orbitList(), os = $("#orbit"); os.innerHTML = ol.map(o => `<option value="${o}">Lap ${o} (${D.segments.filter(x => x.orbit === o).length} segments)</option>`).join("");
  let bestO = ol[0], bn = 0; for (const o of ol) { const n = D.segments.filter(x => x.orbit === o).length; if (n > bn) { bn = n; bestO = o; } } os.value = bestO; os.addEventListener("change", () => showLap(+os.value));
  if ($("#matchbtn")) $("#matchbtn").addEventListener("click", () => setMatch(!L.match)); if ($("#l_match")) $("#l_match").addEventListener("change", e => setMatch(e.target.checked));
  $("#mprev").addEventListener("click", () => jumpWin(-1)); $("#mnext").addEventListener("click", () => jumpWin(1));
  const mt = $("#mticks"); for (const w of MATCHED.windows) { const i = document.createElement("i"); i.style.left = (w.start / 86400 * 100) + "%"; i.style.width = Math.max(3, (w.end - w.start) / 86400 * 100 * W / 100) + "px"; i.title = `${hms(w.start).slice(0, 8)} ${w.stations.join(", ")} + ${w.beacons.join(", ")}`; i.onclick = () => { T = w.start; $("#slider").value = T; lastWin = null; faceSat(); dirty = true; }; mt.appendChild(i); }
  heightCheck();
  showStation(); showDist(); allDayStats(); showLap(bestO); rawViewer(); corroboration();
  sel.a = sel.b = null; sel.pass = null;
  const hp = new URLSearchParams(location.hash.slice(1));
  if (hp.get("t")) { T = +hp.get("t"); sl.value = T; }
  if (hp.get("p") && PROJ[hp.get("p")]) { setProj(hp.get("p")); view.morph = 1; }
  if (hp.get("match")) setMatch(true);
  if (hp.get("scan")) { L.scan = true; $("#l_scan").checked = true; }
  showStation(); showDist();
  if (SIM.initPublic) SIM.initPublic();
  requestAnimationFrame(loop);
  draw();
  document.body.dataset.ok = "1"; document.body.dataset.beacons = String(Object.keys(D.beacons).length); document.body.dataset.passes = String(D.passes.filter(p => p.status === "ok").length); document.body.dataset.cor = String(COR.length); document.body.dataset.matched = String(MATCHED.windows.length);
}
window.addEventListener("error", e => { document.body.dataset.jserror = String(e.message); });
if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
