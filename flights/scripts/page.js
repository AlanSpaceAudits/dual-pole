"use strict";
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const J = id => JSON.parse(document.getElementById(id).textContent);
const DATA_TEXT = document.getElementById("d-data").textContent;
const D = JSON.parse(DATA_TEXT), PG = J("d-pg"), LANDJ = J("d-land"), META = J("d-meta"), SHOTS = J("d-shots");
const DEG = Math.PI / 180, R = 6371.0;
const C = Object.fromEntries(D._fix_columns.map((c, i) => [c.name, i]));
const FL = D.flights, FBYID = Object.fromEntries(FL.map(f => [f.id, f]));
const esc = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const fmt = (v, n = 1) => v == null || Number.isNaN(v) ? "" : Number(v).toLocaleString("en-US", {minimumFractionDigits: n, maximumFractionDigits: n});
const utc = t => new Date(t * 1000).toISOString().slice(0, 19).replace("T", " ");
const hms = s => s ? s.slice(11, 19) : "";
const sod = s => Date.parse(s) / 1000;
const GAP = 600, REC = "#4fd1ff";
const gapTxt = sec => { const m = Math.round(sec / 60); return m >= 60 ? `${Math.floor(m / 60)} h ${String(m % 60).padStart(2, "0")} min` : `${m} min`; };
const fdef = k => ((D._fields[k] || (Object.entries(D._fields).find(([n]) => n.split(" / ").includes(k)) || [])[1]) || {}).definition || "";

/* ---------------- land ---------------- */
const dec = e => { const pts = []; let x = e[0], y = e[1]; pts.push([y / 1000, x / 1000]);
  for (let i = 2; i < e.length; i += 2) { x += e[i]; y += e[i + 1]; pts.push([y / 1000, x / 1000]); } return pts; };
const LAND = LANDJ.rings.map(([ni, e]) => dec(e)), LNAME = LANDJ.rings.map(([ni]) => LANDJ.names[ni]);
const BORD = J("d-borders").lines.map(dec);
/* label positions: island groups at the vertex-weighted centre of their Natural Earth rings (longitudes unwrapped), airports of the flight set */
const GROUPS = [["Hawaii", /^(Hawai‘i|Maui|O‘ahu|Kaua‘i|Moloka‘i|Läna‘i|Ni‘ihau),/], ["Fiji", /(^Fiji$|, Fiji$)/], ["Samoa", /^(Savai‘i|Upolu), Samoa/],
  ["Tonga", /^(Tonga|Tongatapu, Tonga)$/], ["Cook Islands", /^(Cook Islands, New Zealand|Aitutaki, Cook Islands|Mangaia, Cook Islands)$/],
  ["French Polynesia", /(French Polynesia, France|, French Polynesia)$/], ["Kiribati (Kiritimati)", /^Kiritimati, Kiribati$/], ["Kiribati (Tarawa)", /^Tarawa, Kiribati$/],
  ["New Caledonia", /^(New Caledonia, France|Île de Pins, New Caledonia|Îles Loyauté, New Caledonia)$/], ["New Zealand", /^New Zealand$/, [-48, -34, 165, 179]]];
const LABELS = (() => { const out = [];
  const seen = new Set(); for (const f of FL) for (const a of [f.airport_origin, f.airport_destination]) if (!seen.has(a.code)) { seen.add(a.code); out.push({t: a.code, lat: a.lat, lon: a.lon, ap: true}); }
  for (const [t, re, bb] of GROUPS) { let la = 0, lo = 0, n = 0, ref = null;
    LAND.forEach((r, i) => { if (!re.test(LNAME[i])) return; for (const p of r) { if (bb && (p[0] < bb[0] || p[0] > bb[1] || p[1] < bb[2] || p[1] > bb[3])) continue;
      if (ref === null) ref = p[1]; const l = ((p[1] - ref + 540) % 360) - 180 + ref; la += p[0]; lo += l; n++; } });
    if (n) out.push({t, lat: la / n, lon: ((lo / n + 540) % 360) - 180, ap: false}); }
  return out; })();

/* ---------------- presenter's sheet (same bilinear lookup as presenter_proj.proj) ---------------- */
function presKm(lat, lon) {
  lon = ((lon + 180) % 360 + 360) % 360 - 180;
  const i = lat + 90, j = lon + 180, X = PG.x, Y = PG.y;
  const i0 = Math.min(Math.max(Math.floor(i), 0), 179), j0 = Math.min(Math.max(Math.floor(j), 0), 359), fi = i - i0, fj = j - j0;
  if (lat > -1 && lat < 0) {
    const x0 = (1 - fj) * X[i0][j0] + fj * X[i0][j0 + 1], y0 = (1 - fj) * Y[i0][j0] + fj * Y[i0][j0 + 1];
    const x1 = (1 - fj) * PG.x0s[j0] + fj * PG.x0s[j0 + 1], y1 = (1 - fj) * PG.y0s[j0] + fj * PG.y0s[j0 + 1];
    return [(1 - fi) * x0 + fi * x1, (1 - fi) * y0 + fi * y1];
  }
  const a = (1 - fj) * X[i0][j0] + fj * X[i0][j0 + 1], b = (1 - fj) * X[i0 + 1][j0] + fj * X[i0 + 1][j0 + 1];
  const c = (1 - fj) * Y[i0][j0] + fj * Y[i0][j0 + 1], d = (1 - fj) * Y[i0 + 1][j0] + fj * Y[i0 + 1][j0 + 1];
  return [(1 - fi) * a + fi * b, (1 - fi) * c + fi * d];
}
// the comparison map: the presenter's sheet (DP) or the one-pole flat disc (AE: 111.195 km per degree north-south, each ring 2πR(90° − φ) around)
function aeKm(lat, lon) { const c = 6371 * (90 - lat) * Math.PI / 180, l = lon * Math.PI / 180; return [c * Math.cos(l), c * Math.sin(l)]; }   // laid out as Gleason's map: Greenwich to the right, 90° E at the top, 180° to the left
let projSheet = presKm;
let SHEET_EXT = (() => { let m = 0; for (const A of [PG.x, PG.y]) for (const r of A) for (const v of r) m = Math.max(m, Math.abs(v)); return m * 1.03; })();
let LAND_SHEET = LAND.map(r => r.map(p => presKm(p[0], p[1]))), BORD_SHEET = BORD.map(r => r.map(p => presKm(p[0], p[1])));
const DP_EXT = SHEET_EXT, ML = () => st.model === "ae" ? "AE" : "DP", MN = () => st.model === "ae" ? "the AE flat disc" : "the presenter's sheet";

/* ---------------- state ---------------- */
const st = {f: null, t: 0, play: false, rate: 600, last: 0, log: true,
  model: "dp", globe: {lam0: -170, phi0: 0, zoom: 1.6, pan: [0, 0]}, sheet: {zoom: 1, pan: [0, 0]}, sort: {k: "date_utc", d: 1}};

/* ---------------- tabs and hash ---------------- */
const TABS = [["flights", "Flights"], ["routes", "Routes"], ["summary", "Summary of checks"], ["claim", "Claim 3 and outcome"], ["how", "How this was computed"], ["sources", "Data sources"]];
function showTab(k) { for (const [id] of TABS) { $(`#v-${id}`).classList.toggle("on", id === k); $(`#tab-${id}`).classList.toggle("on", id === k); }
  if (k === "flights") { resizeAll(); draw(); }
  if (k === "summary") buildSummary(); }
$("#tabs").innerHTML = TABS.map(([k, n]) => `<button id="tab-${k}" data-k="${k}">${n}</button>`).join("");
$("#tabs").onclick = e => { const k = e.target.dataset.k; if (!k) return; history.replaceState(null, "", "#tab-" + k); showTab(k); };
function hashParams() { const h = decodeURIComponent(location.hash.slice(1)); const [main, ...rest] = h.split("&");
  const p = new URLSearchParams(rest.join("&")); return {main, p}; }
function applyHash() {
  const {main, p} = hashParams();
  if (main.startsWith("flight-") && FBYID[main]) { showTab("flights"); selectFlight(main, false); }
  else if (main.startsWith("route-")) { showTab("routes"); const r = document.getElementById(main); if (r) { $$("#routetab tr.sel").forEach(x => x.classList.remove("sel")); r.classList.add("sel"); r.scrollIntoView({block: "center"}); } }
  else if (main.startsWith("tab-")) showTab(main.slice(4));
  else { showTab("flights"); if (!st.f) selectFlight(META.default_flight, false); }
  if (p.get("pos") && st.f) { const f = st.f, t0 = f.fixes[0][C.t_unix_s], t1 = f.fixes.at(-1)[C.t_unix_s]; setT(t0 + (t1 - t0) * +p.get("pos")); }
  if (p.get("rate")) { st.rate = +p.get("rate"); $$("#rates button").forEach(b => b.classList.toggle("on", +b.dataset.r === st.rate)); }
  if (p.get("play")) { st.play = true; st.last = performance.now(); $("#play").textContent = "\u23F8 Pause"; }
  if (p.get("shot")) openShot(p.get("shot"));
  if (p.get("scroll")) setTimeout(() => { const el = document.getElementById(p.get("scroll")); if (el) el.scrollIntoView(); }, 50);
}
window.addEventListener("hashchange", applyHash);

/* ---------------- banner ---------------- */
const q0 = META.quotes[1];
const bannerHTML = () => `<span>Claim 3 (follow-up review): <q>${esc(q0.text)}</q> (<a href="${q0.url}" target="_blank" rel="noopener">${q0.label}</a>)</span>
  <span class="badge">${esc(META.outcome.badge)}</span><a href="#tab-claim">H₁, H₀ and conditions</a><span style="margin-left:18px"><span class="me">[M] measured</span> · [D] derived from coordinates · [P] predicted · <span class="co">GE: the globe (WGS84)</span> · <span class="sh">${st.model === "ae" ? "AE: the one-pole flat disc (111.195 km per degree north-south, rings 2πR(90° − φ) around)" : "DP: the presenter's dual-pole sheet"}</span> · <span class="na">hover a column header for its definition</span></span>`;
$("#banner").innerHTML = bannerHTML();

/* ---------------- mid-route check: legs between heard stretches, one-speed arrival times, broadcast track against each map ---------------- */
function gcBear(a, b) { const f1 = a[0] * DEG, f2 = b[0] * DEG, dl = (b[1] - a[1]) * DEG;
  return (Math.atan2(Math.sin(dl) * Math.cos(f2), Math.cos(f1) * Math.sin(f2) - Math.sin(f1) * Math.cos(f2) * Math.cos(dl)) / DEG + 360) % 360; }
function sheetBear(a, b) {   // straight line on the sheet from a toward b, clockwise from the sheet's north at a (the direction of increasing latitude there)
  const A = projSheet(a[0], a[1]), N = projSheet(a[0] + 0.05, a[1]), E = projSheet(a[0], a[1] + 0.05), B = projSheet(b[0], b[1]);
  const n = [N[0] - A[0], N[1] - A[1]], e = [E[0] - A[0], E[1] - A[1]], d = [B[0] - A[0], B[1] - A[1]], cr = (u, v) => u[0] * v[1] - u[1] * v[0];
  const g = Math.atan2(Math.abs(cr(n, d)), n[0] * d[0] + n[1] * d[1]) / DEG; return Math.sign(cr(n, d)) === Math.sign(cr(n, e)) ? g : 360 - g; }
