"use strict";
// Magnetic field globe: canvas 2D, orthographic. Data: OBS (measured), MOD (IGRF-14 model), SHEET (presenter's sheet), LAND.
const DEG = Math.PI / 180, GREEN = "#5fe08a", BLUE = "#5fb4ff", GOLD = "#ffc428";
const cv = document.getElementById("cv"), ctx = cv.getContext("2d"), tip = document.getElementById("tip");
const V = {mode: "globe", lam: -55, phi: 12, zoom: 1, field: "full", labels: "full", eq: true, poles: true, conj: true,
           sz: 1, spx: 0, spy: 0};
let W = 800, H = 600, DPR = 1, hits = [];

function resize() {
  const r = cv.getBoundingClientRect(); DPR = window.devicePixelRatio || 1;
  W = r.width; H = r.height; cv.width = Math.round(W * DPR); cv.height = Math.round(H * DPR); draw();
}
const unit = (lat, lon) => { const a = lat * DEG, b = lon * DEG; return [Math.cos(a) * Math.cos(b), Math.cos(a) * Math.sin(b), Math.sin(a)]; };
const add = (a, b, k = 1) => [a[0] + k * b[0], a[1] + k * b[1], a[2] + k * b[2]];
function scale() { return Math.min(W, H) * 0.3 * V.zoom; }
// orthographic view; d > 0 faces the viewer; vis false when the point is behind the globe
function P(p) {
  const l0 = V.lam * DEG, f0 = V.phi * DEG, sl = Math.sin(l0), cl = Math.cos(l0), sf = Math.sin(f0), cf = Math.cos(f0);
  const x = -sl * p[0] + cl * p[1], y = -sf * cl * p[0] - sf * sl * p[1] + cf * p[2], d = cf * cl * p[0] + cf * sl * p[1] + sf * p[2];
  const s = scale(); return {x: W / 2 + x * s, y: H / 2 - y * s, d, vis: d > 0 || x * x + y * y > 1};
}
function localFrame(lat, lon) {
  const a = lat * DEG, b = lon * DEG;
  return {u: [Math.cos(a) * Math.cos(b), Math.cos(a) * Math.sin(b), Math.sin(a)],
          n: [-Math.sin(a) * Math.cos(b), -Math.sin(a) * Math.sin(b), Math.cos(a)], e: [-Math.sin(b), Math.cos(b), 0]};
}
const fmt = (v, d = 1) => (v >= 0 ? "+" : "−") + Math.abs(v).toFixed(d);
const fmtN = v => Math.round(v).toLocaleString("en-US");

function line3(pts, style, width, dash) {
  ctx.strokeStyle = style; ctx.lineWidth = width; ctx.setLineDash(dash || []);
  ctx.beginPath(); let pen = false;
  for (const p of pts) { const q = P(p); if (q.vis) { pen ? ctx.lineTo(q.x, q.y) : ctx.moveTo(q.x, q.y); pen = true; } else pen = false; }
  ctx.stroke(); ctx.setLineDash([]);
}
function arrowHead(x0, y0, x1, y1, col, sz) {
  const a = Math.atan2(y1 - y0, x1 - x0);
  ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(x1, y1);
  ctx.lineTo(x1 - sz * Math.cos(a - 0.45), y1 - sz * Math.sin(a - 0.45)); ctx.lineTo(x1 - sz * Math.cos(a + 0.45), y1 - sz * Math.sin(a + 0.45));
  ctx.closePath(); ctx.fill();
}
function marker(p, kind, label) {
  const q = P(p); if (!q.vis || q.d < 0) return;
  ctx.strokeStyle = BLUE; ctx.fillStyle = BLUE; ctx.lineWidth = 2;
  if (kind === "dip") { ctx.beginPath(); ctx.moveTo(q.x, q.y - 7); ctx.lineTo(q.x + 7, q.y); ctx.lineTo(q.x, q.y + 7); ctx.lineTo(q.x - 7, q.y); ctx.closePath(); ctx.fill(); }
  else { ctx.beginPath(); ctx.arc(q.x, q.y, 6, 0, 2 * Math.PI); ctx.stroke(); ctx.beginPath(); ctx.moveTo(q.x - 9, q.y); ctx.lineTo(q.x + 9, q.y); ctx.moveTo(q.x, q.y - 9); ctx.lineTo(q.x, q.y + 9); ctx.stroke(); }
  placeText(q.x, q.y, [label], ["#b9dcff"], ["12px system-ui,sans-serif"]);
}
// labels: try a few spots around the anchor, take the first that does not overlap a label already placed
let RECTS = [];
function placeText(x, y, lines, cols, fonts) {
  ctx.font = fonts[0]; let w = 0; lines.forEach((t, i) => { ctx.font = fonts[i] || fonts[0]; w = Math.max(w, ctx.measureText(t).width); });
  const h = 13 * lines.length + 2;
  const spots = [[9, -12], [9, 4], [-w - 9, -12], [-w - 9, 4], [9, -28], [-w / 2, -h - 12], [-w / 2, 12], [9, 20], [-w - 9, -28], [-w - 9, 20]];
  let pick = spots[0];
  for (const s of spots) { const r = [x + s[0], y + s[1], w, h]; if (!RECTS.some(q => r[0] < q[0] + q[2] && q[0] < r[0] + r[2] && r[1] < q[1] + q[3] && q[1] < r[1] + r[3])) { pick = s; break; } }
  RECTS.push([x + pick[0], y + pick[1], w, h]);
  ctx.strokeStyle = "rgba(8,12,18,.85)"; ctx.lineWidth = 3;
  lines.forEach((t, i) => { ctx.font = fonts[i] || fonts[0]; ctx.fillStyle = cols[i]; const yy = y + pick[1] + 11 + 13 * i; ctx.strokeText(t, x + pick[0], yy); ctx.fillText(t, x + pick[0], yy); });
}

