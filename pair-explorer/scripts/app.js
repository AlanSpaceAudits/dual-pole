(() => {
"use strict";
const J = id => JSON.parse(document.getElementById(id).textContent);
const G = J("d-gnss"), E = J("d-ev"), LANDJ = J("d-land"), PG = J("d-pgrid"), DO = J("d-doris");
const R = 6371.0, DEG = Math.PI / 180, C = 299792458, CF = C / 1.468;
const $ = s => document.querySelector(s);
const fmt = (x, n = 1) => (x == null || !isFinite(x)) ? "" : Number(x).toLocaleString("en-US", {minimumFractionDigits: n, maximumFractionDigits: n});
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const hms = s => { s = ((s % 86400) + 86400) % 86400; const h = Math.floor(s / 3600), m = Math.floor(s / 60) % 60, x = Math.floor(s % 60); return [h, m, x].map(v => String(v).padStart(2, "0")).join(":"); };
const RX = JSON.parse(document.getElementById("d-rinex").textContent), RXC = {};
async function rinexOf(code) { if (RXC[code]) return RXC[code]; const x = RX[code]; if (!x) return null;
  const b = Uint8Array.from(atob(x.z), c => c.charCodeAt(0)), txt = await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
  const ep = {}; let cur = null; for (const l of txt.split("\n")) { if (l[0] === ">") { cur = []; ep[+l.slice(13, 15) * 60 + +l.slice(16, 18)] = cur; } if (cur) cur.push(l); }
  return RXC[code] = Object.assign({ep}, x); }
let rxKey = "";
const rxTypes = rx => rx.hdr.filter(l => l.includes("SYS / # / OBS TYPES")).map(l => l.slice(7, 58).trim().split(/\s+/)).flat();
const OBSD = {C: "pseudo (m)", L: "phase (cyc)", D: "Doppler (Hz)", S: "S/N (dB-Hz)"};
function rxLabels(rx) { const ty = rxTypes(rx), pad = (s_, n) => s_.length > n ? s_.slice(0, n) : s_.padStart(n);
  const ep = "> year mo dy hr mn second    F sats";
  const codes = "Sat" + ty.map(t => pad(t, 14) + "  ").join(""), desc = "   " + ty.map(t => pad(`L${t[1]} ${OBSD[t[0]] || t}`, 14) + "LS").join("");
  return `<span class="rxh">${esc(ep)}\n${esc(codes)}\n${esc(desc)}</span>`; }
const RXLEG = `<p class="muted" style="margin:2px 0;font-size:13px">Labels above each block: epoch line = year month day hour minute second (GPS time), F = epoch flag, sats = number of satellites; one 16-character field per observation type, L = loss-of-lock flag, S = signal-strength digit.</p>`;
// parsed RINEX observation table: one row per (station, satellite), one column per observation type, LLI/SSI digits in their own columns
const OBSM = {C: "pseudorange (m)", L: "carrier phase (cycles)", D: "Doppler (Hz)", S: "signal (dB-Hz)"};
const sepNum = v => { const t = v.trim(); if (!t) return ""; const m = t.match(/^(-?)(\d+)(\.\d+)?$/); return m ? m[1] + m[2].replace(/\B(?=(\d{3})+(?!\d))/g, ",") + (m[3] || "") : t; };
function rxTable(blocks, sel, clickable) { // blocks: [{code, col, rx, ep, lines}]
  const types = [...new Set(blocks.flatMap(b => rxTypes(b.rx)))], hasL = {}, hasS = {};
  const parse = (b, l) => { const ty = rxTypes(b.rx), o = {}; ty.forEach((t, k) => { const f = l.slice(3 + 16 * k, 19 + 16 * k); o[t] = [f.slice(0, 14), f[14] || " ", f[15] || " "]; if ((f[14] || " ") !== " ") hasL[t] = 1; if ((f[15] || " ") !== " ") hasS[t] = 1; }); return o; };
  const rows = blocks.map(b => ({b, recs: b.lines.map(l => ({sv: l.slice(0, 3), o: parse(b, l)}))}));
  const hiC = (b, t) => t === "C1C" ? "c1" : t === (b.rx.kind === "D1C" ? "D1C" : "L1C") ? "d1" : "";
  const isC = t => t[0] === "C", tt = v => { const x = parseFloat(v); return isFinite(x) && v.trim() ? fmt(x / C * 1000, 5) : ""; };
  const head = `<tr><th rowspan="2" class="sv">Station</th><th rowspan="2" class="sv">Sat</th>${types.map(t => `<th class="code" colspan="${1 + !!hasL[t] + !!hasS[t]}">${t}</th>${isC(t) ? `<th class="code cmp" rowspan="1"><i>computed</i></th>` : ""}`).join("")}</tr>
  <tr>${types.map(t => `<th class="mean">${t[0] === "C" || t[0] === "L" || t[0] === "D" || t[0] === "S" ? `L${t[1]} ${OBSM[t[0]]}` : t}</th>${hasL[t] ? `<th class="fl" title="LLI: loss-of-lock indicator (blank = none)">LLI</th>` : ""}${hasS[t] ? `<th class="fl" title="SSI: signal-strength indicator, 1 (weak) to 9 (strong)">SSI</th>` : ""}${isC(t) ? `<th class="mean cmp" title="${t} / 299,792,458 m/s × 1000; computed here, not a field of the file">${t} travel time (ms)</th>` : ""}`).join("")}</tr>`;
  const body = rows.map(({b, recs}) => { const e = b.ep || ""; const Y = e.slice(2, 6), Mo = e.slice(7, 9), D = e.slice(10, 12), h = e.slice(13, 15), mi = e.slice(16, 18), sc = e.slice(19, 29).trim(), fl = e.slice(31, 32).trim(), n = e.slice(32, 35).trim();
    const gps = e ? +h * 3600 + +mi * 60 + +sc : null;
    return `<tr class="cap"><td colspan="${2 + types.length * 4}" style="color:${b.col}"><b>${b.code}</b> · ${esc(b.rx.file)} · epoch ${Y}-${Mo}-${D} ${e ? hms(gps) : "?"} GPS time (${e ? hms(gps - 18) : "?"} UTC) · flag ${esc(fl)} · ${esc(n)} satellites in the epoch${recs.length ? "" : " · no record"}</td></tr>` +
      recs.map(r => `<tr class="rec${r.sv === sel ? " sel" : ""}${clickable ? " click" : ""}" data-sv="${r.sv}" style="--sc:${b.col}"><td class="st">${b.code}</td><td class="sv">${r.sv}</td>${types.map(t => { const v = r.o[t]; const c = hiC(b, t);
        return `<td class="n ${c}">${v ? sepNum(v[0]) : ""}</td>${hasL[t] ? `<td class="fl">${v ? esc(v[1].trim()) : ""}</td>` : ""}${hasS[t] ? `<td class="fl">${v ? esc(v[2].trim()) : ""}</td>` : ""}${isC(t) ? `<td class="n cmp" data-pr="${v ? v[0].trim() : ""}">${v ? tt(v[0]) : ""}</td>` : ""}`; }).join("")}</tr>`).join(""); }).join("");
  const raw = blocks.map(b => `<span style="color:${b.col}">${b.code} · ${esc(b.rx.file)}</span>\n${b.rx.hdr.map(esc).join("\n")}\n${esc(b.ep || "")}\n${b.lines.map(esc).join("\n")}`).join("\n\n");
  return `<div class="rxwrap"><table class="rxt">${head}${body}</table></div><p class="muted" style="margin:4px 0;font-size:13px">Teal: C1C pseudorange. Gold: the Doppler column (D1C; L1C carrier phase at stations that log no Doppler). Numbers exactly as in the file, with thousands separators added. Columns marked <i>computed</i> are not in the file: travel time = pseudorange / 299,792,458 m/s × 1000.</p>
  <details class="rawx"><summary>Exact lines from the file</summary><pre class="rx">${raw}</pre></details>`; }
const bigBtn = id => `<button class="bigb" data-big="${id}">⤢ Open large</button>`;
let bigFrom = null;
function openBig(id) { const el = document.getElementById(id), ov = $("#bigview"); if (!el || bigFrom) return; bigFrom = {el, ph: document.createComment("big"), id}; el.parentNode.insertBefore(bigFrom.ph, el);
  $("#bigbody").appendChild(el); ov.style.display = "flex"; el.classList.add("inbig"); setTimeout(() => { if (id === "deriv" && S.sel) { const A = GC.A, B = GC.B; drawOneSat(A, B, S.sel); } }, 30); }
function closeBig() { if (!bigFrom) return; const {el, ph} = bigFrom; el.classList.remove("inbig"); if (ph) { ph.parentNode.insertBefore(el, ph); ph.remove(); } else el.remove(); bigFrom = null; $("#bigview").style.display = "none"; if (S.sel && GC) setTimeout(() => drawOneSat(GC.A, GC.B, S.sel), 30); }
document.addEventListener("click", e => { const b = e.target.closest(".bigb"); if (b) { e.preventDefault(); bigFrom ? closeBig() : openBig(b.dataset.big); } });
/* ---------------- "How the timing works" explainer ---------------- */
const EXS = {sv: "G12", A: "KIRI", B: "NAUR", mn: 208, k: 40}; // worked example: G12 at 03:28:00 GPS time; corrected values at 03:20:00 (both solutions + embedded lines)
async function exNumbers() { const {sv, A, B, mn, k} = EXS, ra = await rinexOf(A), rb = await rinexOf(B), ic = rxTypes(ra).indexOf("C1C"), icb = rxTypes(rb).indexOf("C1C");
  const la = (ra.ep[mn] || []).find(l => l.slice(0, 3) === sv), lb = (rb.ep[mn] || []).find(l => l.slice(0, 3) === sv);
  const PA = parseFloat(la.slice(3 + 16 * ic, 17 + 16 * ic)), PB = parseFloat(lb.slice(3 + 16 * icb, 17 + 16 * icb)), tag = mn * 60;
  const cvw = commonView(A, B, k), row = cvw.rows.find(r => r.sv === sv);
  return {sv, A, B, mn, k, ra, rb, la, lb, ep: ra.ep[mn][0], epb: rb.ep[mn][0], PA, PB, tag, ttA: PA / C, ttB: PB / C, sendA: tag - PA / C, row, cvw, a: cvw.a, b: cvw.b}; }
const exT = t => { const w = Math.floor(t), f = t - w; return hms(w) + "." + f.toFixed(8).slice(2); };
async function openExplainer() { if (bigFrom) closeBig(); const n = await exNumbers(), {sv, A, B, row} = n, p = projOf(row, A, B), o = oneSat(A, B, "G28", null), bl = sdBaseline(A, B, n.k), g = (t, d = 3) => fmt(t, d);
  const chips = (sh, y, col) => { let d = "", x = 20, v = 0; const pat = [1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 1, 0, 0, 1, 0, 1, 0, 0, 1, 1]; for (let i = 0; i < pat.length; i++) { const nv = pat[i]; d += (i ? `L${x + sh},${y - nv * 18}` : `M${x + sh},${y - nv * 18}`); x += 16; d += `L${x + sh},${y - nv * 18}`; v = nv; } return `<path d="${d}" fill="none" stroke="${col}" stroke-width="2"/>`; };
  const corr = `<svg viewBox="0 0 480 110" class="exd">${chips(0, 40, "#ffc428")}<text x="350" y="30" fill="#ffc428" font-size="12">arriving code</text>${chips(64, 90, "#5aa9ff")}<text x="350" y="80" fill="#5aa9ff" font-size="12">receiver's copy</text>
    <line x1="20" y1="100" x2="84" y2="100" stroke="#fff"/><text x="30" y="108" fill="#fff" font-size="11">shift = travel time</text></svg>`;
  const tl = (() => { const x0 = 40, sc = 300 / 0.0815, xa = x0 + n.ttA * sc, xb = x0 + n.ttB * sc; return `<svg viewBox="0 0 420 80" class="exd"><line x1="${x0}" y1="40" x2="400" y2="40" stroke="#6b7585"/><line x1="${x0}" y1="22" x2="${x0}" y2="58" stroke="#fff" stroke-width="2"/><text x="${x0}" y="16" fill="#fff" font-size="12" text-anchor="middle">${sv} sends</text>
    <line x1="${xa}" y1="28" x2="${xa}" y2="52" stroke="${COLA}" stroke-width="3"/><text x="${xa}" y="70" fill="${COLA}" font-size="12" text-anchor="end">${A} +${g(n.ttA * 1000, 3)} ms</text><line x1="${xb}" y1="28" x2="${xb}" y2="52" stroke="${COLB}" stroke-width="3"/><text x="${xb}" y="16" fill="${COLB}" font-size="12">${B} +${g(n.ttB * 1000, 3)} ms</text></svg>`; })();
  const tbl = rxTable([{code: A, col: COLA, rx: n.ra, ep: n.ep, lines: [n.la]}, {code: B, col: COLB, rx: n.rb, ep: n.epb, lines: [n.lb]}], sv, false);
  const el = document.createElement("div"); el.id = "explainer"; el.className = "ex inbig";
  el.innerHTML = `<h2>How the timing works</h2>
  <section><h3>1. What the satellite sends</h3><p>Each GPS satellite sends one continuous radio signal on 1,575.42 MHz. On it rides a repeating code (C/A code): 1,023 chips that repeat every 1 ms, a different pattern for each satellite. On top of the code is the navigation message at 50 bits per second. Every 6 s it carries the satellite's time stamp (time of week), its clock correction and its orbit. The time stamp keeps advancing, so every moment of the signal carries a later time.</p></section>
  <section><h3>2. What the receiver does</h3><p>The receiver makes its own copy of the code from its own clock and slides it until it lines up with the arriving code. It reads the time stamp from the message. That gives the send time (by the satellite clock) and the receive time (by the receiver clock).</p>${corr}</section>
  <section><h3>3. What the file stores</h3><p>Every 30 s the receiver writes one row per satellite. Pseudorange = c × (receive time − send time), in metres. The epoch line is the receive time.</p>
  <p><b>${sv} at ${A}, epoch ${hms(n.tag)} GPS time (${hms(n.tag - 18)} UTC):</b> C1C = <b>${g(n.PA)} m</b> → travel time = ${g(n.PA)} / 299,792,458 = <b>${g(n.ttA * 1000, 5)} ms</b> → sent at <b>${exT(n.sendA)}</b> by the satellite clock (${exT(n.sendA - 18)} UTC).</p>${tbl}</section>
  <section><h3>4. Why "pseudo"</h3><p>Both clocks have errors. The satellite's clock error is broadcast in its message and corrected (for ${sv} at ${hms(n.k * 300)}: c·dt<sub>s</sub> = ${g(row.ra[4])} m). The receiver's clock error is solved together with the position from 4 or more satellites (at ${hms(n.k * 300)}: ${A} ${g(n.a.clk)} m, ${B} ${g(n.b.clk)} m).</p></section>
  <section><h3>5. Two stations, one satellite</h3><p>Same satellite, same time stamp: ${A} C1C ${g(n.PA)} m (${g(n.ttA * 1000, 5)} ms), ${B} C1C ${g(n.PB)} m (${g(n.ttB * 1000, 5)} ms). Raw difference ${g(n.PA - n.PB, 1)} m (${g((n.PA - n.PB) / C * 1000, 5)} ms) at ${hms(n.tag)} GPS time.</p>
  <p>Each pseudorange is first corrected for its own receiver clock; the satellite clock error is the same in both and drops out. At ${hms(n.k * 300)} GPS time (${hms(n.k * 300 - 18)} UTC), with both station solutions: r<sub>${A}</sub> = ${g(row.rA)} m, r<sub>${B}</sub> = ${g(row.rB)} m, Δr = <b>${g(row.dr)} m</b>; from the orbit and the surveyed positions Δr = ${g(row.pr)} m; difference ${g(row.res)} m.</p>${tl}</section>
  <section><h3>6. Why one Δr is not 699.7 km</h3>${projHTML(row, A, B).replace(/^<p class="st">[^<]*<\/p>/, "")}<p>All ${bl.n} shared satellites at ${hms(n.k * 300)} together give the full distance: <b>${g(bl.len / 1000)} km</b>. One satellite over its pass gives it too: G28 alone <b>${g(o.len / 1000)} km ± ${g(o.sig, 1)} m</b>. Step by step: select a shared satellite on the map and open "How this baseline was derived".</p></section>
  <section><h3>7. Doppler in one line</h3><p>Doppler is the rate of change of the same distance: zero when the satellite is closest to the station. <a href="#" id="exdop">Open the Doppler view →</a></p></section>
  ${(() => { const r = RC["KIRI_G29_1"]; return `<section><h3>8. Distance change from Doppler alone</h3><p>Range rate from the measured Doppler: ṙ = −(c / 1575.42 MHz) × D1C. Distance change: Δr(t) = ∫ ṙ dt, set to zero at the closest approach. No orbit, no coordinates, no model.</p>
  <p>G29 at KIRI, ${hms(r.t1)}–${hms(r.t2)} GPS time: the distance shrank <b>${fmt(r.shrank / 1000, 1)} km</b> to the closest approach (pseudorange: ${fmt(r.p_shrank / 1000, 1)} km) and grew <b>${fmt(r.grew / 1000, 1)} km</b> after it (pseudorange: ${fmt(r.p_grew / 1000, 1)} km); largest difference ${fmt(r.maxdiff, 0)} m with both set to zero at the closest approach${(() => { const g = PS.find(q => q.st === "KIRI" && q.sv === "G29" && q.p === 1); return g && g.rc && g.rc.mf != null ? `, ${fmt(g.rc.mf, 0)} m with both set to zero at the first point` : ""; })()}.</p>
  <p>The frequency gives how much the distance changed; the travel time (pseudorange) gives how far: ${fmt(r.p_tca / 1000, 0)} km at the closest approach. Both are measured.</p></section>`; })()}`;
  $("#bigbody").appendChild(el); bigFrom = {el, ph: null, id: "explainer"}; $("#bigview").style.display = "flex";
  $("#exdop").onclick = e => { e.preventDefault(); closeBig(); setDop(true); }; return n; }
async function exCheck() { const n = await exNumbers(), ok = Math.abs(n.PA - 23986314.991) < 1e-6 && fmt(n.ttA * 1000, 5) === "80.00973" && exT(n.sendA) === "03:27:59.91999027" && Math.abs(n.PB - 24427032.103) < 1e-6 && fmt(n.ttB * 1000, 5) === "81.47981";
  SELF.push(["explainer numbers match the data (G12 KIRI/NAUR 03:28)", ok, `${fmt(n.PA, 3)} m → ${fmt(n.ttA * 1000, 5)} ms, sent ${exT(n.sendA)}; NAUR ${fmt(n.PB, 3)} m → ${fmt(n.ttB * 1000, 5)} ms`]); showSelf(); }
async function rinexBox() { const el = $("#rinex"); if (!el || !GC) return; const mn = S.devMin != null ? S.devMin : Math.floor(S.T / 240) * 4, key = [GC.A, GC.B, mn, S.sel].join();
  if (key === rxKey) return; rxKey = key; const blocks = [];
  for (const [code, col] of [[GC.A, COLA], [GC.B, COLB]]) { const r = await rinexOf(code); if (!r) continue; const L = r.ep[mn] || []; blocks.push({code, col, rx: r, ep: L[0] || "", lines: L.slice(1)}); }
  if (rxKey !== key) return; el.innerHTML = rxTable(blocks, S.sel, true); $("#rxt").textContent = `${hms(mn * 60)} GPS time epoch (${hms(mn * 60 - 18)} UTC; every 4 min embedded)`;
  el.querySelectorAll("tr.rec").forEach(s => s.onclick = () => { S.sel = s.dataset.sv; dirty = true; renderPanel(); });
  if (S.devMin != null) { const f = el.querySelector("tr.rec.sel"); if (f) { const w = f.closest(".rxwrap"); w.scrollTop = f.offsetTop - 60; } } }
const sod = s => { const [h, m, x] = s.split(":"); return +h * 3600 + +m * 60 + +x; };
const MAPS = [["globe", "Globe"], ["disc", "Flat disc"], ["dualpole", "Dual-pole"], ["presenter", "Presenter's map"]];
const MAPNOTE = {globe: "Sphere, R = 6,371 km, seen from space. Drag to turn, wheel to zoom.",
  disc: "Flat disc: azimuthal equidistant about the North Pole. Distances from the North Pole are true; the South Pole is the rim.",
  dualpole: "Dual-pole: azimuthal equidistant about 0°, 0°. The point 0°, 180° becomes the whole rim.",
  presenter: "The presenter's map: his drawn rings and meridians every 15°, digitised, at the map's own scale."};
const EVS = [["gps", "GPS signals"], ["doris", "DORIS sat"], ["survey", "Survey"], ["ping", "Ping / route"], ["cable", "Cable"], ["flight", "Flight"]];
const PRESETS = [["Tarawa, Kiribati", "Nauru"], ["Tarawa, Kiribati", "Funafuti, Tuvalu"], ["Nauru", "Majuro, Marshall Islands"], ["Auckland, New Zealand", "Tarawa, Kiribati"], ["Guam", "Nauru"]];
const PL = E.places, PIDX = Object.fromEntries(PL.map((p, i) => [p.name, i]));
const COLA = "#ffc428", COLB = "#5fb0ff";

/* ---------------- land ---------------- */
const LAND = LANDJ.rings.map(([ni, e]) => { const pts = []; let x = e[0], y = e[1]; pts.push([y / 1000, x / 1000]);
  for (let i = 2; i < e.length; i += 2) { x += e[i]; y += e[i + 1]; pts.push([y / 1000, x / 1000]); }
  let la = 0, lo = 0, mx = 0; for (const p of pts) { la += p[0]; lo += p[1]; } la /= pts.length; lo /= pts.length;
  for (const p of pts) mx = Math.max(mx, Math.abs(p[0] - la) + Math.abs(p[1] - lo));
  return {name: LANDJ.names[ni], pts, c: [la, lo], r: mx, scr: null}; });

/* ---------------- projections ---------------- */
const view = {proj: "globe", prev: null, morph: 1, t0: 0, lam0: 170, phi0: 2, zoom: {globe: 1, disc: 1, dualpole: 1, presenter: 1}, pan: {globe: [0, 0], disc: [0, 0], dualpole: [0, 0], presenter: [0, 0]}};
const ext = {globe: R * 1.05, disc: Math.PI * R * 1.02, dualpole: Math.PI * R * 1.02, presenter: 0};
(() => { let m = 0; for (const A of [PG.x, PG.y]) for (const r of A) for (const v of r) m = Math.max(m, Math.abs(v)); ext.presenter = m * 1.02; })();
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
function projKm(p, lat, lon) {
  const la = lat * DEG, lo = lon * DEG;
  if (p === "globe") { const l0 = view.lam0 * DEG, f0 = view.phi0 * DEG, dl = lo - l0;
    const cosc = Math.sin(f0) * Math.sin(la) + Math.cos(f0) * Math.cos(la) * Math.cos(dl);
    return [R * Math.cos(la) * Math.sin(dl), R * (Math.cos(f0) * Math.sin(la) - Math.sin(f0) * Math.cos(la) * Math.cos(dl)), cosc > 0]; }
  if (p === "disc") { const rho = R * (Math.PI / 2 - la); return [rho * Math.sin(lo), -rho * Math.cos(lo), true]; }
  if (p === "dualpole") { const c = Math.acos(Math.max(-1, Math.min(1, Math.cos(la) * Math.cos(lo)))), k = c > 1e-9 ? c / Math.sin(c) : 1;
    return [R * k * Math.cos(la) * Math.sin(lo), R * k * Math.sin(la), c < Math.PI - 1e-6]; }
  const q = presKm(lat, lon); return [q[0], q[1], true];
}
const gcKm = (a, b) => { const f1 = a[0] * DEG, f2 = b[0] * DEG; return R * Math.acos(Math.max(-1, Math.min(1, Math.sin(f1) * Math.sin(f2) + Math.cos(f1) * Math.cos(f2) * Math.cos((b[1] - a[1]) * DEG)))); };
const flatKm = (p, a, b) => { const A = projKm(p, a[0], a[1]), B = projKm(p, b[0], b[1]); return Math.hypot(A[0] - B[0], A[1] - B[1]); };
const dist = (p, a, b) => p === "globe" ? gcKm(a, b) : flatKm(p, a, b);
const pathKm = (p, pts) => { let d = 0; for (let i = 1; i < pts.length; i++) d += dist(p, pts[i - 1], pts[i]); return d; };
let W = 800, H = 600, DPR = 1;
const scaleOf = p => Math.min(W, H) * (p === "globe" ? 0.46 : 0.43) / ext[p] * view.zoom[p];
function scr1(p, lat, lon) { const q = projKm(p, lat, lon), s = scaleOf(p), pan = view.pan[p]; return [W / 2 + pan[0] + q[0] * s, H / 2 + pan[1] - q[1] * s, q[2]]; }
function scr3(X, Y, Z) { // Earth-fixed km on the globe view
  const l0 = view.lam0 * DEG, f0 = view.phi0 * DEG, sl = Math.sin(l0), cl = Math.cos(l0), sf = Math.sin(f0), cf = Math.cos(f0);
  const x = -sl * X + cl * Y, y = -sf * cl * X - sf * sl * Y + cf * Z, d = cf * cl * X + cf * sl * Y + sf * Z;
  const s = scaleOf("globe"), pan = view.pan.globe; return [W / 2 + pan[0] + x * s, H / 2 + pan[1] - y * s, d > 0 || x * x + y * y > R * R];
}
const ease = t => t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
function mix(a, b) { const t = ease(view.morph); return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, t < .5 ? a[2] : b[2]]; }
function scr(lat, lon) { return view.morph >= 1 || !view.prev ? scr1(view.proj, lat, lon) : mix(scr1(view.prev, lat, lon), scr1(view.proj, lat, lon)); }
// a point above the ground: globe at its height, flat maps at the point below it
function scrUp(xyz, ll) { const one = p => p === "globe" ? scr3(xyz[0], xyz[1], xyz[2]) : scr1(p, ll[0], ll[1]);
  return view.morph >= 1 || !view.prev ? one(view.proj) : mix(one(view.prev), one(view.proj)); }
const flatNow = () => view.proj !== "globe";

/* ---------------- canvas ---------------- */
const cv = $("#map"), ctx = cv.getContext("2d");
const landCv = document.createElement("canvas"), lctx = landCv.getContext("2d");
let landKey = "";
function resize() { const r = cv.getBoundingClientRect(); DPR = window.devicePixelRatio || 1; W = r.width; H = r.height;
  for (const c of [cv, landCv]) { c.width = W * DPR; c.height = H * DPR; } ctx.setTransform(DPR, 0, 0, DPR, 0, 0); lctx.setTransform(DPR, 0, 0, DPR, 0, 0); landKey = ""; }
window.addEventListener("resize", () => { resize(); dirty = true; });
function path(c, pts, style, opts = {}) {
  c.beginPath(); let pen = false, prev = null; const tearPx = Math.max(W, H) * 0.12, tears = [];
  for (const g of pts) { const s = scr(g[0], g[1]);
    if (!s[2]) { pen = false; prev = null; continue; }
    if (prev && !opts.noTear && Math.hypot(s[0] - prev[0], s[1] - prev[1]) > tearPx) { tears.push([prev, s]); pen = false; }
    if (pen) c.lineTo(s[0], s[1]); else { c.moveTo(s[0], s[1]); pen = true; } prev = s; }
  Object.assign(c, style); c.stroke(); return tears;
}
function gc(a, b, n = 48) { const v = p => [Math.cos(p[0] * DEG) * Math.cos(p[1] * DEG), Math.cos(p[0] * DEG) * Math.sin(p[1] * DEG), Math.sin(p[0] * DEG)];
  const A = v(a), B = v(b), w = Math.acos(Math.max(-1, Math.min(1, A[0] * B[0] + A[1] * B[1] + A[2] * B[2]))), out = [];
  for (let i = 0; i <= n; i++) { const t = i / n, s1 = w > 1e-9 ? Math.sin((1 - t) * w) / Math.sin(w) : 1 - t, s2 = w > 1e-9 ? Math.sin(t * w) / Math.sin(w) : t;
    const x = s1 * A[0] + s2 * B[0], y = s1 * A[1] + s2 * B[1], z = s1 * A[2] + s2 * B[2]; out.push([Math.atan2(z, Math.hypot(x, y)) / DEG, Math.atan2(y, x) / DEG]); }
  return out; }
// the line between two places as each map draws it: great circle on the globe, straight on a flat sheet
function pairLine(c, a, b, style) { if (flatNow() && view.morph >= 1) { const p = scr(a[0], a[1]), q = scr(b[0], b[1]); c.beginPath(); c.moveTo(p[0], p[1]); c.lineTo(q[0], q[1]); Object.assign(c, style); c.stroke(); }
  else path(c, gc(a, b), style); }
function drawLand() {
  const key = [view.proj, view.prev, view.morph, view.lam0, view.phi0, view.zoom[view.proj], view.pan[view.proj], W, H].join();
  if (key === landKey) return; landKey = key;
  const c = lctx; c.clearRect(0, 0, W, H);
  if (view.proj === "globe" && view.morph >= 1) { const s = scaleOf("globe"), pan = view.pan.globe; c.fillStyle = "#0c1a2c"; c.beginPath(); c.arc(W / 2 + pan[0], H / 2 + pan[1], R * s, 0, 7); c.fill(); }
  // graticule every 15 degrees
  c.lineWidth = 1; c.strokeStyle = "rgba(90,120,160,.22)";
  for (let la = -75; la <= 75; la += 15) { const pts = []; for (let lo = -180; lo <= 180; lo += 2) pts.push([la, lo]); path(c, pts, {strokeStyle: la === 0 ? "rgba(255,110,110,.45)" : "rgba(90,120,160,.22)"}); }
  for (let lo = -180; lo < 180; lo += 15) { const pts = []; for (let la = -89; la <= 89; la += 2) pts.push([la, lo]); path(c, pts, {strokeStyle: "rgba(90,120,160,.22)"}); }
  const tearPx = Math.max(W, H) * 0.12;
  c.fillStyle = "#2b4a3a"; c.strokeStyle = "#5f9a78"; c.lineWidth = .8;
  for (const L of LAND) { L.scr = null;
    const q = scr(L.c[0], L.c[1]); if (!q[2] && L.r < 5) continue;
    if (q[0] < -W || q[0] > 2 * W || q[1] < -H || q[1] > 2 * H) continue;
    const S = []; let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9, ok = true, prev = null;
    for (const g of L.pts) { const s = scr(g[0], g[1]); if (!s[2]) { ok = false; break; } if (prev && Math.hypot(s[0] - prev[0], s[1] - prev[1]) > tearPx) { ok = false; break; } prev = s;
      S.push(s[0], s[1]); x0 = Math.min(x0, s[0]); x1 = Math.max(x1, s[0]); y0 = Math.min(y0, s[1]); y1 = Math.max(y1, s[1]); }
    if (!ok) { // ring crosses the globe's edge or a tear of the sheet: outline only where it is drawable
      path(c, L.pts, {strokeStyle: "#5f9a78", lineWidth: .8}); c.fillStyle = "#2b4a3a"; continue; }
    if (x1 < 0 || x0 > W || y1 < 0 || y0 > H) continue;
    L.scr = {S, bb: [x0, y0, x1, y1]};
    if (x1 - x0 < 2.5 && y1 - y0 < 2.5) { c.fillStyle = "#7fc79c"; c.fillRect((x0 + x1) / 2 - 1.2, (y0 + y1) / 2 - 1.2, 2.4, 2.4); c.fillStyle = "#2b4a3a"; continue; }
    c.beginPath(); c.moveTo(S[0], S[1]); for (let i = 2; i < S.length; i += 2) c.lineTo(S[i], S[i + 1]); c.closePath(); c.fill(); c.stroke(); }
}
function landAt(x, y) { let best = null, ba = 1e18;
  for (const L of LAND) { const s = L.scr; if (!s) continue; const [x0, y0, x1, y1] = s.bb;
    const small = x1 - x0 < 8 && y1 - y0 < 8, cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
    if (small) { const d = Math.hypot(x - cx, y - cy); if (d < 7 && d < ba) { best = L; ba = d; } continue; }
    if (x < x0 || x > x1 || y < y0 || y > y1) continue;
    const S = s.S; let inn = false; for (let i = 0, j = S.length - 2; i < S.length; j = i, i += 2) { const yi = S[i + 1], yj = S[j + 1]; if ((yi > y) !== (yj > y) && x < (S[j] - S[i]) * (y - yi) / (yj - yi) + S[i]) inn = !inn; }
    const area = (x1 - x0) * (y1 - y0) + 100; if (inn && area < ba) { best = L; ba = area; } }
  return best; }

/* ---------------- GPS ---------------- */
const SV = Object.keys(G.sats).sort(), LAM1 = C / G.f1;
function satXYZ(sv, t) { const a = G.sats[sv]; let m = Math.floor(t / 60); m = Math.max(0, Math.min(1439, m)); const f = t / 60 - m, i = m * 3;
  const A = [a[i], a[i + 1], a[i + 2]], B = [a[i + 3], a[i + 4], a[i + 5]], P = [0, 1, 2].map(k => A[k] + (B[k] - A[k]) * f);
  const r = Math.hypot(...A) + (Math.hypot(...B) - Math.hypot(...A)) * f, n = Math.hypot(...P); return P.map(v => v * r / n); }
function geod(p) { const a = 6378.137, e2 = 0.00669437999014, pr = Math.hypot(p[0], p[1]); let la = Math.atan2(p[2], pr);
  for (let k = 0; k < 5; k++) { const N = a / Math.sqrt(1 - e2 * Math.sin(la) ** 2); la = Math.atan2(p[2] + e2 * N * Math.sin(la), pr); }
  return [la / DEG, Math.atan2(p[1], p[0]) / DEG]; }
const subAt = (sv, t) => geod(satXYZ(sv, t));
const dopAt = (code, sv, t) => { const d = G.dop[code] && G.dop[code][sv]; if (!d) return null; const m = Math.floor(t / 60), f = t / 60 - m, a = d[m], b = d[Math.min(1439, m + 1)];
  if (a == null) return null; return b == null ? a : a + (b - a) * f; };
const STX = code => G.stations[code].xyz.map(v => v / 1000);
// one station-to-satellite link at the solution epoch: measured range (pseudorange with both clocks removed) against the length the map draws
// (globe: straight 3D distance; flat maps: sqrt(sheet distance to the point below the satellite^2 + computed height^2))
function linkEval(code, sv, p, T) { const e = G.spp[code][Math.floor(T / 300)]; if (!e) return null; const r = e.s.find(q => q[0] === sv); if (!r) return null;
  const meas = (r[3] + r[4] - e.clk) / 1000, S = [r[7] / 1000, r[8] / 1000, r[9] / 1000], X = STX(code); let drawn;
  if (p === "globe") drawn = Math.hypot(S[0] - X[0], S[1] - X[1], S[2] - X[2]);
  else { const h = Math.hypot(...S) - R, d = flatKm(p, ptS(code), geod(S)); drawn = Math.hypot(d, h); }
  return {meas, drawn, off: drawn - meas, ok: Math.abs(drawn - meas) <= 1}; }
// per satellite: does each map keep one speed over every segment of 30 min or less (within 10 % of that satellite's median)
const SEGS = G.segs.map(([sv, a, b, ta, tb, dt, sig, fa, fb]) => { const t0 = sod(ta), t1 = t0 + dt, trk = [fa];
  for (let t = Math.ceil(t0 / 30) * 30 + 30; t < t1; t += 30) trk.push(subAt(sv, t)); trk.push(fb); return {sv, a, b, t0, t1, dt, sig, fa, fb, trk, long: dt > 1800}; });
const SATFIT = {};
for (const [p] of MAPS) { const by = {};
  for (const s of SEGS) if (!s.long) (by[s.sv] = by[s.sv] || []).push(pathKm(p, s.trk) / s.dt);
  for (const sv in by) { const v = by[sv].sort((x, y) => x - y), med = v[v.length >> 1], n = v.length;
    (SATFIT[sv] = SATFIT[sv] || {})[p] = {n, med, min: v[0], max: v[n - 1], fit: n < 4 ? null : v.every(x => Math.abs(x / med - 1) <= 0.10)}; } }

/* ---------------- common view: satellites recorded by both stations ---------------- */
const SHPAL = ["255,99,132", "54,215,183", "255,159,64", "153,102,255", "75,192,255", "255,205,86", "201,203,207", "255,120,220", "120,220,90", "255,140,110", "130,160,255", "230,230,120", "100,240,240", "240,170,255"];
const FEAT = new Set(["G06", "G09", "G28", "G29"]); const star = sv => FEAT.has(sv) ? "★" : "";
// per epoch: every satellite in both stations' solutions; ranges with each station's clocks removed, orbit (globe) prediction, each map's need
function commonView(A, B, k) { const a = G.spp[A][k], b = G.spp[B][k]; if (!a || !b) return null; const XA = G.stations[A].xyz, XB = G.stations[B].xyz, rows = [];
  for (const ra of a.s) { const rb = b.s.find(q => q[0] === ra[0]); if (!rb) continue;
    const mA = ra[3] + ra[4] - a.clk, mB = rb[3] + rb[4] - b.clk, d3 = (r, X) => Math.hypot(r[7] - X[0], r[8] - X[1], r[9] - X[2]);
    const pr = d3(ra, XA) - d3(rb, XB), dr = mA - mB, need = {};
    for (const p of ["disc", "dualpole", "presenter"]) { const x = linkEval(A, ra[0], p, k * 300), y = linkEval(B, ra[0], p, k * 300); need[p] = (x.drawn - y.drawn) * 1000; }
    rows.push({sv: ra[0], rA: mA, rB: mB, dr, pr, res: dr - pr, need, ra, rb}); }
  rows.sort((p, q) => p.sv < q.sv ? -1 : 1); rows.forEach((r, i) => r.col = SHPAL[i % SHPAL.length]); return {rows, a, b}; }
// independent baseline from the shared satellites only: single differences SD_i = (P_IF + c dt_s) at A minus the same at B; the satellite clock cancels.
// Model SD_i = |S_i(A) - X_A| - |S_i(B) - X_B| + d, with X_B fixed (B's surveyed position) and unknowns X_A (3) and d (receiver clock difference). Start X_A = X_B.
function sdBaseline(A, B, k) { const cvw = commonView(A, B, k); if (!cvw || cvw.rows.length < 5) return null; const XB = G.stations[B].xyz; let X = XB.slice(), d = 0; const steps = [];
  const iters = [];
  for (let it = 0; it < 10; it++) { const Hm = [], y = [];
    for (const r of cvw.rows) { const SA = r.ra.slice(7), SB = r.rb.slice(7), rA = Math.hypot(SA[0] - X[0], SA[1] - X[1], SA[2] - X[2]), rB = Math.hypot(SB[0] - XB[0], SB[1] - XB[1], SB[2] - XB[2]);
      const sd = (r.ra[3] + r.ra[4]) - (r.rb[3] + r.rb[4]); Hm.push([(X[0] - SA[0]) / rA, (X[1] - SA[1]) / rA, (X[2] - SA[2]) / rA, 1]); y.push(sd - (rA - rB + d)); }
    const dx = lsq(Hm, y); X = X.map((v, i) => v + dx[i]); d += dx[3]; steps.push(Math.hypot(dx[0], dx[1], dx[2])); iters.push(dx); if (steps[steps.length - 1] < 1e-3) break; }
  const rows = cvw.rows.map(r => { const SA = r.ra.slice(7), SB = r.rb.slice(7), rA = Math.hypot(SA[0] - X[0], SA[1] - X[1], SA[2] - X[2]), rB = Math.hypot(SB[0] - XB[0], SB[1] - XB[1], SB[2] - XB[2]), sd = (r.ra[3] + r.ra[4]) - (r.rb[3] + r.rb[4]);
    return {sv: r.sv, sd, u: [(X[0] - SA[0]) / rA, (X[1] - SA[1]) / rA, (X[2] - SA[2]) / rA], post: sd - (rA - rB + d)}; });
  return {n: cvw.rows.length, X, d, steps, iters, rows, len: Math.hypot(X[0] - XB[0], X[1] - XB[1], X[2] - XB[2]), ref: Math.hypot(...G.stations[A].xyz.map((v, i) => v - XB[i]))}; }
function lsq(Hm, y) { const n = Hm[0].length, N = Array.from({length: n}, () => new Array(n + 1).fill(0));
  Hm.forEach((h, r) => { for (let i = 0; i < n; i++) { for (let j = 0; j < n; j++) N[i][j] += h[i] * h[j]; N[i][n] += h[i] * y[r]; } });
  for (let i = 0; i < n; i++) { let p = i; for (let r = i + 1; r < n; r++) if (Math.abs(N[r][i]) > Math.abs(N[p][i])) p = r; [N[i], N[p]] = [N[p], N[i]];
    for (let r = 0; r < n; r++) if (r !== i) { const f = N[r][i] / N[i][i]; for (let c = i; c <= n; c++) N[r][c] -= f * N[i][c]; } }
  return N.map((r, i) => r[n] / r[i]); }
let SDDAY = null; // baseline every 5 min, computed once per pair
/* ---------------- state ---------------- */
const S = {a: PIDX["Tarawa, Kiribati"], b: PIDX["Nauru"], ev: "gps", T: 6 * 3600, playing: true, speed: 60, sel: null, hover: null, labels: true};
let dirty = true, lastFrame = 0;
const pairKey = () => `${Math.min(S.a, S.b)}-${Math.max(S.a, S.b)}`;
const EVP = () => E.ev[pairKey()] || {};
const stationsOf = i => PL[i].tags.filter(t => t.startsWith("GNSS ")).map(t => t.slice(5)).filter(c => G.stations[c]);
const beaconsOf = i => PL[i].tags.filter(t => t.startsWith("DORIS ")).map(t => t.slice(6));
const ptOf = i => [PL[i].lat, PL[i].lon];
function gpsCtx() { const A = stationsOf(S.a)[0], B = stationsOf(S.b)[0]; if (!A || !B) return null;
  const pairs = G.pairs.filter(p => (p[1] === A && p[2] === B) || (p[1] === B && p[2] === A)).map(([sv, a, b, dm, dp, rs, sg]) => a === A ? {sv, dm, dp, rs, sg} : {sv, dm: -dm, dp: -dp, rs: -rs, sg});
  const tA = G.tca.filter(r => r.st === A), tB = G.tca.filter(r => r.st === B);
  return {A, B, pairs, tA, tB, svs: [...new Set(pairs.map(p => p.sv))].sort()}; }
let GC = null;

/* ---------------- verdicts per evidence ---------------- */
const SR = E.flown_rule;
const tile = (fit, big, d) => ({fit, big, d});
function verdicts() {
  const ev = EVP()[S.ev], out = {}, a = ptOf(S.a), b = ptOf(S.b);
  if (S.ev === "gps") { if (!GC) return null;
    for (const [p] of MAPS) { const r = GC.svs.map(sv => SATFIT[sv] && SATFIT[sv][p]).filter(x => x && x.fit != null); const k = r.filter(x => x.fit).length;
      out[p] = tile(r.length ? k === r.length : null, `${k} / ${r.length}`, `satellites keep one speed; stations ${fmt(dist(p, ptS(GC.A), ptS(GC.B)), 0)} km apart`); }
    return out; }
  if (!ev) return null;
  if (S.ev === "survey") { const x = ev[0]; for (const [p] of MAPS) { const d = dist(p, x.pa, x.pb), dev = (d / x.geod - 1) * 100;
    out[p] = tile(Math.abs(dev) <= 1, `${fmt(d, 0)} km`, `${dev >= 0 ? "+" : ""}${fmt(dev, 1)}% from the measured ${fmt(x.geod, 1)} km`); } }
  if (S.ev === "ping") for (const [p] of MAPS) { let worst = null, ok = true;
    for (const x of ev) { const d = dist(p, x.pa, x.pb), need = 2 * d / (x.sat ? C : CF) * 1e6; if (need > x.rtt) ok = false; if (!worst || need / x.rtt > worst.r) worst = {r: need / x.rtt, need, x, d}; }
    out[p] = tile(ok, `${fmt(worst.need, 1)} ms`, `needed for ${fmt(worst.d, 0)} km; measured ${fmt(worst.x.rtt, 1)} ms`); }
  if (S.ev === "cable") for (const [p] of MAPS) { let ok = true, w = null;
    for (const x of ev) { const d = dist(p, x.pa, x.pb); if (d > x.len) ok = false; if (!w || d / x.len > w.r) w = {r: d / x.len, d, x}; }
    out[p] = tile(ok, `${fmt(w.d, 0)} km`, `the whole cable is ${fmt(w.x.len, 0)} km`); }
  if (S.ev === "flight") for (const [p] of MAPS) { let ok = true, w = null;
    for (const x of ev) { let v, f;
      if (x.kind === "scheduled") { v = dist(p, x.pa, x.pb) / (x.block / 60); f = v <= 1200; }
      else { v = pathKm(p, x.pts) / (x.air / 60); f = v >= SR.min_flight_median_kmh && v <= SR.p99_kmh; }
      if (!f) ok = false; if (!w || Math.abs(v - 900) > Math.abs(w.v - 900)) w = {v, x}; }
    out[p] = tile(ok, `${fmt(w.v, 0)} km/h`, `speed needed (${w.x.kind === "scheduled" ? "scheduled block time" : "flown, ADS-B"})`); }
  if (S.ev === "doris") for (const [p] of MAPS) { const f = ev.map(x => x.fit[p]).filter(v => v != null), x = ev[0];
    out[p] = tile(f.length ? f.every(Boolean) : null, `${fmt(x.kms[p], 2)} km/s`, `${x.a} to ${x.b}; lap of ${x.nlap} segments ${f.length ? (f.every(Boolean) ? "keeps one speed" : "does not keep one speed") : "too short to test"}`); }
  return out;
}
const ptS = code => [G.stations[code].lat, G.stations[code].lon];

/* ---------------- drawing ---------------- */
let hits = [], placed = [], cap = "", lastCap = null;
function free(x, y, w, h) { for (const r of placed) if (x < r[0] + r[2] && x + w > r[0] && y < r[1] + r[3] && y + h > r[1]) return false; return true; }
function marker(c, p, col, label, below) { if (!p[2]) return; c.fillStyle = col; c.strokeStyle = "#000"; c.lineWidth = 2; c.beginPath(); c.arc(p[0], p[1], 7, 0, 7); c.fill(); c.stroke();
  c.font = "bold 15px system-ui"; const w = c.measureText(label).width, x = p[0] + 11 + w > W - 6 ? p[0] - 11 - w : p[0] + 11; if (p[1] > H - 70) below = false; if (p[1] < 40) below = true; text(c, label, x, p[1] + (below ? 20 : -10), col, "bold 15px system-ui"); placed.push([x, p[1] + (below ? 6 : -24), w, 18]); }
function text(c, s, x, y, col, font = "14px system-ui") { c.font = font; const w = c.measureText(s).width; if (x + w > W - 6) x = Math.max(6, W - 6 - w); if (x < 6) x = 6; c.lineWidth = 3.5; c.strokeStyle = "rgba(0,0,0,.85)"; c.strokeText(s, x, y); c.fillStyle = col; c.fillText(s, x, y); }
function draw(now) {
  drawLand(); ctx.clearRect(0, 0, W, H); ctx.drawImage(landCv, 0, 0, W, H);
  if (S.hover && S.hover.scr) { const s = S.hover.scr.S; ctx.beginPath(); ctx.moveTo(s[0], s[1]); for (let i = 2; i < s.length; i += 2) ctx.lineTo(s[i], s[i + 1]); ctx.closePath();
    ctx.fillStyle = "rgba(255,230,140,.55)"; ctx.fill(); ctx.strokeStyle = "#ffe68c"; ctx.lineWidth = 2; ctx.stroke(); }
  hits = []; placed = []; cap = ""; for (const el of [$("#maplegend"), $("#mapcap")]) if (el.offsetWidth) placed.push([el.offsetLeft, el.offsetTop, el.offsetWidth, el.offsetHeight]); const a = ptOf(S.a), b = ptOf(S.b);
  if (S.ev === "gps" && GC) drawGPS(now); else if (S.ev === "doris" && EVP().doris) drawDORIS(now); else drawStatic();
  const pa = S.ev === "gps" && GC ? scrUp(STX(GC.A), ptS(GC.A)) : scr(a[0], a[1]), pb = S.ev === "gps" && GC ? scrUp(STX(GC.B), ptS(GC.B)) : scr(b[0], b[1]);
  marker(ctx, pa, COLA, PL[S.a].name + (S.ev === "gps" && GC ? ` (${GC.A})` : ""), pa[1] > pb[1]); marker(ctx, pb, COLB, PL[S.b].name + (S.ev === "gps" && GC ? ` (${GC.B})` : ""), pb[1] >= pa[1]);
  $("#maplegend").textContent = MAPNOTE[view.proj]; if (cap !== lastCap) { $("#mapcap").innerHTML = cap; $("#mapcap").style.display = cap ? "" : "none"; lastCap = cap; }
}
function drawStatic() { const ev = EVP()[S.ev] || [], a = ptOf(S.a), b = ptOf(S.b);
  const st = {strokeStyle: "#ffffff", lineWidth: 2.4, globalAlpha: 1};
  if (S.ev === "flight") { for (const x of ev) { if (x.kind === "flown") { const t = path(ctx, x.pts, {strokeStyle: "#ffd166", lineWidth: 2.2}); ctx.setLineDash([5, 5]); for (const [p, q] of t) { ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]); ctx.strokeStyle = "#ff5a5a"; ctx.stroke(); } ctx.setLineDash([]); }
    else pairLine(ctx, x.pa, x.pb, {strokeStyle: "#5aa9ff", lineWidth: 2.4}); } }
  else if (S.ev === "ping") { ctx.setLineDash([7, 6]); for (const x of ev) pairLine(ctx, x.pa, x.pb, {strokeStyle: "#4fd18b", lineWidth: 2}); ctx.setLineDash([]); }
  else if (S.ev === "cable") { for (const x of ev) pairLine(ctx, x.pa, x.pb, {strokeStyle: "#ff9f43", lineWidth: 2.6}); }
  else if (S.ev === "survey") { pairLine(ctx, ev[0] ? ev[0].pa : a, ev[0] ? ev[0].pb : b, st); }
  else pairLine(ctx, a, b, {strokeStyle: "rgba(255,255,255,.5)", lineWidth: 1.5});
  if (ev.length || S.ev === "survey") { const p = scr(a[0], a[1]), q = scr(b[0], b[1]); if (p[2] && q[2]) {
    const d = dist(view.proj, a, b); text(ctx, `${fmt(d, 0)} km on this map`, (p[0] + q[0]) / 2 + 10, (p[1] + q[1]) / 2 - 10, "#ffffff", "bold 15px system-ui"); } }
}
function drawGPS(now) {
  const T = S.T, A = GC.A, B = GC.B, m = Math.min(1439, Math.floor(T / 60)), glb = view.proj === "globe" && view.morph >= 1;
  const rec = code => new Set(SV.filter(sv => G.dop[code][sv] && G.dop[code][sv][m] != null));
  const rA = rec(A), rB = rec(B), pos = {}, sub = {};
  for (const sv of SV) { pos[sv] = satXYZ(sv, T); sub[sv] = geod(pos[sv]); }
  // last hour trail (whole day for the selected satellite)
  for (const sv of SV) { const on = sv === S.sel, pts = []; const t0 = on ? 0 : Math.max(0, T - 3600), t1 = on ? 86400 : T;
    for (let t = t0; t <= t1; t += on ? 120 : 120) pts.push(t);
    ctx.beginPath(); let prev = null, prevLL = null;
    for (const t of pts) { const P = satXYZ(sv, t), ll = geod(P), q = scrUp(P, ll);
      if (prev && q[2] && prev[2]) { let jump = false;
        if (flatNow() && on) { const v = flatKm(view.proj, prevLL, ll) / 120; jump = v > 10; }
        if (jump || Math.hypot(q[0] - prev[0], q[1] - prev[1]) > Math.max(W, H) * .25) { ctx.stroke(); if (on) { ctx.save(); ctx.setLineDash([6, 4]); ctx.strokeStyle = "#ff5050"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(prev[0], prev[1]); ctx.lineTo(q[0], q[1]); ctx.stroke(); ctx.restore(); } ctx.beginPath(); ctx.moveTo(q[0], q[1]); }
        else ctx.lineTo(q[0], q[1]); } else if (q[2]) ctx.moveTo(q[0], q[1]);
      prev = q; prevLL = ll; }
    ctx.strokeStyle = on ? "rgba(255,255,255,.85)" : "rgba(140,165,200,.28)"; ctx.lineWidth = on ? 2 : 1; ctx.stroke(); }
  // links and pulses (signals travel down from the satellite)
  const sA = scrUp(STX(A), ptS(A)), sB = scrUp(STX(B), ptS(B)), ph = (now || 0) / 900;
  const spp = code => { const e = G.spp[code][Math.floor(T / 300)]; return e ? Object.fromEntries(e.s.map(r => [r[0], (r[3] + r[4] - e.clk)])) : {}; };
  const rgA = spp(A), rgB = spp(B);
  const pv = view.proj, redLabs = []; let nFit = 0, nAll = 0;
  const CV = commonView(A, B, Math.floor(T / 300)), SHC = {}; if (CV) for (const r of CV.rows) SHC[r.sv] = r.col; S.cv = CV;
  const foc = S.hl || S.sel, tags = {}, inR = p => p[0] >= 0 && p[0] <= W && p[1] >= 0 && p[1] <= H;
  const exitPt = (p, q) => { let t = 1; const dx = q[0] - p[0], dy = q[1] - p[1], m = 6;
    if (dx > 0) t = Math.min(t, (W - m - p[0]) / dx); if (dx < 0) t = Math.min(t, (m - p[0]) / dx); if (dy > 0) t = Math.min(t, (H - m - p[1]) / dy); if (dy < 0) t = Math.min(t, (m - p[1]) / dy);
    return [p[0] + dx * t, p[1] + dy * t]; };
  linkSegs = [];
  for (let [code, set, sp, col, rg] of [[A, rA, sA, "255,196,40", rgA], [B, rB, sB, "95,176,255", rgB]]) for (const sv of set) {
    const q = scrUp(pos[sv], sub[sv]); const L = linkEval(code, sv, pv, T); if (L) { nAll++; if (L.ok) nFit++; }
    if (!q[2] || !sp[2]) continue; const sc = SHC[sv], shared = !!sc, on = sv === foc, dim = foc && !on, bad = L && !L.ok;
    if (shared) col = sc;
    ctx.globalAlpha = dim ? .13 : 1;
    ctx.strokeStyle = bad ? "rgba(255,80,80,.9)" : shared ? `rgba(${sc},${on ? 1 : .8})` : "rgba(160,160,160,.35)"; ctx.lineWidth = on ? 3 : shared || bad ? 1.6 : 1.1;
    ctx.beginPath(); ctx.moveTo(q[0], q[1]); ctx.lineTo(sp[0], sp[1]); ctx.stroke(); linkSegs.push([sp, q, sv]);
    if (shared && !inR(q) && inR(sp) && !tags[sv] && !dim) tags[sv] = [exitPt(sp, q), sc];
    if (bad && !dim) redLabs.push([on ? 0 : 1, `${sv} ${code}: map ${fmt(L.drawn, 0)} km, measured ${fmt(L.meas, 0)} km, off by ${fmt(Math.abs(L.off), 0)} km`, (q[0] + sp[0]) / 2, (q[1] + sp[1]) / 2]);
    ctx.fillStyle = bad ? "#ff5050" : shared ? `rgb(${col})` : "rgba(200,200,200,.7)";
    for (let k = 0; k < 3; k++) { const f = (ph + k / 3 + SV.indexOf(sv) * .137) % 1; ctx.beginPath(); ctx.arc(q[0] + (sp[0] - q[0]) * f, q[1] + (sp[1] - q[1]) * f, on ? 3.8 : 2.6, 0, 7); ctx.fill(); }
    ctx.globalAlpha = 1; }
  // the triangle satellite - A - B for the focused shared satellite
  const fr = CV && foc && CV.rows.find(r => r.sv === foc); dotSeg = null;
  if (fr && sA[2] && sB[2]) { const q = scrUp(pos[foc], sub[foc]), vis = (p, q2) => { const e = inR(q2) ? q2 : exitPt(p, q2); return [(p[0] + e[0]) / 2, (p[1] + e[1]) / 2]; };
    ctx.setLineDash([6, 4]); ctx.strokeStyle = "#fff"; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(sA[0], sA[1]); ctx.lineTo(sB[0], sB[1]); ctx.stroke(); ctx.setLineDash([]);
    const base = Math.hypot(...STX(A).map((v, i) => v - STX(B)[i]));
    const bl5 = SDDAY && SDDAY.v[Math.floor(T / 300)]; dotSeg = [sA, sB];
    text(ctx, (bl5 ? `${fmt(bl5.len / 1000, 3)} km from ${bl5.n} shared satellites (click for derivation)` : `${A}–${B} ${fmt(base, 1)} km`) + (flatNow() ? ` (this map: ${fmt(flatKm(view.proj, ptS(A), ptS(B)), 0)} km)` : ""), (sA[0] + sB[0]) / 2 + 8, (sA[1] + sB[1]) / 2 + 18, "#ffffff", "bold 15px system-ui");
    const mA = vis(sA, q), mB = vis(sB, q);
    text(ctx, `r₁ ${A} ${fmt(fr.rA / 1000, 1)} km`, mA[0] + 10, mA[1], `rgb(${fr.col})`, "bold 15px system-ui"); text(ctx, `r₂ ${B} ${fmt(fr.rB / 1000, 1)} km`, mB[0] + 10, mB[1] + 18, `rgb(${fr.col})`, "bold 15px system-ui");
    text(ctx, `${foc}: Δr = r₁ − r₂ = ${fmt(fr.dr / 1000, 3)} km (${fmt(fr.dr / C * 1000, 4)} ms); orbit ${fmt(fr.pr / 1000, 3)} km`, 12, H - 40, `rgb(${fr.col})`, "bold 15px system-ui"); }
  for (const sv in tags) { const [[x, y], sc] = tags[sv]; ctx.font = "bold 13px system-ui"; const w = ctx.measureText(sv).width + 10, bx = Math.min(W - w - 2, Math.max(2, x - w / 2)), by = Math.min(H - 20, Math.max(2, y - 9));
    ctx.fillStyle = `rgb(${sc})`; ctx.fillRect(bx, by, w, 18); ctx.fillStyle = "#000"; ctx.fillText(sv, bx + 5, by + 13); hits.push([bx + w / 2, by + 9, sv]); }
  S.links = {n: nAll, fit: nFit, proj: pv, te: Math.floor(T / 300) * 300};
  redLabs.sort((a, b) => a[0] - b[0]); ctx.font = "13.5px system-ui";
  for (const [, t, x, y] of redLabs) { const w = ctx.measureText(t).width + 6; for (const [dx, dy] of [[4, -8], [-w - 4, -8], [4, 10], [-w / 2, -22]]) if (free(x + dx, y + dy - 12, w, 16)) { placed.push([x + dx, y + dy - 12, w, 16]); text(ctx, t, x + dx, y + dy, "#ff8080", "13.5px system-ui"); break; } }
  // closest approaches: point below the satellite at each station's measured closest approach (within 20 min, or the selected satellite all day)
  for (const [list, col] of [[GC.tA, COLA], [GC.tB, COLB]]) for (const r of list) {
    if (!GC.svs.includes(r.sv)) continue; const t = sod(r.t), on = r.sv === S.sel; if (!on && Math.abs(t - T) > 1200) continue;
    const q = scr(r.sub[0], r.sub[1]); if (!q[2]) continue; const flash = Math.abs(t - T) < 90;
    ctx.save(); ctx.translate(q[0], q[1]); ctx.rotate(Math.PI / 4); ctx.fillStyle = col; ctx.strokeStyle = "#000"; ctx.lineWidth = 1.5; const z = flash ? 8 : 5; ctx.fillRect(-z, -z, 2 * z, 2 * z); ctx.strokeRect(-z, -z, 2 * z, 2 * z); ctx.restore();
    if (flash || on && Math.abs(t - T) < 1200) text(ctx, `${r.sv} closest to ${r.st} ${r.t.slice(0, 10)} (orbit ${r.tp.slice(0, 10)})`, q[0] + 12, q[1] + 5, col, "bold 14px system-ui"); }
  // satellites
  const labs = [];
  for (const sv of SV) { const q = scrUp(pos[sv], sub[sv]); if (!q[2]) continue; const any = rA.has(sv) || rB.has(sv), on = sv === S.sel;
    ctx.globalAlpha = foc && sv !== foc ? .3 : 1; ctx.fillStyle = SHC[sv] ? `rgb(${SHC[sv]})` : on ? "#fff" : any ? "#e8ecf3" : "#5c6678"; ctx.beginPath(); ctx.arc(q[0], q[1], on || sv === foc ? 7.5 : 5, 0, 7); ctx.fill(); ctx.globalAlpha = 1;
    hits.push([q[0], q[1], sv]);
    labs.push([on ? 0 : rA.has(sv) && rB.has(sv) && !(redLabs.length && !on) ? 1 : 2, sv, q]); }
  labs.sort((p, q) => p[0] - q[0]);
  for (const [rank, sv, q] of labs) { const on = sv === S.sel, f = (r) => r ? `${fmt(r / 1000, 1)} km · ${fmt(r / C * 1000, 2)} ms` : "below 10° mask";
    if (S.labels && rank < 2) { const w = 205; let done = false; for (const [dx, dy] of [[8, -20], [-w - 8, -20], [8, 4], [-w - 8, 4], [8, -44]]) if (!done && free(q[0] + dx, q[1] + dy, w, 50)) { done = true;
      placed.push([q[0] + dx, q[1] + dy, w, 50]); const x0 = q[0] + dx, y0 = q[1] + dy;
      text(ctx, sv, x0, y0 + 13, on ? "#fff" : "#dfe6f0", "bold 14px system-ui"); text(ctx, `${A} ${f(rgA[sv])}`, x0, y0 + 30, COLA, "13.5px system-ui"); text(ctx, `${B} ${f(rgB[sv])}`, x0, y0 + 46, COLB, "13.5px system-ui"); } if (done) continue; }
    if (free(q[0] + 6, q[1] - 17, 30, 15)) { placed.push([q[0] + 6, q[1] - 17, 30, 15]); text(ctx, sv, q[0] + 7, q[1] - 5, rank < 2 ? "#dfe6f0" : "#9aa6b8", "13px system-ui"); } }
  cap = !flatNow() || view.morph < 1 ? `GPS satellites from the broadcast orbit (computed), about 20,200 km up. Lines: satellites each receiver recorded now (both stations: coloured; one: grey). Labels: measured range and light time. Diamonds: measured closest approaches.`
    : `${MAPS.find(m => m[0] === view.proj)[1]}: dots = the point below each satellite (computed), trail = last hour. Click a satellite for its whole-day route.`;
  if (S.sel && flatNow() && view.morph >= 1) { const p = view.proj; let L = 0, Lg = 0, mx = 0, prev = subAt(S.sel, 0);
    for (let t = 60; t <= 86400; t += 60) { const q = subAt(S.sel, t), d = flatKm(p, prev, q); L += d; Lg += gcKm(prev, q); mx = Math.max(mx, d / 60); prev = q; }
    const n0 = subAt(S.sel, Math.max(0, T - 30)), n1 = subAt(S.sel, Math.min(86400, T + 30));
    cap += `<br><b>${S.sel} now: ${fmt(flatKm(p, n0, n1) / 60, 2)} km/s on this sheet, ${fmt(gcKm(n0, n1) / 60, 2)} km/s on the globe. Route over the day: ${fmt(L, 0)} km on this sheet (up to ${fmt(mx, 1)} km/s), ${fmt(Lg, 0)} km on the globe.</b> Red dashes: jumps across a tear of the sheet.`; }
}
function drawDORIS(now) {
  const T = S.T, tr = DO.track, i = Math.min(Math.max(Math.floor(T / 20), 0), tr.length - 2), f = (T - tr[i][0]) / (tr[i + 1][0] - tr[i][0]);
  const at = j => tr[Math.max(0, Math.min(tr.length - 1, j))];
  const ll = k => { const a = at(k), b = at(k + 1); let dl = b[2] - a[2]; if (dl > 180) dl -= 360; if (dl < -180) dl += 360; return [a[1] + (b[1] - a[1]) * f, a[2] + dl * f, a[3] + (b[3] - a[3]) * f]; };
  const xyz = (la, lo, h) => { const r = R + h; return [r * Math.cos(la * DEG) * Math.cos(lo * DEG), r * Math.cos(la * DEG) * Math.sin(lo * DEG), r * Math.sin(la * DEG)]; };
  const pts = []; for (let k = i - 170; k <= i; k += 2) { const p = at(k); pts.push(p); }
  ctx.beginPath(); let prev = null; for (const p of pts) { const q = scrUp(xyz(p[1], p[2], p[3]), [p[1], p[2]]); if (prev && q[2] && Math.hypot(q[0] - prev[0], q[1] - prev[1]) < Math.max(W, H) * .2) ctx.lineTo(q[0], q[1]); else ctx.moveTo(q[0], q[1]); prev = q; }
  ctx.strokeStyle = "rgba(255,196,40,.55)"; ctx.lineWidth = 1.6; ctx.stroke();
  const [la, lo, h] = ll(i), q = scrUp(xyz(la, lo, h), [la, lo]);
  const ev = EVP().doris || [], codes = [...new Set(ev.flatMap(x => [x.a, x.b]))];
  for (const c of codes) { const bcn = DO.beacons[c], p = scrUp(xyz(bcn.lat, bcn.lon, 0), [bcn.lat, bcn.lon]); const inPass = DO.passes.some(ps => ps.code === c && T >= ps.start && T <= ps.end);
    if (inPass && q[2] && p[2]) { ctx.strokeStyle = "#ffc428"; ctx.lineWidth = 1.6; ctx.beginPath(); ctx.moveTo(p[0], p[1]); ctx.lineTo(q[0], q[1]); ctx.stroke();
      const ph = (now || 0) / 700; ctx.fillStyle = "#ffc428"; for (let k = 0; k < 3; k++) { const g = (ph + k / 3) % 1; ctx.beginPath(); ctx.arc(p[0] + (q[0] - p[0]) * g, p[1] + (q[1] - p[1]) * g, 3, 0, 7); ctx.fill(); } }
    ctx.fillStyle = "#ffc428"; ctx.fillRect(p[0] - 4, p[1] - 4, 8, 8); text(ctx, c, p[0] + 8, p[1] + 16, "#ffc428", "bold 14px system-ui"); }
  for (const x of ev) { const A = DO.beacons[x.a], B = DO.beacons[x.b]; pairLine(ctx, [A.lat, A.lon], [B.lat, B.lon], {strokeStyle: "rgba(255,255,255,.6)", lineWidth: 1.5}); }
  if (q[2]) { ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(q[0], q[1], 6, 0, 7); ctx.fill(); text(ctx, `${DO.satellite} (computed from the orbit, ${fmt(h, 0)} km up)`, q[0] + 10, q[1] - 8, "#fff", "bold 14px system-ui"); }
  cap = `${DO.satellite}, position from its orbit (computed). The beacon transmits; the satellite measures the Doppler (one way). Yellow pulses: beacon in a recorded pass.`;
}

