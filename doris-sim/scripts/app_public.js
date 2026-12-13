/* Public build additions: embedded primary files, datasets as layers, Hunga Tonga 2022 event mode, file viewer, self-test. */
(() => {
"use strict";
const S = window.SIM, PUB = window.PUB || {}, FILES = window.RAWFILES || [];
const $ = s => document.querySelector(s), esc = S.esc, fmt = S.fmt, hms = S.hms, R = 6371, DEG = Math.PI / 180;
const C_F = 299792.458 / 1.468;
/* ---------- embedded files ---------- */
const FIDX = {}; FILES.forEach((f, i) => FIDX[f.name] = i);
const cache = {};
async function bytesOf(name) {
  if (cache[name]) return cache[name];
  const f = FILES[FIDX[name]]; if (!f) throw new Error("not embedded: " + name);
  const bin = Uint8Array.from(atob(f.b64), c => c.charCodeAt(0));
  const ds = new Blob([bin]).stream().pipeThrough(new DecompressionStream("gzip"));
  const buf = new Uint8Array(await new Response(ds).arrayBuffer()); cache[name] = buf; return buf;
}
async function textOf(name) { return new TextDecoder().decode(await bytesOf(name)); }
S.textOf = textOf;
/* ---------- file viewer ---------- */
const V = {name: null, lines: [], at: 0};
async function openFile(name, opts = {}) {
  const f = FILES[FIDX[name]]; const box = $("#fv"); box.style.display = "block";
  $("#fv_title").textContent = name; $("#fv_meta").innerHTML = `Source: ${f.url ? `<a href="${esc(f.url)}">${esc(f.url)}</a>` : "saved page"} · accessed ${esc(f.accessed)} · ${fmt(f.size / 1024, 0)} kB · ${esc(f.license)}${f.scrubbed ? ` · ${f.scrubbed} field(s) holding the requesting machine's address or location were replaced with [removed]` : ""}`;
  V.name = name; V.hl = null;
  if (f.kind === "binary") { V.lines = []; $("#fv_body").innerHTML = `<p class="muted">Binary file (miniSEED). Download it below; the record sections in the Ground panel are plotted from this file (decimated).</p>`; }
  else if (opts.trace) { const o = JSON.parse(await textOf(name)); const tr = o.trace; delete o.trace; const head = JSON.stringify(o, null, 1).split("\n"); head[head.length - 1] = ' "trace": [  (one row per report: seconds after timestamp, lat, lon, altitude ft, ground speed kt, track, flags, ...)';
    V.lines = head.concat(tr.map((r, k) => `  /* row ${k} */ ` + JSON.stringify(r) + (k < tr.length - 1 ? "," : ""))).concat([" ]", "}"]);
    V.hl = new Set(opts.trace.filter(v => v != null).map(v => head.length + v)); showLines(head.length + (opts.trace[0] || 0)); }
  else { let t = await textOf(name); if (/\.json$/.test(name) && t.split("\n").length < 5) { try { t = JSON.stringify(JSON.parse(t), null, 1); } catch (e) {} } V.lines = t.split("\n"); let at = 0;
    if (opts.line) at = opts.line - 1; else if (opts.find) { const k = V.lines.findIndex(l => l.includes(opts.find)); if (k >= 0) at = k; }
    showLines(at); }
  box.scrollIntoView({behavior: "smooth", block: "start"});
}
function showLines(at) {
  V.at = Math.max(0, Math.min(at, V.lines.length - 1)); const a = Math.max(0, V.at - 40), b = Math.min(V.lines.length, a + 240);
  let h = ""; for (let i = a; i < b; i++) { const l = V.lines[i].length > 600 ? V.lines[i].slice(0, 600) + " …" : V.lines[i]; h += `<span class="ln">${String(i + 1).padStart(7)}</span> ${(i === V.at || (V.hl && V.hl.has(i))) ? `<span class="hl">${esc(l)}</span>` : esc(l)}\n`; }
  $("#fv_body").innerHTML = `<pre class="raw" style="max-height:520px">${h}</pre><div class="muted">Lines ${a + 1} to ${b} of ${V.lines.length}.</div>`;
}
function download() { bytesOf(V.name).then(b => { const u = URL.createObjectURL(new Blob([b])); const a = document.createElement("a"); a.href = u; a.download = V.name.split("/").pop(); a.click(); setTimeout(() => URL.revokeObjectURL(u), 3000); }); }
S.openFile = openFile;
/* ---------- datasets ---------- */
const DSN = {pings: "Pings", flights: "Flights scheduled (timetables)", flown: "Flights flown (ADS-B)", cables: "Cables", gnss: "GNSS baselines"};
const DCOL = {pings: "#4fd18b", flights: "#5aa9ff", flown: "#ffd166", cables: "#ff9f43", gnss: "#38d6e0"};
/* flown flights: map length along the reports (across a gap: great circle on the globe, straight line on a flat map) */
function flownLen(p, x) { const P = x.pts; let d = 0; for (let k = 1; k < P.length; k++) { const a = [P[k - 1][0], P[k - 1][1]], b = [P[k][0], P[k][1]];
    if (P[k][3] - P[k - 1][3] > 600) d += p === "globe" ? gcKm(a, b) : mapKm(p, a, b);  // across a gap: the shortest path each map allows
    else d += p === "globe" ? gcKm(a, b) : mapKm(p, a, b); } return d; }
const FLC = {}; function flownL(p, i) { const k = p + i; if (FLC[k] == null) FLC[k] = flownLen(p, PUB.flown.items[i]); return FLC[k]; }
function drawFlown(x, on) {
  const P = x.pts; let seg = [];
  const flush = () => { if (seg.length > 1) S.path(seg, {strokeStyle: on ? "#fff" : DCOL.flown, lineWidth: on ? 2.6 : 1.1, globalAlpha: on ? 1 : .75}, {tears: on}); seg = []; };
  for (let k = 0; k < P.length; k++) { if (k && P[k][3] - P[k - 1][3] > 600) { seg.push([P[k - 1][0], P[k - 1][1]]); flush();
      S.ctx.save(); S.ctx.setLineDash([4, 5]); S.path(S.gc([P[k - 1][0], P[k - 1][1]], [P[k][0], P[k][1]], 30), {strokeStyle: on ? "#fff" : DCOL.flown, lineWidth: on ? 1.6 : .8, globalAlpha: on ? .9 : .45}); S.ctx.restore(); }
    seg.push([P[k][0], P[k][1]]); }
  flush(); S.ctx.globalAlpha = 1;
  if (on) [[P[0], "#4fd18b"], [P[P.length - 1], "#ff6b6b"]].forEach(([q, c]) => { const s = S.scr(q[0], q[1]); if (s[2]) { S.ctx.fillStyle = c; S.ctx.beginPath(); S.ctx.arc(s[0], s[1], 5, 0, 7); S.ctx.fill(); } });
}
function mapKm(p, a, b) { const A = S.projKm(p, a[0], a[1]), B = S.projKm(p, b[0], b[1]); return Math.hypot(A[0] - B[0], A[1] - B[1]); }
function gcKm(a, b) { const f1 = a[0] * DEG, f2 = b[0] * DEG; return R * Math.acos(Math.max(-1, Math.min(1, Math.sin(f1) * Math.sin(f2) + Math.cos(f1) * Math.cos(f2) * Math.cos((b[1] - a[1]) * DEG)))); }
const MAPS = [["disc", "Flat disc"], ["dualpole", "Dual-pole AE"], ["presenter", "Presenter's map"]];
function detailFlown(x, i) {
  const r = x.r, hrs = r.airborne_min / 60; const gl = flownL("globe", i);
  let h = `<h2>${esc(r.callsigns)} ${esc(r.route)}</h2><div class="kv"><span>Aircraft</span><span>${esc(r.registration || "")} ${esc(r.type || "")}, hex ${esc(r.icao_hex)}</span><span>Date (UTC)</span><span>${esc(r.day)}</span>
  <span>First airborne report</span><span>${esc(r.first_report_utc.slice(11, 19))} UTC, ${fmt(r.first_lat, 4)}°, ${fmt(r.first_lon, 4)}°, ${r.first_alt_ft} ft, ${fmt(r.first_km_from_airport, 1)} km from the airport</span>
  <span>Last airborne report</span><span>${esc(r.last_report_utc.slice(11, 19))} UTC, ${fmt(r.last_lat, 4)}°, ${fmt(r.last_lon, 4)}°, ${r.last_alt_ft} ft, ${fmt(r.last_km_from_airport, 1)} km from the airport</span>
  ${wheelsRow(x.wheels_off, "Wheels off")}${wheelsRow(x.wheels_on, "Wheels on")}
  <span>Airborne time</span><span><b>${fmt(r.airborne_min, 1)} min</b> (${r.reports} reports; ${fmt(r.minutes_with_reports, 0)} min with reports; longest gap ${fmt(r.longest_gap_min, 0)} min over open ocean, no receivers: drawn dashed)</span>
  <span>Globe track</span><span><b>${fmt(r.track_km, 0)} km</b>, mean ${fmt(r.mean_speed_globe_kmh, 0)} km/h (this page: ${fmt(gl, 0)} km from the drawn reports)</span>
  <span>Broadcast ground speed</span><span>cruise median ${fmt(r.broadcast_gs_cruise_median_kmh, 0)} km/h, max ${fmt(r.broadcast_gs_max_kmh, 0)} km/h (the aircraft's own reports)</span>
  <span>Own speed × time</span><span>${fmt(r.cruise_gs_times_airborne_time_km, 0)} km = ${fmt(r.cruise_gs_times_airborne_time_km / r.track_km, 3)} × the globe track</span>
  <span>Equator crossed at</span><span>${r.equator_crossing_lon != null ? fmt(r.equator_crossing_lon, 1) + "°" : "n/a"}</span></div>`;
  const rows = MAPS.map(([p, n]) => { const d = flownL(p, i), dd = mapKm(p, x.a, x.b); return `<tr><td class="c-${p}">${n}</td><td class="n">${fmt(d, 0)}</td><td class="n">${fmt(dd, 0)}</td><td class="n">${fmt(d / hrs, 0)}</td><td class="n">${fmt((r.broadcast_gs_cruise_median_kmh * hrs) / d, 2)}</td></tr>`; }).join("");
  h += `${x.fals ? `<p><span class="pill a">crosses the equator near 180°</span></p>` : ""}<h3>On each flat map</h3><table><tr><th>Map</th><th class="n">along the reports km</th><th class="n">first to last, straight km</th><th class="n">speed needed km/h</th><th class="n">own speed × time ÷ map length</th></tr>${rows}</table>
  <p class="muted">Along the reports: each reported step placed on the map; across a gap with no reports, the straight line on that map (the shortest path the map allows); on the globe, the great circle.</p><p><button class="btn" id="openraw">Open the archive record (${esc(x.raw.file)})</button></p>`;
  return h;
}
function flownExplain() {
  const c = PUB.flown_sources || {}, n = k => fmt(c[k] || 0, 0);
  return `<div class="warnbox"><b>Where the flown-flight data comes from</b><ul style="margin:.3em 0 .2em 1.1em;padding:0">
<li><b>Who collects it.</b> adsb.lol is a community project. Volunteers run small ADS-B receivers and share what they hear. adsb.lol publishes the daily archives openly (Open Database License). This is not airport or airline data.</li>
<li><b>What is measured, and by whom.</b> Each aircraft broadcasts its own GPS position, altitude, ground speed and an on-ground or airborne flag about every second, from its certified transponder. This is required equipment, and it is the same broadcast that air traffic control uses (for example in Australia). The ground receivers only record when each broadcast was heard, with their own clocks. Several independent receivers usually hear the same flight.</li>
<li><b>So:</b> take-off and landing times come from the ground receivers' clocks near the airports, where the on-ground flag changes (wheels off, wheels on). Positions and speeds come from the aircraft's own GPS and air data.</li>
<li><b>Source type of every row in the ${FILES.filter(f => f.trace).length} embedded archive records (${PUB.flown.items.length} flights):</b> direct ADS-B ${n("ADS-B (direct)")}, TIS-B ${n("TIS-B")}, ADS-R ${n("ADS-R")}, MLAT ${n("MLAT")}.</li>
<li><b>Official equivalents</b> exist (airport and air traffic control radar logs, airline OOOI datalink times), but they are not published openly.</li></ul></div>`;
}
function wheelsRow(w, kind) { return w ? `<span>${kind}</span><span>${esc(w.ground_utc.slice(11, 19))} UTC ground report, ${esc(w.air_utc.slice(11, 19))} UTC ${kind === "Wheels off" ? "first airborne" : "last airborne"} report (trace rows ${w.ground_row} and ${w.air_row})</span>` : `<span>${kind}</span><span class="muted">no ground report heard within 30 min</span>`; }
function detail(ds, x) {
  const g = gcKm(x.a, x.b); let h = "";
  const rows = MAPS.map(([p, n]) => { const d = mapKm(p, x.a, x.b); let need = "";
    if (ds === "pings") need = `${fmt(2 * d / C_F * 1000, 1)} ms`; else if (ds === "flights") need = `${fmt(d / (x.block / 60), 0)} km/h`; else if (ds === "cables") need = d > x.len_km ? "longer than the cable" : "within the length"; else need = `${fmt(d / x.geod, 2)}×`;
    return `<tr><td class="c-${p}">${n}</td><td class="n">${fmt(d, 0)}</td><td class="n">${need}</td></tr>`; }).join("");
  const needH = {pings: "minimum RTT needed", flights: "speed needed", cables: "vs published length", gnss: "vs measured"}[ds];
  if (ds === "pings") h = `<h2>${esc(x.probe)} to ${esc(x.tsite)}</h2><div class="kv"><span>Target</span><span>${esc(x.target)} (${esc(x.tnet)})</span><span>Packets</span><span>${x.packets}</span><span>Record</span><span>Globalping measurement ${esc(x.raw.measurement || "")}, result ${x.raw.result != null ? x.raw.result + 1 : ""}</span><span>Min RTT</span><span><b>${fmt(x.rtt, 1)} ms</b></span><span>Light limit</span><span>RTT/2 × c/1.468 = <b>${fmt(x.dmax, 0)} km</b> at most</span><span>Globe</span><span>${fmt(g, 0)} km (sphere)</span>${x.note ? `<span>Note</span><span>${esc(x.note)}</span>` : ""}</div>`;
  if (ds === "flights") h = `<h2>${esc(x.frm)} to ${esc(x.to)}</h2><div class="kv"><span>Route</span><span>${esc(x.frm_name)} to ${esc(x.to_name)}</span><span>Airline</span><span>${esc(x.airline)} ${esc(x.fn)}</span><span>Aircraft</span><span>${esc(x.aircraft || "")}</span><span>Block time</span><span><b>${fmt(x.block, 0)} min</b> (gate to gate)</span><span>Globe</span><span>${fmt(x.globe_km, 0)} km, mean ${fmt(x.speed, 0)} km/h</span><span>Source</span><span><a href="${esc(x.url)}">${esc(x.url)}</a></span></div>`;
  if (ds === "cables") h = `<h2>${esc(x.cable)}</h2><div class="kv"><span>Landing points</span><span>${esc(x.pa)} to ${esc(x.pb)}</span><span>Published length</span><span><b>${fmt(x.len_km, 0)} km</b> (whole system: the path between these two points is no longer)</span><span>Globe</span><span>${fmt(x.globe_km, 0)} km</span><span>In service</span><span>${x.inservice ? "yes" : "planned"}</span></div>`;
  if (ds === "gnss") h = `<h2>${esc(x.sa)} to ${esc(x.sb)}</h2><div class="kv"><span>Stations</span><span>${esc(x.na)} to ${esc(x.nb)}</span><span>Ellipsoid (WGS84)</span><span><b>${fmt(x.geod, 3)} km</b> from measured positions</span><span>Chord</span><span>${fmt(x.chord, 3)} km (straight through the Earth, from X, Y, Z)</span><span>Sphere</span><span>${fmt(x.sphere, 1)} km</span></div>`;
  h += `<p>${x.fals ? `<span class="pill a">crosses the equator near 180° (at ${x.eq.map(v => fmt(v, 1) + "°").join(", ")})</span>` : ""}</p>`;
  const raw = x.raw && x.raw.file ? x.raw : null;
  if (raw) h += `<p><button class="btn" id="openraw">Open the source record (${esc(raw.file)})</button></p>`;
  if (ds === "gnss") h += `<p><button class="btn" id="openraw2">Station ${esc(x.sa)} source file</button> <button class="btn" id="openraw3">Station ${esc(x.sb)} source file</button></p>`;
  return h;
}
/* ---------- ground 2022 ---------- */
const GD = PUB.ground || {}, SRC = GD.source || {lat: 0, lon: 0};
let gsub = "pressure", gsel = null;
const EV = {t: 2 * 3600, speed: 312.5};
function destPt(lat, lon, brg, dk) { const d = dk / R, f = lat * DEG, l = lon * DEG, b = brg * DEG; const f2 = Math.asin(Math.sin(f) * Math.cos(d) + Math.cos(f) * Math.sin(d) * Math.cos(b)); const l2 = l + Math.atan2(Math.sin(b) * Math.sin(d) * Math.cos(f), Math.cos(d) - Math.sin(f) * Math.sin(f2)); return [f2 / DEG, ((l2 / DEG + 540) % 360) - 180]; }
function drawEvent() {
  const ctx = S.ctx, rkm = EV.speed * EV.t / 1000;
  if (rkm > 0 && rkm < 20000) { const pts = []; for (let b = 0; b <= 360; b += 3) pts.push(destPt(SRC.lat, SRC.lon, b, rkm)); S.path(pts, {strokeStyle: "rgba(255,107,107,.9)", lineWidth: 2.2}, {tears: true}); }
  const q = S.scr(SRC.lat, SRC.lon); if (q[2]) { ctx.fillStyle = "#ff6b6b"; ctx.beginPath(); for (let k = 0; k < 10; k++) { const r = k % 2 ? 4 : 10, a = k * Math.PI / 5 - Math.PI / 2; ctx.lineTo(q[0] + r * Math.cos(a), q[1] + r * Math.sin(a)); } ctx.closePath(); ctx.fill(); ctx.fillStyle = "#ffd0d0"; ctx.font = "bold 12px system-ui"; ctx.fillText("Hunga Tonga-Hunga Ha'apai", q[0] + 12, q[1] + 4); }
  for (const kind of ["pressure", "sealevel"]) for (const s of GD[kind] || []) { if (S.L.fals && !s.fals) continue; if (S.L.focus && !nearIsl(s.lat, s.lon)) continue; const p = S.scr(s.lat, s.lon); if (!p[2]) continue;
    const hit = (kind === "pressure" ? s.peak_s : s.pick_s) <= EV.t; ctx.fillStyle = hit ? (kind === "pressure" ? "#ff6b6b" : "#5aa9ff") : "#3a4458"; ctx.strokeStyle = gsel === s ? "#fff" : "#000"; ctx.lineWidth = gsel === s ? 2.5 : 1;
    ctx.beginPath(); if (kind === "pressure") ctx.arc(p[0], p[1], 5, 0, 7); else ctx.rect(p[0] - 4, p[1] - 4, 8, 8); ctx.fill(); ctx.stroke();
    if (gsel === s || S.L.labels) { ctx.fillStyle = "#e6edf7"; ctx.font = "11px system-ui"; ctx.fillText(s.station || s.code, p[0] + 7, p[1] - 6); } }
  if (gsel) S.path(S.gc([SRC.lat, SRC.lon], [gsel.lat, gsel.lon], 40), {strokeStyle: "#ffffff", lineWidth: 2}, {tears: true});
}
function apparent(s, t) { return MAPS.map(([p, n]) => { const d = mapKm(p, [SRC.lat, SRC.lon], [s.lat, s.lon]); return [p, n, d, d * 1000 / t]; }); }
function groundPanel() {
  const box = $("#dspanel"); const L = GD[gsub] || [];
  let h = `<h2>Hunga Tonga-Hunga Ha'apai, 15 January 2022</h2><p class="muted">Source (USGS ${esc(SRC.id)}): ${fmt(SRC.lat, 3)}°, ${fmt(SRC.lon, 3)}°, ${esc(SRC.time)} UTC. The time slider now runs from the eruption; the red circle is the pressure wave at 312.5 m/s on the globe (the speed fitted to the barometer peaks).</p>
  <div class="seg" style="display:inline-flex;margin:4px 0"><button data-g="pressure" class="${gsub === "pressure" ? "on" : ""}">Barometers</button><button data-g="sealevel" class="${gsub === "sealevel" ? "on" : ""}">Sea level</button><button data-g="seismic" class="${gsub === "seismic" ? "on" : ""}">Earthquake P waves</button></div>
  <div id="gdetail"></div><h3>Time against distance, on each map</h3><canvas class="plot" id="tvd" style="height:230px"></canvas><div id="tvdfit"></div><div class="tw" style="max-height:300px"><table>`;
  if (gsub === "seismic") h += `<tr><th>Event</th><th>Station</th><th class="n">km</th><th class="n">pick s</th><th class="n">ak135 s</th></tr>` + L.map((s, i) => `<tr class="click" data-i="${i}"><td>${esc(s.event)} M${esc(s.mag)}</td><td>${esc(s.station)}</td><td class="n">${fmt(s.geod, 0)}</td><td class="n">${fmt(s.pick_s, 1)}</td><td class="n">${fmt(s.ak135, 1)}</td></tr>`).join("");
  else h += `<tr><th>Station</th><th class="n">globe km</th><th>arrival (UTC)</th><th class="n">globe m/s</th></tr>` + L.map((s, i) => { const t = gsub === "pressure" ? s.peak_s : s.pick_s; return `<tr class="click${s.fals ? " sel" : ""}" data-i="${i}"><td>${esc(s.station)}</td><td class="n">${fmt(s.geod, 0)}</td><td>${esc((gsub === "pressure" ? s.peak_utc : s.pick_utc) || "no pick").slice(11, 19)}</td><td class="n">${t ? fmt(s.geod * 1000 / t, 1) : ""}</td></tr>`; }).join("");
  box.innerHTML = h + `</table></div><p class="muted">Highlighted rows: the path from the source crosses the equator near 180°. ${esc(gsub === "seismic" ? "The earthquake P waves belong to three other events (2018, 2023, 2025) in the same region; their record sections are shown from the raw files." : "")}</p>`;
  box.querySelectorAll("[data-g]").forEach(b => b.addEventListener("click", () => { gsub = b.dataset.g; gsel = null; groundPanel(); }));
  box.querySelectorAll("tr.click").forEach(tr => tr.addEventListener("click", () => { gsel = L[+tr.dataset.i]; groundDetail(); S.redraw(); }));
  tvd(); if (gsel) groundDetail();
}
function groundDetail() {
  const s = gsel, t = gsub === "pressure" ? s.peak_s : s.pick_s; let h = `<h3>${esc(s.station)} ${esc(s.id || s.code || "")}</h3>`;
  if (gsub !== "seismic" && t) { h += `<table><tr><th>Map</th><th class="n">distance km</th><th class="n">apparent speed m/s</th></tr><tr><td class="c-globe">Globe (WGS84)</td><td class="n">${fmt(s.geod, 0)}</td><td class="n">${fmt(s.geod * 1000 / t, 1)}</td></tr>` + apparent(s, t).map(([p, n, d, v]) => `<tr><td class="c-${p}">${n}</td><td class="n">${fmt(d, 0)}</td><td class="n">${fmt(v, 1)}</td></tr>`).join("") + `</table>`; EV.t = t; S.redraw(); }
  if (gsub === "seismic") h += `<p class="muted">Event ${esc(s.event)}, M${esc(s.mag)}, depth ${esc(s.depth)} km. P pick ${fmt(s.pick_s, 2)} s after the origin; ak135 predicts ${fmt(s.ak135, 2)} s for the globe distance (residual ${fmt(s.resid, 2)} s). ${s.flag ? "Flagged: " + esc(s.flag) : ""}</p>`;
  h += `<canvas class="plot" id="wave" style="height:170px"></canvas><p><button class="btn" id="gopen">Raw file (${esc(s.raw.file)})</button></p>`;
  $("#gdetail").innerHTML = h; $("#gopen").onclick = () => openFile(s.raw.file, {});
  plotWave(s, t);
}
function plotWave(s, t) {
  const c = $("#wave"), w0 = s.wave; if (!c || !w0) return; const r = c.getBoundingClientRect(), dpr = window.devicePixelRatio || 1; c.width = r.width * dpr; c.height = r.height * dpr; const g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0);
  const W = r.width, H = r.height, off = s.wave_t0 || 0; const T = w0.t.map(x => x + (gsub === "seismic" ? off : 0)); const t0 = T[0], t1 = T[T.length - 1]; let m = 1e-9; for (const v of w0.v) m = Math.max(m, Math.abs(v));
  const X = x => 40 + (x - t0) / (t1 - t0) * (W - 50), Y = v => H / 2 - v / m * (H / 2 - 12);
  g.strokeStyle = "#5aa9ff"; g.lineWidth = 1; g.beginPath(); w0.v.forEach((v, i) => { i ? g.lineTo(X(T[i]), Y(v)) : g.moveTo(X(T[i]), Y(v)); }); g.stroke();
  if (t) { g.strokeStyle = "#ffc428"; g.lineWidth = 1.6; g.beginPath(); g.moveTo(X(t), 6); g.lineTo(X(t), H - 6); g.stroke(); g.fillStyle = "#ffc428"; g.font = "11px system-ui"; g.fillText("pick", X(t) + 4, 16); }
  g.fillStyle = "#8f9bb0"; g.font = "10.5px system-ui"; g.fillText(`${fmt(t0 / 60, 0)} min`, 40, H - 4); g.fillText(`${fmt(t1 / 60, 0)} min after origin`, W - 130, H - 4);
}
function fit(xs, ys) { const n = xs.length; if (n < 2) return null; const mx = xs.reduce((a, b) => a + b) / n, my = ys.reduce((a, b) => a + b) / n; let sxy = 0, sxx = 0, syy = 0; for (let i = 0; i < n; i++) { sxy += (xs[i] - mx) * (ys[i] - my); sxx += (xs[i] - mx) ** 2; syy += (ys[i] - my) ** 2; } const k = sxy / sxx, b = my - k * mx; let e = 0; for (let i = 0; i < n; i++) e += (ys[i] - (k * xs[i] + b)) ** 2; return {k, b, rms: Math.sqrt(e / n), r: sxy / Math.sqrt(sxx * syy)}; }
function tvd() {
  const c = $("#tvd"); if (!c) return; const L = (GD[gsub] || []).filter(s => (gsub === "pressure" ? s.peak_s : s.pick_s)); if (!L.length) return;
  const r = c.getBoundingClientRect(), dpr = window.devicePixelRatio || 1; c.width = r.width * dpr; c.height = r.height * dpr; const g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0);
  const tt = L.map(s => (gsub === "pressure" ? s.peak_s : s.pick_s)); const sets = [["globe", "Globe", L.map(s => s.geod)]].concat(MAPS.map(([p, n]) => [p, n, L.map(s => mapKm(p, [SRC.lat, SRC.lon], [s.lat, s.lon]))]));
  let dmax = 0; sets.forEach(([, , d]) => d.forEach(v => dmax = Math.max(dmax, v))); const tmax = Math.max(...tt) * 1.05;
  const W = r.width, H = r.height, X = d => 46 + d / dmax * (W - 56), Y = t => H - 22 - t / tmax * (H - 32);
  g.fillStyle = "#8f9bb0"; g.font = "10.5px system-ui"; g.fillText("distance on the map (km) →", W - 170, H - 6); g.fillText(`${fmt(tmax / 60, 0)} min`, 4, 14); g.fillText("0", 4, H - 22);
  const KC = {globe: "#4fd18b", disc: "#5aa9ff", dualpole: "#b48cff", presenter: "#ff6b6b"}; let rows = "";
  for (const [p, n, d] of sets) { g.fillStyle = KC[p]; d.forEach((v, i) => { g.beginPath(); g.arc(X(v), Y(tt[i]), 3, 0, 7); g.fill(); }); const f = fit(d, tt);
    if (f) { g.strokeStyle = KC[p]; g.globalAlpha = .6; g.beginPath(); g.moveTo(X(0), Y(f.b)); g.lineTo(X(dmax), Y(f.k * dmax + f.b)); g.stroke(); g.globalAlpha = 1;
      rows += `<tr><td class="c-${p}">${n}</td><td class="n">${fmt(1000 / f.k, 1)}</td><td class="n">${fmt(f.rms / 60, 1)}</td><td class="n">${fmt(f.r, 4)}</td></tr>`; } }
  $("#tvdfit").innerHTML = `<table><tr><th>Map</th><th class="n">best-line speed (m/s)</th><th class="n">rms (min)</th><th class="n">r</th></tr>${rows}</table><p class="muted">A single wave from one source gives one straight line: small rms and r close to 1.</p>`;
}
S.eventClock = () => EV;
/* ================= datasets as tables of rows, every model side by side ================= */
const MODELS = [["globe", "Globe"], ["disc", "Flat disc"], ["dualpole", "Dual-pole AE"], ["presenter", "Presenter's map"]];
const dist = (p, a, b) => p === "globe" ? gcKm(a, b) : mapKm(p, a, b);
const TABDEF = [["station", "Station"], ["doris", "DORIS passes"], ["laser", "DORIS + laser"], ["pings", "Pings"], ["flown", "Flown"], ["flights", "Scheduled"],
  ["cables", "Cables"], ["gnss", "GNSS"], ["gpsdop", "GPS Doppler (ground stations)"], ["live", "Tarawa-Nauru live"], ["ground", "Ground 2022"], ["mapm", "The map"], ["files", "Files"]];
