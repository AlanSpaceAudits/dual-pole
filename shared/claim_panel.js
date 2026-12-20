/* Claim and test panel for the sims. Include after claims_data.js:
   <script src="../shared/claim_panel.js" data-key="starfinder" data-tabbar=".tabs"></script>
   data-key: the entry of window.CLAIMS; data-tabbar (optional): CSS selector of the page's tab bar, where a "Claim and test"
   button is added (otherwise a fixed button at the top right). Opens with the button or #claim in the address; Esc closes.
   Each quote plays its clip in the panel (YouTube or Vimeo, from the quoted moment); every timestamp link plays too. */
(function () {
  "use strict";
  const me = document.currentScript, KEY = me.dataset.key, BAR = me.dataset.tabbar, DATA = (window.CLAIMS || {})[KEY];
  if (!DATA) return;
  const E = s => String(s ?? "").replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
  const mmss = s => { s = Math.max(0, s | 0); const h = Math.floor(s / 3600), m = Math.floor(s % 3600 / 60), x = s % 60; return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0"); };
  const css = `
#cp-btn-fixed{position:fixed;top:8px;right:10px;z-index:99998;background:#7a2e12;color:#fff;border:1px solid #c2562b;border-radius:5px;padding:6px 12px;font:600 13px system-ui,sans-serif;cursor:pointer;box-shadow:0 2px 8px #0008}
#cp-btn-fixed:hover{background:#9a3a17}
.cp-tabbtn{font-weight:600!important;color:#ffcfb3!important}
#cp-ov{position:fixed;inset:0;z-index:99999;background:#0b0f15f2;color:#e6e6e6;font:14px/1.5 system-ui,sans-serif;display:none;overflow:auto}
#cp-ov.on{display:block}
#cp-in{max-width:1100px;margin:0 auto;padding:14px 18px 60px}
#cp-top{position:sticky;top:0;background:#0b0f15;padding:8px 0 10px;border-bottom:1px solid #263040;z-index:2}
#cp-top h1{font-size:19px;margin:0 0 6px;display:flex;justify-content:space-between;align-items:center;gap:10px}
#cp-x{background:#263548;color:#fff;border:1px solid #3d516a;border-radius:4px;padding:3px 10px;cursor:pointer;font-size:14px}
#cp-player{display:none;gap:12px;align-items:flex-start}
#cp-player.on{display:flex}
#cp-player iframe{width:480px;height:270px;border:0;border-radius:6px;background:#000;flex:0 0 auto}
#cp-nowq{font-size:13.5px;color:#cfd8e3}
.cp-sec{background:#141b25;border:1px solid #263040;border-radius:7px;padding:12px 14px;margin:14px 0}
.cp-sec h2{font-size:17px;margin:0 0 4px}
.cp-meta{font-size:12.5px;color:#9aa6b8;margin-bottom:8px}
.cp-meta a,#cp-ov a{color:#7fb6ff}
.cp-q{border-left:3px solid #6b7280;padding:4px 10px;margin:8px 0;background:#0f151d;border-radius:0 5px 5px 0}
.cp-q i,.cp-qt{font-style:italic}
.cp-who{font-size:12.5px;color:#9aa6b8;margin-top:3px}
.cp-play{background:#2f6f4f;color:#fff;border:1px solid #4fa37a;border-radius:4px;padding:2px 9px;margin-right:8px;cursor:pointer;font-size:12.5px}
.cp-play:hover{background:#3b8a62}
.cp-h{margin:8px 0}.cp-h b{color:#ffd9a8}
.cp-out{background:#2a1512;border:1px solid #7a2e12;border-radius:6px;padding:8px 10px;margin-top:10px}
.cp-badge{background:#5f6670;color:#fff;border-radius:3px;padding:0 5px;font-size:12px;font-weight:600}
.cp-read{font-size:13.5px;color:#c7d0da}
`;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
  const ov = document.createElement("div"); ov.id = "cp-ov";
  const secs = DATA.map((s, k) => `<div class="cp-sec" id="cp-s${k}"><h2>${s.title}</h2>
    <div class="cp-meta">Main document, section ${E(s.section)}${s.page ? `, page ${E(s.page)}` : ""}: <a href="${E(s.pdf)}" target="_blank">open the PDF here</a></div>
    ${s.quotes.length ? "<div><b>The claim, as said</b></div>" : ""}
    ${s.quotes.map((q, i) => `<div class="cp-q"><div class="cp-qt">${q.q}</div><div class="cp-who">${q.clip ? `<button class="cp-play" data-k="${k}" data-i="${i}">▶ Play ${q.clip.p === "vimeo" ? "from " + mmss(q.clip.start) : mmss(q.clip.start) + " to " + mmss(q.clip.end)}</button>` : ""}${q.who}${q.src ? ". " + q.src : ""}</div></div>`).join("")}
    ${s.reading ? `<div class="cp-read"><b>Reading of the claim.</b> ${s.reading}</div>` : ""}
    ${s.h1 ? `<div class="cp-h"><b>H<sub>1</sub>:</b> ${s.h1}</div>` : ""}${s.h0 ? `<div class="cp-h"><b>H<sub>0</sub>:</b> ${s.h0}</div>` : ""}
    ${s.outcome ? `<div class="cp-out"><b>Outcome.</b> ${s.outcome}</div>` : ""}</div>`).join("");
  ov.innerHTML = `<div id="cp-in"><div id="cp-top"><h1><span>Claim and test</span><button id="cp-x" title="Close (Esc)">Close ✕</button></h1>
    <div id="cp-player"><iframe id="cp-if" referrerpolicy="strict-origin-when-cross-origin" allow="autoplay; encrypted-media; fullscreen" allowfullscreen></iframe><div id="cp-nowq"></div></div></div>${secs}</div>`;
  document.body.appendChild(ov);
  const ifr = ov.querySelector("#cp-if"), pl = ov.querySelector("#cp-player"), now = ov.querySelector("#cp-nowq");
  function play(v, s, e, label, vimeo) {
    if (vimeo) {   // Vimeo has no end parameter: the clip starts at the quote and plays on
      ifr.src = `https://player.vimeo.com/video/${v}?autoplay=1#t=${s}s`;
      pl.classList.add("on");
      now.innerHTML = `${label || ""}<div class="cp-who" style="margin-top:6px">If the clip does not start here: <a href="https://vimeo.com/${v}#t=${s}s" target="_blank">open it on Vimeo at ${mmss(s)}</a></div>`;
      ov.scrollTop = 0; return;
    }
    if (location.protocol === "file:") { window.open(`https://www.youtube.com/watch?v=${v}&t=${s}s`, "_blank"); return; }   // YouTube embeds need a page origin
    ifr.src = `https://www.youtube-nocookie.com/embed/${v}?start=${s}${e ? "&end=" + e : ""}&autoplay=1&rel=0`;
    pl.classList.add("on");
    now.innerHTML = `${label || ""}<div class="cp-who" style="margin-top:6px">If the clip does not start here: <a href="https://www.youtube.com/watch?v=${v}&t=${s}s" target="_blank">open it on YouTube at ${mmss(s)}</a></div>`;
    ov.scrollTop = 0;
  }
  ov.addEventListener("click", e => {
    const b = e.target.closest(".cp-play");
    if (b) { const q = DATA[b.dataset.k].quotes[b.dataset.i]; play(q.clip.v, q.clip.start, q.clip.end, `<div class="cp-qt">${q.q}</div><div class="cp-who">${q.clip.title} (${E(q.clip.date)})</div>`, q.clip.p === "vimeo"); return; }
    const a = e.target.closest("a.cp-clip");
    if (a && a.dataset.v) { e.preventDefault(); play(a.dataset.v, Math.max(0, +a.dataset.s - 2), 0, a.closest(".cp-q") ? a.closest(".cp-q").querySelector(".cp-qt").innerHTML : "", a.dataset.p === "vimeo"); }
  });
  const open = () => { ov.classList.add("on"); if (location.hash !== "#claim") history.replaceState(null, "", "#claim"); };
  const close = () => { ov.classList.remove("on"); ifr.src = "about:blank"; pl.classList.remove("on"); if (location.hash === "#claim") history.replaceState(null, "", location.pathname + location.search); };
  ov.querySelector("#cp-x").onclick = close;
  document.addEventListener("keydown", e => { if (e.key === "Escape" && ov.classList.contains("on")) close(); });
  const bar = BAR && document.querySelector(BAR);
  if (bar) {
    const proto = bar.querySelector("button, a");
    const b = document.createElement(proto && proto.tagName === "A" ? "a" : "button");
    if (proto) b.className = proto.className.replace(/\b(on|active|sel|selected|current)\b/g, "").trim();
    b.classList.add("cp-tabbtn"); b.textContent = "Claim and test"; if (b.tagName === "A") b.href = "#claim";
    b.addEventListener("click", e => { e.preventDefault(); e.stopPropagation(); open(); }, true);
    bar.prepend(b);
  } else {
    const b = document.createElement("button"); b.id = "cp-btn-fixed"; b.textContent = "Claim and test"; b.onclick = open; document.body.appendChild(b);
  }
  if (location.hash === "#claim") open();
  window.addEventListener("hashchange", () => { if (location.hash === "#claim") open(); });
})();