/* ---------------- right panel ---------------- */
const TILEN = {globe: "Globe", disc: "Flat disc", dualpole: "Dual-pole", presenter: "The presenter's map"};
function renderPanel() {
  const ev = EVP()[S.ev], A = PL[S.a].name, B = PL[S.b].name, V = verdicts();
  let head = "", raw = "", how = "";
  if (!V) { head = `No ${EVS.find(e => e[0] === S.ev)[1].toLowerCase()} data for ${esc(A)} and ${esc(B)}.`; }
  else if (S.ev === "gps") { const rs = GC.pairs.map(p => p.rs).sort((x, y) => x - y), med = rs[rs.length >> 1], rms = Math.sqrt(rs.reduce((s, v) => s + v * v, 0) / rs.length);
    head = `<b>${GC.svs.length} GPS satellites</b> passed over both ${GC.A} (${esc(A)}) and ${GC.B} (${esc(B)}) on 1 Nov 2026. Measured time between their closest approaches matches the orbit: median ${fmt(med, 3)} s, RMS ${fmt(rms, 3)} s (${rs.length} pairs).`;
    raw = gpsRaw(); how = gpsHow(); }
  else if (S.ev === "survey") { const x = ev[0]; head = `Measured station positions put ${esc(A)} <b>${fmt(x.geod, 1)} km</b> from ${esc(B)} (WGS84 ellipsoid; straight chord ${fmt(x.chord, 1)} km).`;
    raw = `<table><tr><th>Station</th><th>Lat</th><th>Lon</th></tr><tr><td>${x.a}</td><td>${fmt(x.pa[0], 5)}</td><td>${fmt(x.pa[1], 5)}</td></tr><tr><td>${x.b}</td><td>${fmt(x.pb[0], 5)}</td><td>${fmt(x.pb[1], 5)}</td></tr></table><p class="muted">Positions: Nevada Geodetic Laboratory, IGS20 daily solutions (last epoch in file).</p>`;
    how = `<p>The distance on each map between the two measured positions is compared with the measured distance. A map fits when it is within 1%.</p>`; }
  else if (S.ev === "ping") { const best = ev.slice().sort((p, q) => p.rtt - q.rtt)[0];
    head = `Fastest round trip ${esc(best.probe)} → ${esc(best.tsite)}: <b>${fmt(best.rtt, 1)} ms</b>. Light in fibre covers at most <b>${fmt(best.rtt / 2 / 1000 * CF / 1000, 0)} km</b> each way in that time.`;
    raw = `<table><tr><th>Probe</th><th>Target</th><th>Packets</th><th>RTT ms</th><th>Max km</th></tr>${ev.map(x => `<tr><td>${esc(x.probe)} (AS${esc(x.asn)})</td><td>${esc(x.tnet)}, ${esc(x.tsite)}</td><td>${x.pk}</td><td>${fmt(x.rtt, 2)}</td><td>${fmt(x.rtt / 2 / 1000 * (x.sat ? C : CF) / 1000, 0)}</td></tr>`).join("")}</table><p class="muted">Globalping measurements; minimum round trip of the packets.</p>`;
    how = `<p>d<sub>max</sub> = RTT / 2 × c / 1.468 (light in fibre; c for satellite paths). A map fits when its distance needs a round trip no longer than the measured one, for every probe.</p>`; }
  else if (S.ev === "cable") { head = ev.map(x => `<b>${esc(x.name)}</b> joins ${esc(x.na)} and ${esc(x.nb)}; the whole system is <b>${fmt(x.len, 0)} km</b> of cable${x.ins ? "" : " (not yet in service)"}.`).join("<br>");
    raw = `<table><tr><th>Cable</th><th>Length km</th><th>Globe km</th></tr>${ev.map(x => `<tr><td>${esc(x.name)}</td><td>${fmt(x.len, 0)}</td><td>${fmt(gcKm(x.pa, x.pb), 0)}</td></tr>`).join("")}</table><p class="muted">Lengths: published system lengths (submarine cable map).</p>`;
    how = `<p>A map fits when its distance between the two landing points is not longer than the whole cable.</p>`; }
  else if (S.ev === "flight") { head = ev.map(x => x.kind === "scheduled" ? `<b>${esc(x.frm)} → ${esc(x.to)}</b> (${esc(x.airline)}): scheduled block time <b>${fmt(x.block, 0)} min</b>.` : `<b>${esc(x.cs)} ${esc(x.route)}</b>, ${esc(x.day)}: <b>${fmt(x.air, 0)} min</b> airborne, ${fmt(x.trk, 0)} km on the globe from ADS-B.`).join("<br>");
    raw = `<table><tr><th>Flight</th><th>Time min</th><th>Globe km</th><th>Globe km/h</th></tr>${ev.map(x => x.kind === "scheduled" ? `<tr><td>${esc(x.fn)}</td><td>${fmt(x.block, 0)}</td><td>${fmt(gcKm(x.pa, x.pb), 0)}</td><td>${fmt(gcKm(x.pa, x.pb) / x.block * 60, 0)}</td></tr>` : `<tr><td>${esc(x.cs)} ${esc(x.reg || "")}</td><td>${fmt(x.air, 1)}</td><td>${fmt(pathKm("globe", x.pts), 0)}</td><td>${fmt(pathKm("globe", x.pts) / x.air * 60, 0)}</td></tr>`).join("")}</table>`;
    how = `<p>Scheduled: a map fits when the speed it needs for the block time is at most 1,200 km/h. Flown: the length along the ADS-B reports on that map ÷ airborne time must lie between ${fmt(SR.min_flight_median_kmh, 0)} and ${fmt(SR.p99_kmh, 0)} km/h (the range of cruise ground speeds heard).</p>`; }
  else if (S.ev === "doris") { head = `${DO.satellite} passed ${esc(ev[0].a)} then ${esc(ev[0].b)}: <b>${fmt(ev[0].dt, 1)} s</b> between measured closest approaches.`;
    raw = `<table><tr><th>Segment</th><th>Δt s</th>${MAPS.map(m => `<th>${m[1]} km/s</th>`).join("")}</tr>${ev.map(x => `<tr class="click" data-t="${x.ta}"><td>${x.a}→${x.b}</td><td>${fmt(x.dt, 1)}</td>${MAPS.map(([p]) => `<td class="${x.fit[p] == null ? "na" : x.fit[p] ? "ok" : "bad"}">${fmt(x.kms[p], 3)}</td>`).join("")}</tr>`).join("")}</table>`;
    how = `<p>Closest approach = zero crossing of the measured Doppler at each beacon. One orbit keeps nearly one speed: a map fits a lap when every segment of it is within ±5% of the lap's median speed on that map (laps of 4 or more segments).</p>`; }
  $("#headline").innerHTML = head;
  $("#tiles").innerHTML = V ? MAPS.map(([p]) => { const v = V[p], c = v.fit == null ? "na" : v.fit ? "ok" : "bad";
    return `<div class="tile ${c}${p === view.proj ? " cur" : ""}" data-p="${p}"><div class="t"><span>${TILEN[p]}</span><span class="v">${v.fit == null ? "–" : v.fit ? "✓" : "✗"}</span></div><div class="v" style="font-size:20px;margin-top:4px">${v.big}</div><div class="d">${v.d}</div></div>`; }).join("") : "";
  $("#shared").innerHTML = ""; $("#shared").style.display = S.ev === "gps" && GC ? "" : "none";
  $("#live").innerHTML = S.ev === "gps" && GC ? `<div class="box"><h3>Now: <span id="nowt"></span></h3><p id="linkfit" style="margin:2px 0 8px"></p><div id="nowtab"></div></div><div class="box" id="rxbox"><h3>Raw RINEX now <span class="muted" id="rxt"></span> ${bigBtn("rxbox")}</h3><div id="rinex"><p class="muted">Loading…</p></div></div><div class="box"><h3 id="doph"></h3><canvas class="plot" id="dop"></canvas></div><div class="box"><h3>Distance between the stations, solved from the raw pseudoranges every 5 min</h3><canvas class="plot" id="chord"></canvas></div>` : "";
  $("#raw").innerHTML = raw; $("#how").innerHTML = how; if (S.ev === "gps" && V) $("#rawd").open = true;
  document.querySelectorAll(".tile").forEach(t => t.onclick = () => setProj(t.dataset.p));
  document.querySelectorAll("tr.click").forEach(tr => tr.onclick = () => { if (tr.dataset.sv) S.sel = tr.dataset.sv; if (tr.dataset.t) { S.T = +tr.dataset.t - 120; S.playing = false; } dirty = true; renderPanel(); });
  $("#rawd").style.display = $("#howd").style.display = V ? "" : "none";
  lastLive = -1;
}
function gpsRaw() { const e = k => G.spp[k][Math.floor(S.T / 300)];
  let h = `<h3 style="margin:6px 0">Closest approaches over both stations</h3><table><tr><th>Sat</th><th>Δt measured s</th><th>Δt orbit s</th><th>Diff s</th></tr>${GC.pairs.map(p => `<tr class="click${p.sv === S.sel ? " sel" : ""}" data-sv="${p.sv}" data-t="${(GC.tA.find(r => r.sv === p.sv) || {t: "00:00:00"}).t.slice(0, 8).split(":").reduce((a, v) => a * 60 + +v, 0)}"><td>${p.sv}${star(p.sv)}</td><td>${fmt(p.dm, 3)}</td><td>${fmt(p.dp, 3)}</td><td>${fmt(p.rs, 3)}</td></tr>`).join("")}</table>`;
  for (const [k, col] of [[GC.A, COLA], [GC.B, COLB]]) { const q = e(k); if (!q) { h += `<p>${k}: no solution at this epoch.</p>`; continue; }
    h += `<h3 style="color:${col};margin:12px 0 4px">${k} at ${hms(Math.floor(S.T / 300) * 300)} UTC: ${q.s.length} satellites, least squares in ${q.steps.length} steps (${q.steps.map(v => fmt(v, 3)).join(", ")} m)</h3>
    <p class="muted" style="margin:2px 0 6px">Solved X, Y, Z ${q.x.map(v => fmt(v, 1)).join(", ")} m; receiver clock ${fmt(q.clk, 1)} m (${fmt(q.clk / C * 1e9, 1)} ns)</p>
    <table><tr><th>Sat</th><th>P<sub>IF</sub> measured m</th><th>c·dt<sub>s</sub> m</th><th>ρ computed m</th><th>Resid m</th></tr>${q.s.map(r => `<tr class="click${r[0] === S.sel ? " sel" : ""}" data-sv="${r[0]}"><td>${r[0]}</td><td>${fmt(r[3], 3)}</td><td>${fmt(r[4], 3)}</td><td>${fmt(r[5], 3)}</td><td>${fmt(r[6], 3)}</td></tr>`).join("")}</table>`; }
  return h; }
