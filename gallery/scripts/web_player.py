"""Public web gallery: the single-file gallery plus a source player whose behaviour follows each source's licence.
hosted: open-licensed ESO videos, web copies in web/media/ played in the page; youtube: the original upload in YouTube's
embedded player inside the same pop-up; link: the credit and a button to the owner's page (no republishing).
Writes web/Star_Trails_Gallery_Web.html and web/media/."""
import html, json, os, re, subprocess, urllib.request

import local_player
import make_standalone

HERE = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(HERE, "web")
MEDIA = os.path.join(WEB, "media")
CREDITS = os.path.join(HERE, "eso_credits.json")
E = html.escape


def eso_credit(url):
    cache = json.load(open(CREDITS)) if os.path.exists(CREDITS) else {}
    if url not in cache:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        page = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
        m = re.search(r"Credit:\s*(?:</[^>]+>\s*)*(?:<[^>]+>\s*)*([^<]+)", page)
        cache[url] = m.group(1).strip() if m else ""
        json.dump(cache, open(CREDITS, "w"), indent=1)
    return cache[url]


def web_copy(r, src):
    key = re.sub(r"[^A-Za-z0-9_.-]", "_", r["clip"])
    out = os.path.join(MEDIA, key + ".mp4")
    if not os.path.exists(out):
        os.makedirs(MEDIA, exist_ok=True)
        subprocess.run(["nice", "-n", "19", "ffmpeg", "-v", "error", "-y", "-i", src, "-map", "0:v:0", "-an",
                        "-vf", "scale='min(1280,iw)':-2,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "26",
                        "-movflags", "+faststart", out], check=True)
    return "media/" + os.path.basename(out)


def first_url(*texts):
    for t in texts:
        m = re.search(r"https?://[^\s)\]]+", t or "")
        if m:
            return m.group(0).rstrip(".,")
        m = re.search(r"\b((?:[a-z0-9-]+\.)+(?:org|edu|com|space|net|gov)(?:/[^\s)\]]*)?)", t or "")
        if m:
            return "https://" + m.group(1).rstrip(".,")
    return None


def mode_of(r, manifest):
    m = manifest.get(r["clip"], {})
    text = " ".join(x for x in (r.get("src"), m.get("source")) if x)
    yt = re.search(r"(?:youtu\.be/|youtube\.com/watch\?v=)([\w-]{11})", text)
    if yt:
        return dict(mode="youtube", vid=yt.group(1), credit=r.get("src") or text, link=f"https://www.youtube.com/watch?v={yt.group(1)}")
    eso = re.search(r"https://www\.eso\.org/public/videos/([\w.-]+)/", text)
    lic = (r.get("lic") or m.get("license") or "")
    if eso and "CC BY" in lic:
        p = local_player.playable(r)
        if p and p[0] == "video":
            url = eso.group(0)
            cred = eso_credit(url)
            if cred:
                return dict(mode="hosted", src=web_copy(r, p[1]), credit=f"Credit: {cred}. Licence: CC BY 4.0 (ESO). Shown here as a 1280 px web copy.", link=url)
    url = first_url(text, m.get("coord_source_url"))
    return dict(mode="link", credit=text or "Source not recorded.", link=url)