const DSCOL = {doris: "#ffc428", laser: "#b48cff", pings: "#4fd18b", flown: "#ffd166", flights: "#5aa9ff", cables: "#ff9f43", gnss: "#38d6e0", ground: "#ff8a8a", gpsdop: "#7fd6ff"};
const ROWDS = new Set(["doris", "laser", "pings", "flown", "flights", "cables", "gnss", "gpsdop", "ground"]);
const RULE = {
  doris: "One orbit keeps nearly one speed. A model fits a lap only if every segment of that lap (measured closest approach at both ends) is within ±5% of one speed, the lap's median on that map. Every segment of a lap carries the lap's verdict. Laps with fewer than 4 segments are not tested. Near the centre of an azimuthal map (the North Pole for the flat disc, 0°, 0° for the dual-pole AE) short segments can match the globe closely; the lap test is what decides.",
  laser: "Pass: one fixed height fits every laser point of the window (spread of the heights at most 2% of their median). Globe: h = √(R² + ρ² + 2Rρ sin e) − R. Flat maps: h = ρ sin e (the same for all three flat maps).",
  pings: "Pass: the round trip the map needs (light in fibre, c / 1.468, there and back) is not longer than the measured minimum round trip.",
  flown: "",
  flights: "Pass: the speed the map needs for the scheduled block time is at most 1,200 km/h (an airliner's ground speed with a strong tail wind).",
  cables: "Pass: the distance on the map between the two landing points is not longer than the published length of the whole cable system.",
  gnss: "Pass: the distance on the map is within 1% of the distance from the measured station positions (WGS84 ellipsoid).",
  ground: "Barometers: for each model one straight line t = t0 + d / v is fitted to all barometer picks (robust least squares, d = that model's distance). The model fits the set if v is 280 to 340 m/s (the Lamb-wave speed range; about 310 to 320 m/s was observed for this eruption, Matoza et al., 2022) and t0 is 0 to 30 min after the USGS origin time. A barometer fits if its model fits the set and its residual from the line is within 10 min. Tide gauges: at most 350 m/s from the origin time (pressure or ocean wave). Earthquake P waves: globe residual against ak135 at most 15 s; flat maps have no travel-time model."
};
RULE.gpsdop = "A map fits a satellite when every segment of 30 minutes or less stays within ±10% of one speed.";
const SR = PUB.flown_speed_rule || {p99_kmh: 1110, min_flight_median_kmh: 725};
RULE.flown = `Fits when the speed the map needs over the airborne time (length along the reports ÷ airborne time) lies in the range of ground speeds airliners reach in these records: from ${fmt(SR.min_flight_median_kmh, 0)} km/h (the lowest median cruise speed heard on any of the ${PUB.flown.items.length} flights) to ${fmt(SR.p99_kmh, 0)} km/h (the 99th percentile of all ${fmt(SR.n, 0)} cruise ground speeds heard at or above 25,000 ft; the highest heard is ${fmt(SR.max_kmh, 0)} km/h). The rule does not use the stretches over open ocean where no receiver heard the aircraft. Each cell also gives own median heard cruise speed × airborne time ÷ map length.`;
const footOf = {}; (window.DORIS.passes || []).forEach(p => { if (p.tca != null) footOf[p.tca] = p.foot; });
function cell(d, need, txt, pass) { return {d, need, txt, pass}; }
const ROWS = {}; let LAPS = {}, GFIT = {}, SATFIT = {};
/* ---------- GPS Doppler: computed orbit (broadcast ephemeris) sub-points, tracking intervals ---------- */
const GP = PUB.gpsdop || {segments: [], passes: [], stations: [], orbits: {}, track: {}, headers: {}};
function gpsAt(sv, t) { const o = GP.orbits[sv]; if (!o) return null; const st = GP.orbit_step_s, k = Math.max(0, Math.min(o.length - 2, Math.floor(t / st))), f = t / st - k, a = o[k], b = o[k + 1];
  const dl = ((b[1] - a[1] + 540) % 360) - 180; return [a[0] + f * (b[0] - a[0]), ((a[1] + f * dl + 540) % 360) - 180]; }