function gpsHow() { const q = G.spp[GC.A][Math.floor(S.T / 300)]; let h = "";
  const r = q && (q.s.find(x => x[0] === S.sel) || q.s[0]);
  if (r) { const x = q.x;
    h += `<p><b>Worked example: ${r[0]} seen from ${GC.A} at ${hms(Math.floor(S.T / 300) * 300)} UTC</b></p>
    <p>1. Ionosphere-free combination of the two measured pseudoranges:<br>P<sub>IF</sub> = (f₁²·P₁ − f₂²·P₂) / (f₁² − f₂²) = (1575.42² × ${fmt(r[1], 3)} − 1227.60² × ${fmt(r[2], 3)}) / (1575.42² − 1227.60²) = <b>${fmt(r[3], 3)} m</b></p>
    <p>2. Satellite position from the broadcast orbit at the transmit time: X<sub>s</sub>, Y<sub>s</sub>, Z<sub>s</sub> = ${r.slice(7).map(v => fmt(v, 1)).join(", ")} m</p>
    <p>3. Range to the solved position (${x.map(v => fmt(v, 1)).join(", ")} m):<br>ρ = √(ΔX² + ΔY² + ΔZ²) = √(${fmt(r[7] - x[0], 1)}² + ${fmt(r[8] - x[1], 1)}² + ${fmt(r[9] - x[2], 1)}²) = <b>${fmt(r[5], 3)} m</b></p>
    <p>4. Residual = P<sub>IF</sub> + c·dt<sub>s</sub> − ρ − c·dt<sub>r</sub> = ${fmt(r[3], 3)} + ${fmt(r[4], 3)} − ${fmt(r[5], 3)} − ${fmt(q.clk, 3)} = <b>${fmt(r[6], 3)} m</b></p>
    <p>Range label on the map = P<sub>IF</sub> + c·dt<sub>s</sub> − c·dt<sub>r</sub> (both clocks removed); light time = range ÷ c.</p>`; }
  const bl = sdBaseline(GC.A, GC.B, Math.floor(S.T / 300));
  h += `<p><b>Shared satellites: range differences and the baseline.</b> For a satellite recorded by both stations at the same epoch:<br>
  r = P<sub>IF</sub> + c·dt<sub>s</sub> − c·dt<sub>r</sub> at each station; Δr = r(${GC.A}) − r(${GC.B}); Δt = Δr / c.<br>
  Orbit Δr = |S − X<sub>${GC.A}</sub>| − |S − X<sub>${GC.B}</sub>| with S from the broadcast orbit and X the surveyed positions; resid = measured − orbit.<br>
  Single difference, no receiver solution used: SD<sub>i</sub> = (P<sub>IF</sub> + c·dt<sub>s</sub>)<sub>${GC.A}</sub> − (P<sub>IF</sub> + c·dt<sub>s</sub>)<sub>${GC.B}</sub>. The satellite clock is common to both and cancels.<br>
  Model: SD<sub>i</sub> = |S<sub>i</sub> − X<sub>${GC.A}</sub>| − |S<sub>i</sub> − X<sub>${GC.B}</sub>| + d, with X<sub>${GC.B}</sub> fixed and the unknowns X<sub>${GC.A}</sub> (3) and d (the receiver clock difference).<br>
  Start X<sub>${GC.A}</sub> = X<sub>${GC.B}</sub>; linearise: SD<sub>i</sub> − model = u<sub>i</sub>·ΔX + Δd, u<sub>i</sub> = (X<sub>${GC.A}</sub> − S<sub>i</sub>) / |X<sub>${GC.A}</sub> − S<sub>i</sub>|; solve by least squares; repeat.<br>
  Baseline = |X<sub>${GC.A}</sub> − X<sub>${GC.B}</sub>|.${bl ? ` At ${hms(Math.floor(S.T / 300) * 300)} UTC: ${bl.n} satellites, steps ${bl.steps.map(v => fmt(v / 1000, 3)).join(", ")} km → <b>${fmt(bl.len / 1000, 3)} km</b>; d = ${fmt(bl.d, 1)} m.` : ""}</p>`;
  h += `<p><b>Doppler and closest approach.</b> Each receiver logs the Doppler of every satellite every 30 s (${G.stations[GC.A].dop} at ${GC.A}, ${G.stations[GC.B].dop} at ${GC.B}). Range rate = −λ₁ × Doppler, λ₁ = c / 1575.42 MHz = 0.1903 m. The closest approach is where the range rate crosses zero (cubic fit over ±10 min). The orbit gives the predicted time.</p>
  <p><b>One speed per satellite.</b> Between closest approaches at consecutive stations, the point below the satellite moves a distance on each map. A map fits a satellite when every segment of 30 min or less stays within ±10% of that satellite's median speed on that map (4 or more segments). The tile counts the satellites seen by both stations.</p>`;
  return h; }
