"""Local gallery with an in-page player for the original footage of every card.
Writes Star_Trails_Gallery_Local_Player.html next to the img/ folder. Frame folders become H.264 proxies and an MKV is
remuxed to WebM once (cached in proxies/), so every source plays in the browser's own video element."""
import html, json, os, re, subprocess, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
PROXY = os.path.join(HERE, "proxies")
IMG_EXT = (".jpg", ".jpeg", ".png", ".tif", ".tiff", ".bmp", ".webp")
FRAME_FPS = 24


def source_of(r):
    js = json.load(open(r["res"]))
    src = js.get("input") or ""
    if not os.path.exists(src):
        sd = os.path.join(r["dir"], "source")
        if os.path.isdir(sd) and os.listdir(sd):
            src = os.path.join(sd, sorted(os.listdir(sd))[0])
    return src if os.path.exists(src) else None


def playable(r):
    """(kind, path) for the browser: 'video' or 'image'; proxies made once for frame folders and MKV."""
    src = source_of(r)
    if not src:
        return None
    key = re.sub(r"[^A-Za-z0-9_.-]", "_", r["clip"])
    if os.path.isdir(src):
        out = os.path.join(PROXY, key + ".mp4")
        if not os.path.exists(out):
            os.makedirs(PROXY, exist_ok=True)
            fs = sorted(f for f in os.listdir(src) if f.lower().endswith(IMG_EXT))
            lst = os.path.join(os.environ["GALLERY_TMP"], key + "_frames.txt")
            with open(lst, "w") as fh:
                for f in fs:
                    fh.write(f"file '{os.path.join(src, f)}'\nduration {1 / FRAME_FPS:.6f}\n")
            subprocess.run(["nice", "-n", "19", "ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst,
                            "-vf", "scale='min(3840,iw)':-2,format=yuv420p", "-r", str(FRAME_FPS), "-c:v", "libx264",
                            "-preset", "medium", "-crf", "18", "-movflags", "+faststart", out], check=True)
            os.remove(lst)
        return "video", out
    ext = os.path.splitext(src)[1].lower()
    if ext in IMG_EXT:
        return "image", src
    if ext == ".mkv":
        out = os.path.join(PROXY, key + ".webm")
        if not os.path.exists(out):
            os.makedirs(PROXY, exist_ok=True)
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-c", "copy", out], check=True)
        return "video", out
    return "video", src


def url(p):
    return "file://" + urllib.parse.quote(p)