function drawGlobe() {
  const s = scale(), cx = W / 2, cy = H / 2;
  const lines = V.field === "full" ? MOD.lines_full : V.field === "dip" ? MOD.lines_dip : [];
  // field lines behind the globe but outside its disc
  for (const L of lines) drawFieldLine(L.p, false);
  const gr = ctx.createRadialGradient(cx - s * 0.3, cy - s * 0.35, s * 0.1, cx, cy, s);
  gr.addColorStop(0, "#1d3550"); gr.addColorStop(1, "#0b1726");
  ctx.fillStyle = gr; ctx.beginPath(); ctx.arc(cx, cy, s, 0, 2 * Math.PI); ctx.fill();
  ctx.strokeStyle = "#3a5272"; ctx.lineWidth = 1; ctx.stroke();
  for (let la = -60; la <= 60; la += 30) { const pts = []; for (let lo = -180; lo <= 180; lo += 3) pts.push(unit(la, lo)); line3(pts, la === 0 ? "rgba(170,185,205,.45)" : "rgba(120,140,165,.25)", 1); }
  for (let lo = -180; lo < 180; lo += 30) { const pts = []; for (let la = -90; la <= 90; la += 3) pts.push(unit(la, lo)); line3(pts, "rgba(120,140,165,.25)", 1); }
  for (const ring of LAND) line3(ring.map(q => unit(q[1], q[0])), "#8ea3bd", 1.1);
  if (V.eq) {
    const eq = V.field === "dip" ? MOD.equator_dip : MOD.equator_full;
    line3(eq.map(q => unit(q[0], q[1])), BLUE, 2.2, [7, 5]);
  }
  for (const L of lines) drawFieldLine(L.p, true);
  if (V.poles) {
    const pl = MOD.poles;
    if (V.field !== "dip") { marker(unit(pl.dip_n.lat, pl.dip_n.lon), "dip", "N dip pole"); marker(unit(pl.dip_s.lat, pl.dip_s.lon), "dip", "S dip pole"); }
    marker(unit(pl.geo_n.lat, pl.geo_n.lon), "geo", "N geomagnetic pole");
    marker(unit(pl.geo_s.lat, pl.geo_s.lon), "geo", "S geomagnetic pole");
  }
  drawNeedles();
}
function drawFieldLine(pts, front) {
  // front pass: segments on the near side; back pass: far-side segments that show beside the globe
  ctx.lineWidth = 1.3; ctx.strokeStyle = front ? "rgba(95,180,255,.62)" : "rgba(95,180,255,.22)";
  ctx.beginPath(); let prev = null;
  for (const p of pts) {
    const q = P(p);
    if (prev && q.vis && prev.vis && ((q.d > 0 && prev.d > 0) === front)) { ctx.moveTo(prev.x, prev.y); ctx.lineTo(q.x, q.y); }
    prev = q;
  }
  ctx.stroke();
}
function drawNeedles() {
  hits = [];
  const items = OBS.map(o => {
    const f = localFrame(o.lat, o.lon), L = 0.22 * o.F / 60000;
    const b = [0, 1, 2].map(k => (o.X * f.n[k] + o.Y * f.e[k] - o.Z * f.u[k]) / o.F);  // field direction, X north, Y east, Z down
    const site = f.u, piv = add(site, f.u, L / 2 + 0.012);
    return {o, site, piv, head: add(piv, b, L / 2), tail: add(piv, b, -L / 2), d: P(piv).d};
  }).sort((a, b) => a.d - b.d);
  for (const it of items) {
    const ps = P(it.piv), ss = P(it.site), h = P(it.head), t = P(it.tail);
    if (!ps.vis || ps.d < -0.05) continue;
    ctx.strokeStyle = "rgba(200,210,225,.55)"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(ss.x, ss.y); ctx.lineTo(ps.x, ps.y); ctx.stroke();
    ctx.fillStyle = "#dde3ec"; ctx.beginPath(); ctx.arc(ss.x, ss.y, 2.2, 0, 2 * Math.PI); ctx.fill();
    ctx.lineCap = "round";
    ctx.strokeStyle = "#2f7a4b"; ctx.lineWidth = 4; ctx.beginPath(); ctx.moveTo(t.x, t.y); ctx.lineTo(ps.x, ps.y); ctx.stroke();
    ctx.strokeStyle = GREEN; ctx.beginPath(); ctx.moveTo(ps.x, ps.y); ctx.lineTo(h.x, h.y); ctx.stroke();
    ctx.lineCap = "butt"; arrowHead(ps.x, ps.y, h.x, h.y, GREEN, 10);
    ctx.fillStyle = "#e8edf4"; ctx.beginPath(); ctx.arc(ps.x, ps.y, 2.4, 0, 2 * Math.PI); ctx.fill();
    hits.push({x: ps.x, y: ps.y, o: it.o, d: ps.d});
  }
  for (const h of [...hits].sort((a, b) => b.d - a.d)) if (V.labels !== "off" && h.d > 0.05) label(h.x, h.y, h.o);
}
function label(x, y, o) {
  if (V.labels === "full") placeText(x, y, [o.code, `I ${fmt(o.I)}\u00b0  D ${fmt(o.D)}\u00b0`], ["#eaffef", GREEN], ["bold 12px system-ui,sans-serif", "11px system-ui,sans-serif"]);
  else placeText(x, y, [o.code], ["#eaffef"], ["bold 12px system-ui,sans-serif"]);
}