let lastLive = -1;
const v3 = {sub: (a, b) => a.map((x, i) => x - b[i]), dot: (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], n: a => Math.hypot(a[0], a[1], a[2])};
function projOf(r, A, B) { const XK = G.stations[A].xyz, XN = G.stations[B].xyz, b = v3.sub(XN, XK), mid = XK.map((x, i) => (x + XN[i]) / 2), S_ = r.ra.slice(7), d = v3.sub(S_, mid), u = d.map(x => x / v3.n(d));
  const cos = v3.dot(b, u) / v3.n(b), up = XK.map(x => x / v3.n(XK)), dk = v3.sub(S_, XK), el = Math.asin(v3.dot(dk, up) / v3.n(dk)) / DEG;
  return {cos, th: Math.acos(cos) / DEG, proj: v3.n(b) * cos, blen: v3.n(b), el}; }
let MAXDR = null;
function maxDr(A, B) { if (MAXDR && MAXDR.key === A + B) return MAXDR; let best = null;
  for (let k = 0; k < 288; k++) { const cvw = commonView(A, B, k); if (!cvw) continue; for (const r of cvw.rows) if (!best || Math.abs(r.dr) > Math.abs(best.r.dr)) best = {k, r}; }
  return MAXDR = {key: A + B, k: best.k, r: best.r, p: projOf(best.r, A, B)}; }
function projHTML(row, A, B) { const p = projOf(row, A, B), m = maxDr(A, B), W = 380, H = 150, cx = 80, cy = 110, L = 240, th = p.th * DEG;
  const ux = Math.cos(th), uy = -Math.sin(th), fx = cx + L * p.cos * ux, fy = cy + L * p.cos * uy;
  const svg = `<svg viewBox="0 -22 ${W} ${H + 90}" class="tl" style="height:230px"><line x1="${cx}" y1="${cy}" x2="${cx + L}" y2="${cy}" stroke="#fff" stroke-width="2" stroke-dasharray="6 4"/>
    <circle cx="${cx}" cy="${cy}" r="5" fill="${COLA}"/><circle cx="${cx + L}" cy="${cy}" r="5" fill="${COLB}"/><text x="${cx - 6}" y="${cy + 20}" fill="${COLA}" font-size="12">${A}</text><text x="${cx + L - 10}" y="${cy + 20}" fill="${COLB}" font-size="12">${B}</text>
    <text x="${cx + L / 2}" y="${cy + 20}" fill="#fff" font-size="12" text-anchor="middle">b = ${fmt(p.blen / 1000, 3)} km</text>
    <line x1="${cx}" y1="${cy}" x2="${cx + 130 * ux}" y2="${cy + 130 * uy}" stroke="rgb(${row.col})" stroke-width="2"/><text x="${cx + 135 * ux}" y="${cy + 135 * uy}" fill="rgb(${row.col})" font-size="12">toward ${row.sv}</text>
    <line x1="${cx + L}" y1="${cy}" x2="${fx}" y2="${fy}" stroke="#9aa6b8" stroke-dasharray="3 3"/><line x1="${cx}" y1="${cy}" x2="${fx}" y2="${fy}" stroke="#ffc428" stroke-width="4" opacity=".7"/>
    <text x="${cx + 26}" y="${cy - 6}" fill="#cfd8e6" font-size="12">θ = ${fmt(p.th, 2)}°</text><text x="${(cx + fx) / 2 - 10}" y="${(cy + fy) / 2 - 10}" fill="#ffc428" font-size="12" text-anchor="end">b·cos θ</text></svg>`;
  return `<p class="st">Why Δr is not ${fmt(p.blen / 1000, 1)} km</p><p>For one satellite, Δr is the baseline projected on the direction to that satellite: Δr ≈ b·û = ${fmt(p.blen / 1000, 3)} km × cos θ, θ = the angle between the ${A}→${B} line and the direction to ${row.sv}.
  Here θ = <b>${fmt(p.th, 3)}°</b>: ${fmt(p.blen / 1000, 3)} × cos ${fmt(p.th, 3)}° = <b>${fmt(p.proj / 1000, 3)} km</b>; measured Δr = <b>${fmt(row.dr / 1000, 3)} km</b> (${row.sv} at ${fmt(p.el, 1)}° elevation at ${A}).</p>${svg}
  <p>Largest |Δr| of the day for any shared satellite: <b>${m.r.sv}</b> at ${hms(m.k * 300)} GPS time, Δr ${fmt(m.r.dr / 1000, 3)} km, θ ${fmt(m.p.th, 2)}°, elevation ${fmt(m.p.el, 1)}° at ${A}. Low satellites in line with the two islands give |Δr| close to ${fmt(m.p.blen / 1000, 1)} km.</p>`; }
function inv(N) { const n = N.length, M = N.map((r, i) => [...r, ...r.map((_, j) => +(i === j))]);
  for (let i = 0; i < n; i++) { let p = i; for (let r = i + 1; r < n; r++) if (Math.abs(M[r][i]) > Math.abs(M[p][i])) p = r; [M[i], M[p]] = [M[p], M[i]]; const d = M[i][i];
    for (let c = 0; c < 2 * n; c++) M[i][c] /= d; for (let r = 0; r < n; r++) if (r !== i) { const f = M[r][i]; for (let c = 0; c < 2 * n; c++) M[r][c] -= f * M[i][c]; } }
  return M.map(r => r.slice(n)); }
// one satellite over its pass: Δr_k (single difference with each station's own receiver clock removed) fitted for X_A, X_B fixed; or the double difference with a second satellite (clock-free)
function oneSat(A, B, sv, sv2) { const XN = G.stations[B].xyz, obs = [];
  for (let k = 0; k < 288; k++) { const a = G.spp[A][k], b = G.spp[B][k]; if (!a || !b) continue; const f = (e, s_) => e.s.find(q => q[0] === s_);
    const ra = f(a, sv), rb = f(b, sv); if (!ra || !rb) continue;
    if (sv2) { const ra2 = f(a, sv2), rb2 = f(b, sv2); if (!ra2 || !rb2) continue; obs.push({k, y: ((ra[3] + ra[4]) - (rb[3] + rb[4])) - ((ra2[3] + ra2[4]) - (rb2[3] + rb2[4])), SA: ra.slice(7), SB: rb.slice(7), SA2: ra2.slice(7), SB2: rb2.slice(7)}); }
    else obs.push({k, y: (ra[3] + ra[4] - a.clk) - (rb[3] + rb[4] - b.clk), SA: ra.slice(7), SB: rb.slice(7)}); }
  if (obs.length < 6) return null; let X = XN.slice(); const d3 = (S_, P) => v3.n(v3.sub(S_, P));
  const model = (o, X_) => sv2 ? (d3(o.SA, X_) - d3(o.SB, XN)) - (d3(o.SA2, X_) - d3(o.SB2, XN)) : d3(o.SA, X_) - d3(o.SB, XN);
  const grad = (o, X_) => { const u = v3.sub(X_, o.SA).map(x => x / d3(o.SA, X_)); if (!sv2) return u; const u2 = v3.sub(X_, o.SA2).map(x => x / d3(o.SA2, X_)); return u.map((x, i) => x - u2[i]); };
  let Hm, y;
  for (let it = 0; it < 15; it++) { Hm = obs.map(o => grad(o, X)); y = obs.map(o => o.y - model(o, X)); const dx = lsq(Hm, y); X = X.map((v, i) => v + dx[i]); if (v3.n(dx) < 1e-3) break; }
  Hm = obs.map(o => grad(o, X)); const res = obs.map(o => o.y - model(o, X)), s0 = Math.sqrt(res.reduce((a, v) => a + v * v, 0) / (obs.length - 3));
  const N = [0, 1, 2].map(i => [0, 1, 2].map(j => Hm.reduce((a, h) => a + h[i] * h[j], 0))), Q = inv(N).map(r => r.map(v => v * s0 * s0)), b = v3.sub(X, XN), len = v3.n(b), u = b.map(v => v / len);
  const sig = Math.sqrt([0, 1, 2].reduce((a, i) => a + [0, 1, 2].reduce((c, j) => c + u[i] * Q[i][j] * u[j], 0), 0));
  return {n: obs.length, len, sig, s0, obs, res, X}; }
function oneSatHTML(A, B, sv) { const o = oneSat(A, B, sv, null), others = [...new Set(G.spp[A].flatMap(e => e ? e.s.map(r => r[0]) : []))].filter(x => x !== sv).sort(), d = S.dd2 ? oneSat(A, B, sv, S.dd2) : null;
  if (!o) return `<p class="st">5. One satellite over its pass</p><p>${sv} has fewer than 6 epochs at both stations.</p>`;
  return `<p class="st">5. One satellite over its pass: ${sv} alone</p>
  <p>Every epoch (5 min) that both stations recorded ${sv}: measured Δr<sub>k</sub> = r<sub>${A}</sub> − r<sub>${B}</sub>, each range with its own station's receiver clock removed. The per-epoch receiver-clock difference comes from each station's own solution; that is what makes one satellite enough. ${sv} moves across the sky, so the direction û changes over the pass and fixes the baseline vector: Δr<sub>k</sub> = |S<sub>k</sub> − X<sub>${A}</sub>| − |S<sub>k</sub> − X<sub>${B}</sub>|, X<sub>${B}</sub> fixed, 3 unknowns, least squares.</p>
  <canvas id="onesat" class="plot" style="height:200px"></canvas>
  <p>${sv} alone: <b class="ok">${fmt(o.len / 1000, 3)} km ± ${fmt(o.sig, 1)} m</b> from ${o.n} epochs (residual rms ${fmt(o.s0, 2)} m); surveyed ${fmt(v3.n(v3.sub(G.stations[A].xyz, G.stations[B].xyz)) / 1000, 3)} km.</p>
  <p>Double difference (no receiver clocks at all): ${sv} minus <select id="ddsel"><option value="">pick a second satellite</option>${others.map(x => `<option ${x === S.dd2 ? "selected" : ""}>${x}</option>`).join("")}</select>
  ${d ? ` → <b class="ok">${fmt(d.len / 1000, 3)} km ± ${fmt(d.sig, 1)} m</b> from ${d.n} common epochs (rms ${fmt(d.s0, 2)} m). DD<sub>k</sub> = (ΔP<sub>${sv}</sub> − ΔP<sub>${S.dd2}</sub>)<sub>k</sub>; satellite and receiver clocks cancel.` : S.dd2 ? ` → fewer than 6 common epochs.` : ""}</p>`; }
function drawOneSat(A, B, sv) { const c = $("#onesat"); if (!c) return; const o = oneSat(A, B, sv, null); if (!o) return; const [x, Wd, Hd] = setupPlot(c);
  const XK = G.stations[A].xyz, XN = G.stations[B].xyz, bvec = v3.sub(XN, XK), mid = XK.map((q, i) => (q + XN[i]) / 2);
  const pts = o.obs.map(q => { const dd = v3.sub(q.SA, mid), u = dd.map(v => v / v3.n(dd)); return [q.k * 300, q.y / 1000, v3.dot(bvec, u) / 1000]; });
  const t0 = pts[0][0], t1 = pts[pts.length - 1][0], lo = Math.min(...pts.map(p => Math.min(p[1], p[2]))) - 20, hi = Math.max(...pts.map(p => Math.max(p[1], p[2]))) + 20, L = 58, B_ = 26;
  const X = t => L + (t - t0) / (t1 - t0 || 1) * (Wd - L - 10), Y = v => 8 + (hi - v) / (hi - lo) * (Hd - 8 - B_);
  x.fillStyle = "#0b0e14"; x.fillRect(0, 0, Wd, Hd); x.font = "12px system-ui"; x.fillStyle = "#9aa6b8";
  for (let st = (hi - lo) > 600 ? 200 : 50, v = Math.ceil(lo / st) * st; v <= hi; v += st) { x.strokeStyle = "#1f2838"; x.beginPath(); x.moveTo(L, Y(v)); x.lineTo(Wd, Y(v)); x.stroke(); x.textAlign = "right"; x.fillText(fmt(v === 0 ? 0 : v, 0).replace(/^-0$/, "0") + " km", L - 4, Y(v) + 4); } x.textAlign = "left";
  x.strokeStyle = "#ffc428"; x.lineWidth = 2; x.beginPath(); pts.forEach((p, i) => i ? x.lineTo(X(p[0]), Y(p[2])) : x.moveTo(X(p[0]), Y(p[2]))); x.stroke(); x.lineWidth = 1;
  x.fillStyle = "#5fe08a"; for (const p of pts) { x.beginPath(); x.arc(X(p[0]), Y(p[1]), 3, 0, 7); x.fill(); }
  x.fillStyle = "#cfd8e6"; x.fillText(`green: measured Δr every 5 min · yellow: ${fmt(v3.n(bvec) / 1000, 3)} km × cos θ(t) from the orbit · ${hms(t0).slice(0, 5)}–${hms(t1).slice(0, 5)} GPS time`, L + 4, Hd - 8); }