function gpsTracked(code, T) { const tr = GP.track[code] || {}; return Object.keys(tr).filter(sv => tr[sv].some(([a, b]) => T >= a - 15 && T <= b + 15)); }
S.gpsAt = gpsAt; S.gpsTracked = gpsTracked;
function build(ds) {
  if (ROWS[ds]) return ROWS[ds];
  let out = [];
  if (ds === "pings") out = PUB.pings.items.map((x, i) => ({id: "p" + i, x, i, label: `${x.probe} → ${x.tsite}`, sub: `${x.target} ${x.tnet}${x.ok ? "" : " · rejected: answers too fast for its listed island"}`,
    groups: {"Probe city": [x.probe], "Target island": [x.tsite]}, lines: [[x.a, x.b]], fals: x.fals, measured: {txt: `${fmt(x.rtt, 1)} ms`, v: x.rtt}, bad: !x.ok,
    m: Object.fromEntries(MODELS.map(([p]) => { const d = dist(p, x.a, x.b), need = 2 * d / C_F * 1000; return [p, cell(d, need, `${fmt(need, 1)} ms`, need <= x.rtt)]; })), tip: `${fmt(x.rtt, 1)} ms measured`}));
  if (ds === "flights") out = PUB.flights.items.map((x, i) => ({id: "f" + i, x, i, label: `${x.frm} → ${x.to}`, sub: `${x.airline} ${x.fn || ""}`, groups: {"Route": [[x.frm, x.to].sort().join("-")], "Airline": [x.airline]},
    lines: [[x.a, x.b]], fals: x.fals, measured: {txt: `${fmt(x.block, 0)} min block`, v: x.block},
    m: Object.fromEntries(MODELS.map(([p]) => { const d = dist(p, x.a, x.b), need = d / (x.block / 60); return [p, cell(d, need, `${fmt(need, 0)} km/h`, need <= 1200)]; })), tip: `${fmt(x.block, 0)} min scheduled`}));
  if (ds === "flown") out = PUB.flown.items.map((x, i) => { const hrs = x.r.airborne_min / 60, cs = x.r.callsigns || "";
    return {id: "w" + i, x, i, label: `${cs} ${x.r.route}`, sub: `${x.r.day} · ${x.r.registration || ""} ${x.r.type || ""}`, groups: {"Set": [x.set], "Route": [x.r.route], "Airline": [cs.replace(/[0-9].*$/, "") || cs]},
      pts: x.pts, lines: [], fals: x.fals, measured: {txt: `${fmt(x.r.airborne_min, 0)} min airborne; own cruise ${fmt(x.r.broadcast_gs_cruise_median_kmh, 0)} km/h (median heard)`, v: x.r.airborne_min},
      m: Object.fromEntries(MODELS.map(([p]) => { const d = flownL(p, i), need = d / hrs, ratio = x.r.broadcast_gs_cruise_median_kmh * hrs / d;
        return [p, cell(d, need, `${fmt(need, 0)} km/h · own speed × time ÷ length ${fmt(ratio, 2)}`, need >= SR.min_flight_median_kmh && need <= SR.p99_kmh)]; })), tip: `${fmt(x.r.airborne_min, 0)} min airborne`}; });
  if (ds === "cables") out = PUB.cables.items.map((x, i) => ({id: "c" + i, x, i, label: x.cable, sub: `${x.pa} → ${x.pb}${x.inservice ? "" : " (planned)"}`, groups: {"Cable system": [x.cable]},
    lines: [[x.a, x.b]], fals: x.fals, measured: {txt: `${fmt(x.len_km, 0)} km cable`, v: x.len_km},
    m: Object.fromEntries(MODELS.map(([p]) => { const d = dist(p, x.a, x.b); return [p, cell(d, d / x.len_km, `${fmt(d / x.len_km * 100, 0)}% of the cable`, d <= x.len_km)]; })), tip: `${fmt(x.len_km, 0)} km of cable`}));
  if (ds === "gnss") out = PUB.gnss.items.map((x, i) => ({id: "g" + i, x, i, label: `${x.sa} → ${x.sb}`, sub: `${x.na} → ${x.nb}`, groups: {"Station": [x.sa, x.sb]}, lines: [[x.a, x.b]], fals: x.fals,
    measured: {txt: `${fmt(x.geod, 1)} km measured`, v: x.geod},
    m: Object.fromEntries(MODELS.map(([p]) => { const d = dist(p, x.a, x.b), r = d / x.geod; return [p, cell(d, r, `${r >= 1 ? "+" : ""}${fmt((r - 1) * 100, 1)}%`, Math.abs(r - 1) <= 0.01)]; })), tip: `${fmt(x.geod, 1)} km`}));
  if (ds === "doris") {
    const segs = window.DORIS.segments.filter(s => footOf[s.ta] && footOf[s.tb]);
    out = segs.map((s, i) => { const a = footOf[s.ta], b = footOf[s.tb];
      const trk = []; for (let tt = s.ta; tt < s.tb; tt += 10) { const q = S.satAt(tt); trk.push([q[0], q[1]]); } { const q = S.satAt(s.tb); trk.push([q[0], q[1]]); }
      return {id: "d" + i, x: s, i, label: `${s.a} → ${s.b}`, sub: `lap ${s.orbit}, ${hms(s.ta).slice(0, 8)} UTC`, groups: {"Beacon": [s.a, s.b], "Lap": ["lap " + s.orbit]}, lines: [[a, b]], trk,
        fals: !!(a[0] * b[0] < 0 && Math.abs(Math.abs(a[1]) - 180) < 25 && Math.abs(Math.abs(b[1]) - 180) < 25), measured: {txt: `${fmt(s.dt, 2)} s`, v: s.dt},
        m: Object.fromEntries(MODELS.map(([p]) => { const d = dist(p, a, b); return [p, cell(d, d / s.dt, `${fmt(d / s.dt, 3)} km/s`, null)]; })), tip: `${fmt(s.dt, 1)} s between closest approaches`}; });
    LAPS = {};
    for (const [p] of MODELS) { const by = {}; out.forEach(r => (by[r.x.orbit] = by[r.x.orbit] || []).push(r.m[p].need));
      for (const k in by) { const v = by[k].slice().sort((a, b) => a - b), med = v[v.length >> 1], n = v.length;
        const fit = n < 4 ? null : v.every(x => Math.abs(x / med - 1) <= 0.05);
        (LAPS[k] = LAPS[k] || {})[p] = {n, med, min: v[0], max: v[n - 1], ratio: v[n - 1] / v[0], fit}; }
      out.forEach(r => { const L = LAPS[r.x.orbit][p], c = r.m[p], dev = (c.need / L.med - 1) * 100;
        c.dev = dev; c.pass = L.fit;
        c.txt = `${fmt(c.need, 3)} km/s, ${dev >= 0 ? "+" : ""}${fmt(dev, 1)}% from the lap median; ` + (L.fit == null ? `lap ${r.x.orbit}: too few segments` : L.fit ? `lap ${r.x.orbit} keeps one speed (max/min ${fmt(L.ratio, 2)})` : `lap ${r.x.orbit} does not keep one speed (max/min ${fmt(L.ratio, 2)})`); }); }
  }
  if (ds === "laser") out = (window.MATCHED.windows || []).map((w, i) => {
    const lines = [];  // drawn live from the satellite at the current time (laserLinks)
    const hs = {globe: [], flat: []};
    for (const p of w.points) { if (p.elev == null) continue; const rho = p.range_km, e = p.elev * DEG; hs.globe.push(Math.sqrt(R * R + rho * rho + 2 * R * rho * Math.sin(e)) - R); hs.flat.push(rho * Math.sin(e)); }
    const spr = v => { if (!v.length) return [NaN, NaN, NaN]; const s = v.slice().sort((a, b) => a - b); return [s[0], s[s.length - 1], s[s.length >> 1]]; };
    const G = spr(hs.globe), F = spr(hs.flat), ok = q => isFinite(q[2]) && (q[1] - q[0]) / q[2] <= 0.02;
    const ne = hs.globe.length;
    const mk = q => ne < 3 ? cell(NaN, NaN, ne ? `only ${ne} point${ne > 1 ? "s" : ""} with an elevation: not testable` : "no elevation in this station's records: not testable", null) : cell(q[2], (q[1] - q[0]) / q[2], `h ${fmt(q[0], 0)} to ${fmt(q[1], 0)} km`, ok(q));
    return {id: "l" + i, x: w, i, label: `${hms(w.start).slice(0, 8)} ${w.stations.join("+")}`, sub: `with ${w.beacons.join(", ")}`, groups: {"Laser station": w.stations, "DORIS beacon": w.beacons},
      lines, fals: false, measured: {txt: `${w.n_laser} ranges, ≤ ${fmt(w.max_abs_laser_diff_km * 1000, 0)} m from the orbit`, v: w.n_laser},
      m: {globe: mk(G), disc: mk(F), dualpole: mk(F), presenter: mk(F)}, tip: `${w.n_laser} laser ranges + ${w.beacons.length} beacons`};
  });
  if (ds === "gpsdop") {
    out = GP.segments.map((s, i) => { const trk = [s.fa]; for (let t = s.ta + 30; t < s.tb; t += 30) trk.push(gpsAt(s.sv, t)); trk.push(s.fb);
      const m = Object.fromEntries(MODELS.map(([p]) => { let d = 0; for (let k = 1; k < trk.length; k++) d += dist(p, trk[k - 1], trk[k]); return [p, cell(d, d / s.dt, "", null)]; }));
      return {id: "q" + i, x: s, i, label: `${s.sv} ${s.a} → ${s.b}`, sub: `${hms(s.ta).slice(0, 8)} to ${hms(s.tb).slice(0, 8)} UTC`, groups: {"Satellite": [s.sv], "Station": [s.a, s.b], "Station pair": [[s.a, s.b].sort().join("-")]},
        lines: [[s.fa, s.fb]], trk, fals: s.fals, measured: {txt: `${fmt(s.dt, 2)} s ± ${fmt(s.sig, 2)} s`, v: s.dt}, m, tip: `${s.sv}: ${fmt(s.dt, 1)} s between closest approaches`}; });
    SATFIT = {};
    out.forEach(r => { r.long = r.x.dt > 1800; if (r.long) r.sub += " · not tested"; });
    for (const [p] of MODELS) { const by = {}; out.forEach(r => { if (!r.long) (by[r.x.sv] = by[r.x.sv] || []).push(r.m[p].need); });
      for (const k in by) { const v = by[k].slice().sort((a, b) => a - b), med = v[v.length >> 1], n = v.length;
        (SATFIT[k] = SATFIT[k] || {})[p] = {n, med, min: v[0], max: v[n - 1], ratio: v[n - 1] / v[0], fit: n < 4 ? null : v.every(x => Math.abs(x / med - 1) <= 0.10)}; }
      out.forEach(r => { const c0 = r.m[p]; if (r.long) { c0.pass = null; c0.txt = `${fmt(c0.need, 3)} km/s · not tested`; return; }
        const L = SATFIT[r.x.sv][p], c = r.m[p], dev = (c.need / L.med - 1) * 100; c.dev = dev; c.tol = 10; c.of = "satellite"; c.pass = L.fit;
        c.txt = `${fmt(c.need, 3)} km/s, ${dev >= 0 ? "+" : ""}${fmt(dev, 1)}% from the satellite median; ` + (L.fit == null ? `${r.x.sv}: too few segments` : L.fit ? `${r.x.sv} keeps one speed (max/min ${fmt(L.ratio, 2)})` : `${r.x.sv} does not keep one speed (max/min ${fmt(L.ratio, 2)})`); }); }
  }
  if (ds === "ground") { const src = [SRC.lat, SRC.lon]; let k = 0;
    for (const kind of ["pressure", "sealevel", "seismic"]) for (const s of GD[kind] || []) {
      const t = kind === "pressure" ? s.peak_s : s.pick_s, inst = {pressure: "Barometer", sealevel: "Tide gauge", seismic: "Seismic (P wave)"}[kind];
      if (kind === "seismic") { out.push({id: "s" + (k++), x: s, kind, label: `${s.station} · ${s.event}`, sub: `M${s.mag}, ${fmt(s.geod, 0)} km`, groups: {"Instrument": [inst], "Station": [s.station]}, lines: [], fals: false,
        measured: {txt: `P at ${fmt(s.pick_s, 1)} s`, v: s.pick_s}, m: {globe: cell(s.geod, s.resid, `residual ${fmt(s.resid, 1)} s`, s.resid != null && Math.abs(s.resid) <= 15), disc: cell(NaN, NaN, "no model", null), dualpole: cell(NaN, NaN, "no model", null), presenter: cell(NaN, NaN, "no model", null)}, tip: inst}); continue; }
      out.push({id: "s" + (k++), x: s, kind, label: `${s.station}`, sub: `${inst}${t ? "" : ", no pick"}`, groups: {"Instrument": [inst], "Station": [s.station]}, lines: [[src, [s.lat, s.lon]]], fals: s.fals,
        measured: {txt: t ? `${fmt(t / 60, 1)} min after` : "no pick", v: t || NaN},
        m: Object.fromEntries(MODELS.map(([p]) => { const d = p === "globe" ? s.geod : mapKm(p, src, [s.lat, s.lon]), v = t ? d * 1000 / t : NaN;
          return [p, cell(d, v, t ? `${fmt(v, 0)} m/s` : "", t ? (kind === "pressure" ? null : v <= 350) : null)]; })), tip: inst + (t ? `, ${fmt(t / 60, 0)} min` : "")}); } }
  if (ds === "ground") { GFIT = {};
    const bar = out.filter(r => r.kind === "pressure" && isFinite(r.measured.v));
    for (const [p] of MODELS) { const d = bar.map(r => r.m[p].d), t = bar.map(r => r.measured.v); let w = d.map(() => 1), k = 0, b = 0;
      for (let it = 0; it < 30; it++) { let sw = 0, sx = 0, sy = 0, sxx = 0, sxy = 0; for (let i = 0; i < d.length; i++) { sw += w[i]; sx += w[i] * d[i]; sy += w[i] * t[i]; sxx += w[i] * d[i] * d[i]; sxy += w[i] * d[i] * t[i]; }
        k = (sw * sxy - sx * sy) / (sw * sxx - sx * sx); b = (sy - k * sx) / sw; w = d.map((x, i) => { const e = Math.abs(t[i] - (b + k * x)); return e <= 300 ? 1 : 300 / e; }); }
      const res = t.map((y, i) => y - (b + k * d[i])), v = 1000 / k, rms = Math.sqrt(res.reduce((a, e) => a + e * e, 0) / res.length), fit = v >= 280 && v <= 340 && b >= 0 && b <= 1800;
      GFIT[p] = {v, t0: b, rms, fit, n: bar.length}; bar.forEach((r, i) => { const c = r.m[p]; c.res = res[i]; c.pass = fit && Math.abs(res[i]) <= 600;
        c.txt = `${fmt(c.need, 0)} m/s from origin; line ${fmt(v, 0)} m/s, t0 +${fmt(b / 60, 1)} min, residual ${res[i] >= 0 ? "+" : ""}${fmt(res[i] / 60, 1)} min${fit ? "" : " (the line does not fit this model)"}`; }); } }
  ROWS[ds] = out; return out;
}
/* ---------- state ---------- */
let tab = "home";
const SATTABS = new Set(["station", "doris", "laser"]);
S.satTab = () => SATTABS.has(tab);
const HID = {}, SEL = {}, SORT = {}, ONLY = {};
const hid = ds => HID[ds] || (HID[ds] = new Set((build(ds) || []).filter(r => r.bad).map(r => r.id)));
function shown(ds) { const H = hid(ds); return build(ds).filter(r => !H.has(r.id) && (!S.L.fals || r.fals) && (!S.L.focus || inFocus(ds, r))); }
/* ---------- Tarawa and Nauru focus ---------- */
const ISL = [["Tarawa", 1.35, 172.95], ["Nauru", -0.53, 166.93]];
const nearIsl = (lat, lon) => ISL.some(([, a, b]) => gcKm([lat, lon], [a, b]) < 60);
const TN = {sta: new Set(["KIRI", "NAUR"]), air: new Set(["INU", "TRW"]), ping: /Tarawa|Yaren/, cable: /Tarawa|Nauru/};
function inFocus(ds, r) { const x = r.x;
  if (ds === "pings") return TN.ping.test(x.tsite);
  if (ds === "flights") return TN.air.has(x.frm) || TN.air.has(x.to);
  if (ds === "cables") return TN.cable.test(x.pa) || TN.cable.test(x.pb);
  if (ds === "gnss" || ds === "gpsdop") return TN.sta.has(x.sa || x.a) || TN.sta.has(x.sb || x.b);
  if (ds === "doris") return x.a === "BETB" || x.b === "BETB";
  if (ds === "laser") return x.beacons.includes("BETB");
  if (ds === "ground") return nearIsl(x.lat, x.lon);
  if (ds === "flown") { const P = x.pts; return nearIsl(P[0][0], P[0][1]) || nearIsl(P[P.length - 1][0], P[P.length - 1][1]); }
  return false; }