// ---------------------------------------------------------------- presenter's sheet
function sheetXY(x, y) { const s = Math.min(W / 44000, H / 42500) * V.sz; return [W / 2 + V.spx + x * s, H / 2 + V.spy - (y + 1144) * s]; }
function drawSheet() {
  ctx.fillStyle = "#0e1622"; ctx.fillRect(0, 0, W, H);
  const pl = (pts, col, w, dash) => { ctx.strokeStyle = col; ctx.lineWidth = w; ctx.setLineDash(dash || []); ctx.beginPath(); pts.forEach((p, i) => { const q = sheetXY(p[0], p[1]); i ? ctx.lineTo(q[0], q[1]) : ctx.moveTo(q[0], q[1]); }); ctx.stroke(); ctx.setLineDash([]); };
  for (const g of SHEET.grat) pl(g, "rgba(120,140,165,.28)", 1);
  for (const g of SHEET.land) pl(g, "#8ea3bd", 1.1);
  for (const [c, t] of [[SHEET.nc, "north centre"], [SHEET.sc, "south centre"]]) {
    const q = sheetXY(c[0], c[1]); ctx.fillStyle = "#c9d4e3"; ctx.beginPath(); ctx.arc(q[0], q[1], 3.5, 0, 2 * Math.PI); ctx.fill();
    ctx.font = "12px system-ui,sans-serif"; ctx.fillText(t, q[0] + 7, q[1] + 4);
  }
  hits = [];
  const byCode = Object.fromEntries(OBS.map(o => [o.code, o]));
  if (V.conj) for (const s of SHEET.stations) if (s.cx !== undefined) {
    const a = sheetXY(s.x, s.y), b = sheetXY(s.cx, s.cy);
    ctx.strokeStyle = "rgba(95,180,255,.55)"; ctx.lineWidth = 1.2; ctx.setLineDash([3, 4]); ctx.beginPath(); ctx.moveTo(a[0], a[1]); ctx.lineTo(b[0], b[1]); ctx.stroke(); ctx.setLineDash([]);
    ctx.strokeStyle = BLUE; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(b[0], b[1], 4.5, 0, 2 * Math.PI); ctx.stroke();
    placeText(b[0], b[1], [s.code + "\u2032"], ["#9ccbff"], ["10px system-ui,sans-serif"]);
  }
  for (const s of SHEET.stations) {
    const o = byCode[s.code], q = sheetXY(s.x, s.y), L = 70 * o.H / 36000 * Math.sqrt(V.sz);
    const hx = q[0] + s.nx * L, hy = q[1] - s.ny * L, tx = q[0] - s.nx * L * 0.6, ty = q[1] + s.ny * L * 0.6;
    ctx.lineCap = "round"; ctx.strokeStyle = "#2f7a4b"; ctx.lineWidth = 3.5; ctx.beginPath(); ctx.moveTo(tx, ty); ctx.lineTo(q[0], q[1]); ctx.stroke();
    ctx.strokeStyle = GREEN; ctx.beginPath(); ctx.moveTo(q[0], q[1]); ctx.lineTo(hx, hy); ctx.stroke(); ctx.lineCap = "butt";
    arrowHead(q[0], q[1], hx, hy, GREEN, 9);
    // dip: cross = field goes into the sheet (down), dot = comes out of the sheet (up)
    ctx.strokeStyle = GREEN; ctx.lineWidth = 1.5; ctx.beginPath(); ctx.arc(q[0], q[1], 6, 0, 2 * Math.PI); ctx.fillStyle = "#0e1622"; ctx.fill(); ctx.stroke();
    if (o.I > 0) { ctx.beginPath(); ctx.moveTo(q[0] - 4, q[1] - 4); ctx.lineTo(q[0] + 4, q[1] + 4); ctx.moveTo(q[0] + 4, q[1] - 4); ctx.lineTo(q[0] - 4, q[1] + 4); ctx.stroke(); }
    else { ctx.fillStyle = GREEN; ctx.beginPath(); ctx.arc(q[0], q[1], 2.2, 0, 2 * Math.PI); ctx.fill(); }
    hits.push({x: q[0], y: q[1], o, s});
  }
  for (const h of hits) if (V.labels !== "off") label(h.x, h.y, h.o);
}