const derivEpoch = () => Math.min(71, Math.round(S.T / 1200)) * 4; // nearest epoch (multiple of 20 min) with the embedded RINEX lines (4 min) and both solutions (5 min)
let dvKey = "";
const nsT = t => { const w = Math.floor(t), f = t - w; return hms(w) + "." + f.toFixed(9).slice(2); };
async function derivCard() { const el = $("#deriv"); if (!el || !GC) return; const foc = S.sel; const k = derivEpoch(), mn = k * 5, key = [GC.A, GC.B, foc, k].join();
  const cvw = foc ? commonView(GC.A, GC.B, k) : null, row = cvw && cvw.rows.find(r => r.sv === foc);
  if (!row) { el.style.display = "none"; el.innerHTML = ""; dvKey = ""; S.devMin = null; return; } if (key === dvKey) return; dvKey = key; S.devMin = mn;
  const bl = sdBaseline(GC.A, GC.B, k), A = GC.A, B = GC.B, tag = mn * 60, a = cvw.a, b = cvw.b, ra = row.ra, rb = row.rb;
  const rxA = await rinexOf(A), rxB = await rinexOf(B); if (dvKey !== key) return;
  const lines = (rx) => { const L = rx.ep[mn] || []; return [L[0] || "", L.find(l => l.slice(0, 3) === foc) || ""]; };
  const fld = (rx, name) => { const ty = rx.hdr.filter(l => l.includes("SYS / # / OBS TYPES")).map(l => l.slice(7, 58).trim().split(/\s+/)).flat(); return ty.indexOf(name); };
  const mark = (rx, l) => { const ic = fld(rx, "C1C"), id = rx.kind === "D1C" ? fld(rx, "D1C") : fld(rx, "L1C"); const seg = []; let p = 0;
    for (const [i, cls] of [[ic, "m1"], [id, "m2"]].filter(q => q[0] >= 0).sort((x, y) => x[0] - y[0])) { const s0 = 3 + 16 * i; seg.push(esc(l.slice(p, s0)), `<mark class="${cls}">${esc(l.slice(s0, s0 + 16))}</mark>`); p = s0 + 16; }
    return seg.join("") + esc(l.slice(p)); };
  const [ea, la] = lines(rxA), [eb, lb] = lines(rxB);
  const rA = row.rA, rB = row.rB, T = tag - a.clk / C - rA / C, tA = T + rA / C, tB = T + rB / C, dtms = (tA - tB) * 1000;
  const f1 = G.f1, f2 = G.f2, pif = (c1, c2) => (f1 * f1 * c1 - f2 * f2 * c2) / (f1 * f1 - f2 * f2);
  const scale = 300 / Math.max(rA, rB) * C, x0 = 40, xa = x0 + (tA - T) * scale, xb = x0 + (tB - T) * scale;
  const svg = `<svg viewBox="0 0 420 80" class="tl"><line x1="${x0}" y1="40" x2="400" y2="40" stroke="#6b7585"/><line x1="${x0}" y1="22" x2="${x0}" y2="58" stroke="#fff" stroke-width="2"/><text x="${x0}" y="16" fill="#fff" font-size="12" text-anchor="middle">T at ${foc}</text>
    <line x1="${xa}" y1="28" x2="${xa}" y2="52" stroke="${COLA}" stroke-width="3"/><line x1="${xb}" y1="28" x2="${xb}" y2="52" stroke="${COLB}" stroke-width="3"/>
    <text x="${xa}" y="70" fill="${COLA}" font-size="12" text-anchor="${xa < xb ? "end" : "start"}">${A} +${fmt((tA - T) * 1000, 3)} ms</text><text x="${xb}" y="16" fill="${COLB}" font-size="12" text-anchor="${xb < xa ? "end" : "start"}">${B} +${fmt((tB - T) * 1000, 3)} ms</text></svg>`;
  const snap = Math.abs(S.T - tag) > 1 ? ` <span class="muted">(nearest epoch with the embedded RINEX lines and both solutions)</span>` : "";
  const sdI = (ra[3] + ra[4]) - (rb[3] + rb[4]);
  el.style.display = ""; el.innerHTML = `${bigBtn("deriv")}<h3>How this baseline was derived · <span style="color:rgb(${row.col})">${foc}</span> at ${hms(tag)} GPS time (${hms(tag - 18)} UTC)${snap}</h3>
  <p class="st">1. The two raw records (same receiver time tag; <mark class="m1">C1C pseudorange</mark>, <mark class="m2">${rxA.kind === "D1C" ? "D1C Doppler" : "L1C phase"}</mark>)</p>
  ${rxTable([{code: A, col: COLA, rx: rxA, ep: ea, lines: la ? [la] : []}, {code: B, col: COLB, rx: rxB, ep: eb, lines: lb ? [lb] : []}], null, false)}
  <p class="st">2. One transmitted signal, two arrivals</p>
  <table class="dv2"><tr><td>Transmit instant T (the signal ${A} received at the tag)</td><td>${nsT(T)} GPS · ${nsT(T - 18)} UTC</td></tr>
  <tr><td style="color:${COLA}">arrives at ${A}: t = T + r<sub>${A}</sub>/c</td><td>${nsT(tA)} GPS · ${nsT(tA - 18)} UTC</td></tr>
  <tr><td style="color:${COLB}">arrives at ${B}: t = T + r<sub>${B}</sub>/c</td><td>${nsT(tB)} GPS · ${nsT(tB - 18)} UTC</td></tr>
  <tr><td>Δt = (r<sub>${A}</sub> − r<sub>${B}</sub>)/c</td><td><b>${fmt(dtms, 6)} ms</b> = Δr <b>${fmt((rA - rB) / 1000, 3)} km</b></td></tr></table>${svg}
  ${projHTML(row, A, B)}
  <p class="st">3. Step by step for ${foc}</p>
  <pre class="calc">${[[A, ra, a], [B, rb, b]].map(([s_, r, e]) => `${s_}: C1C ${fmt(r[1], 3)} m, C2W ${fmt(r[2], 3)} m
  P_IF = (f₁²·C1C − f₂²·C2W)/(f₁² − f₂²) = ${fmt(pif(r[1], r[2]), 3)} m
  + c·dt_s (satellite clock) ${fmt(r[4], 3)} m − c·δt_r (${s_}'s own solution) ${fmt(e.clk, 3)} m
  r_${s_} = ${fmt(r[3] + r[4] - e.clk, 3)} m`).join("\n")}
single difference ΔP = (P_IF + c·dt_s)_${A} − (P_IF + c·dt_s)_${B} = ${fmt(sdI, 3)} m (the satellite clock cancels; receiver clocks stay in as c·Δδt)
Δr measured = r_${A} − r_${B} = ${fmt(row.dr, 3)} m
Δr orbit    = |S − X_${A}| − |S − X_${B}| = ${fmt(row.pr, 3)} m (broadcast orbit, surveyed positions)
residual    = ${fmt(row.res, 3)} m</pre>
  <p class="st">4. The dotted line from all ${bl.n} shared satellites at this epoch</p>
  <p>ΔP<sub>i</sub> = |S<sub>i</sub> − X<sub>${A}</sub>| − |S<sub>i</sub> − X<sub>${B}</sub>| + c·Δδt, X<sub>${B}</sub> fixed at its surveyed position, start X<sub>${A}</sub> = X<sub>${B}</sub>. Rows of the design matrix: [u<sub>x</sub> u<sub>y</sub> u<sub>z</sub> 1], u = (X<sub>${A}</sub> − S<sub>i</sub>)/|X<sub>${A}</sub> − S<sub>i</sub>| (final values).</p>
  <div style="overflow-x:auto"><table class="shtab"><tr><th>Sat</th><th>ΔP<sub>i</sub> m</th><th>u<sub>x</sub></th><th>u<sub>y</sub></th><th>u<sub>z</sub></th><th>post-fit m</th></tr>${bl.rows.map(r => `<tr class="${r.sv === foc ? "sel" : ""}"><td>${r.sv}</td><td>${fmt(r.sd, 3)}</td><td>${fmt(r.u[0], 5)}</td><td>${fmt(r.u[1], 5)}</td><td>${fmt(r.u[2], 5)}</td><td>${fmt(r.post, 2)}</td></tr>`).join("")}</table></div>
  <pre class="calc">${bl.iters.map((d, i) => `iteration ${i + 1}: ΔX ${fmt(d[0], 3)}  ΔY ${fmt(d[1], 3)}  ΔZ ${fmt(d[2], 3)} m   Δ(c·Δδt) ${fmt(d[3], 3)} m`).join("\n")}
X_${A} = ${bl.X.map(v => fmt(v, 3)).join(", ")} m   c·Δδt = ${fmt(bl.d, 3)} m
X_${B} = ${G.stations[B].xyz.map(v => fmt(v, 3)).join(", ")} m (fixed)
baseline = |X_${A} − X_${B}| = <b>${fmt(bl.len / 1000, 6)} km</b> (surveyed ${fmt(bl.ref / 1000, 6)} km)</pre>
  ${oneSatHTML(A, B, foc)}`;
  drawOneSat(A, B, foc);
  const dd = $("#ddsel"); if (dd) dd.onchange = e => { S.dd2 = e.target.value || null; dvKey = ""; derivCard(); };
  S.devCheck = {dtms, dr: rA - rB, len: bl.len}; rxKey = ""; rinexBox(); }
function sharedBox() { const el = $("#shared"); if (!el || !GC) return; const k = Math.floor(S.T / 300), cvw = commonView(GC.A, GC.B, k);
  if (!SDDAY || SDDAY.key !== GC.A + GC.B) { SDDAY = {key: GC.A + GC.B, v: G.spp[GC.A].map((e, i) => sdBaseline(GC.A, GC.B, i))}; }
  if (!cvw) { el.innerHTML = `<p class="muted">No solution at both stations at this epoch.</p>`; return; }
  const ck = (r, p) => { const ok = Math.abs(r.need[p] - r.dr) <= 1000; return `<span class="${ok ? "ok" : "bad"}" title="${MAPS.find(m => m[0] === p)[1]} needs Δr ${fmt(r.need[p] / 1000, 1)} km">${ok ? "✓" : "✗"}</span>`; };
  const foc = S.hl || S.sel, bl = SDDAY.v[k], all = SDDAY.v.filter(Boolean).map(b => b.len).sort((a, b) => a - b);
  el.innerHTML = `<h3>Shared satellites now: ${cvw.rows.length} recorded by both ${GC.A} and ${GC.B} <span class="muted">(epoch ${hms(k * 300)} UTC)</span></h3>
  <div style="overflow-x:auto"><table class="shtab"><tr><th>Sat</th><th>r ${GC.A} km</th><th>r ${GC.B} km</th><th>Δr km<br><span class="muted">orbit</span></th><th>Δt ms</th><th>resid<br>m</th><th title="Flat disc, dual-pole, presenter's map">maps</th></tr>
  ${cvw.rows.map(r => `<tr class="click${r.sv === foc ? " sel" : ""}" data-sv="${r.sv}"><td><span class="sw" style="background:rgb(${r.col})"></span>${r.sv}${star(r.sv)}</td><td>${fmt(r.rA / 1000, 1)}</td><td>${fmt(r.rB / 1000, 1)}</td><td><b>${fmt(r.dr / 1000, 3)}</b><br><span class="muted">${fmt(r.pr / 1000, 3)}</span></td><td>${fmt(r.dr / C * 1000, 3)}</td><td>${fmt(r.res, 1)}</td><td style="letter-spacing:2px">${ck(r, "disc")}${ck(r, "dualpole")}${ck(r, "presenter")}</td></tr>`).join("")}</table></div>
  <p class="muted" style="margin:4px 0">Δr = r(${GC.A}) − r(${GC.B}), measured; orbit = the same from the broadcast orbit and the surveyed station positions. ✓/✗: the Δr each flat map needs is within 1 km of the measured Δr (hover for the value).</p>
  <p style="margin:6px 0 0"><b>Baseline from the shared satellites alone:</b> ${bl ? `<b class="ok">${fmt(bl.len / 1000, 3)} km</b> from ${bl.n} satellites at this epoch (surveyed ${fmt(bl.ref / 1000, 3)} km); day median ${fmt(all[all.length >> 1] / 1000, 3)} km over ${all.length} epochs` : "fewer than 5 shared satellites at this epoch"}.</p>
  <p style="margin:4px 0 0"><a href="#" id="exlink">How the timing works (pseudorange, travel time, two stations) →</a></p>
  ${dkOK() ? `<p style="margin:4px 0 0"><a href="#" id="dblink">Doppler zero crossings alone: <b>${fmt(DB.base_km, 3)} ± ${fmt(DB.sigma_km, 3)} km</b> from ${DB.n} pass pairs →</a></p>` : ""}`;
  const xl = $("#exlink"); if (xl) xl.onclick = e => { e.preventDefault(); openExplainer(); };
  const dl = $("#dblink"); if (dl) dl.onclick = e => { e.preventDefault(); setDop(true); setTimeout(() => $("#dbcard").scrollIntoView({behavior: "smooth"}), 100); };
  el.querySelectorAll("tr.click").forEach(tr => { tr.onmouseenter = () => { S.hl = tr.dataset.sv; dirty = true; }; tr.onmouseleave = () => { S.hl = null; dirty = true; }; tr.onclick = () => { S.sel = tr.dataset.sv; dirty = true; renderPanel(); }; }); }
function renderLive() {
  if (S.ev !== "gps" || !GC) return; const m = Math.floor(S.T / 15) + view.proj + S.sel + (S.hl || ""); if (m === lastLive) return; lastLive = m;
  $("#nowt").textContent = `${hms(S.T)} UTC`;
  const L = S.links; if (L) $("#linkfit").innerHTML = `Links that fit this map now: <b class="${L.fit === L.n ? "ok" : "bad"}">${L.fit} of ${L.n}</b> (${MAPS.find(m => m[0] === L.proj)[1].toLowerCase()}) <span class="muted">· epoch ${hms(L.te)} UTC; a link fits when the length this map draws is within 1 km of the measured range</span>`;
  derivCard().then(() => rinexBox()); sharedBox();
  const sh = SV.filter(sv => dopAt(GC.A, sv, S.T) != null && dopAt(GC.B, sv, S.T) != null);
  $("#nowtab").innerHTML = sh.length ? `<table><tr><th>Sat</th><th>${GC.A} Hz</th><th>${GC.B} Hz</th><th>${GC.A} m/s</th><th>${GC.B} m/s</th></tr>${sh.map(sv => { const a = dopAt(GC.A, sv, S.T), b = dopAt(GC.B, sv, S.T);
    return `<tr class="click${sv === S.sel ? " sel" : ""}" data-sv="${sv}"><td>${sv}${star(sv)}</td><td>${fmt(a, 1)}</td><td>${fmt(b, 1)}</td><td>${fmt(-a * LAM1, 1)}</td><td>${fmt(-b * LAM1, 1)}</td></tr>`; }).join("")}</table><p class="muted" style="margin:4px 0 0">Measured Doppler (Hz), both stations at once. m/s = range rate (−λ₁ × Doppler); negative = coming closer.</p>` : `<p class="muted">No satellite recorded at both stations right now.</p>`;
  document.querySelectorAll("#nowtab tr.click").forEach(tr => tr.onclick = () => { S.sel = tr.dataset.sv; dirty = true; renderPanel(); });
  if (m % 20 === 0 || !$("#chord").dataset.done) { plotChord(); $("#chord").dataset.done = 1; }
  plotDop();
}
function setupPlot(c) { const r = c.getBoundingClientRect(), d = window.devicePixelRatio || 1; c.width = r.width * d; c.height = r.height * d; const x = c.getContext("2d"); x.setTransform(d, 0, 0, d, 0, 0); return [x, r.width, r.height]; }
function plotDop() { const c = $("#dop"); if (!c) return; const [x, Wd, Hd] = setupPlot(c);
  const sv = S.sel && G.dop[GC.A][S.sel] ? S.sel : (GC.svs.find(s => dopAt(GC.A, s, S.T) != null) || GC.svs[0]);
  $("#doph").textContent = `${sv}: measured Doppler over the day (${GC.A} yellow, ${GC.B} blue); vertical lines = closest approach (zero crossing)`;
  let fm = 1; for (const k of [GC.A, GC.B]) for (const v of G.dop[k][sv] || []) if (v != null) fm = Math.max(fm, Math.abs(v));
  const X = t => t / 86400 * Wd, Y = f => Hd / 2 - f / fm * (Hd / 2 - 8);
  x.fillStyle = "#0b0e14"; x.fillRect(0, 0, Wd, Hd); x.strokeStyle = "#3a4250"; x.beginPath(); x.moveTo(0, Hd / 2); x.lineTo(Wd, Hd / 2); x.stroke();
  for (const [k, col] of [[GC.A, COLA], [GC.B, COLB]]) { x.fillStyle = col; (G.dop[k][sv] || []).forEach((v, i) => { if (v != null) x.fillRect(X(i * 60), Y(v), 1.6, 1.6); }); }
  for (const [L, col] of [[GC.tA, COLA], [GC.tB, COLB]]) for (const r of L) if (r.sv === sv) { const t = sod(r.t); x.strokeStyle = col; x.beginPath(); x.moveTo(X(t), 0); x.lineTo(X(t), Hd); x.stroke(); }
  x.strokeStyle = "#fff"; x.beginPath(); x.moveTo(X(S.T), 0); x.lineTo(X(S.T), Hd); x.stroke();
  x.fillStyle = "#9aa6b8"; x.font = "12px system-ui"; x.fillText(`±${fmt(fm, 0)} Hz`, 4, 12); x.fillText("00:00", 2, Hd - 3); x.fillText("24:00 UTC", Wd - 62, Hd - 3); }
function plotChord() { const c = $("#chord"); if (!c) return; const [x, Wd, Hd] = setupPlot(c);
  const v = G.spp[GC.A].map((e, k) => { const f = G.spp[GC.B][k]; return e && f ? Math.hypot(e.x[0] - f.x[0], e.x[1] - f.x[1], e.x[2] - f.x[2]) : null; });
  const ok = v.filter(q => q != null).sort((p, q) => p - q); if (!ok.length) return; const med = ok[ok.length >> 1], lo = med - 15, hi = med + 15;
  x.fillStyle = "#0b0e14"; x.fillRect(0, 0, Wd, Hd); x.strokeStyle = "#3a4250"; x.beginPath(); x.moveTo(0, Hd / 2); x.lineTo(Wd, Hd / 2); x.stroke();
  x.fillStyle = "#5fe08a"; v.forEach((q, k) => { if (q != null) x.fillRect(k / 287 * Wd - 1, Hd - (q - lo) / (hi - lo) * Hd - 1, 2.4, 2.4); });
  x.strokeStyle = "#fff"; x.beginPath(); x.moveTo(S.T / 86400 * Wd, 0); x.lineTo(S.T / 86400 * Wd, Hd); x.stroke();
  x.fillStyle = "#cfd8e6"; x.font = "12px system-ui"; x.fillText(`median ${fmt(med / 1000, 3)} km; band ±15 m; every 5 min, single-point solutions, no troposphere model`, 4, 13); }

/* ---------------- controls ---------------- */
function setProj(p) { if (p === view.proj) return; view.prev = view.proj; view.proj = p; view.morph = 0; view.t0 = performance.now();
  document.querySelectorAll("#maps button").forEach(b => b.classList.toggle("on", b.dataset.p === p)); fitView(p); renderPanel(); dirty = true; }
function fitView(p) {
  const a = ptOf(S.a), b = ptOf(S.b);
  if (p === "globe") { const m = gc(a, b, 2)[1]; view.lam0 = m[1]; view.phi0 = Math.max(-60, Math.min(60, m[0]));
    if (S.ev === "gps") { ext.globe = 26560 * 1.08; view.zoom.globe = 1; } else if (S.ev === "doris") { ext.globe = (R + 1350) * 1.05; view.zoom.globe = 1; }
    else { ext.globe = R * 1.05; view.zoom.globe = Math.max(1, Math.min(14, R * 1.05 / (gcKm(a, b) * 0.9 + 300))); }
    view.pan.globe = [0, 0]; landKey = ""; return; }
  if (S.ev === "gps") { view.zoom[p] = 1; view.pan[p] = [0, 0]; return; }
  const A = projKm(p, a[0], a[1]), B = projKm(p, b[0], b[1]), d = Math.hypot(A[0] - B[0], A[1] - B[1]) + 400;
  const z = Math.max(1, Math.min(14, ext[p] * 1.05 / d)); view.zoom[p] = z; const s = scaleOf(p);
  view.pan[p] = z <= 1.01 ? [0, 0] : [-(A[0] + B[0]) / 2 * s, (A[1] + B[1]) / 2 * s];
}
function setPair(a, b) { if (a == null || b == null || a === b) return; S.a = a; S.b = b; $("#pa").value = PL[a].name; $("#pb").value = PL[b].name;
  GC = gpsCtx(); const ev = EVP(); if (!avail(S.ev)) S.ev = (EVS.find(([k]) => avail(k)) || ["gps"])[0];
  S.sel = null; startTime(); renderCards(); fitView(view.proj); renderPanel(); dirty = true; landKey = ""; }
function avail(k) { return k === "gps" ? !!GC && GC.pairs.length > 0 : !!(EVP()[k] && EVP()[k].length); }
function startTime() { if (S.ev === "gps" && GC) { const t = GC.pairs.length ? Math.min(...GC.tA.filter(r => GC.svs.includes(r.sv)).map(r => sod(r.t)).filter(t => t > 3 * 3600)) : 6 * 3600; S.T = isFinite(t) ? t - 300 : 6 * 3600; S.speed = 60; }
  if (S.ev === "doris" && EVP().doris) { S.T = EVP().doris[0].ta - 240; S.speed = 10; }
  document.querySelectorAll("#speeds button").forEach(b => b.classList.toggle("on", +b.dataset.s === S.speed)); }
function renderCards() { $("#cards").innerHTML = EVS.map(([k, n]) => { const ok = avail(k), ev = EVP()[k];
  const sub = !ok ? "none for this pair" : k === "gps" ? `${GC.svs.length} satellites over both, ${GC.pairs.length} pairs` : k === "survey" ? `${fmt(ev[0].geod, 1)} km measured` : k === "doris" ? `${ev.length} segment${ev.length > 1 ? "s" : ""}` : `${ev.length} record${ev.length > 1 ? "s" : ""}`;
  return `<button class="card${ok ? "" : " off"}${k === S.ev ? " on" : ""}" data-k="${k}" ${ok ? "" : "disabled"}><b>${n}</b><span>${sub}</span></button>` + (k === "gps" && ok && S.ev === "gps" && dkOK() ? `<button class="dopbtn${S.dop ? " on" : ""}">Doppler (waterfall, S-curves)</button>` : ""); }).join("");
  document.querySelectorAll(".dopbtn").forEach(b => b.onclick = () => setDop(!S.dop)); $("#doptog").style.display = dkOK() ? "" : "none"; if (!dkOK() && S.dop) setDop(false);
  document.querySelectorAll(".card").forEach(c => c.onclick = () => { if (c.disabled) return; S.ev = c.dataset.k; S.sel = null; startTime(); renderCards(); fitView(view.proj); renderPanel(); dirty = true; landKey = ""; });
  $("#time").classList.toggle("hide", !(S.ev === "gps" || S.ev === "doris")); $("#labbox").style.display = S.ev === "gps" ? "" : "none"; resize(); }
function placeFromInput(v) { v = v.trim().toLowerCase(); let i = PL.findIndex(p => p.name.toLowerCase() === v); if (i < 0) i = PL.findIndex(p => p.name.toLowerCase().startsWith(v)); if (i < 0) i = PL.findIndex(p => p.name.toLowerCase().includes(v)); return i < 0 ? null : i; }
const COLS = {lw: {el: "#left", side: 1, mn: 170, mx: 460, def: 230, wide: 380}, rw: {el: "#right", side: -1, mn: 320, mx: 1100, def: 440, wide: 900}};
function setCol(k, w, save = true) { const c = COLS[k], root = document.documentElement, other = k === "lw" ? colW("rw") : colW("lw"), room = window.innerWidth - other - 380;
  w = Math.round(Math.max(c.mn, Math.min(c.mx, room, w))); root.style.setProperty("--" + k, w + "px"); resize(); dirty = true;
  if (save) { try { localStorage.setItem("pe_" + k, w); } catch (e) {} lastLive = -1; dkKey = ""; rxKey = ""; if (S.dop) renderDop(); } }
const colW = k => $(COLS[k].el).getBoundingClientRect().width;
function initResize() {
  for (const k in COLS) { let v = 0; try { v = +localStorage.getItem("pe_" + k); } catch (e) {} if (v) document.documentElement.style.setProperty("--" + k, v + "px"); }
  for (const [id, k] of [["#lgrip", "lw"], ["#rgrip", "rw"]]) { const g = $(id), c = COLS[k]; if (!g) continue;
    g.addEventListener("pointerdown", e => { e.preventDefault(); const x0 = e.clientX, w0 = colW(k); document.body.classList.add("dragging"); try { g.setPointerCapture(e.pointerId); } catch (_) {}
      const mv = ev => setCol(k, w0 + c.side * (ev.clientX - x0), false);
      const up = () => { g.removeEventListener("pointermove", mv); g.removeEventListener("pointerup", up); document.body.classList.remove("dragging"); setCol(k, colW(k)); };
      g.addEventListener("pointermove", mv); g.addEventListener("pointerup", up); });
    g.addEventListener("dblclick", () => setCol(k, colW(k) < (c.def + c.wide) / 2 ? c.wide : c.def));
    g.addEventListener("keydown", e => { if (e.key === "ArrowLeft" || e.key === "ArrowRight") { e.preventDefault(); e.stopPropagation(); setCol(k, colW(k) + (e.key === "ArrowRight" ? 1 : -1) * c.side * (e.shiftKey ? 100 : 20)); } }); }
  $("#widebtn").onclick = () => setCol("rw", colW("rw") < 670 ? 900 : 440); }
function gripTest() { const g = $("#rgrip"), r = g.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + 200, w0 = colW("rw");
  const ev = (t, cx) => new PointerEvent(t, {bubbles: true, clientX: cx, clientY: y, pointerId: 1, pointerType: "mouse", isPrimary: true, buttons: 1});
  g.dispatchEvent(ev("pointerdown", x)); g.dispatchEvent(ev("pointermove", x - 150)); g.dispatchEvent(ev("pointermove", x - 300)); g.dispatchEvent(ev("pointerup", x - 300));
  const w1 = colW("rw"); g.focus(); g.dispatchEvent(new KeyboardEvent("keydown", {key: "ArrowRight", bubbles: true})); const w2 = colW("rw");
  g.dispatchEvent(new MouseEvent("dblclick", {bubbles: true})); const w3 = colW("rw");
  document.body.dataset.griptest = `${Math.round(w0)}>${Math.round(w1)}>${Math.round(w2)}>${Math.round(w3)}`; try { localStorage.removeItem("pe_rw"); } catch (e) {} }
function init() { initResize(); $("#exbtn").onclick = () => openExplainer(); $(".bigclose").onclick = closeBig; $("#bigview").onclick = e => { if (e.target.id === "bigview") closeBig(); };
  const names = [...new Set(PL.map(p => p.name))].sort();
  $("#places").innerHTML = names.map(n => `<option value="${esc(n)}">`).join("");
  $("#presets").innerHTML = `<option value="">Presets…</option>` + PRESETS.map(([a, b], i) => `<option value="${i}">${esc(a.split(",")[0])} ↔ ${esc(b.split(",")[0])}</option>`).join("");
  $("#presets").onchange = e => { const p = PRESETS[+e.target.value]; if (p) setPair(PIDX[p[0]], PIDX[p[1]]); e.target.value = ""; };
  for (const [id, k] of [["#pa", "a"], ["#pb", "b"]]) $(id).onchange = e => { const i = placeFromInput(e.target.value); if (i == null) { e.target.value = PL[S[k]].name; return; } k === "a" ? setPair(i, S.b) : setPair(S.a, i); };
  $("#swap").onclick = () => setPair(S.b, S.a); $("#doptog").onclick = () => setDop(!S.dop);
  $("#maps").innerHTML = MAPS.map(([p, n]) => `<button data-p="${p}" class="${p === view.proj ? "on" : ""}">${n}</button>`).join("");
  document.querySelectorAll("#maps button").forEach(b => b.onclick = () => setProj(b.dataset.p));
  $("#play").onclick = () => { S.playing = !S.playing; };
  $("#speeds").innerHTML = [1, 10, 60, 600].map(s => `<button data-s="${s}">${s}×</button>`).join("");
  document.querySelectorAll("#speeds button").forEach(b => b.onclick = () => { S.speed = +b.dataset.s; document.querySelectorAll("#speeds button").forEach(q => q.classList.toggle("on", q === b)); });
  $("#scrub").oninput = e => { S.T = +e.target.value; dirty = true; };
  $("#lab").onchange = e => { S.labels = e.target.checked; dirty = true; };
  // map interaction
  let drag = null;
  cv.onmousedown = e => { drag = {x: e.clientX, y: e.clientY, lam: view.lam0, phi: view.phi0, pan: view.pan[view.proj].slice(), moved: false}; };
  window.addEventListener("mouseup", e => { if (drag && !drag.moved) click(e); drag = null; });
  cv.onmousemove = e => { const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top;
    if (drag) { const dx = e.clientX - drag.x, dy = e.clientY - drag.y; if (Math.abs(dx) + Math.abs(dy) > 3) drag.moved = true;
      if (view.proj === "globe") { const k = 0.25 / view.zoom.globe * (ext.globe / R) * 0.4; view.lam0 = drag.lam - dx * k; view.phi0 = Math.max(-89, Math.min(89, drag.phi + dy * k)); }
      else view.pan[view.proj] = [drag.pan[0] + dx, drag.pan[1] + dy]; dirty = true; return; }
    hoverAt(x, y); };
  cv.onmouseleave = () => { S.hover = null; S.hl = null; $("#tip").style.display = "none"; dirty = true; };
  cv.addEventListener("wheel", e => { e.preventDefault(); const p = view.proj, f = e.deltaY < 0 ? 1.18 : 1 / 1.18, z0 = view.zoom[p], z1 = Math.max(.5, Math.min(400, z0 * f));
    const r = cv.getBoundingClientRect(), mx = e.clientX - r.left - W / 2, my = e.clientY - r.top - H / 2, k = z1 / z0;
    view.pan[p] = [mx - (mx - view.pan[p][0]) * k, my - (my - view.pan[p][1]) * k]; view.zoom[p] = z1; dirty = true; }, {passive: false});
  window.addEventListener("keydown", e => { if (e.target.tagName === "INPUT" && e.target.type !== "checkbox") return;
    if (e.key === "Escape" && bigFrom) { closeBig(); return; }
    if (e.code === "Space") { e.preventDefault(); S.playing = !S.playing; }
    else if (e.key === "ArrowRight") { S.T = Math.min(86399, S.T + 60); dirty = true; } else if (e.key === "ArrowLeft") { S.T = Math.max(0, S.T - 60); dirty = true; }
    else if (e.key === "Escape" && S.dop && S.iso) { S.iso = null; drawWFs(); renderIso(); } else if (e.key === "Escape" && S.dop) setDop(false); else if (e.key === "Escape") { S.sel = null; S.hover = null; $("#tip").style.display = "none"; renderPanel(); dirty = true; } });
  resize(); readHash(); requestAnimationFrame(loop);
}
let linkSegs = [], dotSeg = null;
function segD(p, a, b) { const dx = b[0] - a[0], dy = b[1] - a[1], t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy || 1))); return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy); }
function hoverAt(x, y) { const L = landAt(x, y), tip = $("#tip"); let h = null;
  for (const q of hits) if (Math.hypot(q[0] - x, q[1] - y) < 9) h = q;
  if (!h && S.ev === "gps") { let bd = 5; for (const [a, b, sv] of linkSegs) { const d = segD([x, y], a, b); if (d < bd && S.cv && S.cv.rows.some(r => r.sv === sv)) { bd = d; h = [x, y, sv]; } } }
  const nh = h ? h[2] : null; if (nh !== S.hl) { S.hl = nh; dirty = true; lastLive = -1; }
  if (h) { tip.textContent = `${h[2]}${S.cv && S.cv.rows.some(r => r.sv === h[2]) ? ": recorded by both stations" : ""} (click to follow)`; }
  if (L !== S.hover) { S.hover = L; dirty = true; }
  if (h || L) { if (!h) tip.textContent = L.name; tip.style.display = "block"; tip.style.left = Math.min(W - tip.offsetWidth - 6, x + 14) + "px"; tip.style.top = (y + 16) + "px"; } else tip.style.display = "none"; }