S.focusOn = () => !!S.L.focus; S.inFocus = inFocus;
function liveZoom() { const v = S.view, p = v.proj; if (p === "globe") { v.lam0 = (ISL[0][2] + ISL[1][2]) / 2; v.phi0 = (ISL[0][1] + ISL[1][1]) / 2; v.zoom.globe = .2; v.pan.globe = [0, 0]; } else { v.zoom[p] = 1; v.pan[p] = [0, 0]; } S.redraw(); }
function focusZoom() {
  if (tab === "live") return liveZoom();
  const v = S.view, p = v.proj, a = ISL[0], b = ISL[1];
  if (p === "globe") { v.lam0 = (a[2] + b[2]) / 2; v.phi0 = (a[1] + b[1]) / 2; v.zoom.globe = 1; S.drawNow(); }
  else { v.zoom[p] = 1; v.pan[p] = [0, 0]; S.drawNow(); }
  const cv = S.ctx.canvas.getBoundingClientRect(), A = S.scr(a[1], a[2]), B = S.scr(b[1], b[2]), d = Math.max(4, Math.hypot(A[0] - B[0], A[1] - B[1]));
  const z = Math.max(.4, Math.min(40, v.zoom[p] * .35 * Math.min(cv.width, cv.height) / d)); v.zoom[p] = z; S.drawNow();
  if (p !== "globe") { const A2 = S.scr(a[1], a[2]), B2 = S.scr(b[1], b[2]); const pan = v.pan[p]; v.pan[p] = [pan[0] + cv.width / 2 - (A2[0] + B2[0]) / 2, pan[1] + cv.height / 2 - (A2[1] + B2[1]) / 2]; }
  S.redraw(); }
function drawIslands() { const ctx = S.ctx; for (const [n, la, lo] of ISL) { const p = S.scr(la, lo); if (!p[2]) continue;
  ctx.strokeStyle = "#7fd6ff"; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(p[0], p[1], 9, 0, 7); ctx.stroke(); ctx.font = "bold 14px system-ui"; ctx.fillStyle = "#e6f7ff"; ctx.fillText(n, p[0] + 12, p[1] - 10); } }
function focusCard() {
  const el = $("#focuscard"); if (!el) return; if (!S.L.focus) { el.style.display = "none"; el.innerHTML = ""; return; }
  const gn = PUB.gnss.items.find(x => TN.sta.has(x.sa) && TN.sta.has(x.sb)), K = PUB.gnss.stations.find(s => s.code === "KIRI"), N = PUB.gnss.stations.find(s => s.code === "NAUR");
  const pres = mapKm("presenter", [K.lat, K.lon], [N.lat, N.lon]);
  const fl = PUB.flights.items.filter(x => TN.air.has(x.frm) && TN.air.has(x.to)), cb = PUB.cables.items.find(x => /Tarawa/.test(x.pa + x.pb) && /Nauru/.test(x.pa + x.pb));
  const gp = PUB.pings.items.filter(x => /GU$/.test(x.probe) && TN.ping.test(x.tsite) && x.ok).sort((a, b) => a.rtt - b.rtt)[0];
  const dr = build("doris").filter(r => inFocus("doris", r)), gs = build("gpsdop").filter(r => TN.sta.has(r.x.a) && TN.sta.has(r.x.b)), rs = gs.filter(r => r.x.res != null).map(r => r.x.res).sort((a, b) => a - b);
  const ok = c => c == null ? "" : c ? `<b class="ok">fits</b>` : `<b class="bad">does not fit</b>`;
  let rows = `<tr><td>GNSS baseline KIRI-NAUR (WGS84 ellipsoid)</td><td class="n">${fmt(gn.geod, 3)} km</td><td class="n">${fmt(pres, 1)} km</td><td>${ok(Math.abs(pres / gn.geod - 1) <= .01)}</td></tr>
  <tr><td>GNSS chord KIRI-NAUR (through the Earth)</td><td class="n">${fmt(Math.hypot(K.X - N.X, K.Y - N.Y, K.Z - N.Z), 1)} m</td><td></td><td></td></tr>`;
  for (const f of fl) rows += `<tr><td>Flight ${esc(f.frm)} to ${esc(f.to)}, ${esc(f.airline)} (block time)</td><td class="n">${fmt(f.block, 0)} min</td><td class="n">${fmt(mapKm("presenter", f.a, f.b) / (f.block / 60), 0)} km/h needed</td><td>${ok(mapKm("presenter", f.a, f.b) / (f.block / 60) <= 1200)}</td></tr>`;
  if (cb) rows += `<tr><td>Cable ${esc(cb.cable)}, ${esc(cb.pa)} to ${esc(cb.pb)}</td><td class="n">${fmt(cb.len_km, 0)} km system</td><td class="n">${fmt(mapKm("presenter", cb.a, cb.b), 0)} km</td><td>${ok(mapKm("presenter", cb.a, cb.b) <= cb.len_km)}</td></tr>`;
  if (gp) { const d = mapKm("presenter", gp.a, gp.b); rows += `<tr><td>Ping ${esc(gp.probe)} to ${esc(gp.tsite)} (minimum round trip)</td><td class="n">${fmt(gp.rtt, 1)} ms, at most ${fmt(gp.dmax, 0)} km</td><td class="n">${fmt(d, 0)} km</td><td>${ok(d <= gp.dmax)}</td></tr>`; }
  if (dr.length) rows += `<tr><td>DORIS segments at Betio (BETB)</td><td class="n">${dr.length} segments</td><td class="n">${dr.filter(r => r.m.presenter.pass).length} of ${dr.filter(r => r.m.presenter.pass != null).length} fit</td><td></td></tr>`;
  if (gs.length) rows += `<tr><td>GPS Doppler, one satellite KIRI to NAUR</td><td class="n">${gs.length} segments; measured minus predicted ΔT median ${fmt(rs[rs.length >> 1], 3)} s</td><td class="n">${gs.filter(r => r.m.presenter.pass).length} of ${gs.filter(r => r.m.presenter.pass != null).length} fit</td><td></td></tr>`;
  el.style.display = "block";
  el.innerHTML = `<h3>Tarawa and Nauru</h3><p>Globe ${fmt(gcKm([K.lat, K.lon], [N.lat, N.lon]), 1)} km · presenter's map <b>${fmt(pres, 1)} km</b> (KIRI to NAUR)</p><table class="tbig"><tr><th>Measured</th><th class="n">value</th><th class="n">presenter's map</th><th></th></tr>${rows}</table>`; }