function draw() {
  ctx.setTransform(DPR, 0, 0, DPR, 0, 0); ctx.clearRect(0, 0, W, H); RECTS = [];
  if (V.mode === "globe") drawGlobe(); else drawSheet();
  document.getElementById("legend-globe").style.display = V.mode === "globe" ? "" : "none";
  document.getElementById("legend-sheet").style.display = V.mode === "sheet" ? "" : "none";
}

// ---------------------------------------------------------------- interaction
let drag = null;
cv.addEventListener("pointerdown", e => { drag = {x: e.clientX, y: e.clientY}; cv.setPointerCapture(e.pointerId); });
cv.addEventListener("pointerup", () => { drag = null; });
cv.addEventListener("pointermove", e => {
  if (drag) {
    const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag = {x: e.clientX, y: e.clientY};
    if (V.mode === "globe") { V.lam -= dx * 0.35 / V.zoom; V.phi = Math.max(-90, Math.min(90, V.phi + dy * 0.35 / V.zoom)); }
    else { V.spx += dx; V.spy += dy; }
    tip.style.display = "none"; draw(); return;
  }
  const r = cv.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top;
  let best = null, bd = 16;
  for (const h of hits) { const d = Math.hypot(h.x - mx, h.y - my); if (d < bd) { bd = d; best = h; } }
  if (!best) { tip.style.display = "none"; return; }
  const o = best.o, c = MOD.check.find(q => q.code === o.code), cj = MOD.conj.find(q => q.code === o.code);
  tip.innerHTML = `<b>${o.code}: ${o.nameT}</b> (${Math.abs(o.lat).toFixed(2)}° ${o.lat >= 0 ? "N" : "S"}, ${o.lonE.toFixed(2)}° ${o.lonE >= 0 ? "E" : "W"})
  <div class=tm>Measured (day mean of ${o.n.toLocaleString("en-US")} one-minute values)</div>
  <table><tr><td>X north</td><td>${fmtN(o.X)} nT</td><td>Y east</td><td>${fmtN(o.Y)} nT</td></tr>
  <tr><td>Z down</td><td>${fmtN(o.Z)} nT</td><td>H level</td><td>${fmtN(o.H)} nT</td></tr>
  <tr><td>F total</td><td>${fmtN(o.F)} nT</td><td></td><td></td></tr>
  <tr><td>Dip I</td><td><b>${fmt(o.I, 2)}°</b></td><td>Decl. D</td><td><b>${fmt(o.D, 2)}°</b></td></tr></table>
  <div class=tb>IGRF-14 model at the same date: I ${fmt(c.I_igrf, 2)}°, D ${fmt(c.D_igrf, 2)}°, F ${fmtN(c.F_igrf)} nT</div>
  <div class=tg>Measured minus IGRF: I ${fmt(c.dI_igrf, 2)}°, D ${fmt(c.dD_igrf, 2)}°, F ${c.dF_igrf >= 0 ? "+" : "\u2212"}${fmtN(Math.abs(c.dF_igrf))} nT</div>
  ${V.mode === "sheet" && best.s && best.s.cx !== undefined ? `<div class=tb>Model conjugate point ${cj.lat.toFixed(1)}°, ${cj.lon.toFixed(1)}°: on the globe the needle end on that path points ${Math.abs(cj.dang_globe).toFixed(0)}° from it; on the sheet ${Math.abs(best.s.dang_sheet).toFixed(0)}° (sheet distance ${fmtN(best.s.sheet_km)} km)</div>` : ""}
  <div class=ts>Source: INTERMAGNET, ${o.nameT} observatory (${o.code}), ${o.type} one-minute data, ${o.date}, via the BGS GIN web service.</div>`;
  tip.style.display = "block";
  const tw = tip.offsetWidth, th = tip.offsetHeight;
  tip.style.left = Math.min(mx + 16, W - tw - 6) + "px"; tip.style.top = Math.max(6, Math.min(my + 16, H - th - 6)) + "px";
});
cv.addEventListener("pointerleave", () => { tip.style.display = "none"; });
cv.addEventListener("wheel", e => {
  e.preventDefault(); const k = Math.exp(-e.deltaY * 0.0015);
  if (V.mode === "globe") V.zoom = Math.max(0.3, Math.min(8, V.zoom * k)); else V.sz = Math.max(0.5, Math.min(10, V.sz * k));
  draw();
}, {passive: false});