function click(e) { const r = cv.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let best = null, bd = 12;
  for (const q of hits) { const d = Math.hypot(q[0] - x, q[1] - y); if (d < bd) { bd = d; best = q[2]; } }
  if (dotSeg && (S.hl || S.sel) && segD([x, y], dotSeg[0], dotSeg[1]) < 7) { if (!S.sel) S.sel = S.hl; renderPanel(); dirty = true; setTimeout(() => { const d = $("#deriv"); if (d) d.scrollIntoView({behavior: "smooth"}); }, 300); return; }
  if (best === null && S.hl) best = S.hl; if (best !== null && best !== S.sel) { S.sel = best; renderPanel(); dirty = true; } }
function loop(ts) {
  const dt = lastFrame ? Math.min(.1, (ts - lastFrame) / 1000) : 0; lastFrame = ts;
  if (view.morph < 1) { view.morph = Math.min(1, (ts - view.t0) / 800); dirty = true; }
  const timed = S.ev === "gps" && GC || S.ev === "doris" && EVP().doris;
  if (timed && S.playing) { S.T += dt * S.speed; if (S.T >= 86399) S.T = 0; dirty = true; }
  if (timed) { const sc = $("#scrub"); sc.value = S.T; $("#clock").textContent = `${S.ev === "doris" ? DO.date : G.day} ${hms(S.T)} UTC`; $("#play").textContent = S.playing ? "❚❚" : "▶";
    if (Math.floor(S.T / 300) !== lastEpoch) { lastEpoch = Math.floor(S.T / 300); if (S.ev === "gps" && ($("#rawd").open || $("#howd").open)) { $("#raw").innerHTML = gpsRaw(); $("#how").innerHTML = gpsHow(); bindRows(); } } }
  if (S.dop) drawScurve(); else if (dirty || timed) { draw(ts); dirty = false; } if (timed) renderLive();
  requestAnimationFrame(loop);
}
let lastEpoch = -1;
function bindRows() { document.querySelectorAll("#raw tr.click").forEach(tr => tr.onclick = () => { S.sel = tr.dataset.sv || S.sel; if (tr.dataset.t) { S.T = +tr.dataset.t - 120; S.playing = false; } dirty = true; renderPanel(); }); }
function readHash() { const h = new URLSearchParams(location.hash.slice(1));
  const a = h.get("a") ? placeFromInput(h.get("a")) : S.a, b = h.get("b") ? placeFromInput(h.get("b")) : S.b;
  GC = null; S.a = a; S.b = b; GC = gpsCtx(); if (h.get("e")) S.ev = h.get("e"); setPair(a, b);
  if (h.get("p")) { view.proj = h.get("p"); view.prev = null; view.morph = 1; document.querySelectorAll("#maps button").forEach(x => x.classList.toggle("on", x.dataset.p === view.proj)); fitView(view.proj); }
  if (h.get("t")) S.T = sod(h.get("t")); if (h.get("sv")) S.sel = h.get("sv"); if (h.get("pause")) S.playing = false;
  if (h.get("scroll")) setTimeout(() => { const el = document.getElementById(h.get("scroll")); if (el) el.closest(".box").scrollIntoView(); }, 1500);
  if (h.get("dop")) setTimeout(() => { setDop(true); if (h.get("sv")) { const i = DK.comp.findIndex(q => q.sv === h.get("sv")); if (i >= 0) { S.dkRow = i; renderDop(); } } if (h.get("iso")) { const i = PS.findIndex(p => p.st === "KIRI" && p.sv === h.get("iso")); if (i >= 0) isoPick(i); } if (h.get("dbgrid")) { S.dbgrid = true; renderDop(); } if (h.get("dd2")) S.dd2 = h.get("dd2"); if (h.get("db")) setTimeout(() => $("#dbcard").scrollIntoView(), 300); if (h.get("dscroll")) setTimeout(() => $("#dopview").scrollTop = +h.get("dscroll"), 300); }, 200);
  if (h.get("hl")) S.hl = h.get("hl"); if (h.get("dd2")) S.dd2 = h.get("dd2"); if (h.get("dscr")) setTimeout(() => { const d = $("#" + h.get("dscr")); if (d) { d.scrollIntoView(); if (h.get("dsoff")) $("#right").scrollTop += +h.get("dsoff"); } }, 2500); if (h.get("feat")) { S.feat = h.get("feat"); S.ftab = h.get("ftab") || null; }
  if (h.get("griptest")) setTimeout(gripTest, 500); if (h.get("big")) setTimeout(() => openBig(h.get("big")), 3500); if (h.get("ex")) setTimeout(() => openExplainer().then(() => { if (h.get("exs")) $(".bigin").scrollTop = +h.get("exs"); }), 2500); if (h.get("rw")) setCol("rw", +h.get("rw"), false);
  if (h.get("zoom")) view.zoom[view.proj] *= +h.get("zoom");
  renderPanel(); dirty = true;
  if (h.get("hover")) { const [la, lo] = h.get("hover").split(",").map(Number); setTimeout(() => { draw(0); const q = scr(la, lo); hoverAt(q[0], q[1]); draw(0); }, 300); } }


/* ---------------- Doppler view (Doppler Kit outputs, KIRI and NAUR) ---------------- */
const DK = JSON.parse(document.getElementById("d-dk").textContent);
S.dop = false; S.dkRow = null;
const dkOK = () => S.ev === "gps" && GC && [GC.A, GC.B].sort().join() === "KIRI,NAUR";
const stCol = code => code === GC.A ? COLA : COLB;
// orbit-predicted closest approaches at each station (broadcast ephemeris, measurements/gnss_doppler/tca), matched to the Doppler Kit pass
function dkOrbitDt(r) { const near = (st, t) => G.tca.find(q => q.st === st && q.sv === r.sv && q.tp && Math.abs(sod(q.t) - sod(t)) < 900);
  const k = near("KIRI", r.tk), n = near("NAUR", r.tn); return k && n ? sod(k.tp) - sod(n.tp) : null; }
function dkDefault() { let best = 0, bt = 1e9; DK.comp.forEach((r, i) => { const t = sod(r.tk.slice(0, 8)); const d = t - S.T; if (d >= 0 && d < bt) { bt = d; best = i; } }); return best; }
function setDop(on) { S.dop = on && dkOK(); $("#dopview").style.display = S.dop ? "" : "none"; $("#doptog").textContent = S.dop ? "← Back to the map" : "Doppler";
  document.querySelectorAll(".dopbtn").forEach(b => b.classList.toggle("on", S.dop)); if (S.dop) { if (S.dkRow == null) S.dkRow = dkDefault(); renderDop(); } dirty = true; }
function renderDop() { const r = DK.comp[S.dkRow], img = k => DK.img[k] ? `<img src="data:image/jpeg;base64,${DK.img[k]}" alt="${k}">` : "";
  const ord = [GC.A, GC.B], name = c => c === "KIRI" ? "Tarawa (KIRI)" : "Nauru (NAUR)";
  const od = dkOrbitDt(r);
  $("#dopview").innerHTML = `<div class="dv"><p class="cap">Rendered by Doppler Kit from the raw RINEX Doppler (D1C). The waterfall is drawn from the measured Doppler; RINEX holds no spectrum.</p>
  <h3>Featured passes</h3><div class="feat">${[...FEAT].map(sv => `<button data-f="${sv}" class="${S.feat === sv ? "on" : ""}">★ ${sv}</button>`).join("")}</div>
  ${S.feat ? featPage(S.feat, ord, name) : ""}
  ${dbCard()}
  <h3>Every pass at both islands <span class="muted" style="font-weight:400">· hover a curve for its satellite, click it to isolate and work it out</span> <button id="isoall" class="sbtn">Show all</button></h3>
  <div class="two">${ord.map(c => `<figure><figcaption style="color:${stCol(c)}">${name(c)}: ${PS.filter(p => p.st === c).length} passes (GPS, Galileo, QZSS)</figcaption><canvas class="wf" data-st="${c}"></canvas></figure>`).join("")}</div>
  <p class="cap">Drawn here from the Doppler Kit trace of each pass (measured Doppler, every 60 s). x = offset from 1575.42 MHz, y = time of day (UTC), colour = signal strength S1C.</p>
  <div id="isopanel"></div>
  <h3>Waterfalls, 1 Nov 2026 (Doppler Kit renders, G06 pass marked)</h3><div class="two">${ord.map(c => `<figure><figcaption style="color:${stCol(c)}">${name(c)}</figcaption>${wimg("G06_" + c + "_waterfall")}</figure>`).join("")}</div>
  <h3>S-curves: <select id="dkpick">${DK.comp.map((q, i) => `<option value="${i}" ${i === S.dkRow ? "selected" : ""}>${q.sv} (KIRI pass ${q.kp}, NAUR pass ${q.np}), closest approach ${q.tk.slice(0, 8)} UTC</option>`).join("")}</select></h3>
  <p class="stat"><b>${r.sv}</b>: zero crossings (cubic) KIRI ${r.tk.slice(0, 10)} UTC, NAUR ${r.tn.slice(0, 10)} UTC. Measured ΔT (KIRI − NAUR) <b>${fmt(r.dt, 3)} s</b>; orbit ΔT <b>${od == null ? "n/a" : fmt(od, 3) + " s"}</b>.</p>
  <canvas id="dkcv" class="scurve"></canvas>
  ${FEAT.has(r.sv) ? `<p class="cap">Doppler Kit S-curve renders for ${r.sv}★ (all tabs: Featured passes above):</p><div class="two">${ord.map(c => `<figure><figcaption style="color:${stCol(c)}">${name(c)}</figcaption>${wimg(`${r.sv}_${c}_scurve`)}</figure>`).join("")}</div>` : `<p class="cap">Doppler Kit renders of every tab are embedded for the featured passes ★ G06, G09, G28 and G29.</p>`}
  <h3>Doppler Kit fits per station</h3><table class="dkt"><tr><th>Sat</th><th>KIRI t₀ UTC</th><th>KIRI v m/s</th><th>KIRI d km</th><th>NAUR t₀ UTC</th><th>NAUR v m/s</th><th>NAUR d km</th><th>ΔT cubic s</th><th>ΔT orbit s</th></tr>
  ${DK.comp.map((q, i) => { const o = dkOrbitDt(q); return `<tr class="click${i === S.dkRow ? " sel" : ""}" data-i="${i}"><td>${q.sv}${star(q.sv)}</td><td>${q.t0k.slice(0, 8)}</td><td>${fmt(q.vk, 1)}</td><td>${fmt(q.dk, 1)}</td><td>${q.t0n.slice(0, 8)}</td><td>${fmt(q.vn, 1)}</td><td>${fmt(q.dn, 1)}</td><td>${fmt(q.dt, 3)}</td><td>${o == null ? "" : fmt(o, 3)}</td></tr>`; }).join("")}</table></div>`;
  document.querySelectorAll(".feat button").forEach(b => b.onclick = () => { S.feat = S.feat === b.dataset.f ? null : b.dataset.f; const i = DK.comp.findIndex(q => q.sv === S.feat); if (i >= 0) S.dkRow = i; renderDop(); });
  document.querySelectorAll(".ftabs button").forEach(b => b.onclick = () => { S.ftab = b.dataset.t; renderDop(); });
  $("#dbpick").onchange = e => { S.dbi = +e.target.value; renderDop(); setTimeout(() => $("#dbcard").scrollIntoView(), 50); }; drawDB();
  $("#dbgridb").onclick = () => { S.dbgrid = !S.dbgrid; renderDop(); setTimeout(() => $("#dbcard").scrollIntoView(), 50); };
  document.querySelectorAll(".dbc").forEach(d => d.onclick = () => { S.dbi = +d.dataset.i; renderDop(); setTimeout(() => $("#dbs").scrollIntoView({block: "center"}), 50); });
  document.querySelectorAll(".dbc canvas").forEach(c => drawMini(c, DB.pairs[+c.dataset.i]));
  $("#isoall").onclick = () => { S.iso = null; drawWFs(); renderIso(); };
  document.querySelectorAll("canvas.wf").forEach(c => { c.onmousemove = e => wfHover(c, e); c.onmouseleave = () => { $("#wftip").style.display = "none"; }; c.onclick = e => wfClick(c, e); });
  drawWFs(); renderIso(); drawRC($(".fpage") || undefined);
  $("#dkpick").onchange = e => { S.dkRow = +e.target.value; renderDop(); };
  document.querySelectorAll(".dkt tr.click").forEach(tr => tr.onclick = () => { S.dkRow = +tr.dataset.i; renderDop(); $("#dkpick").scrollIntoView({block: "start"}); });
  dkKey = ""; drawScurve(); }
let dkKey = "";
/* ---------------- distance from the Doppler zero crossings alone ---------------- */
const DB = JSON.parse(document.getElementById("d-dopbase").textContent);
function dbCard() { if (S.dbi == null) S.dbi = 0; const p = DB.pairs[S.dbi], it = DB.iters, last = it[it.length - 1], sd = SDDAY && SDDAY.v.filter(Boolean).map(b => b.len).sort((a, b) => a - b);
  return `<div class="box" id="dbcard"><h3>Distance from the Doppler zero crossings alone</h3>
  <div class="dbsum"><div><span class="muted">Doppler zero crossings only</span><b class="ok">${fmt(DB.base_km, 3)} ± ${fmt(DB.sigma_km, 3)} km</b><span>${DB.n} pass pairs, no pseudoranges</span></div>
  <div><span class="muted">Pseudorange single differences</span><b>${sd ? fmt(sd[sd.length >> 1] / 1000, 3) + " km" : "–"}</b><span>day median, ${sd ? sd.length : 0} epochs</span></div>
  <div><span class="muted">Survey (NGL IGS20 positions)</span><b>${fmt(DB.survey_km, 3)} km</b><span>KIRI to NAUR, straight line</span></div></div>
  <h3 style="margin-top:12px">${DB.n} pass pairs: pick one <select id="dbpick">${DB.pairs.map((q, i) => `<option value="${i}" ${i === S.dbi ? "selected" : ""}>${q.sv}${star(q.sv)} · KIRI ${hms(q.tK)} · ΔT ${fmt(q.dTmeas, 3)} s</option>`).join("")}</select></h3>
  <button id="dbgridb" class="sbtn" style="margin:0 0 8px">${S.dbgrid ? "Hide" : "Show all"} ${DB.n}</button>
  ${S.dbgrid ? `<div class="dbgrid">${DB.pairs.map((q, i) => `<div class="dbc${i === S.dbi ? " on" : ""}" data-i="${i}"><canvas data-i="${i}"></canvas><span>${q.sv}${star(q.sv)} ΔT ${fmt(q.dTmeas, 1)} s</span></div>`).join("")}</div>` : ""}
  <p class="muted" style="margin:4px 0">Closest approach (Doppler zero crossing) at both stations, selected pair:</p>
  <canvas id="dbs" class="plot" style="height:230px"></canvas>
  <p>${p.sv}: KIRI ${nsT(p.tK).slice(0, 12)} GPS (σ ${fmt(p.sK, 3)} s), NAUR ${nsT(p.tN).slice(0, 12)} GPS (σ ${fmt(p.sN, 3)} s). Measured ΔT = t<sub>K</sub> − t<sub>N</sub> = <b>${fmt(p.dTmeas, 3)} s</b>; from the solved position ${fmt(p.dTpred, 3)} s; residual ${fmt(p.resid, 3)} s.</p>
  <canvas id="dbx" class="plot" style="height:260px"></canvas>
  <details><summary>Equations and iterations</summary><div><pre class="calc">closest approach at station X: the root of f(t, X) = (S(t) − X) · V(t) = 0
  S, V, A = position, velocity, acceleration of the satellite from the broadcast orbit, ground-fixed (ECEF), signal travel time included; times in GPS time
  solve for t by Newton: t ← t − f / f',  f' = |V|² + (S − X) · A
observation per pass pair: ΔT_i = t_K,i − t_N,i (measured, cubic zero crossings of the raw Doppler)
model: ΔT_i = t_K(X_K) − t_N(X_NAUR) + τ,  X_NAUR fixed (surveyed); τ = one common receiver-time offset
unknowns: KIRI latitude, longitude (on the WGS84 ellipsoid at NAUR's height, ${fmt(DB.h_held_m, 1)} m) and τ; start at NAUR's position
partials: ∂t_K/∂X = V / (|V|² + (S − X) · A);  ∂X/∂(lat, lon) from the ellipsoid
weights: 1 / (σ_K² + σ_N²), the cubic-fit sigmas
${it.map((q, i) => `iteration ${i + 1}: Δlat ${q.dlat_deg.toExponential(3)}°  Δlon ${q.dlon_deg.toExponential(3)}°  Δτ ${fmt(q.dtau, 4)} s  → baseline ${fmt(q.base_km, 3)} km (rms before step ${fmt(q.rms_s, 3)} s)`).join("\n")}
KIRI solved: ${fmt(DB.lat, 6)}°, ${fmt(DB.lon, 6)}°  (survey ${fmt(DB.lat_survey, 6)}°, ${fmt(DB.lon_survey, 6)}°; ${fmt(DB.shift_from_survey_km * 1000, 0)} m apart)
X_K = ${DB.X_K.map(v => fmt(v, 1)).join(", ")} m   τ = ${fmt(DB.tau_s, 4)} s
baseline = |X_K − X_NAUR| = ${fmt(DB.base_km, 3)} km, formal error ${fmt(DB.sigma_km, 3)} km (σ₀ ${fmt(DB.s0, 2)}), rms residual ${fmt(DB.rms_s, 3)} s over ${DB.n} pairs</pre>
  <table class="shtab"><tr><th>Sat</th><th>t<sub>K</sub> GPS</th><th>t<sub>N</sub> GPS</th><th>ΔT meas s</th><th>ΔT solved s</th><th>resid s</th></tr>${DB.pairs.map((q, i) => `<tr class="${i === S.dbi ? "sel" : ""}"><td>${q.sv}${star(q.sv)}</td><td>${nsT(q.tK).slice(0, 12)}</td><td>${nsT(q.tN).slice(0, 12)}</td><td>${fmt(q.dTmeas, 3)}</td><td>${fmt(q.dTpred, 3)}</td><td>${fmt(q.resid, 3)}</td></tr>`).join("")}</table></div></details></div>`; }