S.focusCard = focusCard;
let hover = null, HITS = [];
/* ---------- drawing ---------- */
// globe: the great circle; a flat map: the straight line on that sheet (the distance every flat-map number uses)
function rowPaths(r) { if (r.pts) return null; if (r.trk) return [r.trk]; const flat = S.view.proj !== "globe" && (S.view.morph >= 1 || S.view.prev !== "globe"); return r.lines.map(([a, b]) => flat ? [a, b] : S.gc(a, b, 32)); }
const VC = {fit: [79, 209, 139], bad: [255, 92, 92], na: [125, 135, 152]};
const vkey = (r, p) => { const c = r.m[p]; return !c || c.pass == null ? "na" : c.pass ? "fit" : "bad"; };
function rowColour(r) {
  if (!S.L.fitcol) return DSCOL[tab];
  const v = S.view, b = VC[vkey(r, v.proj)];
  if (v.morph >= 1 || !v.prev) return `rgb(${b.join(",")})`;
  const a = VC[vkey(r, v.prev)], t = v.morph < .5 ? 2 * v.morph * v.morph : 1 - Math.pow(-2 * v.morph + 2, 2) / 2;
  return `rgb(${a.map((x, k) => Math.round(x + (b[k] - x) * t)).join(",")})`;
}
S.rowColour = rowColour; S.vkey = vkey;
/* satellite measurements: links from the satellite at the current time to the stations measuring it now (within 10 s) */
S.laserNow = [];
function activeNow(w, T) {
  if (T < w.start - 10 || T > w.end + 10) return null;
  const lasers = [...new Set(w.points.filter(p => Math.abs(p.t - T) <= 10).map(p => p.station))];
  const heard = new Set(S.tracking(T)); const beacons = w.beacons.filter(b => heard.has(b));
  return {lasers, beacons};
}
function laserLinks(r, style, on) {
  const T = S.time(), act = activeNow(r.x, T); if (!act) return false;
  const q = S.satAt(T), sat = [q[0], q[1]]; const fit = S.L.fitcol; const segs = [];
  for (const c of act.lasers) { const ls = MATCHED.laser_stations[c]; if (!ls) continue; const g = S.gc(sat, [ls[1], ls[2]], 24); segs.push(["laser", c, g]);
    S.path(g, Object.assign({}, style, {strokeStyle: on ? "#ffffff" : fit ? style.strokeStyle : "#b48cff", lineWidth: on ? 3.2 : 2.6, globalAlpha: 1}), {noTear: false}); }
  for (const b of act.beacons) { const B = window.DORIS.beacons[b]; if (!B) continue; const g = S.gc(sat, [B.lat, B.lon], 24); segs.push(["doris", b, g]);
    S.path(g, Object.assign({}, style, {strokeStyle: on ? "#ffffff" : fit ? style.strokeStyle : "#38d6e0", lineWidth: on ? 2.6 : 1.8, globalAlpha: 1})); }
  S.laserNow.push(...segs.map(([k, c, g]) => ({kind: k, code: c, from: g[0], to: g[g.length - 1]})));
  HITS.push([r, [].concat(...segs.map(x => x[2])).map(p => S.scr(p[0], p[1]))]);
  return true;
}
S.laserActive = () => (MATCHED.windows || []).some(w => activeNow(w, S.time()));
S.staDim = st => {
  if (tab !== "laser") return false;
  const T = S.time(); const act = new Set(S.laserActive() ? [] : S.tracking(T)); for (const w of MATCHED.windows || []) { const a = activeNow(w, T); if (a) { a.lasers.forEach(x => act.add(x)); a.beacons.forEach(x => act.add(x)); } }
  const sw = SEL.laser && build("laser").find(r => r.id === SEL.laser); if (sw) { sw.x.stations.forEach(x => act.add(x)); sw.x.beacons.forEach(x => act.add(x)); }
  return !act.has(st.code);
};
S.drawLayers = function () {
  HITS = []; S.drawnDatasets = 0; S.laserNow = [];
  if (ROWDS.has(tab)) {
    S.drawnDatasets = 1; const sel = SEL[tab], any = !!sel;
    let rowsNow = shown(tab);
    if (tab === "doris") { const T = S.time(); const cur = rowsNow.find(r => T >= r.x.ta && T <= r.x.tb) || rowsNow.reduce((b, r) => (!b || Math.abs(r.x.ta - T) < Math.abs(b.x.ta - T)) ? r : b, null);
      const lap = cur ? cur.x.orbit : null; rowsNow = rowsNow.filter(r => r.x.orbit === lap || r.id === sel); S.dorisLap = lap; }
    let gsr = null; if (tab === "gpsdop") { const T = S.time(); gsr = sel && build("gpsdop").find(r => r.id === sel); rowsNow = rowsNow.filter(r => gsr ? r.x.sv === gsr.x.sv : r.x.tb >= T - 1200 && r.x.ta <= T + 1200); }
    for (const r of rowsNow) { const on = sel === r.id, hv = hover === r.id, col = rowColour(r);
      const style = {strokeStyle: on ? "#ffffff" : col, lineWidth: on ? 3.2 : hv ? 2.4 : 1.2, globalAlpha: on || hv ? 1 : any && !gsr ? .18 : .8};
      if (tab === "laser") { if (laserLinks(r, style, on)) S.ctx.globalAlpha = 1; continue; }
      if (r.pts) drawFlownRow(r, style); else for (const g of rowPaths(r)) S.path(g, style, {tears: on, noTear: g.length === 2});
      S.ctx.globalAlpha = 1;
      const samp = r.pts ? r.pts.filter((_, k) => k % 3 === 0).map(q => [q[0], q[1]]) : [].concat(...rowPaths(r));
      const scr = samp.map(q => S.scr(q[0], q[1])); HITS.push([r, scr]);
      if (on) for (const ln of (r.pts ? [[[r.pts[0][0], r.pts[0][1]], [r.pts[r.pts.length - 1][0], r.pts[r.pts.length - 1][1]]]] : r.lines)) for (const p of ln) { const q = S.scr(p[0], p[1]); if (q[2]) { S.ctx.fillStyle = "#fff"; S.ctx.beginPath(); S.ctx.arc(q[0], q[1], 4.5, 0, 7); S.ctx.fill(); } } }
    if (tab === "gpsdop") drawGps(gsr, rowsNow);
  }
  if (S.L.event) drawEvent();
  if (S.L.focus && tab !== "live") drawIslands();
  if (tab === "live" && window.LIVE) { LIVE.draw(); LIVE.tick(); }
};
S.animating = () => tab === "live" && window.LIVE && LIVE.LV.ready;
S.gpsNow = {links: [], sats: 0, chain: 0};
function drawGps(sr, rowsNow) {
  const T = S.time(), ctx = S.ctx, ssv = sr ? sr.x.sv : null, links = [];
  for (const st of GP.stations) for (const sv of gpsTracked(st.code, T)) { const q = gpsAt(sv, T); if (!q) continue; links.push({st: st.code, sv, from: [st.lat, st.lon], to: q});
    S.path(S.gc([st.lat, st.lon], q, 24), {strokeStyle: sv === ssv ? "#ffffff" : "#7fd6ff", lineWidth: sv === ssv ? 1.8 : .7, globalAlpha: sv === ssv ? .95 : .28}); }
  ctx.globalAlpha = 1;
  if (sr) for (const r of rowsNow) for (const [f, c] of [[r.x.fa, r.x.a], [r.x.fb, r.x.b]]) { const p = S.scr(f[0], f[1]); if (!p[2]) continue;
    ctx.fillStyle = "#ffffff"; ctx.beginPath(); ctx.arc(p[0], p[1], 3.5, 0, 7); ctx.fill(); ctx.font = "11px system-ui"; ctx.fillText(c, p[0] + 5, p[1] + 12); }
  let ns = 0;
  for (const sv in GP.orbits) { const q = gpsAt(sv, T), p = S.scr(q[0], q[1]); if (!p[2]) continue; ns++; const on = sv === ssv;
    ctx.fillStyle = on ? "#ffffff" : "#bfe9ff"; ctx.strokeStyle = "#0b1220"; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(p[0], p[1], on ? 6 : 3.5, 0, 7); ctx.fill(); ctx.stroke();
    ctx.font = on ? "bold 12px system-ui" : "10.5px system-ui"; ctx.fillText(sv, p[0] + 6, p[1] - 5); }
  for (const st of GP.stations) { const p = S.scr(st.lat, st.lon); if (!p[2]) continue; ctx.fillStyle = "#ffc428"; ctx.strokeStyle = "#000"; ctx.lineWidth = 1; ctx.fillRect(p[0] - 4, p[1] - 4, 8, 8); ctx.strokeRect(p[0] - 4, p[1] - 4, 8, 8);
    if (S.L.labels) { ctx.fillStyle = "#ffe9a6"; ctx.font = "11px system-ui"; ctx.fillText(st.code, p[0] + 7, p[1] + 12); } }
  S.gpsNow = {links, sats: ns, chain: sr ? rowsNow.length : 0};
}
S.clockDay = () => tab === "gpsdop" || (tab === "live" && LIVE.day() === "gps") ? "1 Nov 2026" : "1 Dec 2026";
S.altRead = () => tab === "gpsdop" ? `GPS satellites at their computed orbit positions (broadcast ephemeris): ${S.gpsNow.sats} on this view. Thin lines: each station to every GPS satellite it records at this moment (${S.gpsNow.links.length} now), from the raw data epochs.` : "";
function polyval(c, x) { return c.reduce((a, k) => a * x + k, 0); }
function rinHTML(P, st) { return P.rin.map(l => l[0] === "G" ? esc(l.slice(0, st.col)) + `<span class="hl">${esc(l.slice(st.col, st.col + 14))}</span>` + esc(l.slice(st.col + 14)) : esc(l)).join("\n"); }
function passHTML(P, id) { const st = GP.stations.find(s => s.code === P.st);
  return `<h3>${esc(P.st)}: ${esc(P.sv)} closest approach ${hms(P.t)} UTC</h3><p class="muted">${esc(st.doppler)}; ${P.n} points in the ±10 min fit; fit rms ${fmt(P.rms, 4)} m/s; σ ${fmt(P.sig, 3)} s; highest elevation ${fmt(P.el, 1)}°. Predicted from the broadcast orbit: ${P.pred != null ? hms(P.pred) + " UTC (measured minus predicted " + fmt(P.mp, 3) + " s)" : "n/a"}.</p>
  <canvas class="plot" id="${id}_c" style="height:190px"></canvas><p class="muted">Dots: range rate from the raw data, −λ1 × Doppler (λ1 = 0.190294 m). Line: the cubic fitted over ±10 min. Yellow: its zero crossing, the closest approach.</p>
  <h4>RINEX lines ±90 s around the closest approach (${esc(st.file)})</h4><pre class="raw" style="max-height:220px">${rinHTML(P, st)}</pre><p class="muted">Highlighted: the ${st.obs === "D1C" ? "D1C field (Doppler, Hz)" : "L1C field (carrier phase, cycles; Doppler = −dL1C/dt)"} of ${esc(P.sv)}; lines starting with &gt; are epoch records (GPS time).</p>
  <p><button class="btn" id="${id}_h">RINEX header of ${esc(P.st)}</button> <a href="${esc(st.url)}">archive query for ${esc(st.code)}</a></p><pre class="raw" id="${id}_hd" style="display:none;max-height:260px"></pre>`; }
function plotPass(c, P) {
  if (!c) return; const r = c.getBoundingClientRect(), dpr = window.devicePixelRatio || 1; c.width = r.width * dpr; c.height = r.height * dpr; const g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0);
  const W = r.width, H = r.height, v = P.ser.map(q => q[1]); const lo = Math.min(...v), hi = Math.max(...v), X = t => 50 + (t + 720) / 1440 * (W - 60), Y = y => H - 20 - (y - lo) / (hi - lo || 1) * (H - 34);
  g.strokeStyle = "#2a3550"; g.beginPath(); g.moveTo(50, Y(0)); g.lineTo(W - 10, Y(0)); g.stroke();
  g.fillStyle = "#7fd6ff"; for (const [t, y] of P.ser) { g.beginPath(); g.arc(X(t), Y(y), 2.4, 0, 7); g.fill(); }
  g.strokeStyle = "#ffffff"; g.lineWidth = 1.2; g.beginPath(); for (let t = -600; t <= 600; t += 10) { const y = polyval(P.cf, t); t === -600 ? g.moveTo(X(t), Y(y)) : g.lineTo(X(t), Y(y)); } g.stroke();
  g.strokeStyle = "#ffc428"; g.lineWidth = 1.6; g.beginPath(); g.moveTo(X(0), 6); g.lineTo(X(0), H - 18); g.stroke();
  g.fillStyle = "#a9b4c6"; g.font = "11px system-ui"; g.fillText(`${fmt(hi, 0)} m/s`, 2, 12); g.fillText(`${fmt(lo, 0)} m/s`, 2, H - 20); g.fillText("−12 min", 50, H - 4); g.fillText("+12 min", W - 55, H - 4);
  g.fillStyle = "#ffc428"; g.fillText(`TCA ${hms(P.t)}`, X(0) + 5, 16);
}
function gpsDetail(r) {
  const x = r.x, A = GP.passes[x.pa], B = GP.passes[x.pb];
  let h = `<p>Closest approach of ${esc(x.sv)} to ${esc(x.a)} at <b>${hms(x.ta)}</b> UTC and to ${esc(x.b)} at <b>${hms(x.tb)}</b> UTC, each read from that station's raw data (Doppler zero crossing). Measured ΔT <b>${fmt(x.dt, 3)} s</b> ± ${fmt(x.sig, 3)} s.` +
    (x.dtp != null ? ` Predicted from the broadcast orbit: ${fmt(x.dtp, 3)} s; measured minus predicted <b>${x.res >= 0 ? "+" : ""}${fmt(x.res, 3)} s</b>.` : "") + `</p>`;
  h += `<table class="tbig"><tr><th>Model</th><th class="n">along the track km</th><th class="n">straight, sub-point to sub-point km</th><th class="n">speed km/s</th><th>${esc(x.sv)} on this map, all segments</th></tr>` + MODELS.map(([p, n]) => { const c = r.m[p], L = SATFIT[x.sv][p];
    return `<tr><td class="c-${p}">${n}</td><td class="n">${fmt(c.d, 0)}</td><td class="n">${fmt(dist(p, x.fa, x.fb), 0)}</td><td class="n">${fmt(c.need, 3)}</td><td class="${L.fit == null ? "" : L.fit ? "ok" : "bad"}">${fmt(L.min, 3)} to ${fmt(L.max, 3)} km/s (${L.n} tested segments), ${r.long ? "this segment: not tested; " : ""}${L.fit == null ? "not tested" : L.fit ? "keeps one speed" : "does not keep one speed"}</td></tr>`; }).join("") + `</table>`;
  return h + passHTML(A, "pa") + passHTML(B, "pb");
}
function gpsWire(r) { for (const [id, P] of [["pa", GP.passes[r.x.pa]], ["pb", GP.passes[r.x.pb]]]) { plotPass($("#" + id + "_c"), P);
  $("#" + id + "_h").onclick = () => { const e = $("#" + id + "_hd"); e.textContent = (GP.headers[P.st] || []).join("\n"); e.style.display = e.style.display === "none" ? "block" : "none"; }; } }
function drawFlownRow(r, style) {
  const P = r.pts; let seg = [];
  const flush = () => { if (seg.length > 1) S.path(seg, style, {tears: style.lineWidth > 3}); seg = []; };
  for (let k = 0; k < P.length; k++) { if (k && P[k][3] - P[k - 1][3] > 600) { seg.push([P[k - 1][0], P[k - 1][1]]); flush();
      const ga = [P[k - 1][0], P[k - 1][1]], gb = [P[k][0], P[k][1]];
      S.ctx.save(); S.ctx.setLineDash([4, 5]); const fl = S.view.proj !== "globe"; S.path(fl ? [ga, gb] : S.gc(ga, gb, 30), Object.assign({}, style, {lineWidth: style.lineWidth * .7, globalAlpha: style.globalAlpha * .6}), {noTear: fl}); S.ctx.restore(); }
    seg.push([P[k][0], P[k][1]]); }
  flush();
}
function hitAt(x, y) {
  let best = null, bd = 8;
  for (const [r, pts] of HITS) for (let k = 1; k < pts.length; k++) { const a = pts[k - 1], b = pts[k]; if (!a[2] || !b[2]) continue;
    const dx = b[0] - a[0], dy = b[1] - a[1], L2 = dx * dx + dy * dy; if (L2 > 4e5) continue; let t = L2 ? ((x - a[0]) * dx + (y - a[1]) * dy) / L2 : 0; t = Math.max(0, Math.min(1, t));
    const d = Math.hypot(a[0] + t * dx - x, a[1] + t * dy - y); if (d < bd) { bd = d; best = r; } }
  return best;
}
S.hover = (x, y) => { const tip = $("#tip");
  if (tab === "live" && window.LIVE) { const h = LIVE.hover(x, y); if (h) { tip.style.display = "block"; tip.style.left = (x + 14) + "px"; tip.style.top = (y + 10) + "px"; tip.innerHTML = h; } else tip.style.display = "none"; return; }
  if (!ROWDS.has(tab)) { tip.style.display = "none"; return; } const r = hitAt(x, y); const id = r ? r.id : null;
  if (id !== hover) { hover = id; S.redraw(); }
  if (r) { tip.style.display = "block"; tip.style.left = (x + 14) + "px"; tip.style.top = (y + 10) + "px"; tip.innerHTML = `<b>${esc(r.label)}</b><br>${esc(r.tip)}<br><span class="muted">click to select</span>`; } else tip.style.display = "none"; };
S.pickLine = (x, y) => { if (!ROWDS.has(tab)) return false; const r = hitAt(x, y); if (!r) return false; selectRow(tab, r.id, {pan: false}); return true; };
S.clearSel = () => { if (ROWDS.has(tab) && SEL[tab]) { SEL[tab] = null; $("#dsdetail") && ($("#dsdetail").innerHTML = ""); document.querySelectorAll("#dstable tr.sel2").forEach(t => t.classList.remove("sel2")); } if (tab === "ground") gsel = null; $("#tip").style.display = "none"; S.redraw(); };
S.dsActive = () => ROWDS.has(tab);
S.stationClicked = s => {
  const box = $("#stapop"); if (!box) return;
  box.innerHTML = `<div class="warnbox" style="margin-bottom:8px"><b>${esc(s.name)}</b> (${esc(s.code)}) <button class="btn" id="only1">Only this station's lines</button> <button class="btn" id="only0">Show all</button></div>`;
  $("#only1").onclick = () => onlyStation(s); $("#only0").onclick = () => { HID[tab] = new Set(); renderTable(); S.redraw(); };
};
function near(p, s) { return gcKm(p, [s.lat, s.lon]) < 40; }
function onlyStation(s) { const H = new Set(); for (const r of build(tab)) { const ends = r.pts ? [[r.pts[0][0], r.pts[0][1]], [r.pts[r.pts.length - 1][0], r.pts[r.pts.length - 1][1]]] : [].concat(...r.lines);
  if (!ends.some(p => near(p, s)) && !(Object.values(r.groups).flat().some(g => g === s.code || g === s.name))) H.add(r.id); } HID[tab] = H; renderTable(); S.redraw(); }