PLAYER = r"""
<div id="vp" hidden><div id="vp-box">
 <div id="vp-head"><span id="vp-title"></span><span id="vp-src"></span><button id="vp-x" title="Close (Esc)">✕</button></div>
 <div id="vp-stage"><video id="vp-v" playsinline preload="auto"></video><img id="vp-i" alt=""></div>
 <div id="vp-bar">
  <button id="vp-play" title="Play / pause (Space)">▶</button>
  <button id="vp-back" title="Back one frame (,)">⏮</button><button id="vp-fwd" title="Forward one frame (.)">⏭</button>
  <input id="vp-seek" type="range" min="0" max="1000" value="0" step="1">
  <span id="vp-time">0:00 / 0:00</span>
  <select id="vp-rate" title="Speed"><option>0.25</option><option>0.5</option><option selected>1</option><option>2</option><option>4</option></select>
  <label title="Loop"><input id="vp-loop" type="checkbox" checked> loop</label>
  <button id="vp-fs" title="Full screen (F)">⛶</button>
 </div>
</div></div>
<style>
#vp{position:fixed;inset:0;z-index:10000;background:rgba(4,6,10,.94);display:flex;align-items:center;justify-content:center}
#vp[hidden]{display:none}
#vp-box{width:min(96vw,1800px);display:flex;flex-direction:column;gap:.4em}
#vp-head{display:flex;gap:1em;align-items:baseline;color:#dde3ec}
#vp-title{font-weight:600}#vp-src{color:#7f8aa0;font-size:.8em;flex:1;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
#vp-x{background:none;border:0;color:#dde3ec;font-size:1.4em;cursor:pointer}
#vp-stage{background:#000;border-radius:6px;overflow:hidden;display:flex;align-items:center;justify-content:center;max-height:82vh}
#vp-v,#vp-i{max-width:100%;max-height:82vh;display:block}
#vp-bar{display:flex;gap:.6em;align-items:center;color:#c9d1dc}
#vp-bar button{background:#1b2230;color:#dde3ec;border:1px solid #334;border-radius:4px;padding:.25em .6em;cursor:pointer}
#vp-seek{flex:1;accent-color:#ffc428}#vp-time{font-variant-numeric:tabular-nums;min-width:7.5em}
#vp-rate{background:#1b2230;color:#dde3ec;border:1px solid #334}
.playbtn{display:inline-block;margin:.3em 0 .6em;background:#ffc428;color:#111;border:0;border-radius:5px;padding:.4em .9em;font-weight:700;cursor:pointer}
.playbtn:hover{background:#ffd666}.localnote{background:#1b2230;border-left:4px solid #7fb6ff;padding:.5em 1em;margin:1em 0}
</style>
<script>
(() => {
  const vp = document.getElementById('vp'), v = document.getElementById('vp-v'), im = document.getElementById('vp-i');
  const seek = document.getElementById('vp-seek'), tm = document.getElementById('vp-time'), play = document.getElementById('vp-play');
  const bar = document.getElementById('vp-bar');
  const fmt = s => isFinite(s) ? Math.floor(s / 60) + ':' + String(Math.floor(s % 60)).padStart(2, '0') : '0:00';
  let raf = 0, dragging = false;
  // the seek bar follows playback every animation frame for a smooth slider
  const tick = () => { if (!dragging && v.duration) { seek.value = 1000 * v.currentTime / v.duration; tm.textContent = fmt(v.currentTime) + ' / ' + fmt(v.duration); } raf = requestAnimationFrame(tick); };
  function open(kind, src, title, path) {
    document.getElementById('vp-title').textContent = title;
    document.getElementById('vp-src').textContent = path;
    vp.hidden = false; document.body.style.overflow = 'hidden';
    if (kind === 'video') {
      im.style.display = 'none'; v.style.display = 'block'; bar.style.display = 'flex';
      v.loop = document.getElementById('vp-loop').checked; v.playbackRate = +document.getElementById('vp-rate').value;
      v.src = src; v.load(); v.play().catch(() => {}); cancelAnimationFrame(raf); raf = requestAnimationFrame(tick);
    } else {
      v.pause(); v.removeAttribute('src'); v.style.display = 'none'; bar.style.display = 'none';
      im.src = src; im.style.display = 'block';
    }
  }
  function close() { v.pause(); v.removeAttribute('src'); v.load(); im.removeAttribute('src'); vp.hidden = true; document.body.style.overflow = ''; cancelAnimationFrame(raf); }
  document.addEventListener('click', e => {
    const b = e.target.closest('.playbtn'); if (!b) return;
    e.preventDefault(); e.stopPropagation(); open(b.dataset.kind, b.dataset.src, b.dataset.title, b.dataset.path);
  }, true);
  document.getElementById('vp-x').onclick = close;
  vp.addEventListener('click', e => { if (e.target === vp) close(); });
  play.onclick = () => v.paused ? v.play() : v.pause();
  v.addEventListener('play', () => play.textContent = '⏸'); v.addEventListener('pause', () => play.textContent = '▶');
  v.addEventListener('click', () => v.paused ? v.play() : v.pause());
  const step = d => { v.pause(); v.currentTime = Math.max(0, Math.min(v.duration || 0, v.currentTime + d / 30)); };
  document.getElementById('vp-back').onclick = () => step(-1); document.getElementById('vp-fwd').onclick = () => step(1);
  seek.addEventListener('pointerdown', () => dragging = true);
  seek.addEventListener('input', () => { if (v.duration) { const t = v.duration * seek.value / 1000; v.fastSeek ? v.fastSeek(t) : (v.currentTime = t); tm.textContent = fmt(t) + ' / ' + fmt(v.duration); } });
  seek.addEventListener('change', () => { if (v.duration) v.currentTime = v.duration * seek.value / 1000; dragging = false; });
  document.getElementById('vp-rate').onchange = e => v.playbackRate = +e.target.value;
  document.getElementById('vp-loop').onchange = e => v.loop = e.target.checked;
  document.getElementById('vp-fs').onclick = () => (document.fullscreenElement ? document.exitFullscreen() : document.getElementById('vp-stage').requestFullscreen());
  document.addEventListener('keydown', e => {
    if (vp.hidden) return;
    if (e.key === 'Escape') { if (!document.fullscreenElement) close(); }
    else if (e.key === ' ') { e.preventDefault(); v.paused ? v.play() : v.pause(); }
    else if (e.key === ',' ) step(-1); else if (e.key === '.') step(1);
    else if (e.key === 'ArrowLeft') v.currentTime -= 2; else if (e.key === 'ArrowRight') v.currentTime += 2;
    else if (e.key === 'f' || e.key === 'F') document.getElementById('vp-fs').click();
  });
})();
</script>"""

NOTE = ('<div class="localnote"><b>Local version.</b> Each card has a <b>▶ Play original</b> button that plays the source footage (or shows the source photo) '
        'in a player on this page. It reads the original files on this computer and the img folder next to this page, so it does not work when copied elsewhere; '
        'share the single-file gallery instead. Keys in the player: Space play/pause, , and . one frame, ← → two seconds, F full screen, Esc close.</div>')


def write(linked_page, order):
    """linked_page: the gallery HTML using img/ paths; order: runs in card order (card i = order[i-1])."""
    page = linked_page
    for i, r in enumerate(order, 1):
        p = playable(r)
        if not p:
            btn = '<p class="m">Original footage not on this computer.</p>'
        else:
            kind, path = p
            lab = "▶ Play original footage" if kind == "video" else "▶ View original photo"
            btn = (f'<button class="playbtn" data-kind="{kind}" data-src="{html.escape(url(path))}" data-title="{html.escape(r["display"])}" '
                   f'data-path="{html.escape(path)}">{lab}</button>')
        page = re.sub(rf'(<section class=card id="c{i}"><h3>.*?</h3>)', lambda m: m.group(1) + btn, page, count=1, flags=re.S)
    page = page.replace("<h2>Montages</h2>", NOTE + "<h2>Montages</h2>", 1)
    page = page.replace("</body></html>", PLAYER + "</body></html>")
    out = os.path.join(HERE, "Star_Trails_Gallery_Local_Player.html")
    open(out, "w").write(page)
    return out