function drawMini(c, p) { const [x, Wd, Hd] = setupPlot(c), t0 = Math.min(p.tK, p.tN) - 1500, t1 = Math.max(p.tK, p.tN) + 1500; let fm = 1; const pts = {};
  for (const k of ["KIRI", "NAUR"]) { pts[k] = []; for (let m = Math.floor(t0 / 60); m <= Math.ceil(t1 / 60); m++) { const v = G.dop[k][p.sv] && G.dop[k][p.sv][m]; if (v != null) { pts[k].push([m * 60, v]); fm = Math.max(fm, Math.abs(v)); } } }
  const X = t => (t - t0) / (t1 - t0) * Wd, Y = f => Hd / 2 - f / fm * (Hd / 2 - 4);
  x.fillStyle = "#0b0e14"; x.fillRect(0, 0, Wd, Hd); x.strokeStyle = "#3a4250"; x.beginPath(); x.moveTo(0, Hd / 2); x.lineTo(Wd, Hd / 2); x.stroke();
  for (const k of ["KIRI", "NAUR"]) { x.fillStyle = k === "KIRI" ? COLA : COLB; for (const [t, f] of pts[k]) x.fillRect(X(t) - 1, Y(f) - 1, 2, 2); }
  for (const [t, col] of [[p.tK, COLA], [p.tN, COLB]]) { x.strokeStyle = col; x.beginPath(); x.moveTo(X(t), 0); x.lineTo(X(t), Hd); x.stroke(); } }
function drawDB() { const p = DB.pairs[S.dbi], c = $("#dbs"); if (!c) return; let [x, Wd, Hd] = setupPlot(c);
  const t0 = Math.min(p.tK, p.tN) - 1500, t1 = Math.max(p.tK, p.tN) + 1500, pts = {}; let fm = 1;
  for (const k of ["KIRI", "NAUR"]) { pts[k] = []; for (let m = Math.floor(t0 / 60); m <= Math.ceil(t1 / 60); m++) { const v = G.dop[k][p.sv] && G.dop[k][p.sv][m]; if (v != null) { pts[k].push([m * 60, v]); fm = Math.max(fm, Math.abs(v)); } } }
  const L = 60, X = t => L + (t - t0) / (t1 - t0) * (Wd - L - 10), Y = f => Hd / 2 - f / fm * (Hd / 2 - 16);
  x.fillStyle = "#0b0e14"; x.fillRect(0, 0, Wd, Hd); x.strokeStyle = "#5a6475"; x.beginPath(); x.moveTo(L, Hd / 2); x.lineTo(Wd, Hd / 2); x.stroke();
  for (const k of ["KIRI", "NAUR"]) { x.fillStyle = k === "KIRI" ? COLA : COLB; for (const [t, f] of pts[k]) x.fillRect(X(t) - 2, Y(f) - 2, 4, 4); }
  for (const [t, col, k] of [[p.tK, COLA, "KIRI"], [p.tN, COLB, "NAUR"]]) { x.strokeStyle = col; x.lineWidth = 2; x.beginPath(); x.moveTo(X(t), 8); x.lineTo(X(t), Hd - 8); x.stroke(); x.lineWidth = 1; }
  const ya = 22; x.strokeStyle = "#fff"; x.beginPath(); x.moveTo(X(p.tK), ya); x.lineTo(X(p.tN), ya); x.stroke(); x.fillStyle = "#fff"; x.font = "bold 14px system-ui"; x.textAlign = "center"; x.fillText(`ΔT = ${fmt(p.dTmeas, 3)} s`, (X(p.tK) + X(p.tN)) / 2, ya - 6);
  x.textAlign = "right"; x.font = "12px system-ui"; x.fillStyle = "#9aa6b8"; x.fillText(`±${fmt(fm, 0)} Hz`, L - 4, 16); x.textAlign = "left"; x.fillText(`${p.sv} measured Doppler, KIRI yellow, NAUR blue (every 60 s); lines: closest approach (Doppler zero crossing), cubic fit`, L + 4, Hd - 6);
  const c2 = $("#dbx"); [x, Wd, Hd] = setupPlot(c2); const v = DB.pairs.map(q => q.dTmeas), lo = Math.min(...v) - 50, hi = Math.max(...v) + 50, Lx = 64, B = 30;
  const XX = t => Lx + (t - lo) / (hi - lo) * (Wd - Lx - 12), YY = t => Hd - B - (t - lo) / (hi - lo) * (Hd - B - 12);
  x.fillStyle = "#0b0e14"; x.fillRect(0, 0, Wd, Hd); x.strokeStyle = "#5a6475"; x.beginPath(); x.moveTo(XX(lo), YY(lo)); x.lineTo(XX(hi), YY(hi)); x.stroke();
  DB.pairs.forEach((q, i) => { x.fillStyle = i === S.dbi ? "#00e5ff" : "#5fe08a"; x.beginPath(); x.arc(XX(q.dTpred), YY(q.dTmeas), i === S.dbi ? 6 : 4, 0, 7); x.fill(); });
  x.fillStyle = "#9aa6b8"; x.font = "12px system-ui"; x.fillText("x: ΔT predicted from the solved KIRI position (s)   y: ΔT measured (s)   line: equal", Lx, Hd - 8);
  for (const t of [-1000, 0, 1000]) if (t > lo && t < hi) { x.fillText(fmt(t, 0), XX(t) - 10, Hd - B + 14); x.textAlign = "right"; x.fillText(fmt(t, 0), Lx - 4, YY(t) + 4); x.textAlign = "left"; } }
/* ---------------- interactive waterfall over every Doppler Kit pass ---------------- */
const PS = JSON.parse(document.getElementById("d-passes").textContent), F1 = 1575.42e6, WFH = {};
const CMAP = [[0, [44, 16, 92]], [.35, [138, 34, 106]], [.65, [230, 93, 47]], [1, [252, 255, 164]]];
function cmap(v) { v = Math.max(0, Math.min(1, v)); let i = 0; while (i < CMAP.length - 2 && v > CMAP[i + 1][0]) i++; const [a, ca] = CMAP[i], [b, cb] = CMAP[i + 1], f = (v - a) / (b - a); return `rgb(${ca.map((x, k) => Math.round(x + (cb[k] - x) * f)).join(",")})`; }
const SYSC = {G: "rgb(255,159,64)", E: "rgb(80,220,140)", J: "rgb(190,120,255)"};
const hhmm = t => hms(t).slice(0, 5);
function drawWFs() { document.querySelectorAll("canvas.wf").forEach(drawWF); }
function drawWF(c) { const st = c.dataset.st, [x, Wd, Hd] = setupPlot(c), L = 56, B = 34, T = 8, Rm = 10, KHZ = 6;
  const X = f => L + (f / 1000 + KHZ) / (2 * KHZ) * (Wd - L - Rm), Y = t => Hd - B - (t + 60) / (86460) * (Hd - B - T);
  x.fillStyle = "#08090d"; x.fillRect(0, 0, Wd, Hd); x.font = "12px system-ui"; x.fillStyle = "#9aa6b8";
  for (let k = -KHZ; k <= KHZ; k += 2) { x.strokeStyle = k === 0 ? "#5a6475" : "#1a2230"; x.lineWidth = k === 0 ? 2 : 1; x.beginPath(); x.moveTo(X(k * 1000), T); x.lineTo(X(k * 1000), Hd - B); x.stroke(); x.textAlign = "center"; x.fillText(k, X(k * 1000), Hd - B + 15); }
  x.fillText("offset from 1575.42 MHz (kHz)", (L + Wd) / 2, Hd - 4); x.textAlign = "right";
  for (let h = 0; h <= 24; h += 3) { x.strokeStyle = "#1a2230"; x.lineWidth = 1; x.beginPath(); x.moveTo(L, Y(h * 3600)); x.lineTo(Wd - Rm, Y(h * 3600)); x.stroke(); x.fillText(`${String(h).padStart(2, "0")}:00`, L - 6, Y(h * 3600) + 4); }
  x.textAlign = "left"; const pts = WFH[st] = [], iso = S.iso && S.iso[st];
  PS.forEach((p, pi) => { if (p.st !== st) return; const on = iso === pi, dim = S.iso && !on;
    x.globalAlpha = dim ? .12 : 1;
    for (const [t, f, sn] of p.tr) { const px = X(f), py = Y(t); x.fillStyle = on ? "#00e5ff" : sn != null ? cmap((sn - 30) / 22) : SYSC[p.sv[0]]; x.fillRect(px - (on ? 1.6 : 1.1), py - (on ? 1.6 : 1.1), on ? 3.2 : 2.2, on ? 3.2 : 2.2); pts.push([px, py, pi]); }
    let z = p.tr.findIndex((q, i) => i && (q[1] < 0) !== (p.tr[i - 1][1] < 0)); if (z < 0) z = p.tr.length >> 1;
    const q = p.tr[z]; if (q) { x.font = on ? "bold 14px system-ui" : "11px system-ui"; x.fillStyle = on ? "#00e5ff" : "#e8ecf3"; x.fillText(p.sv, X(q[1]) + 4, Y(q[0]) - 3); } });
  x.globalAlpha = 1; if (S.T != null && S.ev === "gps") { x.strokeStyle = "rgba(255,255,255,.5)"; x.beginPath(); x.moveTo(L, Y(S.T)); x.lineTo(Wd - Rm, Y(S.T)); x.stroke(); } }
function wfNear(c, e) { const r = c.getBoundingClientRect(), mx = e.clientX - r.left, my = e.clientY - r.top; let best = null, bd = 9;
  for (const q of WFH[c.dataset.st] || []) { const d = Math.abs(q[0] - mx) + Math.abs(q[1] - my); if (d < bd) { bd = d; best = q[2]; } } return best; }
function wfHover(c, e) { const pi = wfNear(c, e), tip = $("#wftip"); c.style.cursor = pi == null ? "default" : "pointer";
  if (pi == null) { tip.style.display = "none"; return; } const p = PS[pi];
  tip.textContent = `${p.sv} · ${p.st} pass ${p.p} · ${hhmm(p.tr[0][0])}–${hhmm(p.tr[p.tr.length - 1][0])} UTC (click to isolate)`; tip.style.display = "block"; tip.style.left = (e.clientX + 14) + "px"; tip.style.top = (e.clientY + 14) + "px"; }
function isoPick(pi) { const p = PS[pi], mid = q => q.D ? q.D.t0 : q.tr[q.tr.length >> 1][0], other = p.st === "KIRI" ? "NAUR" : "KIRI";
  let o = null, od = 3 * 3600; PS.forEach((q, i) => { if (q.st === other && q.sv === p.sv && Math.abs(mid(q) - mid(p)) < od) { od = Math.abs(mid(q) - mid(p)); o = i; } });
  S.iso = {sv: p.sv, [p.st]: pi, [other]: o}; drawWFs(); renderIso(); }
function wfClick(c, e) { const pi = wfNear(c, e); if (pi == null) return; isoPick(pi); $("#isopanel").scrollIntoView({behavior: "smooth", block: "start"}); }
// full-fit model of the kit: straight pass, constant speed, signal travel time included
function kitModel(D, t) { const v = D.v, d = D.d, f0 = F1 + D.f0; let tau = t - D.t0; for (let k = 0; k < 6; k++) tau = (t - D.t0) - (Math.sqrt(d * d + v * v * tau * tau) - d) / C;
  const rr = v * v * tau / Math.sqrt(d * d + v * v * tau * tau); return f0 / (1 + rr / C) - F1; }
function zeroCross(p) { const t0 = p.D ? p.D.t0 : 0; let best = null; for (let i = 1; i < p.tr.length; i++) { const [ta, fa] = p.tr[i - 1], [tb, fb] = p.tr[i]; if ((fa < 0) !== (fb < 0) && tb - ta <= 120) { const t = ta + (tb - ta) * fa / (fa - fb); if (!best || Math.abs(t - t0) < Math.abs(best - t0)) best = t; } } return best; }
function renderIso() { const el = $("#isopanel"); if (!el) return; if (!S.iso) { el.innerHTML = ""; return; }
  const sts = ["KIRI", "NAUR"].filter(k => S.iso[k] != null), name = c => c === "KIRI" ? "Tarawa (KIRI)" : "Nauru (NAUR)";
  let pair = "";
  if (S.iso.KIRI != null && S.iso.NAUR != null) { const pk = PS[S.iso.KIRI], pn = PS[S.iso.NAUR], cmp = DK.comp.find(r => r.sv === pk.sv && +r.kp === pk.p && +r.np === pn.p && r.tk && r.tn);
    const zk = cmp ? sod(cmp.tk.slice(0, 8)) + +("0" + cmp.tk.slice(8)) : zeroCross(pk), zn = cmp ? sod(cmp.tn.slice(0, 8)) + +("0" + cmp.tn.slice(8)) : zeroCross(pn);
    const orb = pk.sv[0] === "G" ? (() => { const a = G.tca.find(q => q.st === "KIRI" && q.sv === pk.sv && q.tp && Math.abs(sod(q.t) - zk) < 900), b = G.tca.find(q => q.st === "NAUR" && q.sv === pk.sv && q.tp && Math.abs(sod(q.t) - zn) < 900); return a && b ? sod(a.tp) - sod(b.tp) : null; })() : null;
    pair = zk == null || zn == null ? `<div class="box"><b>${pk.sv} at both islands:</b> the measured Doppler of ${zk == null ? "KIRI" : "NAUR"} does not cross zero in this pass.</div>` : `<div class="box"><b>${pk.sv} at both islands:</b> zero crossing ${cmp ? "(cubic fit)" : "(measured trace, straight line between the two points either side)"} KIRI ${hms(zk)}${cmp ? cmp.tk.slice(8, 12) : ""} UTC, NAUR ${hms(zn)}${cmp ? cmp.tn.slice(8, 12) : ""} UTC.
      Measured ΔT (KIRI − NAUR) = <b>${fmt(zk - zn, 3)} s</b>; orbit ΔT = <b>${orb == null ? (pk.sv[0] === "G" ? "n/a" : "n/a (GPS broadcast orbits only)") : fmt(orb, 3) + " s"}</b>.</div>`; }
  if (S.iso.KIRI != null && S.iso.NAUR != null) pair += rcPairHTML(PS[S.iso.KIRI], PS[S.iso.NAUR]);
  el.innerHTML = `<h3 style="color:#00e5ff">${S.iso.sv} isolated${FEAT.has(S.iso.sv) ? " ★ (full Doppler Kit pages: Featured passes above)" : ""}</h3>${pair}<div class="two">${sts.map(k => isoBlock(k, PS[S.iso[k]], name(k))).join("")}${sts.length < 2 ? `<div class="box muted">${S.iso.sv} has no pass at ${["KIRI", "NAUR"].find(k => S.iso[k] == null)} within 3 h.</div>` : ""}</div>`;
  el.querySelectorAll("canvas.iso").forEach(c => drawIso(c, PS[+c.dataset.pi])); drawRC(el); }
/* ---------------- model-free range change from Doppler ---------------- */
const RC = JSON.parse(document.getElementById("d-rc").textContent);
const rcOf = p => RC[`${p.st}_${p.sv}_${p.p}`];
function rcHTML(p) { const r = rcOf(p); if (!r || r.tz == null) return `<p class="muted">No Doppler zero crossing in this pass: no range change to zero.</p>`; const k = v => v == null ? "–" : fmt(v / 1000, 1) + " km", q = p.rc;
  if (q) return `<div class="rcb"><b>Range change (model-free)</b> <span class="muted">ṙ = −(c/1575.42 MHz)·${esc(p.src || "D1C")}; Δr(t) = ∫ṙ dt, zero at the closest approach ${hms(q.tz)} GPS time; numbers from Doppler Kit</span>
  <canvas class="rc" data-key="${p.st}_${p.sv}_${p.p}"></canvas>
  <table class="shtab"><tr><th></th><th>from Doppler</th><th>from C1C pseudorange</th></tr><tr><td>first point ${hms(r.t1)} → closest approach</td><td><b>${k(q.d1)}</b></td><td>${k(q.p1)}</td></tr><tr><td>closest approach → last point ${hms(r.t2)}</td><td><b>${k(q.d2)}</b></td><td>${k(q.p2)}</td></tr>
  <tr><td>range rate at the first / last point</td><td colspan="2">${fmt(q.v1, 1)} / ${fmt(q.v2, 1)} m/s</td></tr>
  <tr><td>largest difference, zero at the closest approach / zero at the first point</td><td colspan="2">${q.mz == null ? "–" : fmt(q.mz, 1) + " m"} / ${q.mf == null ? "–" : fmt(q.mf, 1) + " m"}</td></tr></table></div>`;
  return `<div class="rcb"><b>Range change (model-free)</b> <span class="muted">ṙ = −(c/1575.42 MHz)·${esc(p.src || "D1C")}; Δr(t) = ∫ṙ dt, zero at the closest approach ${hms(r.tz)} GPS time</span>
  <canvas class="rc" data-key="${p.st}_${p.sv}_${p.p}"></canvas>
  <table class="shtab"><tr><th></th><th>from Doppler</th><th>from C1C pseudorange</th></tr><tr><td>shrank, first point ${hms(r.t1)} → closest approach</td><td><b>${k(r.shrank)}</b></td><td>${k(r.p_shrank)}</td></tr><tr><td>grew, closest approach → last point ${hms(r.t2)}</td><td><b>${k(r.grew)}</b></td><td>${k(r.p_grew)}</td></tr>
  <tr><td>largest difference over the ${r.npr} common epochs</td><td colspan="2">${r.maxdiff == null ? "–" : fmt(r.maxdiff, 0) + " m"}</td></tr></table></div>`; }
function rcPlot(c, lines, title) { const [x, Wd, Hd] = setupPlot(c); const all = lines.flatMap(l => l.pts.filter(p => p[1] != null)); if (!all.length) return;
  const t0 = Math.min(...all.map(p => p[0])), t1 = Math.max(...all.map(p => p[0])); let lo = Math.min(...all.map(p => p[1])), hi = Math.max(...all.map(p => p[1])); const pad = (hi - lo) * .08 || 1; lo -= pad; hi += pad;
  const L = 64, B = 26, X = t => L + (t - t0) / (t1 - t0 || 1) * (Wd - L - 10), Y = v => 8 + (hi - v) / (hi - lo) * (Hd - 8 - B);
  x.fillStyle = "#0b0e14"; x.fillRect(0, 0, Wd, Hd); x.font = "12px system-ui"; const st = Math.pow(10, Math.floor(Math.log10((hi - lo) / 4))), step = (hi - lo) / st > 20 ? st * 5 : (hi - lo) / st > 8 ? st * 2 : st;
  for (let v = Math.ceil(lo / step) * step; v <= hi; v += step) { x.strokeStyle = v === 0 ? "#6b7585" : "#1f2838"; x.beginPath(); x.moveTo(L, Y(v)); x.lineTo(Wd, Y(v)); x.stroke(); x.fillStyle = "#9aa6b8"; x.textAlign = "right"; x.fillText(fmt(v, step < 1 ? 2 : 0).replace(/^-0(\.0+)?$/, "0"), L - 4, Y(v) + 4); }
  x.textAlign = "center"; for (let h = Math.ceil(t0 / 3600); h * 3600 <= t1; h++) x.fillText(`${String(((h % 24) + 24) % 24).padStart(2, "0")}:00`, X(h * 3600), Hd - 8); x.textAlign = "left";
  for (const l of lines) { x.strokeStyle = l.col; x.fillStyle = l.col; x.lineWidth = l.w || 2; x.setLineDash(l.dash || []); x.beginPath(); let pen = false;
    for (const [t, v] of l.pts) { if (v == null) { pen = false; continue; } pen ? x.lineTo(X(t), Y(v)) : x.moveTo(X(t), Y(v)); pen = true; } x.stroke(); x.setLineDash([]);
    if (l.dots) for (const [t, v] of l.pts) if (v != null) x.fillRect(X(t) - 2, Y(v) - 2, 4, 4); }
  x.lineWidth = 1; x.fillStyle = "#cfd8e6"; x.fillText(title, L + 4, 18); }
function drawRC(root) { (root || document).querySelectorAll("canvas.rc").forEach(c => { const r = RC[c.dataset.key]; if (!r || r.tz == null) return;
  rcPlot(c, [{col: "#ffc428", pts: r.s.map(q => [q[0], q[1] / 1000])}, {col: "#5fe08a", pts: r.s.map(q => [q[0], q[2] == null ? null : q[2] / 1000]), dash: [5, 4], w: 1.5, dots: true}], "range change (km), GPS time · gold: from Doppler · green dots: from C1C pseudorange"); });
  (root || document).querySelectorAll("canvas.rcp").forEach(c => { const a = RC[c.dataset.a], b = RC[c.dataset.b]; if (!a || !b || a.tz == null || b.tz == null) return; const d = rcPair(a, b); if (!d) return;
    rcPlot(c, [{col: COLA, pts: d.pts.map(q => [q[0], q[1] / 1000])}, {col: COLB, pts: d.pts.map(q => [q[0], q[2] / 1000])}], `range change since ${hms(d.tref)} GPS time (km) · KIRI yellow, NAUR blue, both from Doppler`);
    const c2 = c.nextElementSibling; if (c2 && c2.classList.contains("rcd")) rcPlot(c2, [{col: "#ffffff", pts: d.pts.map(q => [q[0], q[3]])}, {col: "#5fe08a", pts: d.pts.map(q => [q[0], q[4]]), dash: [5, 4], w: 1.5, dots: true}], `change of Δr = r_KIRI − r_NAUR since ${hms(d.tref)} (m) · white: Doppler only · green dots: measured C1C single difference`); }); }
