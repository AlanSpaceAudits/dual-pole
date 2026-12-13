/* Tarawa-Nauru live: GPS satellites from the broadcast orbit, the raw RINEX epochs of KIRI and NAUR, signals, single-epoch position solutions;
   Sentinel-6A with the Betio DORIS beacon. Everything is parsed in the browser from the embedded files. */
(() => {
"use strict";
const CM = 299792458, MU = 3.986005e14, OME = 7.2921151467e-5, F_REL = -4.442807633e-10, DEG = Math.PI / 180, RK = 6371, GPS_UTC = 18;
const FILES = {KIRI: "gnss_live/KIRI00KIR_R_20263050000_01D_30S_MO_GPS.rnx", NAUR: "gnss_live/NAUR00NRU_R_20263050000_01D_30S_MO_GPS.rnx", nav: "gnss_live/KIRI00KIR_R_20263050000_01D_MN.rnx"};
const COL = {KIRI: "#38d6e0", NAUR: "#ff7ad9", both: "#ffc428", bad: "#ff5c5c"};
const LV = {ready: false, day: "gps", eph: {}, obs: {}, ref: {}, sol: {}, ep: {}, hits: [], pulses: 0, lines: [], s6: null, key: ""};
const fnum = s => { s = s.trim(); return s ? parseFloat(s.replace(/D/g, "E")) : 0; };
/* ---------- parsing ---------- */
function readNav(txt) {
  const L = txt.split("\n"), eph = {}; let i = L.findIndex(l => l.includes("END OF HEADER")) + 1;
  while (i < L.length) { const l = L[i], c = l[0];
    if (c === "G") { const d = l.slice(4, 23).trim().split(/\s+/).map(Number), toc = d[3] * 3600 + d[4] * 60 + d[5] + (d[2] - 1) * 86400; // 1 Nov 2026 is the first day of the GPS week
      const v = [0, 1, 2].map(k => fnum(l.slice(23 + 19 * k, 42 + 19 * k))); for (let k = 1; k < 8; k++) { const m = L[i + k] || ""; for (let j = 0; j < 4; j++) v.push(fnum(m.slice(4 + 19 * j, 23 + 19 * j))); }
      (eph[l.slice(0, 3)] = eph[l.slice(0, 3)] || []).push({toc, v}); i += 8; }
    else if (c === "R" || c === "S") i += 4; else if (/[ECJI]/.test(c || "")) i += 8; else i++; }
  return eph;
}
function readObs(txt) {
  const L = txt.split("\n"); let i = 0, ty = [], cur = null;
  for (; i < L.length && !L[i].includes("END OF HEADER"); i++) { const l = L[i]; if (l.includes("SYS / # / OBS TYPES")) { if (l[0] !== " ") cur = l[0]; if (cur === "G") ty = ty.concat(l.slice(7, 58).trim().split(/\s+/)); } }
  const kC = ty.indexOf("C1C"), kD = ty.indexOf("D1C"), kS = ty.indexOf("S1C"), f = (s, k) => { const x = s.slice(3 + 16 * k, 17 + 16 * k).trim(); return x ? +x : null; };
  const eps = []; let e = null;
  for (i++; i < L.length; i++) { const l = L[i];
    if (l[0] === ">") { const p = l.slice(2).trim().split(/\s+/); e = {t: +p[3] * 3600 + +p[4] * 60 + +p[5], line: l, sv: {}}; eps.push(e); }
    else if (l[0] === "G" && e) e.sv[l.slice(0, 3)] = {line: l, P: f(l, kC), D: kD >= 0 ? f(l, kD) : null, S: kS >= 0 ? f(l, kS) : null}; }
  return {types: ty, eps, kC, kD};
}
/* ---------- broadcast orbit (IS-GPS-200) ---------- */
function ephOf(sv, t) { const a = LV.eph[sv]; if (!a) return null; let b = null; for (const e of a) if (e.v[24] === 0 && (!b || Math.abs(e.toc - t) < Math.abs(b.toc - t))) b = e; return b && Math.abs(b.toc - t) < 4 * 3600 ? b : null; }
function satPos(v, t) {
  const [, , , , Crs, dn, M0, Cuc, e, Cus, sqA, toe, Cic, Om0, Cis, i0, Crc, w, Omd, idot] = v, A = sqA * sqA, n = Math.sqrt(MU / A ** 3) + dn; let tk = t - toe;
  if (tk > 302400) tk -= 604800; if (tk < -302400) tk += 604800;
  const M = M0 + n * tk; let E = M; for (let k = 0; k < 10; k++) E = M + e * Math.sin(E);
  const nu = Math.atan2(Math.sqrt(1 - e * e) * Math.sin(E), Math.cos(E) - e), ph = nu + w, s2 = Math.sin(2 * ph), c2 = Math.cos(2 * ph);
  const u = ph + Cus * s2 + Cuc * c2, r = A * (1 - e * Math.cos(E)) + Crs * s2 + Crc * c2, inc = i0 + Cis * s2 + Cic * c2 + idot * tk;
  const x = r * Math.cos(u), y = r * Math.sin(u), Om = Om0 + (Omd - OME) * tk - OME * toe;
  return {p: [x * Math.cos(Om) - y * Math.cos(inc) * Math.sin(Om), x * Math.sin(Om) + y * Math.cos(inc) * Math.cos(Om), y * Math.sin(inc)], E, e, sqA};
}
function satClock(eph, t, q) { const v = eph.v, dt = t - eph.toc; return v[0] + v[1] * dt + v[2] * dt * dt + F_REL * q.e * q.sqA * Math.sin(q.E) - v[25]; }
const norm = a => Math.hypot(a[0], a[1], a[2]), sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
/* satellite at signal transmission, in the reception frame, for a pseudorange P received at t (GPS seconds of the week) */
function satTx(sv, t, P) {
  const eph = ephOf(sv, t); if (!eph) return null; let tt = t - P / CM, q = satPos(eph.v, tt), dts = satClock(eph, tt, q);
  tt = t - P / CM - dts; q = satPos(eph.v, tt); dts = satClock(eph, tt, q);
  const th = OME * (t - tt), p = q.p; return {p: [p[0] * Math.cos(th) + p[1] * Math.sin(th), -p[0] * Math.sin(th) + p[1] * Math.cos(th), p[2]], dts};
}
function geod(p) { const a = 6378137, f = 1 / 298.257223563, e2 = f * (2 - f), lon = Math.atan2(p[1], p[0]), pr = Math.hypot(p[0], p[1]); let lat = Math.atan2(p[2], pr * (1 - e2)), h = 0;
  for (let k = 0; k < 6; k++) { const N = a / Math.sqrt(1 - e2 * Math.sin(lat) ** 2); h = pr / Math.cos(lat) - N; lat = Math.atan2(p[2], pr * (1 - e2 * N / (N + h))); } return [lat / DEG, lon / DEG, h]; }
function elev(p, X) { const up = X.map(v => v / norm(X)), d = sub(p, X); return Math.asin((d[0] * up[0] + d[1] * up[1] + d[2] * up[2]) / norm(d)) / DEG; }
/* Vincenty inverse on WGS84 (m) */
function vincenty(A, B) { const a = 6378137, f = 1 / 298.257223563, b = a * (1 - f), L = (B[1] - A[1]) * DEG, U1 = Math.atan((1 - f) * Math.tan(A[0] * DEG)), U2 = Math.atan((1 - f) * Math.tan(B[0] * DEG));
  const sU1 = Math.sin(U1), cU1 = Math.cos(U1), sU2 = Math.sin(U2), cU2 = Math.cos(U2); let l = L, it = 0, sS, cS, sig, ca2, c2m;
  do { const sl = Math.sin(l), cl = Math.cos(l); sS = Math.hypot(cU2 * sl, cU1 * sU2 - sU1 * cU2 * cl); cS = sU1 * sU2 + cU1 * cU2 * cl; sig = Math.atan2(sS, cS);
    const sa = cU1 * cU2 * sl / sS; ca2 = 1 - sa * sa; c2m = cS - 2 * sU1 * sU2 / ca2; const C = f / 16 * ca2 * (4 + f * (4 - 3 * ca2)), lp = l;
    l = L + (1 - C) * f * sa * (sig + C * sS * (c2m + C * cS * (-1 + 2 * c2m * c2m))); if (Math.abs(l - lp) < 1e-12) break; } while (++it < 200);
  const u2 = ca2 * (a * a - b * b) / (b * b), Aa = 1 + u2 / 16384 * (4096 + u2 * (-768 + u2 * (320 - 175 * u2))), Bb = u2 / 1024 * (256 + u2 * (-128 + u2 * (74 - 47 * u2)));
  const ds = Bb * sS * (c2m + Bb / 4 * (cS * (-1 + 2 * c2m * c2m) - Bb / 6 * c2m * (-3 + 4 * sS * sS) * (-3 + 4 * c2m * c2m))); return b * Aa * (sig - ds); }
/* single-epoch least-squares position and receiver clock from the C1C pseudoranges (no atmosphere model) */
function solve(code, e) {
  const t = e.t; let X = LV.ref[code].slice(), cb = 0, use = [];
  for (let it = 0; it < 6; it++) { const H = [], y = []; use = [];
    for (const [sv, o] of Object.entries(e.sv)) { if (!o.P) continue; const s = satTx(sv, t, o.P); if (!s) continue; const d = sub(s.p, X), rg = norm(d); if (elev(s.p, X) < 10) continue;
      H.push([-d[0] / rg, -d[1] / rg, -d[2] / rg, 1]); y.push(o.P - (rg + cb - CM * s.dts)); use.push(sv); }
    if (H.length < 5) return null; const N = [0, 1, 2, 3].map(i => [0, 1, 2, 3].map(j => H.reduce((a, h) => a + h[i] * h[j], 0))), g = [0, 1, 2, 3].map(i => H.reduce((a, h, k) => a + h[i] * y[k], 0));
    const dx = solve4(N, g); X = [X[0] + dx[0], X[1] + dx[1], X[2] + dx[2]]; cb += dx[3]; }
  const res = {}; let ss = 0;
  for (const sv of use) { const o = e.sv[sv], s = satTx(sv, t, o.P), rg = norm(sub(s.p, X)); res[sv] = o.P - (rg + cb - CM * s.dts); ss += res[sv] ** 2; }
  return {X, cb, rms: Math.sqrt(ss / use.length), n: use.length, res};
}
function solve4(A, b) { const M = A.map((r, i) => r.concat([b[i]])); for (let i = 0; i < 4; i++) { let p = i; for (let k = i + 1; k < 4; k++) if (Math.abs(M[k][i]) > Math.abs(M[p][i])) p = k; [M[i], M[p]] = [M[p], M[i]];
    for (let k = 0; k < 4; k++) if (k !== i) { const f = M[k][i] / M[i][i]; for (let j = i; j < 5; j++) M[k][j] -= f * M[i][j]; } } return M.map((r, i) => r[4] / r[i]); }
/* ---------- state at the slider time ---------- */
function epochOf(code, tg) { const E = LV.obs[code].eps; let lo = 0, hi = E.length - 1; if (!E.length || tg < E[0].t) return null; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (E[m].t <= tg) lo = m; else hi = m - 1; } return tg - E[lo].t < 30 ? E[lo] : null; }
function update() {
  const S = window.SIM, tg = S.time() + GPS_UTC; const ek = ["KIRI", "NAUR"].map(c => { const e = epochOf(c, tg); return e ? e.t : "-"; }).join("|");
  if (ek === LV.key) return false; LV.key = ek;
  for (const c of ["KIRI", "NAUR"]) { const e = epochOf(c, tg); LV.ep[c] = e; LV.sol[c] = e ? solve(c, e) : null; }
  LV.lines = [];
  for (const c of ["KIRI", "NAUR"]) { const e = LV.ep[c], so = LV.sol[c]; if (!e || !so) continue;
    for (const [sv, o] of Object.entries(e.sv)) { if (!o.P) continue; const s = satTx(sv, e.t, o.P); if (!s) continue;
      const range = o.P - so.cb + CM * s.dts; LV.lines.push({c, sv, o, e, s, range, el: elev(s.p, LV.ref[c]), shared: !!(LV.ep[c === "KIRI" ? "NAUR" : "KIRI"] || {sv: {}}).sv[sv]}); } }
  const tol = c => Math.max(50, 5 * ((LV.sol[c] || {}).rms || 10)); LV.lines.forEach(l => l.tol = tol(l.c));
  return true;
}
/* drawn distance on the map shown: globe = straight line between the computed satellite and the station position;
   flat map = satellite at its computed sub-point on the sheet and its computed height above the sheet */
function drawnKm(l, proj) { const S = window.SIM, st = LV.ref[l.c];
  if (proj === "globe") return norm(sub(l.s.p, st)) / 1000;
  const g = geod(l.s.p), sg = LV.geo[l.c], A = S.projKm(proj, sg[0], sg[1]), B = S.projKm(proj, g[0], g[1]); return Math.hypot(Math.hypot(A[0] - B[0], A[1] - B[1]), g[2] / 1000); }
function s6State() { const S = window.SIM, T = S.time(), q = S.satAt(T), P = (window.DORIS.passes || []).find(p => p.code === "BETB" && T >= p.start - 5 && T <= p.end + 5);
  let rr = null; if (P) { const t = P.t; for (let k = 1; k < t.length; k++) if (T >= t[k - 1] && T <= t[k]) { rr = P.rr[k - 1] + (P.rr[k] - P.rr[k - 1]) * (T - t[k - 1]) / (t[k] - t[k - 1]); break; } if (rr == null && Math.abs(T - t[0]) <= 5) rr = P.rr[0]; }
  const heard = S.tracking(T).includes("BETB"); return {q, pass: P, rr, heard}; }
function ecefSph(lat, lon, hkm) { const r = (RK + hkm) * 1000, f = lat * DEG, l = lon * DEG; return [r * Math.cos(f) * Math.cos(l), r * Math.cos(f) * Math.sin(l), r * Math.sin(f)]; }
/* ---------- drawing ---------- */
function pt(p, proj) { const S = window.SIM; if (proj === "globe") return S.scr3(p[0] / 1000, p[1] / 1000, p[2] / 1000); const g = geod(p); return S.scr(g[0], g[1]); }
function pulse(ctx, A, B, col, k0) { const now = performance.now() / 1000; for (let k = 0; k < 3; k++) { const f = ((now * 0.45 + k / 3 + k0) % 1); ctx.fillStyle = col; ctx.beginPath(); ctx.arc(A[0] + (B[0] - A[0]) * f, A[1] + (B[1] - A[1]) * f, 3.2, 0, 7); ctx.fill(); LV.pulses++; } }
function draw() {
  const S = window.SIM, ctx = S.ctx, proj = S.view.proj; LV.hits = []; LV.pulses = 0; LV.drawn = []; if (!LV.ready) return;
  if (proj === "globe") { const c = S.scr3(0, 0, 0), s = S.scale3(); ctx.save(); ctx.setLineDash([4, 6]); ctx.strokeStyle = "rgba(191,233,255,.35)"; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(c[0], c[1], 26560 * s, 0, 7); ctx.stroke(); ctx.restore();
    ctx.fillStyle = "rgba(191,233,255,.6)"; ctx.font = "11px system-ui"; ctx.fillText("GPS orbit shell, about 20,200 km up", c[0] + 26560 * s * .72, c[1] - 26560 * s * .72); }
  if (LV.day === "gps") {
    update(); const tg = S.time() + GPS_UTC, P = {};
    for (const sv of Object.keys(LV.eph)) { const e = ephOf(sv, tg); if (!e) continue; const p = satPos(e.v, tg).p; P[sv] = p; }
    LV.satNow = P;
    for (const l of LV.lines) { const A = pt(l.s.p, proj), B = pt(LV.ref[l.c], proj); if (!A[2] || !B[2]) continue;
      const dk = drawnKm(l, proj), diff = dk * 1000 - l.range, bad = Math.abs(diff) > l.tol, col = bad ? COL.bad : l.shared ? COL.both : COL[l.c];
      ctx.strokeStyle = col; ctx.globalAlpha = l.shared ? .85 : .55; ctx.lineWidth = l.shared ? 1.6 : 1; ctx.beginPath(); ctx.moveTo(A[0], A[1]); ctx.lineTo(B[0], B[1]); ctx.stroke(); ctx.globalAlpha = 1;
      pulse(ctx, A, B, col, (parseInt(l.sv.slice(1)) * .137 + (l.c === "NAUR" ? .5 : 0)) % 1);
      const m = [A[0] + (B[0] - A[0]) * (l.c === "KIRI" ? .3 : .38), A[1] + (B[1] - A[1]) * (l.c === "KIRI" ? .3 : .38)];
      ctx.font = "10px system-ui"; ctx.fillStyle = col; ctx.fillText(`${l.sv} ${S.fmt(l.o.P / 1000, 1)} km · ${S.fmt(l.o.P / CM * 1000, 3)} ms`, m[0] + 3, m[1] - 3);
      LV.hits.push([l, A, B]); LV.drawn.push({c: l.c, sv: l.sv, drawn_km: dk, range_km: l.range / 1000, bad}); }
    for (const [sv, p] of Object.entries(P)) { const q = pt(p, proj); if (!q[2]) continue; const used = LV.lines.some(l => l.sv === sv);
      ctx.fillStyle = used ? "#ffffff" : "#7f93ad"; ctx.beginPath(); ctx.arc(q[0], q[1], used ? 4.5 : 3, 0, 7); ctx.fill(); ctx.font = used ? "bold 11px system-ui" : "10px system-ui"; ctx.fillText(sv, q[0] + 6, q[1] - 5); }
  } else {
    const st = s6State(); LV.s6 = st; const B = window.DORIS.beacons.BETB, pb = ecefSph(B.lat, B.lon, 0), ps = ecefSph(st.q[0], st.q[1], st.q[2]);
    const A = pt(ps, proj), Bb = pt(pb, proj);
    if (st.heard && A[2] && Bb[2]) { ctx.strokeStyle = COL.both; ctx.lineWidth = 1.8; ctx.beginPath(); ctx.moveTo(Bb[0], Bb[1]); ctx.lineTo(A[0], A[1]); ctx.stroke(); pulse(ctx, Bb, A, COL.both, 0);
      ctx.font = "bold 12px system-ui"; ctx.fillStyle = COL.both; ctx.fillText(st.rr != null ? `range rate ${S.fmt(st.rr, 1)} m/s (measured by the satellite)` : "beacon heard", (A[0] + Bb[0]) / 2 + 6, (A[1] + Bb[1]) / 2); }
    if (A[2]) { ctx.fillStyle = "#fff"; ctx.strokeStyle = "#ffc428"; ctx.lineWidth = 2; ctx.beginPath(); ctx.arc(A[0], A[1], 6, 0, 7); ctx.fill(); ctx.stroke(); ctx.font = "bold 12px system-ui"; ctx.fillStyle = "#ffe9a6"; ctx.fillText("Sentinel-6A", A[0] + 9, A[1] + 4); }
    if (Bb[2]) { ctx.fillStyle = "#ffc428"; ctx.fillRect(Bb[0] - 4, Bb[1] - 4, 8, 8); ctx.fillStyle = "#ffe9a6"; ctx.font = "bold 12px system-ui"; ctx.fillText("BETB beacon", Bb[0] + 8, Bb[1] + 16); }
  }
  for (const c of ["KIRI", "NAUR"]) { const q = pt(LV.ref[c], proj); if (!q[2]) continue; ctx.fillStyle = COL[c]; ctx.strokeStyle = "#000"; ctx.lineWidth = 1; ctx.beginPath(); ctx.arc(q[0], q[1], 6, 0, 7); ctx.fill(); ctx.stroke();
    ctx.font = "bold 14px system-ui"; ctx.fillStyle = "#ffffff"; ctx.fillText(c === "KIRI" ? "Tarawa (KIRI)" : "Nauru (NAUR)", q[0] + 9, q[1] + (c === "KIRI" ? -8 : 18)); }
}
function hover(x, y) { let best = null, bd = 7; for (const [l, A, B] of LV.hits) { const dx = B[0] - A[0], dy = B[1] - A[1], L2 = dx * dx + dy * dy; let t = L2 ? ((x - A[0]) * dx + (y - A[1]) * dy) / L2 : 0; t = Math.max(0, Math.min(1, t));
    const d = Math.hypot(A[0] + t * dx - x, A[1] + t * dy - y); if (d < bd) { bd = d; best = l; } }
  if (!best) return null; const S = window.SIM;
  return `<b>${best.c} · ${best.sv}</b> ${best.shared ? "(seen by both stations)" : ""}<br>pseudorange ${S.fmt(best.o.P / 1000, 3)} km · light time ${S.fmt(best.o.P / CM * 1000, 4)} ms<pre class="raw" style="margin:4px 0 0;max-width:560px;white-space:pre;overflow:hidden">${S.esc(best.e.line)}\n${S.esc(best.o.line.slice(0, 120))}…</pre>`; }
/* ---------- side panel ---------- */
function readout() {
  const S = window.SIM, fmt = S.fmt, esc = S.esc, el = document.getElementById("livero"); if (!el || !LV.ready) return;
  if (LV.day !== "gps") { const st = LV.s6 || s6State(), ps = (window.DORIS.passes || []).filter(p => p.code === "BETB");
    el.innerHTML = `<p>Sentinel-6A, 1 December 2026. DORIS: the Betio beacon (BETB) transmits, the satellite receives and measures the Doppler shift, so the range rate is measured on board.</p>
    <p>Now: ${st.heard ? `beacon heard; range rate <b>${st.rr != null ? fmt(st.rr, 1) + " m/s" : "between records"}</b>` : "beacon not heard"}. Satellite ${fmt(st.q[0], 2)}°, ${fmt(st.q[1], 2)}°, ${fmt(st.q[2], 0)} km up (element set).</p>
    <p>${ps.map((p, k) => `<button class="btn" data-s6="${k}">Pass ${k + 1}: ${S.hms(p.start).slice(0, 8)} to ${S.hms(p.end).slice(0, 8)} UTC, closest approach ${S.hms(p.tca).slice(0, 8)}</button>`).join(" ")}</p>`;
    el.querySelectorAll("[data-s6]").forEach(b => b.onclick = () => { S.setTime(ps[+b.dataset.s6].start); S.play(10); }); return; }
  update(); const tg = S.time() + GPS_UTC; let h = `<p class="muted">Epoch ${S.hms(tg).slice(0, 8)} GPS time (${S.hms(tg - GPS_UTC).slice(0, 8)} UTC). Ranges with the clocks removed: pseudorange − receiver clock (solved) + satellite clock (broadcast).</p>`;
  for (const c of ["KIRI", "NAUR"]) { const so = LV.sol[c], L = LV.lines.filter(l => l.c === c).sort((a, b) => a.sv < b.sv ? -1 : 1);
    h += `<h3 style="color:${COL[c]}">${c === "KIRI" ? "Tarawa" : "Nauru"} (${c}): ${L.length} GPS satellites</h3>`;
    if (!so) { h += `<p class="muted">No epoch at this time.</p>`; continue; }
    const g = geod(so.X), d0 = norm(sub(so.X, LV.ref[c]));
    h += `<p>Solved now: ${fmt(g[0], 6)}°, ${fmt(g[1], 6)}°, h ${fmt(g[2], 1)} m (${so.n} satellites, rms ${fmt(so.rms, 1)} m); ${fmt(d0, 1)} m from the station's surveyed position. Receiver clock ${fmt(so.cb / CM * 1000, 6)} ms.</p>
    <div class="tw" style="max-height:260px"><table class="tbig"><tr><th>Sat</th><th class="n">pseudorange km</th><th class="n">light time ms</th><th class="n">Doppler Hz</th><th class="n">range, clocks removed km</th><th class="n">elev.</th></tr>` +
      L.map(l => `<tr data-c="${c}" data-sv="${l.sv}"${l.shared ? ' style="color:#ffc428"' : ""}><td>${l.sv}</td><td class="n" data-pr="${l.o.P}">${fmt(l.o.P / 1000, 3)}</td><td class="n">${fmt(l.o.P / CM * 1000, 4)}</td><td class="n" data-d="${l.o.D}">${l.o.D != null ? fmt(l.o.D, 3) : ""}</td><td class="n">${fmt(l.range / 1000, 3)}</td><td class="n">${fmt(l.el, 1)}°</td></tr>`).join("") + `</table></div>`; }
  const A = LV.sol.KIRI, B = LV.sol.NAUR;
  if (A && B) { const ch = norm(sub(A.X, B.X)) / 1000, ga = geod(A.X), gb = geod(B.X), el2 = vincenty(ga, gb) / 1000, chR = norm(sub(LV.ref.KIRI, LV.ref.NAUR)) / 1000, elR = vincenty(LV.geo.KIRI, LV.geo.NAUR) / 1000;
    LV.solved = {chord: ch, ellipsoid: el2};
    const D = LV.presKm, sh = LV.lines.filter(l => l.c === "KIRI" && l.shared).map(l => [l, LV.lines.find(m => m.c === "NAUR" && m.sv === l.sv)]);
    h += `<h3>Tarawa to Nauru from this epoch</h3><p>Chord <b>${fmt(ch, 3)} km</b> · on the ellipsoid <b>${fmt(el2, 3)} km</b> (surveyed positions: ${fmt(chR, 3)} km chord, ${fmt(elR, 3)} km on the ellipsoid).</p>
    <h3>The same moment on the presenter's map</h3><p>On the presenter's sheet the two stations are <b>${fmt(D, 0)} km</b> apart. One satellite at ranges r1 from Tarawa and r2 from Nauru allows a station distance from |r1 − r2| to r1 + r2.</p>
    <table class="tbig"><tr><th>Sat</th><th class="n">r1 km</th><th class="n">r2 km</th><th class="n">r1 + r2</th><th class="n">|r1 − r2|</th><th>${fmt(D, 0)} km allowed?</th></tr>` +
      sh.map(([a, b]) => { const r1 = a.range / 1000, r2 = b.range / 1000, ok = r1 + r2 >= D && Math.abs(r1 - r2) <= D; return `<tr><td>${a.sv}</td><td class="n">${fmt(r1, 1)}</td><td class="n">${fmt(r2, 1)}</td><td class="n">${fmt(r1 + r2, 1)}</td><td class="n">${fmt(Math.abs(r1 - r2), 1)}</td><td class="${ok ? "ok" : "bad"}">${ok ? "yes" : "no"}</td></tr>`; }).join("") +
      `</table><p>All the ranges of this epoch together fix each station's position: they put Tarawa and Nauru <b>${fmt(ch, 1)} km</b> apart, not ${fmt(D, 0)} km.</p>`;
    const dr = LV.drawn || [], bad = dr.filter(x => x.bad).length;
    h += `<p class="muted">On the map shown now, ${bad} of ${dr.length} drawn signal lines differ from the measured range by more than the measurement error (5 × the epoch's rms, at least 50 m); those are red. On a flat map each satellite sits at its computed sub-point, at its computed height above the sheet.</p>`; }
  el.innerHTML = h;
}
function panel(box) {
  const S = window.SIM;
  box.innerHTML = `<h2>Tarawa-Nauru live</h2><p>Two GNSS stations, Tarawa (KIRI) and Nauru (NAUR), record every GPS satellite they receive, every 30 s, on 1 November 2026. Each line on the map is one signal: satellite to station. The label gives the measured pseudorange and its light time (pseudorange ÷ c), read from the raw RINEX line; hover a line to see that line. Gold: a satellite both stations receive. Satellite positions come from the broadcast orbit (computed). Drag to turn the view, wheel to zoom.</p>
  <div class="seg" style="display:inline-flex;margin:4px 0"><button data-day="gps" class="${LV.day === "gps" ? "on" : ""}">1 Nov 2026: GPS at KIRI and NAUR</button><button data-day="s6" class="${LV.day === "s6" ? "on" : ""}">1 Dec 2026: Sentinel-6A over Betio</button></div>
  <div class="ctrl" style="margin:6px 0">${[1, 10, 60, 600].map(v => `<button class="btn" data-sp="${v}">${v}×</button>`).join("")}<button class="btn" data-sp="0">Pause</button></div><div id="livero">${LV.ready ? "" : "<p class='muted'>Reading the raw files…</p>"}</div>`;
  box.querySelectorAll("[data-day]").forEach(b => b.onclick = () => setDay(b.dataset.day));
  box.querySelectorAll("[data-sp]").forEach(b => b.onclick = () => { const v = +b.dataset.sp; if (v) S.play(v); else S.pause(); });
  if (LV.ready) readout(); else load().then(() => { readout(); S.redraw(); });
}
function setDay(d) { const S = window.SIM; LV.day = d; LV.key = ""; if (d === "s6") { const p = (window.DORIS.passes || []).find(q => q.code === "BETB"); if (p) S.setTime(p.start + 20); } else S.setTime(6 * 3600); const box = document.getElementById("dspanel"); if (box) panel(box); S.redraw(); }
async function load() {
  if (LV.ready) return; if (LV.loading) return LV.loading;
  LV.loading = (async () => { const S = window.SIM, [k, n, nv] = await Promise.all([S.textOf(FILES.KIRI), S.textOf(FILES.NAUR), S.textOf(FILES.nav)]);
    LV.eph = readNav(nv); LV.obs.KIRI = readObs(k); LV.obs.NAUR = readObs(n);
    for (const c of ["KIRI", "NAUR"]) { const s = PUB.gnss.stations.find(x => x.code === c); LV.ref[c] = [s.X, s.Y, s.Z]; LV.geo[c] = geod(LV.ref[c]); }
    LV.presKm = (() => { const a = LV.geo.KIRI, b = LV.geo.NAUR, A = S.projKm("presenter", a[0], a[1]), B = S.projKm("presenter", b[0], b[1]); return Math.hypot(A[0] - B[0], A[1] - B[1]); })();
    LV.ready = true; LV.key = ""; })();
  return LV.loading;
}
LV.geo = {};
let lastKey = "";
window.LIVE = {LV, load, draw, hover, panel, readout, setDay, day: () => LV.day, epochOf, satTx, solve, readObs,
  tick() { if (!LV.ready) return; const k = LV.day + "|" + LV.key; if (k !== lastKey) { lastKey = k; readout(); } }};
const PUB = window.PUB || {};
})();