PLAYER_WEB = local_player.PLAYER.replace(
    '<div id="vp-stage"><video id="vp-v" playsinline preload="auto"></video><img id="vp-i" alt=""></div>',
    '<div id="vp-stage"><video id="vp-v" playsinline preload="auto"></video><img id="vp-i" alt="">'
    '<iframe id="vp-y" allow="autoplay; fullscreen; encrypted-media" allowfullscreen></iframe>'
    '<div id="vp-l"><p id="vp-lt"></p><a id="vp-la" target="_blank" rel="noopener">Open the source page</a></div></div>'
    '<p id="vp-cr"></p>').replace(
    "#vp-v,#vp-i{", "#vp-y{width:min(92vw,1600px);aspect-ratio:16/9;border:0;display:none}#vp-l{display:none;padding:2em;color:#dde3ec;max-width:60em}"
    "#vp-la{display:inline-block;margin-top:1em;background:#ffc428;color:#111;padding:.5em 1em;border-radius:5px;font-weight:700;text-decoration:none}"
    "#vp-cr{color:#9aa6b8;font-size:.85em;margin:.2em 0}#vp-v,#vp-i{").replace(
    "function open(kind, src, title, path) {",
    """function open(kind, src, title, path) {
    const y = document.getElementById('vp-y'), l = document.getElementById('vp-l');
    y.style.display = 'none'; y.removeAttribute('src'); l.style.display = 'none';
    document.getElementById('vp-cr').textContent = vpCredit;
    if (kind === 'youtube' || kind === 'link') {
      document.getElementById('vp-title').textContent = title; document.getElementById('vp-src').textContent = '';
      vp.hidden = false; document.body.style.overflow = 'hidden';
      v.pause(); v.removeAttribute('src'); v.style.display = 'none'; im.style.display = 'none'; bar.style.display = 'none';
      if (kind === 'youtube') { y.src = 'https://www.youtube-nocookie.com/embed/' + src + '?autoplay=1&rel=0'; y.style.display = 'block'; }
      else { document.getElementById('vp-lt').textContent = 'This source is not republished here. ' + vpCredit;
             const a = document.getElementById('vp-la'); if (vpLink) { a.href = vpLink; a.style.display = 'inline-block'; } else a.style.display = 'none';
             l.style.display = 'block'; }
      return;
    }""").replace(
    "function close() { v.pause();",
    "function close() { const y = document.getElementById('vp-y'); y.removeAttribute('src'); y.style.display = 'none'; v.pause();").replace(
    "e.preventDefault(); e.stopPropagation(); open(b.dataset.kind, b.dataset.src, b.dataset.title, b.dataset.path);",
    "e.preventDefault(); e.stopPropagation(); vpCredit = b.dataset.credit || ''; vpLink = b.dataset.link || ''; open(b.dataset.kind, b.dataset.src, b.dataset.title, '');").replace(
    "let raf = 0, dragging = false;", "let raf = 0, dragging = false, vpCredit = '', vpLink = '';")

NOTE = ('<div class="localnote"><b>Playing the sources.</b> Each card has a source button. Open-licensed videos (ESO, CC BY 4.0) play here as web copies with their full credit line. '
        'Videos published on YouTube play in YouTube\'s own player inside the same window. Sources whose owners have not released them for reuse are not republished: '
        'the button shows the credit and opens the owner\'s page. Keys in the player: Space play/pause, , and . one frame, ← → two seconds, F full screen, Esc close.</div>')


def inject(linked_page, order, manifest):
    """The linked page with one source button per card and the web player; img/ paths kept."""
    page = linked_page
    counts = {"hosted": 0, "youtube": 0, "link": 0}
    for i, r in enumerate(order, 1):
        md = mode_of(r, manifest)
        counts[md["mode"]] += 1
        lab = {"hosted": "▶ Play source video", "youtube": "▶ Play source (YouTube)", "link": "↗ Source and credit"}[md["mode"]]
        src = md.get("src") or md.get("vid") or ""
        kind = {"hosted": "video", "youtube": "youtube", "link": "link"}[md["mode"]]
        btn = (f'<button class="playbtn" data-kind="{kind}" data-src="{E(src)}" data-title="{E(r["display"])}" '
               f'data-credit="{E(md["credit"])}" data-link="{E(md.get("link") or "")}">{lab}</button>')
        page = re.sub(rf'(<section class=card id="c{i}"><h3>.*?</h3>)', lambda m: m.group(1) + btn, page, count=1, flags=re.S)
    page = page.replace("<h2>Montages</h2>", NOTE + "<h2>Montages</h2>", 1)
    page = page.replace("</body></html>", PLAYER_WEB + "</body></html>")
    return page, counts


def write(linked_page, order, manifest):
    page, counts = inject(linked_page, order, manifest)
    page = page.replace('href="../dualpole_dossier/', 'href="../../dualpole_dossier/')  # web/ sits one level deeper
    page = make_standalone.convert(page)
    for bad in (os.path.expanduser("~"), "file://"):
        assert bad not in page, f"local path left in the web page: {bad}"
    os.makedirs(WEB, exist_ok=True)
    out = os.path.join(WEB, "Star_Trails_Gallery_Web.html")
    open(out, "w").write(page)
    return out, counts