const angDiff = (u, v) => Math.abs(((u - v + 540) % 360) - 180);
function midCheck(f) {
  const X = f.fixes, n = X.length, t = k => X[k][C.t_unix_s], pos = k => [X[k][C.lat_deg], X[k][C.lon_deg]];
  const cg = [0], cs = [0]; for (let k = 1; k < n; k++) { cg.push(cg[k - 1] + (X[k][C.step_globe_km] || 0)); cs.push(cs[k - 1] + (X[k][C.step_sheet_km] || 0)); }
  const cl = []; let cur = [0]; for (let k = 1; k < n; k++) { if (t(k) - t(k - 1) > 600) { cl.push(cur); cur = [k]; } else cur.push(k); } cl.push(cur);
  // mid-route: a stretch heard by receivers in mid-ocean (islands), with blind ocean (10 min or more without reports) on both sides, away from both airports
  const away = k => X[k][C.km_from_origin] >= 1500 && X[k][C.km_from_destination] >= 1500;
  const mids = cl.slice(1, -1).filter(c => c.length >= 3).map(c => c[c.length >> 1]).filter(away);
  const T = (t(n - 1) - t(0)) / 60, W = [0].concat(mids, [n - 1]);
  const cruise = (a, b) => { const v = []; for (let k = a; k <= b; k++) if (X[k][C.alt_baro_ft] >= 25000 && X[k][C.gs_kmh] != null) v.push(X[k][C.gs_kmh]); v.sort((p, q) => p - q); return v.length ? v[v.length >> 1] : null; };
  const legs = []; for (let i = 1; i < W.length; i++) { const a = W[i - 1], b = W[i], h = (t(b) - t(a)) / 3600;
    legs.push({a, b, min: h * 60, ge: cg[b] - cg[a], dp: cs[b] - cs[a], gev: (cg[b] - cg[a]) / h, dpv: (cs[b] - cs[a]) / h, own: cruise(a, b)}); }
  const gsAt = k => { let a = k, b = k; while (a > 0 && t(a) - t(a - 1) <= 600) a--; while (b < n - 1 && t(b + 1) - t(b) <= 600) b++; const v = []; for (let j = a; j <= b; j++) if (X[j][C.gs_kmh] != null) v.push(X[j][C.gs_kmh]); v.sort((p, q) => p - q); return v.length ? v[v.length >> 1] : null; };
  const wps = mids.map(k => { const tm = (t(k) - t(0)) / 60, ge = T * cg[k] / cg[n - 1], dp = T * cs[k] / cs[n - 1]; return {k, tm, ge, dp, dge: ge - tm, ddp: dp - tm, gs: gsAt(k)}; });   // gs: median broadcast ground speed over the island stretch
  const vge = cg[n - 1] / (T / 60), vdp = cs[n - 1] / (T / 60);   // one constant speed from the first and last fix, along the reports
  const dirs = []; for (let k = 1; k < n; k++) if (t(k) - t(k - 1) >= 1800 && X[k - 1][C.track_deg] != null && X[k][C.track_deg] != null) { const a = pos(k - 1), b = pos(k);
    dirs.push({k, min: (t(k) - t(k - 1)) / 60, leave: {own: X[k - 1][C.track_deg], ge: gcBear(a, b), dp: sheetBear(a, b)}, arrive: {own: X[k][C.track_deg], ge: (gcBear(b, a) + 180) % 360, dp: (sheetBear(b, a) + 180) % 360}}); }
  // each ocean gap of 30 min or more: where receivers lost the aircraft and where they picked it up again
  const ups = []; for (let k = 1; k < n; k++) if (t(k) - t(k - 1) >= 1800) { const tm = (t(k) - t(0)) / 60, ge = T * cg[k] / cg[n - 1], dp = T * cs[k] / cs[n - 1];
    ups.push({lost: k - 1, up: k, min: (t(k) - t(k - 1)) / 60, tm, ge, dp, dge: ge - tm, ddp: dp - tm}); }
  return {T, W, legs, wps, dirs, ups, vge, vdp};
}
// ground speeds airliners reach in these records: from the lowest per-flight cruise median to the 99th percentile of every cruise report (at or above 25,000 ft)
const SR = (() => { const all = [], med = []; for (const f of FL) { if (f.gs_cruise_median_kmh) med.push(f.gs_cruise_median_kmh); for (const x of f.fixes) if (x[C.alt_baro_ft] >= 25000 && x[C.gs_kmh] != null) all.push(x[C.gs_kmh]); }
  all.sort((a, b) => a - b); return {lo: Math.min(...med), hi: all[Math.floor(0.99 * (all.length - 1))]}; })();
// heard stretches: reports less than 10 min apart; times in minutes after the first fix
function stretches(f) { const X = f.fixes, t = k => X[k][C.t_unix_s], out = []; let a = 0;
  for (let k = 1; k <= X.length; k++) if (k === X.length || t(k) - t(k - 1) > 600) { const gaps = []; for (let j = a + 1; j < k; j++) gaps.push(t(j) - t(j - 1)); gaps.sort((p, q) => p - q);
    out.push({a, b: k - 1, t0: (t(a) - t(0)) / 60, t1: (t(k - 1) - t(0)) / 60, n: k - a, med: gaps.length ? gaps[gaps.length >> 1] : null}); a = k; }
  return out; }
for (const f of FL) f._st = stretches(f);
const hm = m => `${Math.floor(m / 60)}:${String(Math.round(m % 60)).padStart(2, "0")}`;
function covBar(f, w, h) { const S = f._st, T = S.at(-1).t1 || 1;
  return `<svg width="${w}" height="${h}" style="display:block"><rect width="${w}" height="${h}" fill="#1a2230"/>` + S.map(s => `<rect x="${(s.t0 / T * w).toFixed(1)}" width="${Math.max(1.5, (s.t1 - s.t0) / T * w).toFixed(1)}" height="${h}" fill="#4fd1ff"/>`).join("") + `</svg>`; }
function derive() { for (const f of FL) { const m = f._mid = midCheck(f), w = m.wps[0];
  f.dv_ge = w && w.gs != null ? m.vge - w.gs : null; f.dv_dp = w && w.gs != null ? m.vdp - w.gs : null;   // derived constant speed (takeoff to landing) minus the speed broadcast at the island mid point, km/h
  f.dt_ge = f.globe_time_at_cruise_h - f.airborne_min / 60; f.dt_dp = f.sheet_time_at_cruise_h - f.airborne_min / 60;
  f.areas = 2 + m.wps.length; f.coverage = f.recorded_pct;   // departure coverage, each island stretch, arrival coverage
  f.mid_heard_min = w ? w.tm : null; f.mid_gs = w ? w.gs : null; f.mid_ge_dmin = w ? w.dge : null; f.mid_dp_dmin = w ? w.ddp : null;
  const dd = m.dirs.map(d => [angDiff(d.leave.own, d.leave.ge), angDiff(d.arrive.own, d.arrive.ge)]).flat(), ds = m.dirs.map(d => [angDiff(d.leave.own, d.leave.dp), angDiff(d.arrive.own, d.arrive.dp)]).flat();
  f.dir_ge_max = dd.length ? Math.max(...dd) : null; f.dir_dp_max = ds.length ? Math.max(...ds) : null; } }
derive();

/* ---------------- flight list ---------------- */
const KEY = new Set(["airborne_min", "gs_cruise_median_kmh", "globe_airports_kmh", "sheet_airports_kmh", "globe_ratio", "sheet_ratio", "globe_time_at_cruise_h", "sheet_time_at_cruise_h"]);
const COLS = [   // [key, short name, unit, align, map colour, tag: M measured, D derived from coordinates, P predicted, hover text]
  ["callsign", "Callsign", "", "l", "me", "M", "Callsign the aircraft broadcast"], ["aircraft_type", "Type", "", "l", "", "", "Aircraft type (ICAO code)"], ["route", "Route", "", "l", "", "", "Origin and destination airports"], ["date_utc", "Date", "UTC", "l", "", "", "Date of the flight, UTC"],
  ["takeoff", "Takeoff", "UTC", "", "", "", "Takeoff time: the first airborne report, or estimated from the climb when the archive starts mid-climb"], ["landing", "Landing", "UTC", "", "", "", "Landing time: the last airborne report, or estimated from the descent"],
  ["areas", "Areas", "heard", "", "me", "M", "Separate receiver areas that heard the flight: departure coverage, each island in mid-ocean heard between two blind stretches, arrival coverage"], ["coverage", "Coverage", "heard", "l", "me", "M", "When receivers heard the flight, takeoff to landing: blue, a stretch of reports less than 10 min apart; dark, no reports (open ocean). Sorts by the share of the flight that was heard. Hover a bar for each stretch."], ["airborne_min", "Air Time", "h", "", "me", "M", "Time in the air, takeoff to landing, hours"],
  ["longest_gap_min", "Gap", "h", "", "me", "M", "Longest stretch with no report (over open ocean, no receiver in range), hours"],
  ["gs_cruise_median_kmh", "Own v", "km/h", "", "me", "M", "Speed the aircraft reported: median of its broadcast ground speeds at or above 25,000 ft"],  
  ["globe_airports_km", "GE d", "km", "", "co", "D", "Distance between the airports on the globe (WGS84 geodesic)"], ["globe_airports_kmh", "GE v", "km/h", "", "co", "D", "Constant speed the globe distance needs over the airborne time"],
  ["sheet_airports_km", "DP d", "km", "", "sh", "D", "Distance between the airports on the presenter's dual-pole sheet (straight line)"], ["sheet_airports_kmh", "DP v", "km/h", "", "sh", "D", "Constant speed the sheet distance needs over the airborne time"],
  ["globe_time_at_cruise_h", "GE Air Time", "h", "", "co", "P", "Predicted air time: the globe distance ÷ Own v, hours"], ["dt_ge", "GE Δt", "h", "", "co", "P", "Predicted GE Air Time minus the measured Air Time, hours"], ["sheet_time_at_cruise_h", "DP Air Time", "h", "", "sh", "P", "Predicted air time: the presenter's sheet distance ÷ Own v, hours"], ["dt_dp", "DP Δt", "h", "", "sh", "P", "Predicted DP Air Time minus the measured Air Time, hours"],
    ["mid_heard_min", "Mid t", "h", "", "me", "M", "Hours from takeoff to the island mid point: the middle of the stretch heard by island receivers in mid-ocean, with blind ocean on both sides. It equals the departure coverage, plus the ocean gap before the island, plus part of the island stretch, so it is longer than that gap."], ["mid_gs", "Mid v", "km/h", "", "me", "M", "Ground speed the aircraft broadcast while the island receivers heard it (median over the island stretch)"],
  ["mid_ge_dmin", "GE Δ", "min", "", "co", "P", "Mid-route check: one constant speed from the takeoff and landing times alone, along the reports on the globe, puts the aircraft at that point this many minutes from when it was heard there"],
  ["mid_dp_dmin", "DP Δ", "min", "", "sh", "P", "Mid-route check: the same on the presenter's sheet"],
  ["dv_ge", "GE Δv", "km/h", "", "co", "P", "Island mid point: the one constant speed takeoff and landing give on the globe (distance along the reports ÷ airborne time) minus the ground speed the aircraft broadcast while the island receivers heard it"],
  ["dv_dp", "DP Δv", "km/h", "", "sh", "P", "Island mid point: the same with the presenter's sheet distance"],
  ["dir_ge_max", "GE Az", "max°", "", "co", "P", "Largest difference between the aircraft's own broadcast track and the globe's direction (great circle) at the ends of its ocean gaps"],
  ["dir_dp_max", "DP Az", "max°", "", "sh", "P", "Largest difference between the aircraft's own broadcast track and the sheet's direction (straight line, from the sheet's north) at the ends of its ocean gaps"]];