S.onlyStation = onlyStation;
/* ---------- table ---------- */
function summary(ds) {
  const all = build(ds), sh = shown(ds); const fits = MODELS.map(([p, n]) => { const t = sh.filter(r => r.m[p].pass != null); const k = t.filter(r => r.m[p].pass).length;
    return `<span class="fit c-${p}">${n}: <b class="${t.length ? (k === t.length ? "ok" : k === 0 ? "bad" : "mid") : ""}">${t.length ? `${k} of ${t.length}` : "n/a"}</b></span>`; }).join("");
  let extra = "";
  if (ds === "ground") { build("ground");
    extra = `<div><b>Barometers: one line t = t0 + d / v per model</b> (${GFIT.globe ? GFIT.globe.n : 0} stations):<br>` + MODELS.map(([p, n]) => { const g = GFIT[p]; return g ? `<span class="c-${p}">${n}: v ${fmt(g.v, 1)} m/s, t0 ${g.t0 >= 0 ? "+" : ""}${fmt(g.t0 / 60, 1)} min, rms ${fmt(g.rms / 60, 1)} min, <b class="${g.fit ? "ok" : "bad"}">${g.fit ? "fits" : "does not fit"}</b></span>` : ""; }).join("<br>") + `</div>`; }
  if (ds === "doris") { build("doris"); const laps = Object.keys(LAPS).sort((a, b) => a - b);
    const rng = p => { const v = shown("doris").map(r => r.m[p].need); return v.length ? `${fmt(Math.min(...v), 3)} to ${fmt(Math.max(...v), 3)} km/s` : ""; };
    extra = `<div><b>Laps that keep one speed</b> (every segment within ±5% of the lap's median on that map): ` + MODELS.map(([p, n]) => { const t = laps.filter(k => LAPS[k][p].fit != null), k = t.filter(k => LAPS[k][p].fit).length;
      return `<span class="c-${p}">${n}: <b class="${k === t.length ? "ok" : k === 0 ? "bad" : "mid"}">${k} of ${t.length} laps</b></span>`; }).join(" · ") + `</div><div>Speed range over the whole day: ` + MODELS.map(([p, n]) => `<span class="c-${p}">${n} ${rng(p)}</span>`).join(" · ") + `</div>` +
      `<details class="grp"><summary>Per lap: min, max, max/min, verdict</summary><table class="tbig"><tr><th>Lap</th><th class="n">segments</th>` + MODELS.map(([p, n]) => `<th class="c-${p}">${n}</th>`).join("") + `</tr>` +
      laps.map(k => `<tr><td>${k}</td><td class="n">${LAPS[k].globe.n}</td>` + MODELS.map(([p]) => { const L = LAPS[k][p]; return `<td class="${L.fit == null ? "" : L.fit ? "ok" : "bad"}">${fmt(L.min, 2)} to ${fmt(L.max, 2)} km/s<br>max/min ${fmt(L.ratio, 2)} · ${L.fit == null ? "too few segments" : L.fit ? "keeps one speed" : "does not"}</td>`; }).join("") + `</tr>`).join("") + `</table></details>`; }
  if (ds === "gpsdop") { build("gpsdop"); const sats = Object.keys(SATFIT).sort(), sm = GP.summary || {}, st = (o, n) => o ? `${n} ${fmt(o.n, 0)}, median ${o.median >= 0 ? "+" : ""}${fmt(o.median, 3)} s, rms ${fmt(o.rms, 3)} s, 95% within ${fmt(o.p95_abs, 3)} s` : "";
    const rng = p => { const v = sh.map(r => r.m[p].need); return v.length ? `${fmt(Math.min(...v), 3)} to ${fmt(Math.max(...v), 3)} km/s` : ""; };
    extra = `<div><b>Satellites that keep one speed</b> (every segment of 30 minutes or less within ±10% of one speed): ` + MODELS.map(([p, n]) => { const t = sats.filter(k => SATFIT[k][p].fit != null), k = t.filter(k => SATFIT[k][p].fit).length;
      return `<span class="c-${p}">${n}: <b class="${k === t.length ? "ok" : k === 0 ? "bad" : "mid"}">${k} of ${t.length} satellites</b></span>`; }).join(" · ") + `</div><div>Sub-point speed over the shown segments: ` + MODELS.map(([p, n]) => `<span class="c-${p}">${n} ${rng(p)}</span>`).join(" · ") + `</div>` +
      `<div><b>Measured against the broadcast orbit:</b> each station's TCA minus the TCA computed from the orbit: ${st(sm.station_tca_resid, "passes")}. Station pairs, same satellite, ΔT measured minus ΔT predicted: ${st(sm.pair_resid, "pairs")}; pairs across the equator near 180°: ${st(sm.pair_resid_across, "pairs")}.</div>` +
      `<details class="grp"><summary>Per satellite: min, max, max/min, verdict</summary><table class="tbig"><tr><th>Satellite</th><th class="n">segments</th>` + MODELS.map(([p, n]) => `<th class="c-${p}">${n}</th>`).join("") + `</tr>` +
      sats.map(k => `<tr><td>${k}</td><td class="n">${SATFIT[k].globe.n}</td>` + MODELS.map(([p]) => { const L = SATFIT[k][p]; return `<td class="${L.fit == null ? "" : L.fit ? "ok" : "bad"}">${fmt(L.min, 3)} to ${fmt(L.max, 3)} km/s<br>max/min ${fmt(L.ratio, 2)} · ${L.fit == null ? "too few segments" : L.fit ? "keeps one speed" : "does not"}</td>`; }).join("") + `</tr>`).join("") + `</table></details>`; }
  if (ds === "flown" && sh.length) { const med = v => { const a = v.filter(isFinite).sort((p, q) => p - q); return a.length ? a[a.length >> 1] : NaN; };
    extra = `<div><b>Own cruise speed × airborne time ÷ length on the map</b> (median; 1 means the aircraft's own speed covers the map distance):`;
    for (const setn of ["Equator crossings", "Southern routes"]) { const ss = sh.filter(r => r.x.set === setn); if (!ss.length) continue;
      extra += `<br>${setn} (${ss.length}): ` + MODELS.map(([p, n]) => `<span class="c-${p}">${n} ${fmt(med(ss.map(r => r.x.r.broadcast_gs_cruise_median_kmh * r.x.r.airborne_min / 60 / r.m[p].d)), 2)}</span>`).join(" · "); }
    const so = sh.filter(r => r.x.set === "Southern routes"); if (so.length) { const v = so.map(r => r.m.disc.need).sort((a, b) => a - b); extra += `<br>Southern routes on the flat disc need ${fmt(v[0], 0)} to ${fmt(v[v.length - 1], 0)} km/h.`; }
    extra += `</div>`; }
  if (S.L.focus && !sh.length) extra = `<div><b>No item in this tab involves Tarawa or Nauru.</b></div>`;
  return `<div class="sumbar">${extra}<div><b>${sh.length} of ${all.length} shown</b>${S.L.fals ? " (falsifier region only)" : ""}. Rows that fit each model:</div><div class="fits">${fits}</div><div class="muted">${esc(RULE[ds])}</div></div>`;
}
function groupsBar(ds) {
  const all = build(ds), H = hid(ds); const dims = {}; for (const r of all) for (const [k, v] of Object.entries(r.groups)) for (const g of v) { const d = (dims[k] = dims[k] || {}); (d[g] = d[g] || []).push(r.id); }
  let h = `<div class="ctrl"><button class="btn" data-a="all">All</button><button class="btn" data-a="none">None</button><button class="btn" data-a="inv">Invert</button></div>`;
  for (const [k, v] of Object.entries(dims)) { const ent = Object.entries(v).sort((a, b) => a[0] < b[0] ? -1 : 1);
    h += `<details class="grp"><summary>${esc(k)} (${ent.length})</summary><div class="chips">` + ent.map(([g, ids]) => { const on = ids.filter(id => !H.has(id)).length;
      return `<label class="chip"><input type="checkbox" data-g="${esc(k)}" data-v="${esc(g)}" ${on ? "checked" : ""}> ${esc(g)} <span class="muted">${on}/${ids.length}</span></label>`; }).join("") + `</div></details>`; }
  return h;
}
function cellHTML(c) { if (!c || c.txt === "no model") return `<td class="mc na">no model</td>`; if (c.pass == null && !isFinite(c.d)) return `<td class="mc na"><div class="need">${esc(c.txt)}</div></td>`; const cls = c.pass == null ? "na" : c.pass ? "ok" : "bad";
  const dv = c.dev != null ? `<div class="${Math.abs(c.dev) <= (c.tol || 5) ? "okt" : "badt"}">${c.dev >= 0 ? "+" : ""}${fmt(c.dev, 1)}% from ${c.of || "lap"} median</div>` : "";
  return `<td class="mc ${cls}"><div>${isFinite(c.d) ? fmt(c.d, 0) + " km" : ""}</div>${dv}<div class="need">${esc(c.dev != null ? c.txt.split("; ").slice(-1)[0].replace(/^lap \d+ /, "lap ").replace(/^G\d+ /, "satellite ") : c.txt)} ${c.pass == null ? "" : c.pass ? "✓" : "✗"}</div></td>`; }
