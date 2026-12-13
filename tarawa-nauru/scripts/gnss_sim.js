(() => {
  const D = JSON.parse(document.getElementById('gnss-data').textContent);
  const LAND = JSON.parse(document.getElementById('gnss-land').textContent);
  const RE = 6371;
  const cv = document.getElementById('gs-canvas'), cx = cv.getContext('2d');
  const sl = document.getElementById('gs-slider'), lab = document.getElementById('gs-time');
  const panel = document.getElementById('gs-panel'), plotC = document.getElementById('gs-chord'), plotD = document.getElementById('gs-dop');
  let k = 144, sel = null, view = 'globe', rot = { lon: 170, lat: 5 }, zoom = 1, playing = false, timer = 0;
  const ST = ['KIRI', 'NAUR'], COL = { KIRI: '#ffc428', NAUR: '#5fb0ff' };
  const rad = d => d * Math.PI / 180;
  const gu = t => { const [h, m] = t.split(':').map(Number), u = ((h * 3600 + m * 60 - 18) % 86400 + 86400) % 86400, p = x => String(x).padStart(2, '0');
    return `${t} GPS time (${p(Math.floor(u / 3600))}:${p(Math.floor(u % 3600 / 60))}:${p(u % 60)} UTC)`; };
  const fmt = (v, n = 3) => v.toLocaleString('en-US', { minimumFractionDigits: n, maximumFractionDigits: n });
  // orthographic: rotate ECEF so the view centre is at (rot.lat, rot.lon), z toward viewer
  function toView(p) {
    const lo = rad(rot.lon), la = rad(rot.lat);
    let x = p[0] * Math.cos(-lo) - p[1] * Math.sin(-lo), y = p[0] * Math.sin(-lo) + p[1] * Math.cos(-lo), z = p[2];
    const x2 = x * Math.cos(la) + z * Math.sin(la), z2 = -x * Math.sin(la) + z * Math.cos(la);
    return [y, z2, x2]; // screen x (east), screen y (north), depth (toward viewer)
  }
  const llToEcef = (la, lo, r = RE) => [r * Math.cos(rad(la)) * Math.cos(rad(lo)), r * Math.cos(rad(la)) * Math.sin(rad(lo)), r * Math.sin(rad(la))];
  function scr(v) { const s = Math.min(cv.width, cv.height) / 2 / (RE * 4.4) * zoom; return [cv.width / 2 + v[0] * s, cv.height / 2 - v[1] * s, s]; }
  function hidden(v) { return v[2] < 0 && Math.hypot(v[0], v[1]) < RE; }
  const stXYZ = s => D.stations[s].xyz.map(v => v / 1000);
  function drawGlobe() {
    const e = D.epochs[k];
    cx.fillStyle = '#05070b'; cx.fillRect(0, 0, cv.width, cv.height);
    const c0 = scr([0, 0, 0]); const R = RE * c0[2];
    cx.fillStyle = '#0e2238'; cx.beginPath(); cx.arc(c0[0], c0[1], R, 0, 7); cx.fill();
    cx.strokeStyle = '#2f5d86'; cx.lineWidth = 1;
    for (const ring of LAND) { cx.beginPath(); let pen = false;
      for (const [lo, la] of ring) { const v = toView(llToEcef(la, lo)); if (v[2] < 0) { pen = false; continue; } const p = scr(v); pen ? cx.lineTo(p[0], p[1]) : cx.moveTo(p[0], p[1]); pen = true; }
      cx.stroke(); }
    cx.strokeStyle = '#ff5050'; cx.beginPath(); let pen = false;
    for (let lo = -180; lo <= 180; lo += 2) { const v = toView(llToEcef(0, lo)); if (v[2] < 0) { pen = false; continue; } const p = scr(v); pen ? cx.lineTo(p[0], p[1]) : cx.moveTo(p[0], p[1]); pen = true; } cx.stroke();
    // satellite tracks
    for (const sv in e.sats) { cx.strokeStyle = sv === sel ? 'rgba(255,255,255,.55)' : 'rgba(120,140,170,.18)'; cx.beginPath(); let first = true;
      for (let j = 0; j < D.epochs.length; j += 2) { const v = toView(D.epochs[j].sats[sv]); if (hidden(v)) { first = true; continue; } const p = scr(v); first ? cx.moveTo(p[0], p[1]) : cx.lineTo(p[0], p[1]); first = false; } cx.stroke(); }
    // links
    const used = {}; for (const s of ST) used[s] = new Set((e.st[s] ? e.st[s].sats : []).map(q => q.sv));
    for (const s of ST) { const a = scr(toView(stXYZ(s)));
      for (const sv of used[s]) { const b = scr(toView(e.sats[sv])); const shared = used.KIRI.has(sv) && used.NAUR.has(sv);
        cx.strokeStyle = sv === sel ? '#ffffff' : shared ? (s === 'KIRI' ? 'rgba(255,196,40,.55)' : 'rgba(95,176,255,.55)') : 'rgba(160,160,160,.35)';
        cx.lineWidth = sv === sel ? 2 : 1; cx.beginPath(); cx.moveTo(a[0], a[1]); cx.lineTo(b[0], b[1]); cx.stroke(); } }
    for (const sv in e.sats) { const v = toView(e.sats[sv]); if (hidden(v)) continue; const p = scr(v); const any = used.KIRI.has(sv) || used.NAUR.has(sv);
      cx.fillStyle = sv === sel ? '#fff' : any ? '#e8ecf3' : '#5c6678'; cx.beginPath(); cx.arc(p[0], p[1], sv === sel ? 6 : 4, 0, 7); cx.fill();
      cx.fillStyle = '#9aa6b8'; cx.font = '11px system-ui'; cx.fillText(sv, p[0] + 6, p[1] - 4); p.push(sv); hits.push(p); }
    for (const s of ST) { const p = scr(toView(stXYZ(s))); cx.fillStyle = COL[s]; cx.beginPath(); cx.arc(p[0], p[1], 5, 0, 7); cx.fill(); cx.font = 'bold 12px system-ui'; cx.fillText(s, p[0] + 7, p[1] + (s === 'KIRI' ? -6 : 14)); }
    cx.fillStyle = '#dde3ec'; cx.font = '13px system-ui';
    cx.fillText(`Globe: GPS satellites at ${gu(e.t)}, about 20,200 km up. Lines: satellites used by each station (both: coloured; one: grey).`, 12, 20);
  }
  function drawSheet() {
    const S = D.sheet; cx.fillStyle = '#05070b'; cx.fillRect(0, 0, cv.width, cv.height);
    let xs = [], ys = []; for (const l of S.grid) for (const [x, y] of l) { xs.push(x); ys.push(y); }
    const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
    const s = Math.min((cv.width - 60) / (x1 - x0), (cv.height - 60) / (y1 - y0)), ox = cv.width / 2 - (x0 + x1) / 2 * s, oy = cv.height / 2 + (y0 + y1) / 2 * s;
    const P = ([x, y]) => [ox + x * s, oy - y * s];
    cx.strokeStyle = '#2f5d86'; cx.lineWidth = 1; for (const l of S.grid) { cx.beginPath(); l.forEach((q, i) => { const p = P(q); i ? cx.lineTo(p[0], p[1]) : cx.moveTo(p[0], p[1]); }); cx.stroke(); }
    // satellite routes: the point below each satellite, placed with the sheet's own grid, every 5 min
    const T = S.tracks, e = D.epochs[k], used = {};
    for (const s_ of ST) used[s_] = new Set((e.st[s_] ? e.st[s_].sats : []).map(q => q.sv));
    const gsp = (sv, j) => { const g = q => { const v = D.epochs[q].sats[sv]; return [Math.atan2(v[2], Math.hypot(v[0], v[1])), Math.atan2(v[1], v[0])]; };
      const [p1, l1] = g(j - 1), [p2, l2] = g(j); return 2 * RE * Math.asin(Math.sqrt(Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin((l2 - l1) / 2) ** 2)) / 300; };
    for (const sv in T) { const on = sv === sel;
      for (let j = 1; j < T[sv].length; j++) { const p = P(T[sv][j - 1]), q = P(T[sv][j]), v = Math.hypot(T[sv][j][0] - T[sv][j - 1][0], T[sv][j][1] - T[sv][j - 1][1]) / 300;
        if (!on && (j > k || j < k - 12)) continue;
        const jump = on && v > 10; cx.strokeStyle = jump ? '#ff5050' : on ? 'rgba(255,255,255,.85)' : 'rgba(150,175,210,.5)';
        cx.lineWidth = on ? 2 : 1; cx.setLineDash(jump ? [6, 4] : []); cx.beginPath(); cx.moveTo(p[0], p[1]); cx.lineTo(q[0], q[1]); cx.stroke(); } }
    cx.setLineDash([]);
    for (const s_ of ST) { const a_ = P(S[s_]);
      for (const sv of used[s_]) { const q = P(T[sv][k]); const shared = used.KIRI.has(sv) && used.NAUR.has(sv);
        cx.strokeStyle = sv === sel ? '#fff' : shared ? (s_ === 'KIRI' ? 'rgba(255,196,40,.45)' : 'rgba(95,176,255,.45)') : 'rgba(160,160,160,.25)';
        cx.lineWidth = sv === sel ? 2 : 1; cx.beginPath(); cx.moveTo(a_[0], a_[1]); cx.lineTo(q[0], q[1]); cx.stroke(); } }
    for (const sv in T) { const p = P(T[sv][k]); const any = used.KIRI.has(sv) || used.NAUR.has(sv);
      cx.fillStyle = sv === sel ? '#fff' : any ? '#e8ecf3' : '#5c6678'; cx.beginPath(); cx.arc(p[0], p[1], sv === sel ? 6 : 4, 0, 7); cx.fill();
      cx.fillStyle = '#9aa6b8'; cx.font = '11px system-ui'; cx.fillText(sv, p[0] + 6, p[1] - 4); hits.push([p[0], p[1], 0, sv]); }
    if (sel && T[sel]) { const t_ = T[sel]; let L = 0, mx = 0;
      for (let j = 1; j < t_.length; j++) { const v = Math.hypot(t_[j][0] - t_[j - 1][0], t_[j][1] - t_[j - 1][1]); L += v; mx = Math.max(mx, v / 300); }
      let G = 0; for (let j = 1; j < t_.length; j++) G += gsp(sel, j) * 300;
      const vk = k > 0 ? Math.hypot(t_[k][0] - t_[k - 1][0], t_[k][1] - t_[k - 1][1]) / 300 : 0;
      cx.fillStyle = '#fff'; cx.font = 'bold 14px system-ui';
      cx.fillText(`${sel} now: ${fmt(vk, 2)} km/s on this sheet, ${k > 0 ? fmt(gsp(sel, k), 2) : '...'} km/s on the globe`, 14, 66);
      cx.fillText(`Route over the day: ${fmt(L, 0)} km on this sheet (up to ${fmt(mx, 1)} km/s), ${fmt(G, 0)} km on the globe`, 14, 86); }
    const a = P(S.KIRI), b = P(S.NAUR);
    cx.strokeStyle = '#ff5050'; cx.lineWidth = 3; cx.beginPath(); cx.moveTo(a[0], a[1]); cx.lineTo(b[0], b[1]); cx.stroke();
    for (const [s_, p] of [['KIRI', a], ['NAUR', b]]) { cx.fillStyle = COL[s_]; cx.beginPath(); cx.arc(p[0], p[1], 6, 0, 7); cx.fill(); cx.font = 'bold 13px system-ui'; cx.fillText(s_, p[0] + 9, p[1] + 4); }
    cx.fillStyle = '#ff8a80'; cx.font = 'bold 15px system-ui'; cx.fillText(`Presenter's map: ${fmt(S.km, 0)} km between the two stations (straight line on the sheet)`, 14, 22);
    cx.fillStyle = '#5fe08a'; cx.fillText(`Measured at ${gu(D.epochs[k].t)}: ${D.epochs[k].chord ? fmt(D.epochs[k].chord / 1000, 3) : '...'} km`, 14, 44);
    cx.fillStyle = '#9aa6b8'; cx.font = '12px system-ui'; cx.fillText('Grid: the presenter\'s drawn rings and meridians every 15°, digitised. Dots: the point below each satellite, same grid. Trail: last hour. Click a dot for its full route.', 14, cv.height - 12);
  }
  let hits = [];
  function draw() { hits = []; view === 'globe' ? drawGlobe() : drawSheet(); drawPanel(); drawChord(); drawDop(); lab.textContent = gu(D.epochs[k].t); sl.value = k; }
  function drawPanel() {
    const e = D.epochs[k]; let h = '';
    for (const s of ST) { const q = e.st[s]; if (!q) { h += `<p>${s}: no solution at this epoch.</p>`; continue; }
      h += `<h4 style="color:${COL[s]}">${s}: ${q.sats.length} satellites used, least squares converged in ${q.steps_m.length} steps (${q.steps_m.map(v => fmt(v, 3)).join(' m, ')} m)</h4>
      <p class=m>Solved X, Y, Z: ${q.x.map(v => fmt(v, 1)).join(', ')} m; receiver clock ${fmt(q.clock_m, 1)} m (${fmt(q.clock_m / D.c * 1e9, 1)} ns)</p>
      <table class=sum><tr><th>Sat</th><th>P<sub>IF</sub> measured (m)</th><th>c·dt<sub>s</sub> (m)</th><th>ρ computed (m)</th><th>Residual (m)</th></tr>
      ${q.sats.map(r => `<tr class="gs-row${r.sv === sel ? ' gs-sel' : ''}" data-sv="${r.sv}"><td>${r.sv}</td><td>${fmt(r.pif, 3)}</td><td>${fmt(r.dts_m, 3)}</td><td>${fmt(r.rho, 3)}</td><td>${fmt(r.res, 3)}</td></tr>`).join('')}</table>`; }
    if (e.chord) h += `<p><b>Chord at this epoch:</b> √(ΔX² + ΔY² + ΔZ²) = <b class=gr>${fmt(e.chord, 2)} m</b></p>`;
    const sv = sel && (e.st.KIRI || { sats: [] }).sats.find(r => r.sv === sel) ? sel : (e.st.KIRI && e.st.KIRI.sats[0] || {}).sv;
    const r = e.st.KIRI && e.st.KIRI.sats.find(q => q.sv === sv);
    if (r) { const x = e.st.KIRI.x, f1 = D.f1, f2 = D.f2;
      h += `<details open><summary>Worked example: ${sv} seen from KIRI at ${gu(e.t)}</summary><div class=work>
      <p>1. Ionosphere-free combination of the two measured pseudoranges:<br>P<sub>IF</sub> = (f₁²·P₁ − f₂²·P₂) / (f₁² − f₂²)<br>= (1575.42² × ${fmt(r.c1, 3)} − 1227.60² × ${fmt(r.c2, 3)}) / (1575.42² − 1227.60²)<br>= <b>${fmt(r.pif, 3)} m</b></p>
      <p>2. Satellite position from the broadcast orbit at the transmit time (corrected for the signal travel time, Sagnac term): X<sub>s</sub>, Y<sub>s</sub>, Z<sub>s</sub> = ${r.sat.map(v => fmt(v, 1)).join(', ')} m</p>
      <p>3. Geometric range to the solved position X, Y, Z = ${x.map(v => fmt(v, 1)).join(', ')} m:<br>ρ = √((X<sub>s</sub> − X)² + (Y<sub>s</sub> − Y)² + (Z<sub>s</sub> − Z)²)<br>= √(${fmt(r.sat[0] - x[0], 1)}² + ${fmt(r.sat[1] - x[1], 1)}² + ${fmt(r.sat[2] - x[2], 1)}²) = <b>${fmt(r.rho, 3)} m</b></p>
      <p>4. Residual = P<sub>IF</sub> + c·dt<sub>s</sub> − ρ − c·dt<sub>r</sub> = ${fmt(r.pif, 3)} + ${fmt(r.dts_m, 3)} − ${fmt(r.rho, 3)} − ${fmt(e.st.KIRI.clock_m, 3)} = <b>${fmt(r.res, 3)} m</b> (troposphere and noise; not modelled here)</p></div></details>`; }
    panel.innerHTML = h;
    panel.querySelectorAll('.gs-row').forEach(tr => tr.onclick = () => { sel = tr.dataset.sv; draw(); });
  }
  function drawChord() {
    const c = plotC.getContext('2d'), W = plotC.width, Hh = plotC.height; c.fillStyle = '#0b0e14'; c.fillRect(0, 0, W, Hh);
    const v = D.epochs.map(e => e.chord).filter(Boolean); const m = v.reduce((a, b) => a + b, 0) / v.length;
    const lo = m - 8, hi = m + 8; c.strokeStyle = '#334'; c.beginPath(); c.moveTo(0, Hh / 2); c.lineTo(W, Hh / 2); c.stroke();
    c.fillStyle = '#5fe08a'; D.epochs.forEach((e, i) => { if (!e.chord) return; const x = i / 287 * W, y = Hh - (e.chord - lo) / (hi - lo) * Hh; c.fillRect(x - 1, y - 1, 2, 2); });
    c.strokeStyle = '#fff'; c.beginPath(); c.moveTo(k / 287 * W, 0); c.lineTo(k / 287 * W, Hh); c.stroke();
    c.fillStyle = '#9aa6b8'; c.font = '11px system-ui'; c.fillText(`Chord every 5 min from the raw pseudoranges, ±8 m around the mean ${fmt(m, 1)} m`, 6, 13);
  }
  function drawDop() {
    const c = plotD.getContext('2d'), W = plotD.width, Hh = plotD.height; c.fillStyle = '#0b0e14'; c.fillRect(0, 0, W, Hh);
    const sv = sel && D.doppler[sel] ? sel : Object.keys(D.doppler)[0]; const d = D.doppler[sv]; let fmax = 1;
    for (const s of ST) for (const [, f] of d[s] || []) fmax = Math.max(fmax, Math.abs(f));
    const X = t => t / 86400 * W, Y = f => Hh / 2 - f / fmax * (Hh / 2 - 14);
    c.strokeStyle = '#444'; c.beginPath(); c.moveTo(0, Hh / 2); c.lineTo(W, Hh / 2); c.stroke();
    for (const s of ST) { c.fillStyle = COL[s]; for (const [t, f] of d[s] || []) c.fillRect(X(t), Y(f), 1.5, 1.5); }
    (D.tca[sv] ? [D.tca[sv]] : []).forEach(([a, b]) => { c.strokeStyle = COL.KIRI; c.beginPath(); c.moveTo(X(a), 0); c.lineTo(X(a), Hh); c.stroke(); c.strokeStyle = COL.NAUR; c.beginPath(); c.moveTo(X(b), 0); c.lineTo(X(b), Hh); c.stroke(); });
    c.strokeStyle = '#fff'; c.beginPath(); c.moveTo(k / 287 * W, 0); c.lineTo(k / 287 * W, Hh); c.stroke();
    c.fillStyle = '#9aa6b8'; c.font = '11px system-ui';
    const t = D.tca[sv]; c.fillText(`${sv} measured Doppler (D1C) over the day: Tarawa yellow, Nauru blue` + (t ? `; closest approaches ${Math.round(t[1] - t[0])} s apart` : ''), 6, 13);
  }
  sl.max = D.epochs.length - 1; sl.oninput = () => { k = +sl.value; draw(); };
  document.getElementById('gs-play').onclick = e => { playing = !playing; e.target.textContent = playing ? 'Pause' : 'Play';
    clearInterval(timer); if (playing) timer = setInterval(() => { k = (k + 1) % D.epochs.length; draw(); }, 120); };
  document.querySelectorAll('[name=gs-view]').forEach(r => r.onchange = () => { view = r.value; draw(); });
  document.getElementById('gs-zoom').oninput = e => { zoom = +e.target.value; draw(); };
  let drag = null; cv.onmousedown = e => drag = [e.clientX, e.clientY, rot.lon, rot.lat];
  window.addEventListener('mouseup', () => drag = null);
  cv.onmousemove = e => { if (!drag || view !== 'globe') return; rot.lon = drag[2] - (e.clientX - drag[0]) * 0.3; rot.lat = Math.max(-89, Math.min(89, drag[3] + (e.clientY - drag[1]) * 0.3)); draw(); };
  cv.onclick = e => { const b = cv.getBoundingClientRect(), x = (e.clientX - b.left) * cv.width / b.width, y = (e.clientY - b.top) * cv.height / b.height;
    let best = null, bd = 14; for (const h of hits) { const d = Math.hypot(h[0] - x, h[1] - y); if (d < bd) { bd = d; best = h[3]; } } if (best) { sel = best; draw(); } };
  const hm = location.hash.match(/gs=([a-z]+),(\d+),?(G\d\d)?/);
  if (hm) { view = hm[1]; k = +hm[2]; sel = hm[3] || null; const r = document.querySelector(`[name=gs-view][value=${view}]`); if (r) r.checked = true; }
  draw(); document.body.setAttribute('data-gnss-sim', 'ok');
})();