const TAGT = {M: "M: measured", D: "D: derived from coordinates on that map", P: "P: predicted on that map"};
const cell = (f, k) => {
  const v = f[k];
  if (k === "origin_last_ground_report" || k === "destination_first_ground_report") return v ? `${hms(v.utc)} <span class="km">${fmt(v.km_from_airport)} km</span>` : (n => `<span class="na" title="${n}" style="cursor:help;border-bottom:1px dotted">${n === "not in archive" ? "not in archive" : "not recorded"} ⓘ</span>`)(notRec(f, k === "origin_last_ground_report"));
  if (k === "takeoff" || k === "landing") return v.kind === "report" ? hms(v.utc) : v.kind === "estimated" ? `<span class="est" style="cursor:help" title="${esc(`Estimated: the ${k === "takeoff" ? "first report is mid-climb" : "last report is mid-descent"} (${(v.report_alt_ft ?? 0).toLocaleString("en-US")} ft at ${hms(v.report_utc)} UTC). The ${k} time is worked back at the aircraft's median ${v.vert_rate_median_fpm > 0 ? "climb" : "descent"} rate, ${fmt(Math.abs(v.vert_rate_median_fpm), 0)} ft/min, to the field elevation, ${fmt(v.field_elevation_ft, 0)} ft.`)}">e</span> ${hms(v.utc)}` : `<span class="na">not estimated</span>`;
  if (k === "first_fix_utc") return `${hms(v)} <span class="km">${fmt(f.first_fix_km_from_origin)} km</span>`;
  if (k === "last_fix_utc") return `${hms(v)} <span class="km">${fmt(f.last_fix_km_from_destination)} km</span>`;
  if (k === "longest_gap_min") return v ? fmt(v / 60, 2) : "none";
  if (k === "equator_crossing_utc") return hms(v);
  if (k === "globe_ratio" || k === "sheet_ratio") return fmt(v, 3);
  if (k === "airborne_min") return fmt(v / 60, 2);
  if (k === "globe_time_at_cruise_h" || k === "sheet_time_at_cruise_h") return fmt(v, 2);
  if (k === "equator_crossing_lon") return fmt(v, 2);
  if (k === "mid_heard_min") return v == null ? '<span class="na">none</span>' : fmt(v / 60, 2);
  if (k === "mid_gs") return v == null ? "" : fmt(v, 1);
  if (k === "mid_ge_dmin" || k === "mid_dp_dmin") return v == null ? "" : `<span class="${Math.abs(v) <= 30 ? "okc" : "badc"}">${v >= 0 ? "+" : "−"}${fmt(Math.abs(v), 0)}</span>`;
  if (k === "dt_ge" || k === "dt_dp") return v == null ? "" : `<span class="${Math.abs(v) <= 0.15 * f.airborne_min / 60 ? "okc" : "badc"}">${v >= 0 ? "+" : "−"}${fmt(Math.abs(v), 2)}</span>`;
  if (k === "dv_ge" || k === "dv_dp") return v == null ? "" : `<span class="${Math.abs(v) <= 0.15 * (f.gs_cruise_median_kmh || 900) ? "okc" : "badc"}">${v >= 0 ? "+" : "−"}${fmt(Math.abs(v), 0)}</span>`;
  if (k === "dir_ge_max" || k === "dir_dp_max") return v == null ? "" : `<span class="${v <= 45 ? "okc" : "badc"}">${fmt(v, 0)}</span>`;
  if (k === "coverage") return `<span title="${esc(f._st.map(s => `${hm(s.t0)} to ${hm(s.t1)} h: ${s.n} reports`).join("; "))}">${covBar(f, 110, 9)}</span>`;
  if (k === "areas") return v;
  if (typeof v === "number") return fmt(v, 1);
  return esc(v ?? "");
};
const routes = [...new Set(FL.map(f => f.route))].sort(), days = [...new Set(FL.map(f => f.date_utc))].sort();
$("#froute").innerHTML = `<option value="">all (${routes.length})</option>` + routes.map(r => `<option>${r}</option>`).join("");
$("#fdate").innerHTML = `<option value="">all</option>` + days.map(r => `<option>${r}</option>`).join("");
function renderHead() { $("#fhead").innerHTML = "<tr>" + COLS.map(([k, n, u, l, kd, tg, tip]) => { n = n.replace(/^DP/, ML()); tip = tip.replace(/the presenter's (dual-pole )?sheet/g, MN());
  return `<th class="sort ${l}${KEY.has(k) ? " key" : ""}" data-k="${k}" title="${esc(tip + (tg ? " [" + TAGT[tg] + "]" : "") + (fdef(k) && st.model !== "ae" ? "\n\n" + fdef(k) : ""))}">${n}${tg ? `<span class="kind ${kd}">${tg}</span>` : ""}<span class="u">${u || "&nbsp;"}</span></th>`; }).join("") + "</tr>"; }
renderHead();
$("#fhead").onclick = e => { const th = e.target.closest("th"); if (!th) return; const k = th.dataset.k; st.sort = {k, d: st.sort.k === k ? -st.sort.d : 1}; renderList(); highlightCols(k); };
for (const id of ["#froute", "#fdate", "#fmin", "#fmax", "#ftext", "#fareas"]) $(id).oninput = renderList;
$("#fnamed").onchange = renderList;
function filtered() {
  const r = $("#froute").value, d = $("#fdate").value, mn = parseFloat($("#fmin").value), mx = parseFloat($("#fmax").value), tx = $("#ftext").value.trim().toUpperCase();
  return FL.filter(f => (!r || f.route === r) && (!d || f.date_utc === d) && (Number.isNaN(mn) || f.sheet_airports_kmh >= mn) && (Number.isNaN(mx) || f.sheet_airports_kmh <= mx)
    && (!tx || (f.callsign + " " + f.icao_hex + " " + (f.registration || "")).toUpperCase().includes(tx)) && (!$("#fnamed").checked || f.named_in_followup_table) && f.areas >= +$("#fareas").value);
}
function renderList() {
  const {k, d} = st.sort, xs = filtered().sort((a, b) => { const sv = v => v && typeof v === "object" ? v.utc : v ?? "", A = sv(a[k]), B = sv(b[k]); return (A > B ? 1 : A < B ? -1 : 0) * d || (a.first_fix_utc > b.first_fix_utc ? 1 : -1); });
  $$("#fhead th").forEach(th => th.classList.remove("asc", "desc")); const th = $(`#fhead th[data-k="${k}"]`); if (th) th.classList.add(d > 0 ? "asc" : "desc");
  $("#fbody").innerHTML = xs.map(f => `<tr class="click${st.f && st.f.id === f.id ? " sel" : ""}" id="row-${f.id}" data-id="${f.id}">` + COLS.map(([k, , , l, kd]) => `<td class="${l} ${kd}${KEY.has(k) ? " key" : ""}">${cell(f, k)}</td>`).join("") + "</tr>").join("");
  $("#count").textContent = `${xs.length} of ${FL.length} flights shown`;
}
/* ---------------- summary of checks: every flight, the globe and both flat maps ---------------- */
function tally() {   // checks on the current model's sheet_* fields; globe fields alongside
  const inR = v => v >= SR.lo && v <= SR.hi, isl = FL.filter(f => f._mid.wps.length), dirs = FL.filter(f => f.dir_ge_max != null);
  const rng = a => { a = a.filter(v => v != null); return [Math.min(...a), Math.max(...a)]; };
  const one = (v, legv, dt, dm, dv, dir, d) => ({d: rng(FL.map(d)), v: rng(FL.map(v)), vIn: FL.filter(f => inR(v(f))).length, legIn: FL.filter(f => f._mid.legs.every(L => inR(L[legv]))).length,
    at: rng(FL.map(dt)), atIn: FL.filter(f => Math.abs(dt(f)) <= 0.15 * f.airborne_min / 60).length, mid: rng(isl.map(dm)), midIn: isl.filter(f => Math.abs(dm(f)) <= 30).length,
    dv: rng(isl.map(dv)), dir: rng(dirs.map(dir)), dirIn: dirs.filter(f => dir(f) <= 45).length});
  return {ge: one(f => f.globe_airports_kmh, "gev", f => f.dt_ge, f => f.mid_ge_dmin, f => f.dv_ge, f => f.dir_ge_max, f => f.globe_airports_km),
    fl: one(f => f.sheet_airports_kmh, "dpv", f => f.dt_dp, f => f.mid_dp_dmin, f => f.dv_dp, f => f.dir_dp_max, f => f.sheet_airports_km), nIsl: isl.length, nDir: dirs.length}; }
let SUMMARY = null;
function buildSummary() {
  if (!SUMMARY) { const cur = st.model; setModel("dp"); const dp = tally(); setModel("ae"); const ae = tally(); setModel(cur); SUMMARY = {ge: dp.ge, dp: dp.fl, ae: ae.fl, nIsl: dp.nIsl, nDir: dp.nDir}; }
  const S = SUMMARY, N = FL.length, r0 = (a, s = "") => `${fmt(a[0], 0)} to ${fmt(a[1], 0)}${s}`, r2 = a => `${sg2(a[0])} to ${sg2(a[1])}`, sg2 = v => (v >= 0 ? "+" : "−") + fmt(Math.abs(v), 2), sgi = v => (v >= 0 ? "+" : "−") + fmt(Math.abs(v), 0);
  const ri = a => `${sgi(a[0])} to ${sgi(a[1])}`, c = (n, of) => `<span class="${n === of ? "okc" : n === 0 ? "badc" : ""}">${n} of ${of}</span>`;
  const row = (name, f) => `<tr><td class="l">${name}</td>${["ge", "ae", "dp"].map(m => `<td>${f(S[m])}</td>`).join("")}</tr>`;
  $("#v-summary").innerHTML = `<section><h2>Summary of checks</h2>
<p>${N} flights across the Pacific, ${FL.map(f => f.date_utc).sort()[0]} to ${FL.map(f => f.date_utc).sort().at(-1)}. Every input is measured: the aircraft's own broadcast GPS position, time, ground speed and track, recorded by receivers on land. The same reports are placed on three maps: the globe (GE), the one-pole flat disc (AE: 111.195 km per degree north-south, each ring 2πR(90° − φ) around) and the presenter's dual-pole sheet (DP). Each check asks whether the distance a map gives fits the measured time and the speed the aircraft itself reported.</p>
<table class="mid"><tr><th class="l">Check</th><th class="co">Globe (GE)</th><th class="sh">AE flat disc</th><th class="sh">DP sheet</th></tr>
${row("Distance between the airports, km", s => r0(s.d))}
${row("Speed needed over the whole flight (distance ÷ Air Time), km/h", s => r0(s.v))}
${row(`Speed needed within the airliner range (${fmt(SR.lo, 0)} to ${fmt(SR.hi, 0)} km/h)`, s => c(s.vIn, N))}
${row("Every leg within the airliner range", s => c(s.legIn, N))}
${row("Predicted Air Time (distance ÷ Own v) minus measured Air Time, h", s => r2(s.at))}
${row("Predicted Air Time within ±15 % of the measured Air Time", s => c(s.atIn, N))}
${row(`Island mid point: predicted arrival minus measured arrival, min (${S.nIsl} flights, first island stretch)`, s => ri(s.mid))}
${row("Island mid point: arrival within ±30 min", s => c(s.midIn, S.nIsl))}
${row("Island mid point: speed needed minus speed broadcast there, km/h", s => ri(s.dv))}
${row(`Direction within 45° of the broadcast track (${S.nDir} flights)`, s => c(s.dirIn, S.nDir))}
${row("Largest direction difference on a flight, °", s => r0(s.dir))}
</table>
<h3>The checks</h3>
<p><b>Speed needed.</b> The map's distance between the airports divided by the measured Air Time (takeoff to landing). The airliner range runs from the lowest Own v of any flight (${fmt(SR.lo, 0)} km/h) to the 99th percentile of every ground speed broadcast at or above 25,000 ft (${fmt(SR.hi, 0)} km/h). <b>Every leg</b> applies the same test to each part of the flight between departure, island and arrival coverage.</p>
<p><b>Predicted Air Time.</b> The map's distance divided by Own v, the median ground speed the aircraft broadcast at or above 25,000 ft. Ground speed already contains the wind. The ±15 % band covers the change in ground speed that winds at cruise height give.</p>
<p><b>Island mid point.</b> ${S.nIsl} flights are heard by island receivers in mid-ocean (Hawaii, New Caledonia, Lord Howe Island), with blind ocean on both sides: these receivers cannot hear the departure or the arrival. One constant speed from takeoff and landing alone predicts when the aircraft reaches the island stretch on each map; the island receivers time-stamp when it was there. The speed check compares the constant speed each map needs with the ground speed the aircraft broadcast over the island.</p>
<p><b>Direction.</b> The track the aircraft broadcast against the bearing of its path on each map: the great-circle bearing on the globe, and the bearing measured from the map's local north on the flat maps. The largest difference along each flight is kept. ${S.nDir} flights have enough reports for the check.</p>
<h3>Result</h3>
<p>The globe passes every speed, Air Time and island check on all ${N} flights; its largest direction difference is ${fmt(S.ge.dir[1], 0)}°. The AE disc passes the speed check on ${S.ae.vIn} of ${N} flights, the Air Time check on ${S.ae.atIn} and the island arrival check on ${S.ae.midIn} of ${S.nIsl}. The DP sheet passes none of the speed, Air Time or island checks: it needs ${r0(S.dp.v, " km/h")} and puts the island arrival ${ri(S.dp.mid)} min off the measured time.</p></section>`; }
/* ---------------- comparison model: DP sheet or AE flat disc ---------------- */
const SHEETF = ["sheet_airports_km", "sheet_airports_kmh", "sheet_airports_xy_km", "sheet_time_at_cruise_h", "sheet_ratio", "sheet_along_fixes_km", "sheet_along_fixes_kmh"], SHEETC = ["sheet_x_km", "sheet_y_km", "step_sheet_km", "step_sheet_kmh"];
// the South Pole edge of a land ring (lat -90, lon -180 to 180) is one point on the DP sheet and the whole rim on the AE disc: trace it in 2 degree steps
const rimDense = r => { const o = []; for (let k = 0; k < r.length; k++) { const p = r[k], q = r[k + 1]; o.push(p);
  if (q && p[0] <= -89.9 && q[0] <= -89.9) { const n = Math.ceil(Math.abs(q[1] - p[1]) / 2); for (let j = 1; j < n; j++) o.push([-90, p[1] + (q[1] - p[1]) * j / n]); } } return o; };
function setModel(m) {
  st.model = m;
  for (const f of FL) {
    if (!f._dp) f._dp = {f: Object.fromEntries(SHEETF.map(k => [k, f[k]])), c: f.fixes.map(x => SHEETC.map(k => x[C[k]]))};
    if (m === "ae") { if (!f._ae) { const X = f.fixes, c = [], h = f.airborne_min / 60; let along = 0, prev = null;
        for (const x of X) { const q = aeKm(x[C.lat_deg], x[C.lon_deg]), st_ = prev ? Math.hypot(q[0] - prev[0], q[1] - prev[1]) : null, dt = x[C.step_dt_s];
          if (st_ != null) along += st_; c.push([q[0], q[1], st_, st_ != null && dt > 0 ? st_ / (dt / 3600) : null]); prev = q; }
        const A = aeKm(f.airport_origin.lat, f.airport_origin.lon), B = aeKm(f.airport_destination.lat, f.airport_destination.lon), d = Math.hypot(A[0] - B[0], A[1] - B[1]), v = f.gs_cruise_median_kmh;
        f._ae = {f: {sheet_airports_km: d, sheet_airports_kmh: d / h, sheet_airports_xy_km: [A, B], sheet_time_at_cruise_h: v ? d / v : null, sheet_ratio: v ? d / (v * h) : null, sheet_along_fixes_km: along, sheet_along_fixes_kmh: along / h}, c}; }
      Object.assign(f, f._ae.f); f.fixes.forEach((x, i) => SHEETC.forEach((k, j) => x[C[k]] = f._ae.c[i][j])); }
    else { Object.assign(f, f._dp.f); f.fixes.forEach((x, i) => SHEETC.forEach((k, j) => x[C[k]] = f._dp.c[i][j])); }
  }
  projSheet = m === "ae" ? aeKm : presKm; SHEET_EXT = m === "ae" ? Math.PI * 6371 * 1.03 : DP_EXT;
  LAND_SHEET = (m === "ae" ? LAND.map(rimDense) : LAND).map(r => r.map(p => projSheet(p[0], p[1]))); BORD_SHEET = BORD.map(r => r.map(p => projSheet(p[0], p[1])));
  derive(); renderHead(); renderList(); $("#banner").innerHTML = bannerHTML(); $("#fminlab").textContent = ML() + " speed needed from"; $("#sleg").textContent = "fix-to-fix, " + ML();
  if (st.f) selectFlight(st.f.id, false); else draw();
}
$("#fmodel").onchange = e => setModel(e.target.value);
// columns that measure or predict the same quantity: clicking one lights the rest
const COLGROUPS = [["gs_cruise_median_kmh", "globe_airports_kmh", "sheet_airports_kmh", "mid_gs", "dv_ge", "dv_dp"],   // speed, km/h
  ["airborne_min", "globe_time_at_cruise_h", "sheet_time_at_cruise_h", "dt_ge", "dt_dp"],   // air time, h
  ["mid_heard_min", "mid_ge_dmin", "mid_dp_dmin"],   // island mid-point time
  ["globe_airports_km", "sheet_airports_km"],   // distance, km
  ["dir_ge_max", "dir_dp_max"],   // direction
  ["areas", "coverage", "longest_gap_min"]];   // coverage
function highlightCols(k) {
  const el = $("#colhl") || document.head.appendChild(Object.assign(document.createElement("style"), {id: "colhl"}));
  st.hl = k; if (!k) { el.textContent = ""; return; }
  const rel = new Set(COLGROUPS.filter(g => g.includes(k)).flat()); rel.delete(k);
  const idx = c => COLS.findIndex(x => x[0] === c) + 1, tag = c => (COLS.find(x => x[0] === c) || [])[5], R = [...rel];
  const sel = (cs, rgba) => cs.length ? cs.map(c => `#fhead th:nth-child(${idx(c)}), #fbody td:nth-child(${idx(c)})`).join(", ") + `{box-shadow: inset 0 0 0 999px ${rgba}}` : "";   // inset tint keeps the sticky header opaque
  el.textContent = sel(R.filter(c => tag(c) === "M"), "rgba(79,209,255,.14)") + sel(R.filter(c => tag(c) !== "M"), "rgba(255,176,40,.16)") + sel([k], "rgba(255,255,255,.13)");
}
$("#fbody").onclick = e => { const tr = e.target.closest("tr"), td = e.target.closest("td"); if (td) { const k = COLS[td.cellIndex][0]; highlightCols(st.hl === k ? null : k); } if (tr) selectFlight(tr.dataset.id, true); };

/* ---------------- flight selection ---------------- */
function selectFlight(id, push) {
  const f = FBYID[id]; if (!f) return; st.f = f; st.play = false; $("#play").textContent = "▶ Play";
  if (push) history.replaceState(null, "", "#" + id);
  $$("#fbody tr.sel").forEach(x => x.classList.remove("sel")); const row = document.getElementById("row-" + id); if (row) { row.classList.add("sel"); row.scrollIntoView({block: "nearest"}); }
  const mid = slerp([f.airport_origin.lat, f.airport_origin.lon], [f.airport_destination.lat, f.airport_destination.lon], 0.5); st.globe.lam0 = mid[1]; st.globe.phi0 = mid[0]; st.globe.pan = [0, 0]; st.globe.zoom = 1.0; st.sheet.zoom = 1; st.sheet.pan = [0, 0];
  const t0 = f.fixes[0][C.t_unix_s], t1 = f.fixes.at(-1)[C.t_unix_s];
  $("#scrub").min = t0; $("#scrub").max = t1; $("#scrub").step = 1;
  buildRaw(f); buildSpeedSummary(f); buildCoverage(f); buildMid(f);
  if (st.model === "ae") { const el = $("#speedsum"); el.innerHTML = el.innerHTML.replace(/\bDP\b/g, "AE").replace(/the presenter's (dual-pole )?sheet/g, "the AE flat disc"); }
  $("#gcap").innerHTML = `<b>Globe (orthographic view)</b>: ${esc(f.callsign)} ${f.route}, ${f.date_utc}. Every fix at its broadcast latitude and longitude.`;
  $("#scap").innerHTML = st.model === "ae" ? `<b>AE flat disc</b>: the same fixes on the one-pole flat disc (111.195 km per degree north-south, each ring 2πR(90° − φ) around), laid out as Gleason's map: Greenwich to the right, 180° to the left. Lines between fixes are straight on the disc (the lines the disc distance adds up).` : `<b>Presenter's sheet</b>: the same fixes placed by proj(lat, lon). Lines between fixes are straight on the sheet (the lines the sheet distance adds up); the equator is drawn on both sides of the tear.`;
  setT(t0); draw();
}
function idxAt(f, t) { let lo = 0, hi = f.fixes.length - 1; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (f.fixes[m][C.t_unix_s] <= t) lo = m; else hi = m - 1; } return lo; }
function setT(t) { st.t = t; $("#scrub").value = t; const f = st.f, i = idxAt(f, t), x = f.fixes[i];
  $("#clock").textContent = `${utc(t)} UTC · fix ${i + 1} of ${f.fixes.length} (trace[${x[C.trace_index]}])`;
  markRaw(i); draw(); }
$("#scrub").oninput = e => { st.play = false; $("#play").textContent = "▶ Play"; setT(+e.target.value); };
$("#play").onclick = () => { st.play = !st.play; $("#play").textContent = st.play ? "⏸ Pause" : "▶ Play"; if (st.play && st.t >= +$("#scrub").max) setT(+$("#scrub").min); st.last = performance.now(); };
$("#rates").innerHTML = [60, 600, 1800, 3600].map(r => `<button data-r="${r}" class="${r === st.rate ? "on" : ""}">×${r}</button>`).join("");
$("#rates").onclick = e => { const r = e.target.dataset.r; if (!r) return; st.rate = +r; $$("#rates button").forEach(b => b.classList.toggle("on", +b.dataset.r === st.rate)); };
function tick(now) { if (st.play && st.f) { const dt = (now - st.last) / 1000; let t = st.t + dt * st.rate; const t1 = +$("#scrub").max; if (t >= t1) { t = t1; st.play = false; $("#play").textContent = "▶ Play"; } setT(t); }
  st.last = now; requestAnimationFrame(tick); }

/* position at time t: between fix i and i+1, in proportion to time (globe: along the great circle; sheet: along the straight line) */
function posAt(f, t) { const i = idxAt(f, t), a = f.fixes[i], b = f.fixes[Math.min(i + 1, f.fixes.length - 1)];
  const dt = b[C.t_unix_s] - a[C.t_unix_s], u = dt > 0 ? Math.min(1, Math.max(0, (t - a[C.t_unix_s]) / dt)) : 0;
  const g = slerp([a[C.lat_deg], a[C.lon_deg]], [b[C.lat_deg], b[C.lon_deg]], u);
  const s = [a[C.sheet_x_km] + (b[C.sheet_x_km] - a[C.sheet_x_km]) * u, a[C.sheet_y_km] + (b[C.sheet_y_km] - a[C.sheet_y_km]) * u];
  return {i, g, s, u}; }
const vec = p => [Math.cos(p[0] * DEG) * Math.cos(p[1] * DEG), Math.cos(p[0] * DEG) * Math.sin(p[1] * DEG), Math.sin(p[0] * DEG)];
function slerp(a, b, t) { const A = vec(a), B = vec(b), w = Math.acos(Math.max(-1, Math.min(1, A[0] * B[0] + A[1] * B[1] + A[2] * B[2])));
  const s1 = w > 1e-9 ? Math.sin((1 - t) * w) / Math.sin(w) : 1 - t, s2 = w > 1e-9 ? Math.sin(t * w) / Math.sin(w) : t;
  const x = s1 * A[0] + s2 * B[0], y = s1 * A[1] + s2 * B[1], z = s1 * A[2] + s2 * B[2]; return [Math.atan2(z, Math.hypot(x, y)) / DEG, Math.atan2(y, x) / DEG]; }
const gcPts = (a, b, n) => { const o = []; for (let k = 0; k <= n; k++) o.push(slerp(a, b, k / n)); return o; };

/* ---------------- canvases ---------------- */
const CV = {globe: $("#gcv"), sheet: $("#scv"), speed: $("#speedcv")};
const SZ = {};
function resizeAll() { const dpr = window.devicePixelRatio || 1; for (const k in CV) { const c = CV[k], r = c.getBoundingClientRect(); SZ[k] = {w: r.width, h: r.height, dpr};
  c.width = Math.max(1, r.width * dpr); c.height = Math.max(1, r.height * dpr); c.getContext("2d").setTransform(dpr, 0, 0, dpr, 0, 0); } landCache.globe = landCache.sheet = ""; }
window.addEventListener("resize", () => { resizeAll(); draw(); });
const landCache = {globe: "", sheet: ""}, landCv = {globe: document.createElement("canvas"), sheet: document.createElement("canvas")};

/* globe: orthographic */
function gScr(lat, lon) { const v = st.globe, l0 = v.lam0 * DEG, f0 = v.phi0 * DEG, la = lat * DEG, dl = lon * DEG - l0;
  const cosc = Math.sin(f0) * Math.sin(la) + Math.cos(f0) * Math.cos(la) * Math.cos(dl);
  const x = R * Math.cos(la) * Math.sin(dl), y = R * (Math.cos(f0) * Math.sin(la) - Math.sin(f0) * Math.cos(la) * Math.cos(dl));
  const z = SZ.globe, s = Math.min(z.w, z.h) * 0.46 / R * v.zoom; return [z.w / 2 + v.pan[0] + x * s, z.h / 2 + v.pan[1] - y * s, cosc > 0]; }
function sScr(x, y) { const z = SZ.sheet, v = st.sheet, s = Math.min(z.w, z.h) * 0.48 / SHEET_EXT * v.zoom; return [z.w / 2 + v.pan[0] + x * s, z.h / 2 + v.pan[1] - y * s, true]; }
function line(c, pts, scr, style, tearPx) { c.beginPath(); let pen = false, prev = null;
  for (const p of pts) { const s = scr(p[0], p[1]); if (!s[2]) { pen = false; prev = null; continue; }
    if (prev && tearPx && Math.hypot(s[0] - prev[0], s[1] - prev[1]) > tearPx) pen = false;
    if (pen) c.lineTo(s[0], s[1]); else { c.moveTo(s[0], s[1]); pen = true; } prev = s; }
  Object.assign(c, style); c.stroke(); }
function drawGlobeBase() {
  const z = SZ.globe, v = st.globe, key = [v.lam0, v.phi0, v.zoom, v.pan, z.w, z.h, st.f && st.f.id].join();
  const lc = landCv.globe; if (landCache.globe === key) return lc; landCache.globe = key;
  lc.width = z.w * z.dpr; lc.height = z.h * z.dpr; const c = lc.getContext("2d"); c.setTransform(z.dpr, 0, 0, z.dpr, 0, 0);
  const s = Math.min(z.w, z.h) * 0.46 / R * v.zoom; c.fillStyle = "#0c1a2c"; c.beginPath(); c.arc(z.w / 2 + v.pan[0], z.h / 2 + v.pan[1], R * s, 0, 7); c.fill();
  for (let la = -75; la <= 75; la += 15) { const p = []; for (let lo = -180; lo <= 180; lo += 2) p.push([la, lo]); if (la) line(c, p, gScr, {strokeStyle: "rgba(90,120,160,.25)", lineWidth: 1}); }
  for (let lo = -180; lo < 180; lo += 15) { const p = []; for (let la = -90; la <= 90; la += 2) p.push([la, lo]); line(c, p, gScr, {strokeStyle: "rgba(90,120,160,.25)", lineWidth: 1}); }
  const lw = landLW(v.zoom); landScr.globe = [];
  const cx = z.w / 2 + v.pan[0], cy = z.h / 2 + v.pan[1], Rp = R * s;
  LAND.forEach((r, i) => { let vis = 0; const S = []; for (const p of r) { const q = gScr(p[0], p[1]); if (q[2]) vis++; else { const d = Math.hypot(q[0] - cx, q[1] - cy) || 1; q[0] = cx + (q[0] - cx) * Rp / d; q[1] = cy + (q[1] - cy) * Rp / d; } S.push(q); }
    if (!vis) return; if (vis === r.length) { fillRing(c, S, i, "globe", lw); return; }
    /* ring across the horizon: back-side points pushed out to the limb for the fill; coast drawn on the front side only */
    c.fillStyle = LANDF; c.beginPath(); c.moveTo(S[0][0], S[0][1]); for (const q of S) c.lineTo(q[0], q[1]); c.closePath(); c.fill();
    line(c, r, gScr, {strokeStyle: COAST, lineWidth: lw}); });
  for (const r of BORD) line(c, r, gScr, BSTYLE);
  drawMarks(c, (la, lo) => gScr(la, lo), "globe");
  drawLabels(c, gScr, "globe");
  return lc; }
/* land: fill, coast and a dot for rings under 3 px; screen rings kept for the hover name */
const COAST = "#9fe0b8", LANDF = "#35604a", BSTYLE = {strokeStyle: "rgba(220,226,236,.6)", lineWidth: .8, lineCap: "round", lineJoin: "round"};
const landScr = {globe: [], sheet: []};
const landLW = zoom => 1.1 * Math.min(2, Math.max(1, Math.pow(zoom, 0.3)));
function fillRing(c, S, i, which, lw) { let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
  for (const q of S) { if (q[0] < x0) x0 = q[0]; if (q[0] > x1) x1 = q[0]; if (q[1] < y0) y0 = q[1]; if (q[1] > y1) y1 = q[1]; }
  const z = SZ[which]; if (x1 < -10 || y1 < -10 || x0 > z.w + 10 || y0 > z.h + 10) return;
  landScr[which].push({i, S, bb: [x0, y0, x1, y1]});
  if (x1 - x0 < 3 && y1 - y0 < 3) { c.fillStyle = COAST; c.beginPath(); c.arc((x0 + x1) / 2, (y0 + y1) / 2, 1.7, 0, 7); c.fill(); return; }
  c.fillStyle = LANDF; c.strokeStyle = COAST; c.lineWidth = lw; c.lineJoin = "round";
  c.beginPath(); c.moveTo(S[0][0], S[0][1]); for (const q of S) c.lineTo(q[0], q[1]); c.closePath(); c.fill("evenodd"); c.stroke(); }   // evenodd: on the AE disc Antarctica is a ring between its coast and the rim
function landAt(which, x, y) { let best = null, ba = 1e18;
  for (const L of landScr[which]) { const [x0, y0, x1, y1] = L.bb, small = x1 - x0 < 8 && y1 - y0 < 8;
    if (small) { const d = Math.hypot(x - (x0 + x1) / 2, y - (y0 + y1) / 2); if (d < 7 && d < ba) { best = L; ba = d; } continue; }
    if (x < x0 || x > x1 || y < y0 || y > y1) continue;
    const S = L.S; let inn = false; for (let i = 0, j = S.length - 1; i < S.length; j = i++) { const yi = S[i][1], yj = S[j][1]; if ((yi > y) !== (yj > y) && x < (S[j][0] - S[i][0]) * (y - yi) / (yj - yi) + S[i][0]) inn = !inn; }
    const area = (x1 - x0) * (y1 - y0) + 100; if (inn && area < ba) { best = L; ba = area; } }
  return best ? LNAME[best.i] : null; }
/* permanent labels; a label that would overlap one already placed is not drawn (airports first; the selected flight's airports are drawn with the track) */
function drawLabels(c, scr, which) {
  const z = SZ[which], placed = [], f = st.f, skip = f ? [f.airport_origin.code, f.airport_destination.code] : [];
  for (const [a, b] of [[f.airport_origin, f.sheet_airports_xy_km[0]], [f.airport_destination, f.sheet_airports_xy_km[1]]]) {
    const s = which === "globe" ? gScr(a.lat, a.lon) : sScr(b[0], b[1]); if (s[2]) placed.push([s[0] - 6, s[1] - 22, s[0] + 46, s[1] + 6]); }
  c.textBaseline = "middle";
  for (const L of LABELS) { if (L.ap && skip.includes(L.t)) continue; const s = scr(L.lat, L.lon); if (!s[2] || s[0] < 0 || s[1] < 0 || s[0] > z.w || s[1] > z.h) continue;
    c.font = L.ap ? "bold 11px system-ui" : "italic 11.5px system-ui"; const w = c.measureText(L.t).width;
    let x, y, bx = null; for (const [ox, oy] of L.ap ? [[6, -7]] : [[-w / 2, 0], [-w / 2, 18], [-w / 2, -18]]) { x = s[0] + ox; y = s[1] + oy; const b = [x - 2, y - 8, x + w + 2, y + 8];
      if (!placed.some(p => b[0] < p[2] && b[2] > p[0] && b[1] < p[3] && b[3] > p[1])) { bx = b; break; } }
    if (!bx) continue; placed.push(bx);
    if (L.ap) { c.fillStyle = "#fff"; c.strokeStyle = "#000"; c.lineWidth = 1.5; c.beginPath(); c.arc(s[0], s[1], 2.6, 0, 7); c.fill(); c.stroke(); }
    c.lineWidth = 3; c.strokeStyle = "rgba(0,0,0,.85)"; c.fillStyle = L.ap ? "#fff" : "#d8f3e2"; c.strokeText(L.t, x, y); c.fillText(L.t, x, y); }
  c.textBaseline = "alphabetic"; }
function drawSheetBase() {
  const z = SZ.sheet, v = st.sheet, key = [v.zoom, v.pan, z.w, z.h, st.f && st.f.id].join();
  const lc = landCv.sheet; if (landCache.sheet === key + st.model) return lc; landCache.sheet = key + st.model;
  lc.width = z.w * z.dpr; lc.height = z.h * z.dpr; const c = lc.getContext("2d"); c.setTransform(z.dpr, 0, 0, z.dpr, 0, 0);
  const sp = (la, lo) => { const q = projSheet(la, lo); return sScr(q[0], q[1]); }, tear = Math.max(z.w, z.h) * 0.08;
  for (let la = -75; la <= 75; la += 15) { if (!la) continue; const p = []; for (let lo = -180; lo <= 180; lo += 2) p.push([la, lo]); line(c, p, sp, {strokeStyle: "rgba(90,120,160,.25)", lineWidth: 1}, tear); }
  for (let lo = -165; lo < 180; lo += 15) { const p = []; for (let la = -89; la <= 89; la += 1) p.push([la, lo]); line(c, p, sp, {strokeStyle: "rgba(90,120,160,.25)", lineWidth: 1}, tear); }
  const lw = landLW(v.zoom); landScr.sheet = [];
  LAND_SHEET.forEach((r, i) => { let ok = true, prev = null; const S = r.map(p => sScr(p[0], p[1]));
    for (const q of S) { if (prev && Math.hypot(q[0] - prev[0], q[1] - prev[1]) > tear) { ok = false; break; } prev = q; }
    if (!ok) { c.strokeStyle = COAST; c.lineWidth = lw; c.beginPath(); let pv = null; for (const q of S) { if (pv && Math.hypot(q[0] - pv[0], q[1] - pv[1]) <= tear) c.lineTo(q[0], q[1]); else c.moveTo(q[0], q[1]); pv = q; } c.stroke(); return; }
    fillRing(c, S, i, "sheet", lw); });
  for (const r of BORD_SHEET) line(c, r, (x, y) => sScr(x, y), BSTYLE, tear);
  drawMarks(c, sp, "sheet");
  drawLabels(c, sp, "sheet");
  return lc; }
/* equator, 180 deg line and the selection band (equator between 90 E and 90 W, through 180) */
function drawMarks(c, sp, which) {
  const z = SZ[which], tear = Math.max(z.w, z.h) * 0.08;
  const eqN = [], eqS = [], band = [], bandS = [], m180 = [];
  for (let lo = -180; lo <= 180; lo += 1) { eqN.push([0, lo]); eqS.push([-0.0001, lo]); }
  for (let lo = 90; lo <= 270; lo += 1) { band.push([0, lo > 180 ? lo - 360 : lo]); bandS.push([-0.0001, lo > 180 ? lo - 360 : lo]); }
  for (let la = -89.5; la <= 89.5; la += 0.5) m180.push([la, 180]);
  const B = {strokeStyle: "rgba(255,170,40,.38)", lineWidth: 9, lineCap: "round"};
  line(c, band, sp, B, tear); if (which === "sheet") line(c, bandS, sp, B, tear);
  line(c, eqN, sp, {strokeStyle: "#ff5050", lineWidth: 2.2, lineCap: "butt"}, tear); if (which === "sheet") line(c, eqS, sp, {strokeStyle: "#ff5050", lineWidth: 2.2}, tear);
  c.setLineDash([7, 5]); line(c, m180, sp, {strokeStyle: "#ffd84a", lineWidth: 1.6}, tear); c.setLineDash([]);
}
function drawTrack(c, which) {
  const f = st.f; if (!f) return; const X = f.fixes, z = SZ[which], tear = Math.max(z.w, z.h) * 0.08;
  const scr = which === "globe" ? p => gScr(p[C.lat_deg], p[C.lon_deg]) : p => sScr(p[C.sheet_x_km], p[C.sheet_y_km]);
  const pos = posAt(f, st.t), gl = which === "globe";
  const pt = p => gl ? [p[C.lat_deg], p[C.lon_deg]] : [p[C.sheet_x_km], p[C.sheet_y_km]], sc = gl ? gScr : sScr;
  /* recorded stretches: runs of fixes with steps of 600 s or less; gaps: steps over 600 s (no reports in between) */
  const runs = [], gaps = []; let r0 = 0;
  for (let i = 1; i <= X.length; i++) if (i === X.length || X[i][C.step_dt_s] > GAP) { if (i - 1 > r0) runs.push([r0, i - 1]); if (i < X.length) gaps.push(i); r0 = i; }
  const sub = (a, b) => { const o = []; for (let k = a; k <= b; k++) o.push(pt(X[k])); return o; };
  c.lineCap = "round"; c.lineJoin = "round";
  for (const i of gaps) { const a = pt(X[i - 1]), b = pt(X[i]); c.setLineDash([5, 5]);
    line(c, gl ? gcPts(a, b, 48) : [a, b], sc, {strokeStyle: i <= pos.i ? "rgba(185,166,214,.8)" : "rgba(170,178,190,.8)", lineWidth: 1.2}); }
  c.setLineDash([]);
  for (const [a, b] of runs) line(c, sub(a, b), sc, {strokeStyle: "rgba(79,209,255,.22)", lineWidth: 11});
  for (const [a, b] of runs) { if (pos.i > a) line(c, sub(a, Math.min(b, pos.i)), sc, {strokeStyle: "#b58cff", lineWidth: 2.6});
    if (pos.i < b) line(c, sub(Math.max(a, pos.i), b), sc, {strokeStyle: REC, lineWidth: 2.6}); }
  c.lineCap = "butt";
  if (z.w > 0) for (const p of X) { const s = scr(p); if (!s[2]) continue; c.fillStyle = "rgba(230,240,255,.75)"; c.fillRect(s[0] - 1, s[1] - 1, 2, 2); }
  // airports
  const ap = [[f.airport_origin, f.sheet_airports_xy_km[0]], [f.airport_destination, f.sheet_airports_xy_km[1]]];
  for (const [a, xy] of ap) { const s = which === "globe" ? gScr(a.lat, a.lon) : sScr(xy[0], xy[1]); if (!s[2]) continue;
    c.fillStyle = "#fff"; c.strokeStyle = "#111"; c.lineWidth = 2; c.beginPath(); c.arc(s[0], s[1], 5, 0, 7); c.fill(); c.stroke();
    c.font = "bold 13px system-ui"; c.fillStyle = "#fff"; c.strokeStyle = "#000"; c.lineWidth = 3; c.strokeText(a.code, s[0] + 8, s[1] - 6); c.fillText(a.code, s[0] + 8, s[1] - 6); }
  // gap labels at the midpoint of each connector (skipped where they would overlap)
  const inGap = pos.i < X.length - 1 && X[pos.i + 1][C.step_dt_s] > GAP;
  const s = gl ? gScr(pos.g[0], pos.g[1]) : sScr(pos.s[0], pos.s[1]), ICT = "between reports (not recorded)";
  c.font = "bold 12px system-ui"; const icw = c.measureText(ICT).width, icx = s[0] - icw / 2, icy = s[1] - 18;
  c.font = "11.5px system-ui"; c.textBaseline = "middle"; const placed = inGap && s[2] ? [[icx - 4, icy - 9, icx + icw + 4, icy + 9], [s[0] - 10, s[1] - 10, s[0] + 10, s[1] + 10]] : [];
  for (const i of gaps) { const a = X[i - 1], b = X[i], m = gl ? slerp(pt(a), pt(b), 0.5) : [(pt(a)[0] + pt(b)[0]) / 2, (pt(a)[1] + pt(b)[1]) / 2], q = sc(m[0], m[1]);
    if (!q[2]) continue; const t = "no reports: " + gapTxt(b[C.step_dt_s]), w = c.measureText(t).width, bxs = [12, -12, 34, -34, 56, -56].flatMap(dy => [[q[0] + 6, q[1] + dy], [q[0] - w - 6, q[1] + dy]]).map(([x, y]) => [x - 2, y - 8, x + w + 2, y + 8]);
    const bx = bxs.find(b => !placed.some(p => b[0] < p[2] && b[2] > p[0] && b[1] < p[3] && b[3] > p[1])), x = bx ? bx[0] + 2 : 0, y = bx ? bx[1] + 8 : 0;
    if (!bx || placed.some(p => bx[0] < p[2] && bx[2] > p[0] && bx[1] < p[3] && bx[3] > p[1])) continue; placed.push(bx);
    c.lineWidth = 3; c.strokeStyle = "rgba(0,0,0,.85)"; c.fillStyle = "#c8ced8"; c.strokeText(t, x, y); c.fillText(t, x, y); }
  c.textBaseline = "alphabetic";
  // aircraft: filled inside a recorded stretch, hollow grey between two reports
  if (s[2] && !inGap) { c.fillStyle = "#ffc428"; c.strokeStyle = "#000"; c.lineWidth = 2; c.beginPath(); c.arc(s[0], s[1], 7, 0, 7); c.fill(); c.stroke(); }
  if (s[2] && inGap) { c.fillStyle = "rgba(5,7,11,.55)"; c.strokeStyle = "#b8bec8"; c.lineWidth = 2.5; c.beginPath(); c.arc(s[0], s[1], 7, 0, 7); c.fill(); c.stroke();
    c.font = "bold 12px system-ui"; c.textBaseline = "middle"; c.lineWidth = 3; c.strokeStyle = "rgba(0,0,0,.9)"; c.fillStyle = "#e3e7ee";
    c.strokeText(ICT, icx, icy); c.fillText(ICT, icx, icy); c.textBaseline = "alphabetic"; }
  const a = X[pos.i], ro = which === "globe"
    ? `fix lat ${fmt(a[C.lat_deg], 4)}  lon ${fmt(a[C.lon_deg], 4)}<br>${a[C.step_globe_km] == null ? "first fix of the flight" : `step from previous fix: ${fmt(a[C.step_globe_km], 1)} km in ${fmt(a[C.step_dt_s], 0)} s<br>step speed (globe): ${fmt(a[C.step_globe_kmh], 0)} km/h`}`
    : `sheet x ${fmt(a[C.sheet_x_km], 0)}  y ${fmt(a[C.sheet_y_km], 0)} km<br>${a[C.step_sheet_km] == null ? "first fix of the flight" : `step from previous fix: ${fmt(a[C.step_sheet_km], 1)} km in ${fmt(a[C.step_dt_s], 0)} s<br>step speed (sheet): ${fmt(a[C.step_sheet_kmh], 0)} km/h`}`;
  const roEl = $(which === "globe" ? "#gro" : "#sro"); roEl.innerHTML = ro + `<br>broadcast GS: ${fmt(a[C.gs_kmh], 0)} km/h`;
  roEl.style.bottom = (roEl.parentElement.querySelector(".leg").offsetHeight + 12) + "px";
}
function draw() {
  if (!st.f || !$("#v-flights").classList.contains("on")) return;
  for (const which of ["globe", "sheet"]) { const c = CV[which].getContext("2d"), z = SZ[which]; if (!z) continue; c.clearRect(0, 0, z.w, z.h);
    const base = which === "globe" ? drawGlobeBase() : drawSheetBase(); c.drawImage(base, 0, 0, z.w, z.h); drawTrack(c, which); }
  drawSpeed();
}
/* pan / zoom / rotate */
function dragView(which) { const cv = CV[which]; let d = null;
  cv.addEventListener("pointerdown", e => { d = [e.clientX, e.clientY]; cv.setPointerCapture(e.pointerId); });
  const tip = cv.parentElement.querySelector(".tip");
  cv.addEventListener("pointerleave", () => { tip.style.display = "none"; });
  cv.addEventListener("pointermove", e => { if (!d) { const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top, n = landAt(which, x, y);
      if (n) { tip.textContent = n; tip.style.display = "block"; tip.style.left = Math.min(r.width - tip.offsetWidth - 6, x + 14) + "px"; tip.style.top = (y + 16) + "px"; } else tip.style.display = "none"; return; }
    tip.style.display = "none"; const dx = e.clientX - d[0], dy = e.clientY - d[1]; d = [e.clientX, e.clientY];
    if (which === "globe") { const z = SZ.globe, s = Math.min(z.w, z.h) * 0.46 * st.globe.zoom; st.globe.lam0 -= dx / s / DEG; st.globe.phi0 = Math.max(-89, Math.min(89, st.globe.phi0 + dy / s / DEG)); }
    else { st.sheet.pan[0] += dx; st.sheet.pan[1] += dy; } draw(); });
  cv.addEventListener("pointerup", () => { d = null; });
  cv.addEventListener("wheel", e => { e.preventDefault(); const k = e.deltaY < 0 ? 1.15 : 1 / 1.15; const v = st[which]; v.zoom = Math.max(0.5, Math.min(60, v.zoom * k));
    if (which === "sheet") { const r = cv.getBoundingClientRect(), mx = e.clientX - r.left - r.width / 2, my = e.clientY - r.top - r.height / 2; v.pan[0] = mx - (mx - v.pan[0]) * k; v.pan[1] = my - (my - v.pan[1]) * k; }
    draw(); }, {passive: false});
  cv.addEventListener("dblclick", () => { if (which === "globe") { const f = st.f, mid = slerp([f.airport_origin.lat, f.airport_origin.lon], [f.airport_destination.lat, f.airport_destination.lon], 0.5); st.globe.lam0 = mid[1]; st.globe.phi0 = mid[0]; st.globe.zoom = 1.0; } else { st.sheet.zoom = 1; st.sheet.pan = [0, 0]; } draw(); });
}
dragView("globe"); dragView("sheet");

/* ---------------- speed panel ---------------- */
$("#logtog").onchange = e => { st.log = e.target.checked; drawSpeed(); };
function buildSpeedSummary(f) {
  $("#speedsum").innerHTML = `Air Time <span class="me">${fmt(f.airborne_min / 60, 2)} h</span> (measured). Constant speed needed to match it: GE <span class="co">${fmt(f.globe_airports_km, 1)} km → ${fmt(f.globe_airports_kmh, 1)} km/h</span>; DP <span class="sh">${fmt(f.sheet_airports_km, 1)} km → ${fmt(f.sheet_airports_kmh, 1)} km/h</span>. Speed the aircraft reported at cruise: <span class="me">${fmt(f.gs_cruise_median_kmh, 1)} km/h</span>. At that speed: GE <span class="co">${fmt(f.globe_time_at_cruise_h, 2)} h</span>, DP <span class="sh">${fmt(f.sheet_time_at_cruise_h, 2)} h</span>; measured airborne <span class="me">${fmt(f.airborne_min / 60, 2)} h</span>.<br>
  Coverage: recorded <span class="me">${fmt(f.recorded_min, 1)} min of ${fmt(f.airborne_min, 1)} min (${fmt(f.recorded_pct, 1)} %)</span>; ${f.gaps_over_10min} gap${f.gaps_over_10min === 1 ? "" : "s"} over 10 min; longest gap <span class="me">${f.longest_gap_min ? gapTxt(f.longest_gap_min * 60) : "none"}</span>.
  ${est("Takeoff", f.takeoff)}; ${est("landing", f.landing)}.${f.airport_reassigned ? ` Airport set by the nearest aerodrome to the low-altitude report: ${Object.entries(f.airport_reassigned).filter(([k]) => k !== "c3_flights_values").map(([k, r]) => `${k} ${esc(r.nearest)} (${esc(r.nearest_name)}, ${fmt(r.km_from_low_report, 1)} km), listed ${esc(r.listed)} (${fmt(r.listed_km_from_low_report)} km)`).join("; ")}.` : ""}<br>
  ${f.origin_last_ground_report ? gr("Last ground report (origin)", f.origin_last_ground_report, f.origin) : "Last ground report (origin): " + notRec(f, true)}; first airborne report ${hms(f.first_fix_utc)} UTC (${fmt(f.first_fix_km_from_origin)} km from ${f.origin}); last airborne report ${hms(f.last_fix_utc)} UTC (${fmt(f.last_fix_km_from_destination)} km from ${f.destination}); ${f.destination_first_ground_report ? gr("first ground report (destination)", f.destination_first_ground_report, f.destination) : "first ground report (destination): " + notRec(f, false)}.
  Equator crossing (computed): ${fmt(f.equator_crossing_lon, 2)}°, ${hms(f.equator_crossing_utc)} UTC, ${f.equator_crossing_in_gap ? `inside a gap of ${gapTxt(f.equator_crossing_step_s)} between two reports` : `between two reports ${fmt(f.equator_crossing_step_s, 0)} s apart`}.`; }
function buildCoverage(f) {
  const S = f._st, T = S.at(-1).t1 || 1, X = f.fixes, W = 1000, H = 16;
  let svg = `<svg viewBox="0 0 ${W} 46" style="width:100%;display:block;margin:4px 0"><rect y="14" width="${W}" height="${H}" fill="#1a2230"/>`;
  S.forEach((s, i) => { const x0 = s.t0 / T * W, x1 = Math.max(x0 + 2, s.t1 / T * W); svg += `<rect x="${x0.toFixed(1)}" y="14" width="${(x1 - x0).toFixed(1)}" height="${H}" fill="#4fd1ff"/>`;
    svg += `<text x="${((x0 + x1) / 2).toFixed(1)}" y="10" fill="#9fdcff" font-size="11" text-anchor="middle">${s.n}</text>`;
    if (i) { const g0 = S[i - 1].t1 / T * W, gm = (g0 + x0) / 2; if (x0 - g0 > 40) svg += `<text x="${gm.toFixed(1)}" y="42" fill="#8792a0" font-size="11" text-anchor="middle">no reports ${hm(s.t0 - S[i - 1].t1)} h</text>`; } });
  svg += `<text x="0" y="42" fill="#8792a0" font-size="11">takeoff</text><text x="${W}" y="42" fill="#8792a0" font-size="11" text-anchor="end">landing ${hm(T)} h</text></svg>`;
  const rows = S.map(s => `<tr><td class="l">${hm(s.t0)} to ${hm(s.t1)} h</td><td>${fmt(s.t1 - s.t0, 0)} min</td><td class="me">${s.n}</td><td>${s.med != null ? fmt(s.med, 0) + " s" : ""}</td><td>${fmt(X[s.a][C.km_from_origin], 0)} to ${fmt(X[s.b][C.km_from_origin], 0)} km</td></tr>`).join("");
  $("#speedsum").insertAdjacentHTML("beforeend", `<div class="mid"><b>Coverage</b> <span class="na">(every airborne report from takeoff to landing; blue: reports less than 10 min apart, number of reports above; dark: no receiver in range)</span>${svg}
  <table><tr><th class="l">Heard stretch (after takeoff)</th><th>length</th><th>reports [M]</th><th>median spacing</th><th>from origin</th></tr>${rows}</table></div>`); }
function buildMid(f) {
  const m = f._mid, X = f.fixes, at = k => hms(new Date(X[k][C.t_unix_s] * 1000).toISOString()), where = k => `${fmt(X[k][C.lat_deg], 2)}°, ${fmt(X[k][C.lon_deg], 2)}°, ${(X[k][C.alt_baro_ft] ?? 0).toLocaleString("en-US")} ft`;
  const nm = k => k === 0 ? "first fix" : k === X.length - 1 ? "last fix" : `heard ${where(k)}`, sg = v => (v >= 0 ? "+" : "−") + fmt(Math.abs(v), 0), ok = (v, lim) => v <= lim ? "okc" : "badc";
  let h = `<div class="mid"><b>Mid-route check</b> <span class="na">(island receivers in mid-ocean; D = v × t on each leg; one constant speed from the first and last fix alone)</span>`;
  const km = v => fmt(v, 0) + " km", pick = m.ups.length ? `<table><tr><th class="l">Lost and picked up (ocean gaps)</th><th>gap min</th><th>at [M] min</th><th class="co">GE [P] min</th><th class="sh">DP [P] min</th></tr>` + m.ups.map(u =>
    `<tr><td class="l">lost ${at(u.lost)} UTC, ${km(X[u.lost][C.km_from_origin])} from ${f.origin}; picked up ${at(u.up)} UTC, ${km(X[u.up][C.km_from_destination])} from ${f.destination}</td><td>${fmt(u.min, 0)}</td><td class="me">${fmt(u.tm, 0)}</td><td>${fmt(u.ge, 0)} <span class="${ok(Math.abs(u.dge), 30)}">${sg(u.dge)}</span></td><td>${fmt(u.dp, 0)} <span class="${ok(Math.abs(u.ddp), 30)}">${sg(u.ddp)}</span></td></tr>`).join("") + `</table>` : "";
  if (!m.wps.length) { $("#speedsum").insertAdjacentHTML("beforeend", h + `<br><span class="na">No island receiver heard this flight mid-route: one leg, the table above is the check.</span>${pick}</div>`); return; }
  h += `<table><tr><th class="l">Leg</th><th>min</th><th>own v [M]</th><th class="co">GE km</th><th class="co">GE v</th><th class="sh">DP km</th><th class="sh">DP v</th></tr>` + m.legs.map(L => {
    const inR = v => v >= SR.lo && v <= SR.hi; return `<tr><td class="l">${nm(L.a)} → ${nm(L.b)}</td><td>${fmt(L.min, 0)}</td><td class="me">${L.own != null ? fmt(L.own, 0) : ""}</td><td class="co">${fmt(L.ge, 0)}</td><td class="${inR(L.gev) ? "okc" : "badc"}">${fmt(L.gev, 0)}</td><td class="sh">${fmt(L.dp, 0)}</td><td class="${inR(L.dpv) ? "okc" : "badc"}">${fmt(L.dpv, 0)}</td></tr>`; }).join("") + `</table>`;
  h += `<table><tr><th class="l">Heard by island receivers</th><th>at [M] min</th><th class="co">GE [P] min</th><th class="sh">DP [P] min</th><th>v there [M] km/h</th><th class="co">GE v [D] km/h</th><th class="sh">DP v [D] km/h</th></tr>` + m.wps.map(w => { const lim = 0.15 * (w.gs || 900);
    return `<tr><td class="l">${at(w.k)} UTC, ${where(w.k)}</td><td class="me">${fmt(w.tm, 0)}</td><td>${fmt(w.ge, 0)} <span class="${ok(Math.abs(w.dge), 30)}">${sg(w.dge)}</span></td><td>${fmt(w.dp, 0)} <span class="${ok(Math.abs(w.ddp), 30)}">${sg(w.ddp)}</span></td><td class="me">${w.gs != null ? fmt(w.gs, 0) : ""}</td><td>${fmt(m.vge, 0)}${w.gs != null ? ` <span class="${ok(Math.abs(m.vge - w.gs), lim)}">${sg(m.vge - w.gs)}</span>` : ""}</td><td>${fmt(m.vdp, 0)}${w.gs != null ? ` <span class="${ok(Math.abs(m.vdp - w.gs), lim)}">${sg(m.vdp - w.gs)}</span>` : ""}</td></tr>`; }).join("") + `</table>`;
  h += pick;
  if (m.dirs.length) h += `<table><tr><th class="l">Ocean gap end</th><th>own track [M]</th><th class="co">GE [P]</th><th class="sh">DP [P]</th></tr>` + m.dirs.map(d => [["leaving", d.k - 1, d.leave], ["heard again", d.k, d.arrive]].map(([lab, k, v]) =>
    `<tr><td class="l">${lab} ${at(k)} UTC${lab === "leaving" ? `, gap ${fmt(d.min, 0)} min` : ""}</td><td class="me">${fmt(v.own, 1)}°</td><td>${fmt(v.ge, 1)}° <span class="${ok(angDiff(v.own, v.ge), 45)}">${fmt(angDiff(v.own, v.ge), 0)}° off</span></td><td>${fmt(v.dp, 1)}° <span class="${ok(angDiff(v.own, v.dp), 45)}">${fmt(angDiff(v.own, v.dp), 0)}° off</span></td></tr>`).join("")).join("") + `</table>`;
  h += `<span class="na">Leg speeds green within the ground speeds airliners reach in these records (${fmt(SR.lo, 0)} to ${fmt(SR.hi, 0)} km/h); arrival times green within 30 min (winds aloft change ground speed by about ±10%); directions green within 45° (flights follow published tracks and winds, not an exact great circle). The track is the aircraft's own broadcast direction over the ground, degrees true.</span></div>`;
  $("#speedsum").insertAdjacentHTML("beforeend", h);
}
/* missing ground report: "not in archive", or, when the end airborne report is above 1,000 ft, the takeoff (landing) was not recorded */
function notRec(f, o) { const e = o ? f.takeoff : f.landing; if (e.kind === "report") return "not in archive";
  const t = sod(e.report_utc) % 86400, edge = o ? t < 60 : t > 86340;
  return `${o ? "takeoff" : "landing"} not recorded; ${o ? "first" : "last"} report at ${fmt(o ? f.first_fix_km_from_origin : f.last_fix_km_from_destination)} km, ${(e.report_alt_ft ?? 0).toLocaleString("en-US")} ft${edge ? (o ? " (00:00 UTC, start of the archive day)" : " (end of the archive day)") : ""}`; }
const est = (n, e) => e.kind === "report" ? `${n} ${hms(e.utc)} UTC (airborne report)` : e.kind === "estimated"
  ? `${n} ${hms(e.utc)} UTC <span class="est">estimated</span> (report at ${e.report_alt_ft.toLocaleString("en-US")} ft, ${hms(e.report_utc)} UTC; ${e.vert_rate_median_fpm > 0 ? "climb" : "descent"} ${fmt(Math.abs(e.vert_rate_median_fpm), 0)} ft/min to the field elevation ${fmt(e.field_elevation_ft, 0)} ft)` : `${n}: not estimated`;
const gr = (n, g, ap) => g ? `${n} ${hms(g.utc)} UTC (${fmt(g.km_from_airport)} km from ${ap})` : `${n}: not in archive`;
function drawSpeed() {
  const f = st.f, z = SZ.speed; if (!f || !z) return; const c = CV.speed.getContext("2d"); c.clearRect(0, 0, z.w, z.h);
  const X = f.fixes, t0 = X[0][C.t_unix_s], t1 = X.at(-1)[C.t_unix_s], L = 52, Rm = 10, T = 8, B = 22, W = z.w - L - Rm, H = z.h - T - B;
  let ymax = 1000; for (const p of X) for (const k of [C.gs_kmh, C.step_globe_kmh, C.step_sheet_kmh]) if (p[k] != null && p[C.step_dt_s] !== 0) ymax = Math.max(ymax, p[k]);
  const ymin = st.log ? 50 : 0; ymax = st.log ? Math.pow(10, Math.ceil(Math.log10(ymax))) : Math.ceil(ymax / 1000) * 1000;
  const yv = v => st.log ? T + H - (Math.log10(Math.max(v, ymin)) - Math.log10(ymin)) / (Math.log10(ymax) - Math.log10(ymin)) * H : T + H - (v - ymin) / (ymax - ymin) * H;
  const xv = t => L + (t - t0) / (t1 - t0) * W;
  c.font = "11px system-ui"; c.fillStyle = "#8d99ab"; c.strokeStyle = "#1f2838"; c.lineWidth = 1;
  const ticks = st.log ? [100, 1000, 10000, 100000, 1e6, 1e7].filter(v => v <= ymax && v >= ymin) : Array.from({length: 6}, (_, k) => ymin + (ymax - ymin) * k / 5);
  for (const v of ticks) { const y = yv(v); c.beginPath(); c.moveTo(L, y); c.lineTo(L + W, y); c.stroke(); c.fillText(v.toLocaleString("en-US"), 2, y + 4); }
  c.save(); c.translate(11, T + H / 2); c.rotate(-Math.PI / 2); c.restore();
  const nh = Math.max(1, Math.round((t1 - t0) / 3600 / 8));
  for (let h = Math.ceil(t0 / 3600) * 3600; h <= t1; h += 3600 * nh) { const x = xv(h); c.beginPath(); c.moveTo(x, T); c.lineTo(x, T + H); c.stroke(); c.fillText(utc(h).slice(11, 16), x - 14, T + H + 14); }
  const ser = (k, col, dots) => { c.strokeStyle = col; c.fillStyle = col; c.lineWidth = 1.2; c.beginPath(); let pen = false;
    for (let i = 0; i < X.length; i++) { const p = X[i], v = p[k]; if (v == null || p[C.step_dt_s] === 0) { pen = false; continue; }
      if (k !== C.gs_kmh && p[C.step_dt_s] > 600) { // a step with no reports in between: one flat line over the step
        const xa = xv(X[i - 1][C.t_unix_s]), xb = xv(p[C.t_unix_s]), y = yv(v); c.moveTo(xa, y); c.lineTo(xb, y); pen = false; continue; }
      const x = xv(p[C.t_unix_s]), y = yv(v); if (dots) c.fillRect(x - 1, y - 1, 2, 2); if (pen) c.lineTo(x, y); else { c.moveTo(x, y); pen = true; } }
    c.stroke(); };
  ser(C.step_sheet_kmh, "#39ff14"); ser(C.step_globe_kmh, "#ff3fb4"); ser(C.gs_kmh, "#4fd1ff", true);
  const x = xv(st.t); c.strokeStyle = "#ffc428"; c.lineWidth = 1.5; c.beginPath(); c.moveTo(x, T); c.lineTo(x, T + H); c.stroke();
  c.fillStyle = "#8d99ab"; c.fillText("km/h", L + 4, T + 11); c.fillText("UTC", L + W - 22, T + H + 14);
}

/* ---------------- raw data panel ---------------- */
const RAWC = ["trace_index", "t_offset_s", "t_unix_s", "lat_deg", "lon_deg", "alt_baro_ft", "gs_kt", "track_deg", "flags", "vert_rate_fpm", "source_type", "alt_geom_ft", "callsign"];
const RAWH = {trace_index: ["trace[i]", "index"], t_offset_s: ["[0] t offset", "s"], t_unix_s: ["time", "UTC"], lat_deg: ["[1] lat", "deg"], lon_deg: ["[2] lon", "deg"], alt_baro_ft: ["[3] alt", "ft"],
  gs_kt: ["[4] gs", "kt"], track_deg: ["[5] track", "deg"], flags: ["[6] flags", ""], vert_rate_fpm: ["[7] v.rate", "ft/min"], source_type: ["[9] source", ""], alt_geom_ft: ["[10] geom alt", "ft"], callsign: ["[8].flight", ""]};
function buildRaw(f) {
  const day = f.date_utc, mem = f.archive_member;
  const file = D._sources[0].files.find(x => x.path === f.raw_file) || {};
  $("#rawhead").innerHTML = `<b>Raw ADS-B records</b> (measured, as stored by adsb.lol; one row per airborne fix; time = timestamp ${f.raw_trace_timestamp} + [0]).<br>
    Archive: <a href="${f.archive_release}" target="_blank" rel="noopener">globe_history_2026 release of ${day}</a>, tar member <code>${esc(mem)}</code>${file.archive_member_offset_bytes != null ? ` at byte ${file.archive_member_offset_bytes.toLocaleString("en-US")} of the joined tar (.aa + .ab)` : ""}.
    Copy: <a href="${f.raw_file}" download>${esc(f.raw_file)}</a> (${(file.size_bytes || 0).toLocaleString("en-US")} bytes, sha256 <code title="${f.raw_file_sha256}">${f.raw_file_sha256.slice(0, 16)}…</code>, same bytes as the tar member).`;
  const rows = f.fixes.map((p, i) => "<tr id=\"rw" + i + "\" data-i=\"" + i + "\">" + RAWC.map(k => { const v = p[C[k]];
    return `<td${k === "source_type" || k === "callsign" ? ' class="l"' : ""}>${k === "t_unix_s" ? utc(v).slice(11) : v == null ? "" : esc(v)}</td>`; }).join("") + "</tr>").join("");
  $("#rawtab").innerHTML = "<thead><tr>" + RAWC.map(k => `<th class="${k === "source_type" || k === "callsign" ? "l" : ""}">${RAWH[k][0]}<span class="u">${RAWH[k][1] || "&nbsp;"}</span></th>`).join("") + "</tr></thead><tbody>" + rows + "</tbody>";
  st.rawCur = -1;
}
function markRaw(i) { if (st.rawCur === i) return; const o = document.getElementById("rw" + st.rawCur); if (o) o.classList.remove("cur");
  const n = document.getElementById("rw" + i); if (n) { n.classList.add("cur"); const w = $("#rawwrap"), top = n.offsetTop - w.clientHeight / 2; if (Math.abs(w.scrollTop - top) > w.clientHeight / 3) w.scrollTop = top; } st.rawCur = i; }
$("#rawtab").onclick = e => { const tr = e.target.closest("tr[data-i]"); if (!tr) return; st.play = false; $("#play").textContent = "▶ Play"; setT(st.f.fixes[+tr.dataset.i][C.t_unix_s]); };

/* ---------------- grips ---------------- */
function grip(el, onMove) { el.addEventListener("pointerdown", e => { e.preventDefault(); el.setPointerCapture(e.pointerId); el.classList.add("act"); document.body.classList.add("dragging");
  const mv = ev => { onMove(ev); }, up = () => { el.removeEventListener("pointermove", mv); el.removeEventListener("pointerup", up); el.classList.remove("act"); document.body.classList.remove("dragging"); resizeAll(); draw(); };
  el.addEventListener("pointermove", mv); el.addEventListener("pointerup", up); }); }
grip($("#g-list"), e => { const r = $("#v-flights").getBoundingClientRect(); const h = Math.max(80, Math.min(r.height - 200, e.clientY - r.top)); $("#v-flights").style.setProperty("--th", h + "px"); resizeAll(); draw(); });
const colsW = () => [$("#pg").getBoundingClientRect().width, $("#ps").getBoundingClientRect().width, $("#side").getBoundingClientRect().width];
grip($("#g-1"), e => { const r = $("#panes").getBoundingClientRect(), w = colsW(), tot = w[0] + w[1]; const a = Math.max(120, Math.min(tot - 120, e.clientX - r.left)); setCols([a, tot - a, w[2]]); });
grip($("#g-2"), e => { const r = $("#panes").getBoundingClientRect(), w = colsW(), tot = w[1] + w[2]; const a = Math.max(120, Math.min(tot - 160, e.clientX - r.left - w[0] - 10)); setCols([w[0], a, tot - a]); });
function setCols(w) { const p = $("#panes"); p.style.setProperty("--c1", w[0] + "fr"); p.style.setProperty("--c2", w[1] + "fr"); p.style.setProperty("--c3", w[2] + "fr"); resizeAll(); draw(); }
grip($("#g-side"), e => { const r = $("#side").getBoundingClientRect(); const h = Math.max(90, Math.min(r.height - 90, e.clientY - r.top)); $("#side").style.setProperty("--sp", h + "px"); resizeAll(); draw(); });

/* ---------------- routes tab ---------------- */
const rg = (a, n = 1) => a[0] === a[1] ? fmt(a[0], n) : `${fmt(a[0], n)} to ${fmt(a[1], n)}`;
$("#routetab").innerHTML = `<thead><tr><th class="l">Route</th><th>Flights</th><th class="l">In follow-up table</th><th>Airborne<span class="u">min (measured)</span></th><th>GS cruise median<span class="u">km/h (measured)</span></th>
  <th>GE dist.<span class="u">km</span></th><th>GE speed needed<span class="u">km/h</span></th><th>DP dist.<span class="u">km</span></th><th>DP speed needed<span class="u">km/h</span></th><th>GE / GS</th><th>DP / GS</th><th>Equator lon<span class="u">deg</span></th><th class="l">Crosses 180</th></tr></thead><tbody>` +
  D.routes.map(r => `<tr class="click" id="${r.id}" data-r="${r.route}"><td class="l"><a href="#${r.id}">${r.route}</a></td><td>${r.flights}</td><td class="l">${r.named_in_followup_table && r.representative ? esc(r.representative) : ""}</td>
    <td class="me">${rg(r.airborne_min_range)}</td><td class="me">${rg(r.gs_cruise_median_kmh_range)}</td><td class="co">${fmt(r.globe_airports_km)}</td><td class="co">${rg(r.globe_airports_kmh_range)}</td>
    <td class="sh">${fmt(r.sheet_airports_km)}</td><td class="sh">${rg(r.sheet_airports_kmh_range)}</td><td class="co">${rg(r.globe_ratio_range, 3)}</td><td class="sh">${rg(r.sheet_ratio_range, 3)}</td>
    <td class="co">${rg(r.equator_crossing_lon_range)}</td><td class="l">${r.crosses_180.map(x => x ? "yes" : "no").join(", ")}</td></tr>`).join("") + "</tbody>";
$("#routetab").onclick = e => { if (e.target.tagName === "A") return; const tr = e.target.closest("tr[data-r]"); if (!tr) return; $("#froute").value = tr.dataset.r; renderList();
  const first = FL.find(f => f.route === tr.dataset.r); showTab("flights"); selectFlight(first.id, true); };

/* ---------------- lightbox ---------------- */
function openShot(id) { const s = SHOTS[id]; if (!s) return; $("#lbt").textContent = s.title; $("#lbimg").src = s.img; $("#lbc").innerHTML = s.caption; $("#lb").classList.add("on"); }
const closeShot = () => { $("#lb").classList.remove("on"); $("#lbimg").removeAttribute("src"); };
$("#lbx").onclick = closeShot; $("#lb").onclick = e => { if (e.target.id === "lb") closeShot(); };
document.addEventListener("keydown", e => { if (e.key === "Escape") closeShot(); });
document.addEventListener("click", e => { const b = e.target.closest("[data-shot]"); if (b) { e.preventDefault(); openShot(b.dataset.shot); } });

/* ---------------- download ---------------- */
$("#dljson").onclick = () => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([DATA_TEXT], {type: "application/json"})); a.download = "flights_adsb_data.json"; document.body.appendChild(a); a.click(); setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 1000); };

/* ---------------- self test ---------------- */
function selftest() { const out = [];
  const f = FBYID[META.worked.flight], p = f.fixes[META.worked.fix];
  const xy = projSheet(p[C.lat_deg], p[C.lon_deg]); out.push(`proj check ${Math.abs(xy[0] - p[C.sheet_x_km]) < 0.2 && Math.abs(xy[1] - p[C.sheet_y_km]) < 0.2 ? "ok" : "FAIL"}`);
  out.push(`flights ${FL.length}, fixes ${FL.reduce((s, f) => s + f.fixes.length, 0)}, crossing 180: ${FL.filter(f => f.crosses_180).length}`);
  $("#selftest").textContent = "Self-test: " + out.join("; "); document.body.dataset.selftest = out.join("; "); }

renderList(); selftest(); resizeAll(); applyHash(); requestAnimationFrame(tick);