function renderTable() {
  const ds = tab; if (!ROWDS.has(ds)) return; const box = $("#dslist"); if (!box) return; const all = build(ds), H = hid(ds); const st = SORT[ds] || {k: "fals", dir: -1};
  let rows = all.filter(r => (!S.L.fals || r.fals) && (!S.L.focus || inFocus(ds, r)));
  const key = r => st.k === "fals" ? (r.fals ? 1 : 0) - (r.bad ? 1 : 0) : st.k === "meas" ? r.measured.v : st.k === "label" ? r.label : r.m[st.k].need;
  rows.sort((a, b) => { const x = key(a), y = key(b); return (x < y ? -1 : x > y ? 1 : 0) * st.dir || (a.i - b.i); });
  let h = summary(ds) + groupsBar(ds) + `<div class="tw tbig" id="dstable"><table><tr><th></th><th data-s="label">Item</th><th data-s="meas">Measured</th>` + MODELS.map(([p, n]) => `<th data-s="${p}" class="c-${p}">${n}</th>`).join("") + `</tr>`;
  const pv = S.view.proj;
  for (const r of rows) h += `<tr class="row${SEL[ds] === r.id ? " sel2" : ""}${r.fals ? " fal" : ""} v-${vkey(r, pv)}" data-id="${r.id}"><td><input type="checkbox" data-id="${r.id}" ${H.has(r.id) ? "" : "checked"}></td><td><div>${esc(r.label)}</div><div class="muted small">${esc(r.sub)}</div></td><td>${esc(r.measured.txt)}</td>${MODELS.map(([p]) => cellHTML(r.m[p])).join("")}</tr>`;
  box.innerHTML = h + `</table></div><p class="muted">The left edge of each row shows its verdict on the map now shown (${esc(MODELS.find(m => m[0] === pv)[1])}): green fits, red does not fit, grey not testable. A gold mark in the first cell: crosses the equator near 180°. Click a column title to sort; click a row or a line on the map to select it; Escape clears.</p>`;
  box.querySelectorAll("th[data-s]").forEach(th => th.addEventListener("click", () => { const k = th.dataset.s; SORT[ds] = {k, dir: st.k === k ? -st.dir : 1}; renderTable(); }));
  box.querySelectorAll("tr.row").forEach(tr => tr.addEventListener("click", e => { if (e.target.tagName === "INPUT") return; selectRow(ds, tr.dataset.id, {pan: true}); }));
  box.querySelectorAll("td input[data-id]").forEach(cb => cb.addEventListener("change", () => { const H2 = hid(ds); if (cb.checked) H2.delete(cb.dataset.id); else H2.add(cb.dataset.id); renderTable(); S.redraw(); }));
  box.querySelectorAll("button[data-a]").forEach(b => b.addEventListener("click", () => { const H2 = hid(ds), ids = all.map(r => r.id);
    if (b.dataset.a === "all") H2.clear(); else if (b.dataset.a === "none") ids.forEach(i => H2.add(i)); else ids.forEach(i => H2.has(i) ? H2.delete(i) : H2.add(i)); renderTable(); S.redraw(); }));
  box.querySelectorAll("input[data-g]").forEach(cb => cb.addEventListener("change", () => { const H2 = hid(ds); for (const r of all) if ((r.groups[cb.dataset.g] || []).includes(cb.dataset.v)) { if (cb.checked) H2.delete(r.id); else H2.add(r.id); } renderTable(); S.redraw(); }));
  if (ds === "flown") flownChart2();
  if (ds === "ground") tvd();
}
function modelTable(r) {
  return `<table class="tbig"><tr><th>Model</th><th class="n">distance</th><th>what it needs</th><th></th></tr>` + MODELS.map(([p, n]) => { const c = r.m[p];
    return `<tr><td class="c-${p}">${n}</td><td class="n">${isFinite(c.d) ? fmt(c.d, 0) + " km" : ""}</td><td>${esc(c.txt)}</td><td class="${c.pass == null ? "" : c.pass ? "ok" : "bad"}">${c.pass == null ? "" : c.pass ? "fits" : "does not fit"}</td></tr>`; }).join("") + `</table><p class="muted">${esc(RULE[tab])}</p>`;
}
function selectRow(ds, id, opt = {}) {
  if (tab !== ds) setTab(ds); SEL[ds] = id; const r = build(ds).find(q => q.id === id); if (!r) return;
  hid(ds).delete(id);
  let h = `<div class="detail"><h2>${esc(r.label)}</h2><p class="muted">${esc(r.sub)}</p><p><b>Measured:</b> ${esc(r.measured.txt)}</p>${modelTable(r)}`;
  const x = r.x;
  if (ds === "pings" || ds === "flights" || ds === "cables" || ds === "gnss") h += detail(ds, x);
  if (ds === "flown") h += detailFlown(x, r.i);
  if (ds === "gpsdop") h += gpsDetail(r);
  if (ds === "doris") h += `<p>Closest approaches measured from the raw Doppler: ${esc(x.a)} at ${hms(x.ta)} UTC, ${esc(x.b)} at ${hms(x.tb)} UTC. Foot points from the element set at those times.</p><p><button class="btn" id="draw1">Raw DORIS lines at ${esc(x.a)}'s closest approach</button> <button class="btn" id="draw2">at ${esc(x.b)}'s</button></p><div id="drawout"></div>`;
  if (ds === "laser") h += `<table class="tbig"><tr><th>UTC</th><th>Station</th><th class="n">c × tof / 2 km</th><th class="n">orbit km</th><th class="n">diff m</th><th class="n">elev.</th><th></th></tr>` +
    x.points.map((p, k) => `<tr><td>${hms(p.t)}</td><td>${esc(p.station)}</td><td class="n">${fmt(p.range_km, 3)}</td><td class="n">${fmt(p.pred_km, 3)}</td><td class="n">${fmt(p.diff_km * 1000, 0)}</td><td class="n">${fmt(p.elev, 1)}°</td><td><button class="btn" data-k="${k}">CRD</button></td></tr>`).join("") + `</table><p class="muted">DORIS beacons heard at the same moments: ${esc(x.beacons.join(", "))}. Range-rate agreement with the orbit: within ${fmt(x.max_abs_rr_diff_ms, 1)} m/s.</p>`;
  if (ds === "ground") h += `<div id="gdetail"></div>`;
  $("#dsdetail").innerHTML = h + `</div>`;
  const o = $("#openraw"); if (o) o.onclick = () => ds === "flown" ? openFile(x.raw.file, {trace: [x.raw.first_row, x.raw.last_row].concat(x.wheels_off ? [x.wheels_off.ground_row, x.wheels_off.air_row] : []).concat(x.wheels_on ? [x.wheels_on.air_row, x.wheels_on.ground_row] : [])}) : openFile(x.raw.file, {find: ds === "pings" ? `"city": "${x.probe.split(",")[0]}"` : (x.raw.find || "")});
  if (ds === "gnss") { const st = PUB.gnss.stations; const A = st.find(s => s.code === x.sa), B = st.find(s => s.code === x.sb); $("#openraw2").onclick = () => openFile(A.raw.file, {find: A.code}); $("#openraw3").onclick = () => openFile(B.raw.file, {find: B.code}); }
  if (ds === "doris") { $("#draw1").onclick = () => S.showRawFor(x.a, x.ta, "#drawout"); $("#draw2").onclick = () => S.showRawFor(x.b, x.tb, "#drawout"); }
  if (ds === "laser") $("#dsdetail").querySelectorAll("button[data-k]").forEach(b => b.onclick = () => { const p = x.points[+b.dataset.k]; openFile("laser/sentinel6a_20261201.np2", {find: "11 " + String(p.t).split(".")[0]}); });
  if (ds === "ground") { gsub = r.kind; gsel = x; groundDetail(); }
  if (ds === "gpsdop") gpsWire(r);
  document.querySelectorAll("#dstable tr.row").forEach(t => t.classList.toggle("sel2", t.dataset.id === id));
  const tr = document.querySelector(`#dstable tr.row[data-id="${id}"]`), tb = $("#dstable"); if (tr && tb && !opt.quiet) tb.scrollTop = Math.max(0, tr.offsetTop - 80);
  if (opt.pan) { const ln = r.pts ? [[r.pts[r.pts.length >> 1][0], r.pts[r.pts.length >> 1][1]]] : r.lines.length ? [S.gc(r.lines[0][0], r.lines[0][1], 2)[1]] : null;
    if (ln) { S.view.lam0 = ln[0][1]; S.view.phi0 = Math.max(-60, Math.min(60, ln[0][0])); } }
  if (ds === "doris" || ds === "gpsdop") { S.setTime(x.ta); }
  if (ds === "laser") { S.setTime(x.start); if (!opt.noplay) S.play(10); }
  const asd = document.querySelector("aside"); if (asd) asd.scrollTop = Math.max(0, $("#dsdetail").offsetTop - 60);
  S.redraw();
}
S.selectRow = selectRow;
function flownChart2() {
  const c = $("#flchart"); if (!c) return; const r = c.getBoundingClientRect(), dpr = window.devicePixelRatio || 1; c.width = r.width * dpr; c.height = r.height * dpr; const g = c.getContext("2d"); g.setTransform(dpr, 0, 0, dpr, 0, 0);
  const W = r.width, H = r.height, rows = shown("flown"); const lo = Math.log10(500), hi = Math.log10(6000), x0 = 700, x1 = 1150;
  const X = v => 52 + (v - x0) / (x1 - x0) * (W - 62), Y = v => H - 26 - (Math.log10(Math.max(v, 500)) - lo) / (hi - lo) * (H - 38);
  g.font = "13px system-ui"; g.fillStyle = "#a9b4c6"; g.strokeStyle = "#1f2a3d"; for (const v of [500, 1000, 2000, 4000, 6000]) { g.beginPath(); g.moveTo(52, Y(v)); g.lineTo(W - 10, Y(v)); g.stroke(); g.fillText(v + "", 4, Y(v) + 4); }
  g.fillText("aircraft's own cruise ground speed (km/h) →", W - 300, H - 6); g.fillText("km/h needed", 4, 14);
  g.strokeStyle = "#ffffff66"; g.beginPath(); g.moveTo(X(x0), Y(x0)); g.lineTo(X(x1), Y(x1)); g.stroke();
  const KC = {globe: "#4fd18b", disc: "#5aa9ff", dualpole: "#b48cff", presenter: "#ff6b6b"};
  for (const [p] of MODELS) { g.fillStyle = KC[p]; for (const rr of rows) { g.beginPath(); g.arc(X(rr.x.r.broadcast_gs_cruise_median_kmh), Y(rr.m[p].need), 2.6, 0, 7); g.fill(); } }
}
/* ---------- tabs ---------- */
function panelFor(t) {
  const box = $("#dspanel");
  if (ROWDS.has(t)) {
    let head = `<h2>${esc(TABDEF.find(x => x[0] === t)[1])}</h2><div id="stapop"></div><div id="dsdetail"></div>`;
    if (t === "flown") head += flownExplain() + `<h3>Speed each map needs, against the aircraft's own speed</h3><canvas class="plot" id="flchart" style="height:260px"></canvas><p class="muted"><span class="c-globe">Globe</span>, <span class="c-disc">flat disc</span>, <span class="c-dualpole">dual-pole AE</span>, <span class="c-presenter">presenter's map</span>. The white line is equal speed.</p>`;
    if (t === "doris" || t === "laser") head += `<p>The satellite is <b>Sentinel-6A (sea-level satellite, 1,345 km up)</b>. It is used because its DORIS receiver logged the island beacons on 1 December 2026: the times here come from its raw data.</p>`;
    if (t === "doris") head += `<p class="muted">The map shows the lap at the slider time: each segment drawn along the satellite track between the two measured closest approaches, and the satellite linked to the beacons it hears now. Move the slider or pick a row to see another lap.</p>`;
    if (t === "gpsdop") { const nph = GP.stations.filter(s => s.obs === "L1C").length;
      head += `<p>Here the ground stations measure the satellites. This is the reverse of DORIS, where the satellite measures the ground beacons. Each of ${GP.stations.length} permanent GNSS stations in the Pacific records, every 30 s, the Doppler shift of every GPS satellite it receives. The records are the stations' raw RINEX files.</p>
      <p>At its closest point to a station, a satellite moves neither toward nor away from that station, so the Doppler shift is zero. The time of the zero crossing is the time of closest approach (TCA). Each TCA here is read from the raw data recorded on the ground: a cubic is fitted to the range rate over ±10 min, and its zero is the TCA (${GP.passes.length} TCAs; ${GP.failed} passes had no clean crossing). ${nph} stations record no Doppler value. For them, the Doppler is the rate of change of the L1 carrier phase (this is shown with each pass).</p>
      <p>The satellite positions come from the GPS broadcast ephemeris (computed orbit). The times are measured. The map shows the time on the slider (1 November 2026): each GPS satellite, and a line from each station to every satellite it records at that moment. Click a row to see that satellite's chain of closest approaches across the stations, with the raw Doppler curve and RINEX lines of each.</p>
      <details class="grp"><summary>Raw files: Geoscience Australia GNSS archive, 1 November 2026 (${GP.stations.length + 1} files)</summary><table class="tbig"><tr><th>Station</th><th>File</th><th>Doppler</th><th>Position</th></tr>` +
        GP.stations.map(s => `<tr><td>${esc(s.code)}</td><td><a href="${esc(s.url)}">${esc(s.file)}</a></td><td>${esc(s.doppler)}</td><td>${esc(s.position)}</td></tr>`).join("") +
        `<tr><td>orbit</td><td><a href="${esc(GP.nav.url)}">${esc(GP.nav.file)}</a></td><td colspan="2">broadcast navigation (GPS records used)</td></tr></table><p class="muted">Accessed ${esc(GP.accessed)}. This page holds extracts of these files: the header of each, and for each pass the Doppler series (±12 min) and the RINEX lines ±90 s around the closest approach. The full method and result tables are in the Files tab (gps_doppler/).</p></details>`; }
    if (t === "ground") head += `<p class="muted">Hunga Tonga-Hunga Ha'apai, 15 January 2022 (USGS ${esc(SRC.id)}). The time slider runs from the eruption; the red circle is a 312.5 m/s wave on the sphere.</p><h3>Time against distance on each map (barometers)</h3><canvas class="plot" id="tvd" style="height:240px"></canvas><div id="tvdfit"></div>`;
    if (t === "laser") head += `<p class="muted">Windows on 1 December 2026 when a laser station ranged the satellite while DORIS beacons were heard (within 10 s). The map shows the measurement as it happens: at the slider time, a line from the satellite to each laser station ranging it now (within 10 s) and to each beacon heard now. Click a row, or use ◀ match ▶ by the time slider, to jump to a window and play it.</p>`;
    box.innerHTML = head + `<div id="dslist"></div>`; renderTable();
    if (SEL[t]) selectRow(t, SEL[t], {quiet: true});
  } else if (t === "mapm") mapPanel();
  else if (t === "live") LIVE.panel(box);
  else if (t === "home") homePanel();
  else if (t === "files") box.innerHTML = `<h2>Primary files</h2><p>${FILES.length} original files are embedded in this page (gzip). The full list with sources is in the Sources section below.</p><p><button class="btn" onclick="document.getElementById('srcsec').scrollIntoView({behavior:'smooth'})">Go to the file list</button></p>`;
}
function homePanel() {
  $("#dspanel").innerHTML = `<h2>Pick a tab to begin</h2><p>Each tab holds one set of measurements, compared on four maps: the globe, a flat disc, a dual-pole sheet and the presenter's map.</p><ul class="start">
  <li><b>Station:</b> the DORIS ground beacons and the satellite Sentinel-6A; click a beacon for its passes and raw records.</li>
  <li><b>DORIS passes:</b> the satellite timed at beacon after beacon on one orbit; one orbit keeps one speed only on the globe.</li>
  <li><b>DORIS + laser:</b> moments when laser stations ranged the satellite while beacons heard it.</li>
  <li><b>Pings:</b> internet round trips between Pacific islands, against the speed of light in fibre.</li>
  <li><b>Flown:</b> real flights from the aircraft's own position reports (ADS-B).</li>
  <li><b>Scheduled:</b> airline timetables across the equator and the 180° line.</li>
  <li><b>Cables:</b> undersea cable lengths against the distance on each map.</li>
  <li><b>GNSS:</b> distances between permanent survey stations from their measured positions.</li>
  <li><b>GPS Doppler (ground stations):</b> Pacific GNSS stations time each GPS satellite's closest approach from their own raw Doppler records.</li>
  <li><b>Tarawa-Nauru live:</b> GPS satellites and their signals to the Tarawa and Nauru stations, from the raw records; Sentinel-6A over the Betio beacon.</li>
  <li><b>Ground 2022:</b> the Hunga Tonga pressure wave, tide gauges and earthquake waves, from the raw records.</li>
  <li><b>The map:</b> how far apart 1° N and 1° S on the 180° line are on the presenter's map.</li>
  <li><b>Files:</b> every original file, readable and downloadable.</li></ul><p class="muted">Use the map buttons at the top left to switch between the globe and the flat maps at any time.</p>`;
}
function setTab(t) {
  if (t === tab && t !== "home") t = "home";
  if (t === "ground" && S.L.focus) t = "live";
  tab = t; hover = null; $("#tip").style.display = "none";
  document.querySelectorAll("#tabs button[data-t]").forEach(b => b.classList.toggle("on", b.dataset.t === t));
  const st = t === "station"; $("#station").style.display = st ? "" : "none"; $("#dist").style.display = st ? "" : "none"; $("#beaconlist").style.display = st ? "" : "none"; $("#dspanel").style.display = st ? "none" : "";
  const sat = SATTABS.has(t); $("#satlayers").style.display = sat ? "" : "none"; document.querySelectorAll(".satleg").forEach(e => e.style.display = sat ? "" : "none"); $("#stationtools").style.display = st ? "" : "none"; document.querySelector(".timebar").style.display = sat || t === "ground" || t === "gpsdop" || t === "live" ? "" : "none";
  if (!sat) S.pause(); const tk = $("#ticks"); if (tk) tk.style.display = t === "gpsdop" ? "none" : "";
  const ev = t === "ground"; if (ev !== S.L.event) { S.L.event = ev; S.setEventMode(ev); }
  S.setMatch(t === "laser");
  if (t === "home") homePanel(); else if (!st) panelFor(t); else beaconList();
  if (t === "live") liveZoom();
  if (t === "mapm" && S.L.focus && S.view.proj !== "presenter") document.querySelector('#projbtns button[data-p="presenter"]').click();
  focusCard(); S.redraw();
}
function setFocus(on) { S.L.focus = on; const c = $("#l_focus"); if (c) c.checked = on; const gb = document.querySelector('#tabs button[data-t="ground"]'); if (gb) gb.style.display = on ? "none" : "";
  if (on && tab !== "live") setTab("live"); if (on) focusZoom(); else { const v = S.view; v.zoom[v.proj] = 1; v.pan[v.proj] = [0, 0]; }
  if (ROWDS.has(tab)) panelFor(tab); else if (tab === "mapm") mapPanel(); else if (tab === "station") beaconList(); focusCard(); S.redraw(); }