// two stations: both Doppler range changes re-zeroed at one common epoch (the 4-min epoch nearest KIRI's closest approach); their difference is the change of r_KIRI − r_NAUR
function rcPair(a, b) { const mb = new Map(b.s.map(q => [q[0], q])), com = a.s.filter(q => mb.has(q[0])); if (com.length < 3) return null;
  const ref = com.reduce((m, q) => Math.abs(q[0] - a.tz) < Math.abs(m[0] - a.tz) ? q : m), rb = mb.get(ref[0]);
  const pts = com.map(q => { const w = mb.get(q[0]), dA = q[1] - ref[1], dB = w[1] - rb[1], pd = q[2] != null && w[2] != null && ref[2] != null && rb[2] != null ? (q[2] - ref[2]) - (w[2] - rb[2]) : null; return [q[0], dA, dB, dA - dB, pd]; });
  const df = pts.filter(p => p[4] != null).map(p => Math.abs(p[3] - p[4])), last = pts[pts.length - 1], first = pts[0];
  return {pts, tref: ref[0], max: df.length ? Math.max(...df) : null, first, last}; }
function rcPairHTML(pa, pb) { const a = rcOf(pa), b = rcOf(pb); if (!a || !b || a.tz == null || b.tz == null) return ""; const d = rcPair(a, b); if (!d) return "";
  return `<div class="rcb"><b>Both stations, range change from Doppler alone</b><canvas class="rc rcp" data-a="${pa.st}_${pa.sv}_${pa.p}" data-b="${pb.st}_${pb.sv}_${pb.p}"></canvas><canvas class="rc rcd"></canvas>
  <p>From ${hms(d.first[0])} to ${hms(d.last[0])} GPS time, r<sub>KIRI</sub> − r<sub>NAUR</sub> changed by <b>${fmt(d.last[3] - d.first[3], 0)} m</b> from Doppler alone${d.last[4] != null && d.first[4] != null ? `; the measured C1C single difference changed by <b>${fmt(d.last[4] - d.first[4], 0)} m</b>` : ""}. Largest difference between the two over ${d.pts.length} common 4-min epochs: ${d.max == null ? "–" : fmt(d.max, 0) + " m"}.</p></div>`; }
function isoBlock(st, p, nm) {
  const D = p.D, M = p.M, A = p.A, fp = F1 + M.fp, fm = F1 + M.fm, f0 = F1 + D.f0, v = C * (fp - fm) / (fp + fm), dw = M.dt * v * Math.sqrt(3) / 2, ds = f0 * v * v / (C * Math.abs(M.slope)), P = p.path;
  const hz = h => fmt(h, 1);
  return `<div class="isob"><div style="color:${stCol(st)};font-weight:600">${nm} · ${p.sv} pass ${p.p} · ${hhmm(p.tr[0][0])}–${hhmm(p.tr[p.tr.length - 1][0])} UTC · ${D.n} points (${esc(p.src)})</div>${p.found ? "" : `<p class="bad" style="margin:4px 0">${p.why.map(esc).join("; ") || "no pass found"}</p>`}
  <canvas class="iso" data-pi="${PS.indexOf(p)}"></canvas>
  <pre class="calc">plateaus   f₊ = ${hz(fp)} Hz (coming)   f₋ = ${hz(fm)} Hz (going)
v = c (f₊ − f₋) / (f₊ + f₋)
  = 299,792,458 × (${hz(fp)} − ${hz(fm)}) / (${hz(fp)} + ${hz(fm)})
  = ${fmt(v, 1)} m/s = ${fmt(v / 1000, 4)} km/s
half-plateau points  t₁ = ${hms(M.ht[0])}, t₂ = ${hms(M.ht[1])} UTC   Δt = ${fmt(M.dt, 2)} s
d = Δt · v · √3/2 = ${fmt(M.dt, 2)} × ${fmt(v, 1)} × 0.866025 = ${fmt(dw / 1000, 1)} km
d = f₀ v² / (c · |slope|) = ${hz(f0)} × ${fmt(v, 1)}² / (299,792,458 × ${fmt(Math.abs(M.slope), 4)}) = ${fmt(ds / 1000, 1)} km
full fit (straight pass, constant speed, travel time included):
  v  = ${fmt(D.v / 1000, 4)} ± ${fmt(D.ev / 1000, 4)} km/s
  d  = ${fmt(D.d / 1000, 1)} ± ${fmt(D.ed / 1000, 1)} km
  t₀ = ${hms(D.t0)} UTC ± ${fmt(D.et0, 1)} s
  f₀ = ${hz(f0)} Hz
  rms left over ${fmt(D.rms, 1)} Hz over ${D.n} points
plateaus from the raw ends: v ${fmt(A.v / 1000, 4)} km/s, d ${fmt(A.d / 1000, 1)} km
path: ${P ? `${P.kind}: smooth pattern ${fmt(P.pat, 1)} Hz rms against scatter ${fmt(P.sc, 1)} Hz rms (p = ${P.p < 1e-300 ? "0" : P.p.toExponential(1)})${P.det != null ? `; detectable from ${fmt(P.det, 1)} Hz rms` : ""}` : "n/a"}</pre>${rcHTML(p)}</div>`; }
function drawIso(c, p) { if (c.dataset.raw || !p.M.ht || p.M.ht.some(v => v == null)) { const [x, Wd, Hd] = setupPlot(c), t0 = p.tr[0][0], t1 = p.tr[p.tr.length - 1][0], lo = Math.min(...p.tr.map(q => q[1])) - 100, hi = Math.max(...p.tr.map(q => q[1])) + 100;
    x.fillStyle = "#0b0e14"; x.fillRect(0, 0, Wd, Hd); x.fillStyle = "#5aa9ff"; for (const [t, f] of p.tr) x.fillRect(56 + (t - t0) / (t1 - t0 || 1) * (Wd - 66) - 1.5, 10 + (hi - f) / (hi - lo) * (Hd - 40) - 1.5, 3, 3); return; }
  const [x, Wd, Hd] = setupPlot(c), D = p.D, M = p.M, t0 = p.tr[0][0], t1 = p.tr[p.tr.length - 1][0];
  let lo = Math.min(M.fm, ...p.tr.map(q => q[1])), hi = Math.max(M.fp, ...p.tr.map(q => q[1])); const pad = (hi - lo) * .08; lo -= pad; hi += pad;
  const L = 56, B = 30, T = 10, Rm = 10, X = t => L + (t - t0) / (t1 - t0) * (Wd - L - Rm), Y = f => T + (hi - f) / (hi - lo) * (Hd - T - B);
  x.fillStyle = "#0b0e14"; x.fillRect(0, 0, Wd, Hd); x.font = "12px system-ui";
  for (let k = Math.ceil(lo / 1000); k * 1000 <= hi; k++) { x.strokeStyle = "#1f2838"; x.beginPath(); x.moveTo(L, Y(k * 1000)); x.lineTo(Wd - Rm, Y(k * 1000)); x.stroke(); x.fillStyle = "#9aa6b8"; x.textAlign = "right"; x.fillText(k + " kHz", L - 4, Y(k * 1000) + 4); }
  x.textAlign = "center"; for (let h = Math.ceil(t0 / 3600); h * 3600 <= t1; h++) { x.fillStyle = "#9aa6b8"; x.fillText(`${String(h % 24).padStart(2, "0")}:00`, X(h * 3600), Hd - 10); } x.textAlign = "left";
  const hl = (f, col, lab) => { x.setLineDash([6, 4]); x.strokeStyle = col; x.beginPath(); x.moveTo(L, Y(f)); x.lineTo(Wd - Rm, Y(f)); x.stroke(); x.setLineDash([]); x.fillStyle = col; x.textAlign = "right"; x.fillText(lab, Wd - Rm - 4, Y(f) - 4); x.textAlign = "left"; };
  hl(M.fp, "#5fe08a", "plateau f₊ (coming)"); hl(M.fm, "#b48cff", "plateau f₋ (going)"); hl(D.f0, "#e6ebf2", "middle f₀");
  x.setLineDash([2, 3]); for (const f of M.hh) { x.strokeStyle = "#ffc428"; x.beginPath(); x.moveTo(L, Y(f)); x.lineTo(Wd - Rm, Y(f)); x.stroke(); } x.setLineDash([]);
  x.fillStyle = "#5aa9ff"; for (const [t, f] of p.tr) x.fillRect(X(t) - 1.5, Y(f) - 1.5, 3, 3);
  x.strokeStyle = "#ff7a7a"; x.lineWidth = 1.5; x.beginPath(); for (let i = 0; i <= 300; i++) { const t = t0 + (t1 - t0) * i / 300, f = kitModel(D, t); i ? x.lineTo(X(t), Y(f)) : x.moveTo(X(t), Y(f)); } x.stroke(); x.lineWidth = 1;
  M.ht.forEach((t, i) => { x.strokeStyle = "#ffc428"; x.beginPath(); x.arc(X(t), Y(M.hh[i]), 7, 0, 7); x.stroke(); x.setLineDash([2, 3]); x.beginPath(); x.moveTo(X(t), Y(M.hh[i])); x.lineTo(X(t), Hd - B - 12); x.stroke(); x.setLineDash([]); });
  const yb = Hd - B - 12; x.strokeStyle = "#ffc428"; x.beginPath(); x.moveTo(X(M.ht[0]), yb); x.lineTo(X(M.ht[1]), yb); x.stroke(); x.fillStyle = "#ffc428"; x.textAlign = "center"; x.fillText(`Δt = ${fmt(M.dt, 2)} s`, (X(M.ht[0]) + X(M.ht[1])) / 2, yb - 5); x.textAlign = "left";
  x.fillStyle = "#cfd8e6"; x.fillText("blue: measured (every 60 s) · red: full fit · yellow: half-plateau points", L + 4, T + 12); }
const FTABS = ["Results", "Waterfall", "S-curve", "Marked waterfall", "Range change", "Math"];
const FTK = {"Results": ["results"], "Waterfall": ["waterfall"], "S-curve": ["scurve"], "Marked waterfall": ["marked"], "Range change": ["range"], "Math": ["math_1", "math_2", "math_3", "math_4"]};
function featPage(sv, ord, name) { S.ftab = S.ftab || "Results";
  const strip = c => { const n = FEATN[`${sv}_${c}`]; return n ? `<div class="fnum" style="border-color:${stCol(c)}"><b style="color:${stCol(c)}">${name(c)}</b> pass ${n.span[0]}–${n.span[1]} UTC, ${n.pts} points (${esc(n.src)})<br>v <b>${fmt(n.v, 4)} ± ${fmt(n.ve, 4)} km/s</b> · d <b>${fmt(n.d, 1)} ± ${fmt(n.de, 1)} km</b> · t₀ <b>${n.t0} UTC</b> · f₀ ${fmt(n.f0, 1)} Hz${n.dt ? ` · half-plateau Δt ${fmt(n.dt, 2)} s` : ""}</div>` : ""; };
  const pk = PS.find(q => q.st === "KIRI" && q.sv === sv && DK.comp.some(r => r.sv === sv && +r.kp === q.p)), pn = PS.find(q => q.st === "NAUR" && q.sv === sv && DK.comp.some(r => r.sv === sv && +r.np === q.p));
  const rcs = pk && pn ? `<div class="two">${[pk, pn].map(p => `<div><div style="color:${stCol(p.st)};font-weight:600">${name(p.st)}</div>${rcHTML(p)}</div>`).join("")}</div>${rcPairHTML(pk, pn)}` : "";
  return `<div class="fpage"><div class="two">${ord.map(strip).join("")}</div>${rcs}<div class="ftabs">${FTABS.map(t => `<button data-t="${t}" class="${t === S.ftab ? "on" : ""}">${t}</button>`).join("")}</div>
  <div class="two">${ord.map(c => `<figure><figcaption style="color:${stCol(c)}">${name(c)} · ${sv} · ${S.ftab}</figcaption>${FTK[S.ftab].map(t => wimg(`${sv}_${c}_${t}`, `${sv} ${c} ${t}`)).join("")}</figure>`).join("")}</div></div>`; }
const FJ = JSON.parse(document.getElementById("d-feat").textContent), FEATIMG = FJ.img, FEATN = FJ.nums;
const wimg = (k, alt) => FEATIMG[k] ? `<img src="data:image/webp;base64,${FEATIMG[k]}" alt="${alt || k}">` : `<div class="pend">Not rendered.</div>`;
function drawScurve() { const c = $("#dkcv"); if (!c) return; const key = S.dkRow + "|" + Math.floor(S.T); if (key === dkKey) return; dkKey = key;
  const r = DK.comp[S.dkRow], pt = (st, p) => (PS.find(q => q.st === st && q.sv === r.sv && q.p === +p) || {tr: []}).tr;
  const [x, Wd, Hd] = setupPlot(c), tr = {KIRI: pt("KIRI", r.kp), NAUR: pt("NAUR", r.np)};
  let t0 = 1e9, t1 = -1e9, fm = 1; for (const k in tr) for (const [t, f] of tr[k]) { t0 = Math.min(t0, t); t1 = Math.max(t1, t); fm = Math.max(fm, Math.abs(f)); } fm *= 1.08;
  const L = 64, Rm = 74, T = 14, B = 34, X = t => L + (t - t0) / (t1 - t0) * (Wd - L - Rm), Y = f => T + (fm - f) / (2 * fm) * (Hd - T - B);
  x.fillStyle = "#0b0e14"; x.fillRect(0, 0, Wd, Hd); x.font = "13px system-ui";
  for (let f = -Math.floor(fm / 1000) * 1000; f <= fm; f += 1000) { x.strokeStyle = f === 0 ? "#6b7585" : "#1f2838"; x.beginPath(); x.moveTo(L, Y(f)); x.lineTo(Wd - Rm, Y(f)); x.stroke();
    x.fillStyle = "#9aa6b8"; x.textAlign = "right"; x.fillText(fmt(f, 0), L - 6, Y(f) + 4); x.textAlign = "left"; x.fillText(fmt(-f * LAM1, 0), Wd - Rm + 6, Y(f) + 4); }
  for (let h = Math.ceil(t0 / 3600); h * 3600 <= t1; h++) { x.strokeStyle = "#1f2838"; x.beginPath(); x.moveTo(X(h * 3600), T); x.lineTo(X(h * 3600), Hd - B); x.stroke(); x.fillStyle = "#9aa6b8"; x.textAlign = "center"; x.fillText(`${String(h % 24).padStart(2, "0")}:00`, X(h * 3600), Hd - B + 16); }
  x.textAlign = "left"; x.fillStyle = "#9aa6b8"; x.save(); x.translate(14, Hd / 2 + 60); x.rotate(-Math.PI / 2); x.fillText("Doppler, measured (Hz)", 0, 0); x.restore();
  x.save(); x.translate(Wd - 10, Hd / 2 - 70); x.rotate(Math.PI / 2); x.fillText("range rate −λ₁ × Doppler (m/s)", 0, 0); x.restore();
  for (const k of ["KIRI", "NAUR"]) { x.fillStyle = k === "KIRI" ? "#ffc428" : "#5fb0ff"; for (const [t, f] of tr[k]) x.fillRect(X(t) - 1.2, Y(f) - 1.2, 2.4, 2.4); }
  for (const [k, tt] of [["KIRI", r.tk], ["NAUR", r.tn]]) { const t = sod(tt.slice(0, 8)) + +("0" + tt.slice(8)); x.strokeStyle = k === "KIRI" ? "#ffc428" : "#5fb0ff"; x.lineWidth = 1.5; x.beginPath(); x.moveTo(X(t), T); x.lineTo(X(t), Hd - B); x.stroke(); x.lineWidth = 1;
    x.fillStyle = x.strokeStyle; x.fillText(`${k} zero crossing ${tt.slice(0, 10)}`, X(t) + 5, k === "KIRI" ? T + 14 : T + 30); }
  if (S.T >= t0 && S.T <= t1) { x.strokeStyle = "#fff"; x.beginPath(); x.moveTo(X(S.T), T); x.lineTo(X(S.T), Hd - B); x.stroke(); }
  x.fillStyle = "#cfd8e6"; x.fillText(`${r.sv}: KIRI yellow, NAUR blue, every 60 s (Doppler Kit trace CSVs); white line = time bar`, L + 4, Hd - 6); }
/* ---------------- self-test ---------------- */
let SELF = [];
function showSelf() { const out = SELF, bad = out.filter(x => !x[1]); document.body.dataset.selftest = bad.length ? "fail" : "ok";
  $("#selftest").textContent = `Self-test: ${out.length - bad.length}/${out.length} pass (${out.map(x => `${x[0]}: ${x[2]}`).join("; ")})` + (bad.length ? ` · failed: ${bad.map(x => `${x[0]} (${x[2]})`).join("; ")}` : ""); window.SELFTEST = out; }
function selftest() { const out = SELF, chk = (n, ok, v) => out.push([n, !!ok, v]);
  const ki = ptS("KIRI"), na = ptS("NAUR");
  chk("globe KIRI-NAUR 699.7 km", Math.abs(gcKm(ki, na) - 699.7) < 2, fmt(gcKm(ki, na), 1));
  chk("presenter KIRI-NAUR about 39,853 km", Math.abs(flatKm("presenter", ki, na) / 39853 - 1) < .02, fmt(flatKm("presenter", ki, na), 0));
  const cnt = p => SV.filter(sv => SATFIT[sv] && SATFIT[sv][p] && SATFIT[sv][p].fit).length;
  chk("satellites keeping one speed: globe 32", cnt("globe") === 32, cnt("globe")); chk("disc 4", cnt("disc") === 4, cnt("disc"));
  chk("dual-pole 0", cnt("dualpole") === 0, cnt("dualpole")); chk("presenter 0", cnt("presenter") === 0, cnt("presenter"));
  chk("land rings", LAND.length > 6000, LAND.length); chk("Guam land", LAND.some(L => L.name.startsWith("Guam")), "");
  chk("places", PL.length > 100, PL.length);
  let red = 0, n = 0, redP = 0; for (const T of [3 * 3600, 9 * 3600, 15 * 3600, 21 * 3600]) for (const code of ["KIRI", "NAUR"]) { const e = G.spp[code][T / 300]; if (!e) continue;
    for (const r of e.s) { const g = linkEval(code, r[0], "globe", T), p = linkEval(code, r[0], "presenter", T); n++; if (!g.ok) red++; if (!p.ok) redP++; } }
  chk("globe: 0 red links at 4 times", n > 20 && red === 0, `${red} of ${n}`); chk("presenter's map has red links", redP > 0, `${redP} of ${n}`);
  chk("Doppler Kit: 44 KIRI-NAUR pairs with traces, 10 renders", DK.comp.length === 44 && DK.comp.every(r => PS.some(q => q.st === "KIRI" && q.sv === r.sv && q.p === +r.kp) && PS.some(q => q.st === "NAUR" && q.sv === r.sv && q.p === +r.np)) && Object.keys(FEATIMG).length === 72 && Object.keys(FEATN).length === 8, `${DK.comp.length} pairs, ${Object.keys(FEATIMG).length} featured renders`);
  const om = DK.comp.map(r => { const o = dkOrbitDt(r); return o == null ? null : Math.abs(o - r.dt); }).filter(v => v != null);
  chk("Doppler Kit pairs matched to orbit ΔT", om.length >= 30, `${om.length} matched, max |diff| ${fmt(Math.max(...om), 2)} s`);
  const bls = [36, 108, 180, 252].map(k => sdBaseline("KIRI", "NAUR", k)).filter(Boolean);
  chk("baseline from shared satellites near 699.7 km", bls.length >= 3 && bls.every(b => Math.abs(b.len / 1000 - 699.7) < 0.2), bls.map(b => fmt(b.len / 1000, 3)).join(", "));
  const cv0 = commonView("KIRI", "NAUR", 108); chk("shared satellites: orbit Δr within 1 km", cv0 && cv0.rows.length >= 5 && cv0.rows.every(r => Math.abs(r.res) < 1000), cv0 ? `${cv0.rows.length} sats, max |resid| ${fmt(Math.max(...cv0.rows.map(r => Math.abs(r.res))), 1)} m` : "");
  const vbad = PS.filter(p => p.found).filter(p => { const fp = F1 + p.M.fp, fm = F1 + p.M.fm; return Math.abs(C * (fp - fm) / (fp + fm) / p.M.vp - 1) > 1e-3; }).length;
  chk("every Doppler Kit pass: trace + plateau v reproduces the kit", PS.length === 167 && PS.every(p => p.tr.length > 10) && vbad === 0, `${PS.length} passes, ${PS.filter(p => p.found).length} valid, ${vbad} mismatches`);
  { const k = 36, bl = sdBaseline("KIRI", "NAUR", k), cvw = commonView("KIRI", "NAUR", k), r = cvw.rows[0], a = cvw.a;
    const T = k * 300 - a.clk / C - r.rA / C, dt = (T + r.rA / C) - (T + r.rB / C);
    const sday = G.spp.KIRI.map((e, i) => i === k ? sdBaseline("KIRI", "NAUR", i) : null)[k];
    chk("derivation: arrival-time difference = Δr/c; card baseline = panel baseline", Math.abs(dt - r.dr / C) < 1e-9 && Math.abs(bl.len - sday.len) < 1e-6, `Δt ${fmt(dt * 1000, 6)} ms, Δr/c ${fmt(r.dr / C * 1000, 6)} ms, ${fmt(bl.len / 1000, 6)} km`); }
  chk("Doppler-only baseline within its formal error of the survey", Math.abs(DB.base_km - DB.survey_km) <= DB.sigma_km && DB.n >= 30, `${fmt(DB.base_km, 3)} ± ${fmt(DB.sigma_km, 3)} km vs ${fmt(DB.survey_km, 3)} km, ${DB.n} pairs`);
  { const r = commonView("KIRI", "NAUR", 108).rows[0], p = projOf(r, "KIRI", "NAUR"), o = oneSat("KIRI", "NAUR", "G10", null);
    chk("projection: Δr ≈ b cos θ (within 1 km); one-satellite baseline near 699.7 km", Math.abs(p.proj - r.dr) < 1000 && o && Math.abs(o.len / 1000 - 699.716) < Math.max(1, 3 * o.sig / 1000), `${r.sv}: ${fmt(p.proj / 1000, 3)} vs ${fmt(r.dr / 1000, 3)} km; G10 alone ${o ? fmt(o.len / 1000, 3) + " km ± " + fmt(o.sig, 1) + " m" : "n/a"}`); }
  { const l = "G02  23986314.991 6"; const html = rxTable([{code: "KIRI", col: COLA, rx: {hdr: ["G    1 C1C                                                  SYS / # / OBS TYPES"], file: "test", kind: "D1C"}, ep: "", lines: [l]}], null, false);
    const m = html.match(/class="n cmp" data-pr="([^"]*)">([^<]*)</); chk("travel-time column = pseudorange / c × 1000", m && m[2] === "80.00973", m ? `${m[1]} m → ${m[2]} ms` : "no cell"); }
  { const r = RC["KIRI_G29_1"], k = v => Math.round(v / 100) / 10; chk("G29 KIRI range change reproduces (5,099.9 / 5,100.0 / 5,269.2 / 5,269.0 km)", k(r.shrank) === 5099.9 && k(r.p_shrank) === 5100 && k(r.grew) === 5269.2 && k(r.p_grew) === 5269, `${k(r.shrank)} / ${k(r.p_shrank)} / ${k(r.grew)} / ${k(r.p_grew)} km, max diff ${fmt(r.maxdiff, 0)} m`); }
  { const g = PS.find(q => q.st === "KIRI" && q.sv === "G29" && q.p === 1).rc; chk("Doppler Kit range_change matches this page (G29 KIRI)", g && Math.abs(-g.d1 - RC.KIRI_G29_1.shrank) < 5 && Math.abs(g.d2 - RC.KIRI_G29_1.grew) < 5 && Object.keys(FEATIMG).filter(k => k.endsWith("_range")).length === 8, g ? `${fmt(-g.d1 / 1000, 3)} / ${fmt(g.d2 / 1000, 3)} km; 8 range renders` : "missing"); }
  chk("raw RINEX embedded for every station", Object.keys(G.stations).every(c => RX[c]), Object.keys(RX).length);
  showSelf(); exCheck(); }
init(); selftest();
})();