function setGroup(name, val) {
  document.querySelectorAll(`[data-g="${name}"]`).forEach(b => b.classList.toggle("on", b.dataset.v === val));
}
const VIEWS = {def: [-50, 18, 1], north: [-80, 72, 1.15], south: [150, -70, 1.15], pac: [-175, 2, 1]};
document.querySelectorAll("button[data-g]").forEach(b => b.addEventListener("click", () => {
  const g = b.dataset.g, v = b.dataset.v;
  if (g === "mode") { V.mode = v; document.body.classList.toggle("sheetmode", v === "sheet"); }
  if (g === "view") { if (V.mode !== "globe") { V.mode = "globe"; setGroup("mode", "globe"); document.body.classList.remove("sheetmode"); } [V.lam, V.phi, V.zoom] = VIEWS[v]; }
  if (g === "field") V.field = v;
  if (g === "labels") V.labels = v;
  setGroup(g, v); draw();
}));
document.querySelectorAll("input[data-t]").forEach(b => b.addEventListener("change", () => { V[b.dataset.t] = b.checked; draw(); }));
document.getElementById("sheetreset").addEventListener("click", () => { V.sz = 1; V.spx = 0; V.spy = 0; draw(); });

// URL: #v=def|north|south|pac|sheet  &f=full|dip|off  &l=full|code|off
(() => {
  const h = new URLSearchParams(location.hash.slice(1));
  if (h.get("f")) { V.field = h.get("f"); setGroup("field", V.field); }
  if (h.get("l")) { V.labels = h.get("l"); setGroup("labels", V.labels); }
  const v = h.get("v");
  if (v === "sheet") { V.mode = "sheet"; setGroup("mode", "sheet"); document.body.classList.add("sheetmode"); }
  else if (v && VIEWS[v]) { [V.lam, V.phi, V.zoom] = VIEWS[v]; setGroup("view", v); }
})();
window.addEventListener("resize", resize);
resize();