S.setFocus = setFocus;
S.setTab = setTab; S.tab = () => tab;
function mapPanel() {
  const m = PUB.map_dateline || {};
  $("#dspanel").innerHTML = `<h2>The presenter's map: the 180° line</h2><figure><a href="${window.IMG.m_dateline}"><img src="${window.IMG.m_dateline}"></a><figcaption>A hand-drawn dual-pole map (photograph published online), with its latitude rings read from the image.</figcaption></figure>
  <ul><li>On this map the 180° line runs from each pole away from the equator, so 1° N and 1° S on it sit at the top and the bottom of the sheet.</li>
  <li>Gap on the sheet: ${fmt(m.gap_px, 0)} px; at the map's own scale on the 0° side (${fmt(m.px_per_deg_0side, 2)} px per degree): <b>${fmt(m.gap_km_0side_scale, 0)} km</b>. Along its own meridians: ${fmt(m.path_along_meridians_km, 0)} km.</li>
  <li>On the globe the two points are <b>${fmt(m.globe_km, 0)} km</b> apart.</li>
  ${S.L.focus ? (() => { const K = PUB.gnss.stations.find(s => s.code === "KIRI"), N = PUB.gnss.stations.find(s => s.code === "NAUR"); return `<li>Tarawa (KIRI) to Nauru (NAUR) on this map: <b>${fmt(mapKm("presenter", [K.lat, K.lon], [N.lat, N.lon]), 0)} km</b>; on the globe ${fmt(gcKm([K.lat, K.lon], [N.lat, N.lon]), 0)} km.</li>`; })() : ""}
  <li>The measurements in the other tabs between places either side of the equator near 180° decide between the two. Turn on "Falsifier region only" to see just those.</li></ul>`;
}
/* ---------- Station tab: show or hide DORIS beacons ---------- */
function beaconList() {
  const box = $("#beaconlist"), B = Object.values(window.DORIS.beacons).sort((a, b) => a.code < b.code ? -1 : 1), H = S.hiddenSta;
  box.innerHTML = `<h3>DORIS beacons: ${B.length - [...H].filter(c => window.DORIS.beacons[c]).length} of ${B.length} shown</h3><div class="ctrl"><button class="btn" data-b="all">All</button><button class="btn" data-b="none">None</button><button class="btn" data-b="inv">Invert</button></div><div class="chips">` +
    B.map(b => `<label class="chip"><input type="checkbox" data-c="${b.code}" ${H.has(b.code) ? "" : "checked"}> ${b.code} <span class="muted">${esc(b.name)}</span></label>`).join("") + `</div>`;
  box.querySelectorAll("input[data-c]").forEach(cb => cb.addEventListener("change", () => { if (cb.checked) H.delete(cb.dataset.c); else H.add(cb.dataset.c); beaconList(); S.redraw(); }));
  box.querySelectorAll("button[data-b]").forEach(b => b.addEventListener("click", () => { for (const x of B) { if (b.dataset.b === "all") H.delete(x.code); else if (b.dataset.b === "none") H.add(x.code); else H.has(x.code) ? H.delete(x.code) : H.add(x.code); } beaconList(); S.redraw(); }));
}
S.onProj = () => { if (ROWDS.has(tab)) renderTable(); if (S.L.focus) focusZoom(); };
S.initPublic = function () {
  S.L.fitcol = true; const fc = $("#l_fitcol"); if (fc) { fc.checked = true; fc.addEventListener("change", () => { S.L.fitcol = fc.checked; S.redraw(); }); }
  $("#tabs").innerHTML = TABDEF.map(([k, n]) => `<button data-t="${k}" class="${k === tab ? "on" : ""}">${n}</button>`).join("") + `<span class="tabsp"></span><button id="tclear" title="Clear: turn the dataset off">Clear</button><button id="twide" title="Wider panel">Wide</button>`;
  document.querySelectorAll("#tabs button[data-t]").forEach(b => b.addEventListener("click", () => setTab(b.dataset.t)));
  $("#tclear").onclick = () => { S.clearSel(); setTab("home"); };
  $("#twide").onclick = () => { const w = document.body.classList.toggle("wide"); window.dispatchEvent(new Event("resize")); renderTable(); };
  { const fc0 = document.createElement("section"); fc0.id = "focuscard"; fc0.className = "warnbox"; fc0.style.display = "none"; $("#tabs").insertAdjacentElement("afterend", fc0); }
  const fo = $("#l_focus"); if (fo) fo.addEventListener("change", () => setFocus(fo.checked));
  const fl0 = $("#l_fals"); if (fl0) fl0.addEventListener("change", () => { S.L.fals = fl0.checked; if (ROWDS.has(tab)) renderTable(); S.redraw(); });
  document.addEventListener("keydown", e => { if (e.key === "Escape") S.clearSel(); });
  // resizable side panel
  const hd = $("#asidegrip"); if (hd) { let dr = null; hd.addEventListener("mousedown", e => { dr = e.clientX; e.preventDefault(); });
    window.addEventListener("mousemove", e => { if (dr == null) return; const w = Math.max(380, Math.min(window.innerWidth - 360, window.innerWidth - e.clientX)); document.documentElement.style.setProperty("--aside", w + "px"); window.dispatchEvent(new Event("resize")); });
    window.addEventListener("mouseup", () => { dr = null; }); }
  $("#fv_dl").onclick = download; $("#fv_close").onclick = () => $("#fv").style.display = "none";
  $("#fv_go").onclick = () => showLines((+$("#fv_line").value || 1) - 1);
  $("#fv_find").onclick = () => { const q = $("#fv_q").value; if (!q) return; for (let k = 1; k <= V.lines.length; k++) { const i = (V.at + k) % V.lines.length; if (V.lines[i].includes(q)) { showLines(i); return; } } };
  const fl = $("#filelist"); const fx = $("#flownsrc"); if (fx) fx.innerHTML = flownExplain();
  fl.innerHTML = `<table class="tbig"><tr><th>File</th><th class="n">kB</th><th>Source</th><th>Accessed</th><th>License or terms</th><th></th></tr>` + FILES.map(f => `<tr><td>${esc(f.name)}</td><td class="n">${fmt(f.size / 1024, 0)}</td><td>${f.url ? `<a href="${esc(f.url)}">${esc(f.url.length > 70 ? f.url.slice(0, 70) + "…" : f.url)}</a>` : "saved page"}</td><td>${esc(f.accessed)}</td><td>${esc(f.license)}</td><td><button class="btn" data-f="${esc(f.name)}">View</button></td></tr>`).join("") + `</table>`;
  fl.querySelectorAll("button[data-f]").forEach(b => b.addEventListener("click", () => openFile(b.dataset.f)));
  beaconList(); setTab("home");
  S.loadState = {tab, sel: Object.keys(SEL).length, stationSel: !!S.stationSelected(), satDrawn: null};
  const hp = new URLSearchParams(location.hash.slice(1)); if (hp.get("tab")) setTab(hp.get("tab")); if (hp.get("wide")) $("#twide").click();
  if (hp.get("sel") && ROWDS.has(tab)) selectRow(tab, hp.get("sel"), {pan: true});
  if (hp.get("focus") === "tn") setFocus(true);
  if (hp.get("selftest")) selftest();
};
async function selftest() {
  const errs = []; let n = 0;
  { S.drawNow(); const L0 = S.loadState; if (L0.tab !== "home" || L0.sel || L0.stationSel) errs.push("load: something preselected " + JSON.stringify(L0)); n++; }
  { setTab("home"); S.drawNow(); if (S.satDrawn) errs.push("load: satellite drawn on the start screen"); n++; } const base = ["beacons", "gnss", "airports", "slr", "land", "grat", "track", "links", "labels", "wholeday", "scan", "scan2", "fals"];
  const check = (c, m) => { if (!c) errs.push(m); n++; };
  for (const p of ["globe", "disc", "dualpole", "presenter"]) { S.setProjNow(p);
    for (const [t] of TABDEF) { try { setTab("home"); setTab(t); S.drawNow(); n++;
        if (ROWDS.has(t)) { check(S.drawnDatasets === 1 && tab === t, `${p}/${t}: not exclusive`);
          const rows = shown(t); if (rows.length) { S.L.fitcol = true; for (const rr of rows.slice(0, 25)) { const want = `rgb(${VC[vkey(rr, p)].join(",")})`; check(rowColour(rr) === want, `${p}/${t}: colour ${rr.id}`); }
            const r = rows[0]; selectRow(t, r.id, {pan: false, noplay: true}); S.drawNow(); check(SEL[t] === r.id && document.querySelector("#dstable tr.sel2"), `${p}/${t}: row select`);
            const h = HITS.find(q => q[0].id === r.id); const pt = h && h[1].find((q, k) => q[2] && h[1][k + 1] && h[1][k + 1][2]);
            if (pt) { const k = h[1].indexOf(pt), q = h[1][k + 1]; SEL[t] = null; S.pickLine((pt[0] + q[0]) / 2, (pt[1] + q[1]) / 2); check(SEL[t] != null, `${p}/${t}: line click`); }
            document.dispatchEvent(new KeyboardEvent("keydown", {key: "Escape"})); check(!SEL[t], `${p}/${t}: Escape`);
            const H = hid(t), before = H.size; document.querySelector('#dslist button[data-a="inv"]').click(); document.querySelector('#dslist button[data-a="all"]').click(); check(hid(t).size === 0, `${p}/${t}: all`);
            const g = document.querySelector("#dslist input[data-g]"); if (g) { g.checked = false; g.dispatchEvent(new Event("change")); check(hid(t).size > 0, `${p}/${t}: group toggle`); document.querySelector('#dslist button[data-a="all"]').click(); }
            const cb = document.querySelector("#dslist td input[data-id]"); if (cb) { cb.checked = false; cb.dispatchEvent(new Event("change")); check(hid(t).size === 1, `${p}/${t}: row toggle`); document.querySelector('#dslist button[data-a="all"]').click(); }
            if (before) rows.filter(r => r.bad).forEach(r => hid(t).add(r.id)); }
          setTab(t); S.drawNow(); check(tab === "home" && S.drawnDatasets === 0, `${p}/${t}: click again clears`); }
        setTab("home"); setTab(t); S.drawNow(); check(!!S.satDrawn === SATTABS.has(t), `${p}/${t}: satellite ${S.satDrawn ? "drawn" : "absent"}`); setTab("home"); }
      catch (e) { errs.push(`${p}/${t}: ${e.message}`); } }
    for (const k of base) { try { S.L[k] = !S.L[k]; S.drawNow(); S.L[k] = !S.L[k]; S.drawNow(); n++; } catch (e) { errs.push(`${p}/${k}: ${e.message}`); } } }
  try { setTab("laser"); S.setProjNow("globe"); const W0 = MATCHED.windows; let tOut = 3600; while (W0.some(w => tOut >= w.start - 20 && tOut <= w.end + 20)) tOut += 60;
    S.setTime(tOut); S.drawNow(); check(S.laserNow.length === 0, "laser: lines outside every window");
    const w = W0[0], tIn = w.points[0].t; S.setTime(tIn); S.drawNow(); const q = S.satAt(tIn);
    check(S.laserNow.length > 0 && S.laserNow.every(l => Math.abs(l.from[0] - q[0]) < .01 && (l.kind === "laser" ? w.points.some(p => p.station === l.code && Math.abs(p.t - tIn) <= 10) : w.beacons.includes(l.code) && S.tracking(tIn).includes(l.code))), "laser: links inside a window");
    setTab("home"); } catch (e) { errs.push("laser links: " + e.message); }
  try { setTab("gpsdop"); S.setProjNow("globe"); const T0 = 6 * 3600; S.setTime(T0); S.drawNow();
    check(S.gpsNow.links.length > 0 && S.gpsNow.links.every(l => gpsTracked(l.st, T0).includes(l.sv)), "gps: live links");
    check(S.gpsNow.sats >= 8 && !S.satDrawn, "gps: GPS satellites drawn, Sentinel-6A absent"); check($("#clock").textContent.startsWith("1 Nov 2026"), "gps: clock date");
    check(GP.passes.every(p => Math.abs(p.cf[3] / p.cf[2]) < 2), "gps: cubic zero at each TCA");
    check(GP.segments.every(s => GP.passes[s.pa].st === s.a && GP.passes[s.pb].st === s.b && Math.abs(GP.passes[s.pa].t - s.ta) < .01 && Math.abs(GP.passes[s.pb].t - s.tb) < .01), "gps: segment ends are measured passes");
    check(Object.keys(SATFIT).length > 20, "gps: per-satellite rule");
    const r = build("gpsdop")[0]; selectRow("gpsdop", r.id, {pan: false}); S.drawNow();
    check($("#pa_c") && $("#pb_c") && [...document.querySelectorAll("#dsdetail pre.raw")].some(e => e.textContent.includes(r.x.sv + " ")), "gps: pass detail with RINEX lines");
    check(S.gpsNow.chain === shown("gpsdop").filter(q => q.x.sv === r.x.sv).length && S.gpsNow.chain > 1, "gps: chain of the selected satellite");
    setTab("home"); } catch (e) { errs.push("gps: " + e.message); }
  try { setTab("home"); S.setProjNow("globe"); setFocus(true); check(tab === "live", "live: focus opens the tab"); await LIVE.load(); LIVE.setDay("gps");
    const LV = LIVE.LV, t1 = 6 * 3600; S.setTime(t1); S.drawNow(); const p1 = JSON.parse(JSON.stringify(LV.satNow)); check(LV.pulses > 0 && LV.lines.length > 10, "live: signal lines and pulses");
    S.setTime(t1 + 600); S.drawNow(); const sv0 = Object.keys(p1)[0]; check(Math.hypot(...[0, 1, 2].map(k => LV.satNow[sv0][k] - p1[sv0][k])) > 1e6, "live: satellites move with the slider");
    LIVE.readout(); const tr = document.querySelector("#livero tr[data-c]"); if (tr) { const c = tr.dataset.c, sv = tr.dataset.sv, e = LIVE.epochOf(c, S.time() + 18), ln = e.sv[sv].line, k = LV.obs[c].kC;
      check(+tr.querySelector("[data-pr]").dataset.pr === +ln.slice(3 + 16 * k, 17 + 16 * k), "live: readout pseudorange equals the raw RINEX field"); } else check(false, "live: readout rows");
    check(LV.solved && Math.abs(LV.solved.chord - 699.716) < 0.1, "live: solved chord " + (LV.solved && LV.solved.chord));
    check(LV.lines.every(l => Math.abs(l.o.P / 1000 - +l.o.line.slice(3 + 16 * LV.obs[l.c].kC, 17 + 16 * LV.obs[l.c].kC) / 1000) < 1e-9), "live: line labels from raw data");
    S.setProjNow("globe"); S.drawNow(); check(LV.drawn.length && LV.drawn.every(d => !d.bad), "live: globe line lengths match the measured ranges " + JSON.stringify(LV.drawn.filter(d => d.bad).map(d => [d.c, d.sv, Math.round((d.drawn_km - d.range_km) * 1000), Math.round(LV.lines.find(l => l.c === d.c && l.sv === d.sv).el)])));
    S.setProjNow("presenter"); S.drawNow(); check(LV.drawn.some(d => d.bad), "live: presenter's sheet shows red lines");
    S.setProjNow("globe"); LIVE.setDay("s6"); const bp = window.DORIS.passes.find(q => q.code === "BETB"); S.setTime(bp.t[10]); S.drawNow();
    check(LV.s6 && LV.s6.heard && Math.abs(LV.s6.rr - bp.rr[10]) < 1e-6 && LV.pulses > 0, "live: Sentinel-6A pulses at Betio with the measured range rate");
    check($("#clock").textContent.startsWith("1 Dec 2026"), "live: DORIS date"); LIVE.setDay("gps"); S.drawNow(); check($("#clock").textContent.startsWith("1 Nov 2026"), "live: GPS date");
    setFocus(false); setTab("home"); } catch (e) { errs.push("live: " + e.message); }
  for (const p of ["globe", "disc", "dualpole", "presenter"]) { try { S.setProjNow(p); setTab("home"); setFocus(true); S.drawNow();
      const cv = S.ctx.canvas.getBoundingClientRect(); check(ISL.every(([, la, lo]) => { const q = S.scr(la, lo); return q[2] && q[0] > 0 && q[0] < cv.width && q[1] > 0 && q[1] < cv.height; }), `focus/${p}: both islands on screen`);
      check($("#focuscard").style.display === "block" && /KIRI to NAUR/.test($("#focuscard").textContent), `focus/${p}: summary card`);
      for (const [t] of TABDEF) { setTab("home"); setTab(t); S.drawNow();
        if (t === "ground") { check(tab === "live" && document.querySelector('#tabs button[data-t="ground"]').style.display === "none" && !S.L.event, `focus/${p}: Ground 2022 hidden`); continue; }
        if (ROWDS.has(t)) { const sh = shown(t); check(sh.every(r => inFocus(t, r)), `focus/${p}/${t}: only Tarawa and Nauru items`);
          check(sh.length > 0 || t === "flown" || t === "laser", `focus/${p}/${t}: no items`);
          check([...document.querySelectorAll("#dstable tr.row")].length === build(t).filter(r => (!S.L.fals || r.fals) && inFocus(t, r)).length, `focus/${p}/${t}: table rows`);
          if (!sh.length) check(/No item in this tab involves Tarawa or Nauru/.test($("#dslist").textContent), `focus/${p}/${t}: empty note`); }
        if (t === "station") { const S0 = window.DORIS.beacons; check(Object.keys(S0).length > 1, "focus: beacons"); } }
      setTab("home"); setFocus(false); check(!$("#focuscard") || $("#focuscard").style.display === "none", `focus/${p}: off`); } catch (e) { errs.push(`focus/${p}: ${e.message}`); } }
  S.setProjNow("globe");
  try { await openFile("doris/s6arx26335.001", {line: 30}); n++; await openFile("ground/pressure/IU.TARA.31.LDO.mseed"); n++; const fx = PUB.flown.items[0]; await openFile(fx.raw.file, {trace: [fx.raw.first_row, fx.raw.last_row]}); n++; } catch (e) { errs.push("files: " + e.message); }
  setTab("home"); S.setProjNow("globe");
  document.body.dataset.selftest = errs.length ? "errors: " + errs.slice(0, 12).join(" | ") : "ok " + n;
}
})();
