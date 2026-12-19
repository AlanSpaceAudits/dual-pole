"""Multi-file copy of the public gallery for the repository. Every picture is its own WebP file (1000 px, quality 55;
tiles at their own size). No footage is copied: each card's source button and source line point to the original online
location (YouTube embed from the start of the used segment, the ESO file and page, the archive page of the camera, the
blind-test source page). The SDSS Stripe 82 links and loops point at the sdss-stripe82/ folder next to gallery/.
Run alone (python3 make_repo_site.py <out dir>) after build_gallery.py has written the linked page."""
import base64, csv, glob, html, json, os, re, shutil, subprocess, sys, urllib.request
from PIL import Image

import local_player
import web_player

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = os.environ["GALLERY_TMP"]
BLIND = os.environ["STAR_TRAILS_BLIND_DIR"]
W, Q = 1000, 55
SDSS_VIDEO = os.path.join(os.path.dirname(HERE), "dualpole_dossier", "sdss_stripe82", "video")
PAGE = "Star_Trails_Before_After_Gallery.html"
SCRIPTS = ("build_gallery.py", "make_standalone.py", "web_player.py", "local_player.py", "make_repo_site.py", "lightbox.html", "starid_section.py")
ESO_FILES = os.path.join(HERE, "eso_files.json")
NOT_RECORDED = "original source location not recorded"
E = html.escape


def webp(src, dst, width):
    im = Image.open(src).convert("RGB")
    if im.width > width:
        im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    im.save(dst, "WEBP", quality=Q, method=4)


def public_script(text):
    """Script text without local defaults: every configurable path must be set in the environment."""
    return re.sub(r'os\.environ\.get\(("[A-Z_0-9]+"), "/[^"]*"\)', r'os.environ[\1]', text)


def eso_file(page):
    """Public file URLs listed on an ESO video page (cached): (preview mp4 for the player, all files)."""
    cache = json.load(open(ESO_FILES)) if os.path.exists(ESO_FILES) else {}
    if page not in cache:
        req = urllib.request.Request(page, headers={"User-Agent": "Mozilla/5.0"})
        t = urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "ignore")
        cache[page] = sorted(set(re.findall(r"https://cdn\.eso\.org/videos/[a-z_0-9]+/[A-Za-z0-9_.-]+\.(?:mp4|zip|m4v|mov)", t)))
        json.dump(cache, open(ESO_FILES, "w"), indent=1)
    files = cache[page]
    play = next((f for f in files if "/dome_preview/" in f and f.endswith(".mp4")), next((f for f in files if f.endswith(".mp4")), None))
    return play, files


def blind_sources():
    out = {}
    for f in (os.path.join(BLIND, "manifest_blind10.csv"),):
        if os.path.exists(f):
            for r in csv.DictReader(open(f)):
                out[r["id"]] = dict(url=r["source_url"], title=r.get("title") or "", lic=r.get("license_terms") or "not stated")
    f = os.path.join(BLIND, "batch2", "batch2_site_list.csv")
    if os.path.exists(f):
        for row in csv.reader(open(f)):
            if row and re.match(r"S\d+$", row[0]) and len(row) > 5:
                out[row[0]] = dict(url=row[5] or row[4], title=f"{row[3]} all-sky camera", lic=row[-1] or "not stated")
    return out


def start_s(r):
    """Start of the used segment in the source video, s (0 when the whole video was used)."""
    js = json.load(open(r["res"]))
    m = re.search(r"frames (\d+) to", js.get("frame_range") or "")
    if not m or int(m.group(1)) == 0:
        return 0
    p = local_player.source_of(r)
    if not p or os.path.isdir(p):
        return 0
    o = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=avg_frame_rate", "-of", "csv=p=0", p],
                       capture_output=True, text=True).stdout.strip()
    n, d = ((o or "0/1").splitlines()[0].strip(",") + "/1").split("/")[:2]
    fps = float(n) / float(d or 1) if float(d or 1) else 0
    return int(int(m.group(1)) / fps) if fps else 0


ESO_KEY = {"ESO4K": "https://www.eso.org/public/videos/bt_lasilla_fd/"}  # run of the 4K master frames of this ESO video


def source_of(r, manifest, blind):
    """Original online location of a card's footage: name, url, licence line and how the page shows it."""
    m = manifest.get(r["clip"], {})
    text = " ".join(x for x in (r.get("src"), m.get("source")) if x)
    lic = r.get("lic") or m.get("license") or ""
    yt = re.search(r"(?:youtu\.be/|youtube\.com/watch\?v=)([\w-]{11})", text)
    if yt:
        s = start_s(r)
        return dict(mode="youtube", name=r.get("src") or text, vid=yt.group(1), start=s,
                    url=f"https://www.youtube.com/watch?v={yt.group(1)}" + (f"&t={s}s" if s else ""),
                    lic="Published on YouTube by its owner; played in YouTube's embedded player, not copied")
    eso = re.search(r"https://www\.eso\.org/public/videos/[\w.-]+/", text)
    page = eso.group(0) if eso else ESO_KEY.get(r["clip"])
    if page:
        play, files = eso_file(page)
        cred = web_player.eso_credit(page)
        return dict(mode="video" if play else "link", src=play, name=f"ESO video {page.rstrip('/').split('/')[-1]}", url=page, files=files,
                    lic=f"CC BY 4.0 (ESO). Credit: {cred.rstrip('/ (')}" if cred else "CC BY 4.0 (ESO)")
    if r["group"].startswith("Blind"):
        b = blind.get(r["clip"].split("_")[0])
        if b and b["url"]:
            return dict(mode="link", name=b["title"] or r["clip"], url=b["url"], lic=b["lic"])
    if "allskykamera" in text:
        u = m.get("coord_source_url") or "https://www.allskykamera.space"
        return dict(mode="link", name="AllSkyKamera network, camera page", url=u, lic=lic or "not stated")
    for dom, name in (("noirlab.edu/science/observing-noirlab/weather-webcams/time-lapse", "NOIRLab time-lapse videos page"),
                      ("veritas.sao.arizona.edu", "VERITAS all-sky camera"), ("laas.org/lockwoodweather", "LAAS Lockwood all-sky camera"),
                      ("irf.se/alis/allsky/krn/", "IRF Kiruna digital all-sky camera")):
        if dom in text:
            return dict(mode="link", name=name, url="https://" + ("www." if dom.startswith("irf") else "") + dom, lic=lic or "not stated")
    u = re.search(r"https?://\S+", r.get("src") or "")
    if u:  # photo catalogue entries: the image page the photo was taken from
        name = (r.get("src") or "")[:u.start()].strip().rstrip(".")
        return dict(mode="link", name=name, url=u.group(0).rstrip(".,"), lic=lic or "not stated")
    return dict(mode="none", name=(r.get("src") or "").strip() or r["display"], url=None, lic=lic or "not stated")


def public_licence(t):
    """Licence line as the source states it (camera terms of the archive), without download-handling notes."""
    m = re.search(r"camera terms:\s*([^)]*)", t or "")
    return f"Camera terms: {m.group(1).strip()}" if m else (t or "not stated").rstrip(".")


def inject(page, order, manifest):
    blind = blind_sources()
    srcs, missing = [], []
    for i, r in enumerate(order, 1):
        s = source_of(r, manifest, blind)
        s["lic"] = public_licence(s["lic"])
        srcs.append(s)
        if s["mode"] == "youtube":
            btn = (f'<button class="playbtn" data-kind="youtube" data-src="{E(s["vid"])}{f"?start={s["start"]}" if s["start"] else ""}" '
                   f'data-title="{E(r["display"])}" data-credit="{E(s["name"])}" data-link="{E(s["url"])}">▶ Play source (YouTube)</button>')
        elif s["mode"] == "video":
            btn = (f'<button class="playbtn" data-kind="video" data-src="{E(s["src"])}" data-title="{E(r["display"])}" '
                   f'data-credit="{E(s["lic"])}" data-link="{E(s["url"])}">▶ Play source (ESO file)</button>')
        elif s["mode"] == "link":
            btn = (f'<button class="playbtn" data-kind="link" data-src="" data-title="{E(r["display"])}" '
                   f'data-credit="{E(s["name"] + ". " + s["lic"])}" data-link="{E(s["url"])}">↗ Source page</button>')
        else:
            btn = ""
            missing.append(r["display"])
        if s["url"]:
            extra = ""
            if s["mode"] == "youtube":
                extra = f' · <a href="{E(s["url"])}" target="_blank" rel="noopener">Watch on YouTube</a>' + (f" (from {s['start'] // 60}:{s['start'] % 60:02d}, the start of the segment used)" if s["start"] else "")
            if s["mode"] == "video":
                extra = f' · file played: <a href="{E(s["src"])}" target="_blank" rel="noopener">{E(s["src"])}</a>'
            line = (f'<p class="srcline"><b>Source:</b> {E(s["name"])}. <a href="{E(s["url"])}" target="_blank" rel="noopener">{E(s["url"])}</a>{extra}. '
                    f'<b>Licence or credit:</b> {E(s["lic"])}.</p>')
        else:
            line = f'<p class="srcline"><b>Source:</b> {E(s["name"])}. <b>{NOT_RECORDED.capitalize()}.</b> <b>Licence or credit:</b> {E(s["lic"])}.</p>'
        page = re.sub(rf'(<section class=card id="c{i}"><h3>.*?</h3>)', lambda mm: mm.group(1) + btn + line, page, count=1, flags=re.S)
    note = ('<div class="localnote"><b>Playing the sources.</b> No footage is copied into this repository. Each card names its source, its original '
            'online location and its licence or credit line. Videos published on YouTube play in YouTube\'s own player, from the start of the segment '
            'the app used. ESO videos (CC BY 4.0) play from ESO\'s own file server. For the other sources the button opens the page the footage '
            'was taken from. Keys in the player: Space play/pause, , and . one frame, ← → two seconds, F full screen, Esc close.</div>')
    page = page.replace("<h2>Montages</h2>", note + "<h2>Montages</h2>", 1)
    player = web_player.PLAYER_WEB.replace("'https://www.youtube-nocookie.com/embed/' + src + '?autoplay=1&rel=0'",
                                           "'https://www.youtube-nocookie.com/embed/' + src + (src.includes('?') ? '&' : '?') + 'autoplay=1&rel=0'")
    assert player != web_player.PLAYER_WEB, "YouTube start hook not found"
    page = page.replace("</style></head>", ".srcline{font-size:.85em;color:#9aa6b8;margin:.1em 0 .6em;overflow-wrap:anywhere}</style></head>", 1)
    page = page.replace("</body></html>", player + "</body></html>")
    return page, srcs, missing


def write(linked_page, order, manifest, dest, card_id):
    page, srcs, missing = inject(linked_page, order, manifest)
    for sub in ("img", "media"):
        if os.path.isdir(os.path.join(dest, sub)):
            shutil.rmtree(os.path.join(dest, sub))
    os.makedirs(os.path.join(dest, "img", "thumb"))
    for p in sorted(set(re.findall(r'(?:src|href)="(img/[^"]+\.(?:jpg|jpeg|png))"', page))):
        new = os.path.splitext(p)[0] + ".webp"
        webp(os.path.join(HERE, p), os.path.join(dest, new), W)
        page = page.replace(f'"{p}"', f'"{new}"')
    # SDSS Stripe 82: loops and posters as files in ../sdss-stripe82/video/, links to that folder
    for f in sorted(os.listdir(SDSS_VIDEO)) if os.path.isdir(SDSS_VIDEO) else []:
        if f.endswith((".mp4", ".jpg")):
            b = base64.b64encode(open(os.path.join(SDSS_VIDEO, f), "rb").read()).decode()
            kind = "video/mp4" if f.endswith(".mp4") else "image/jpeg"
            page = page.replace(f"data:{kind};base64,{b}", f"../sdss-stripe82/video/{f}")
    page = page.replace('href="../dualpole_dossier/sdss_stripe82/', 'href="../sdss-stripe82/')
    page = page.replace('"../dualpole_dossier/claim_tests/followup/starid/', '"../starid/')
    assert "base64," not in page, "embedded data left in the repo page"
    assert 'data-src="media/' not in page, "copied footage referenced"
    for bad in (os.path.expanduser("~"), "file://", "dualpole_dossier"):
        assert bad not in page, f"local reference left in the repo page: {bad}"
    open(os.path.join(dest, PAGE), "w").write(page)
    open(os.path.join(dest, "index.html"), "w").write(
        f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="refresh" content="0; url={PAGE}">'
        f'<title>Star Trails: before and after, every footage</title></head><body><p>Launch: <a href="{PAGE}">Star Trails before-and-after gallery</a></p></body></html>\n')
    fmt = lambda v, p, n: f"{abs(v):.2f}° {p if v >= 0 else n}" if v is not None else "not listed"
    json.dump({"_about": "Card anchors and sources of Star_Trails_Before_After_Gallery.html. Link a card as "
                         "Star_Trails_Before_After_Gallery.html#<id>. number: card number (also anchor #c<number>). "
                         "listed_lat, listed_lon: the site position given with the footage, degrees, north and east positive; null when not listed. "
                         "source_url: original online location of the footage (null when not recorded); source_licence: licence or credit line.",
               "cards": [{"id": card_id(r), "number": i, "display": r["display"], "site": r.get("site") or "",
                          "listed_lat": r.get("lat"), "listed_lon": r.get("lon"),
                          "listed_lat_text": fmt(r.get("lat"), "N", "S"), "listed_lon_text": fmt(r.get("lon"), "E", "W"),
                          "source_name": s["name"], "source_url": s["url"], "source_licence": s["lic"]}
                         for i, (r, s) in enumerate(zip(order, srcs), 1)]},
              open(os.path.join(dest, "card_anchors.json"), "w"), indent=1, ensure_ascii=False)
    sd = os.path.join(dest, "scripts")
    os.makedirs(sd, exist_ok=True)
    for f in SCRIPTS:
        t = open(os.path.join(HERE, f)).read()
        open(os.path.join(sd, f), "w").write(public_script(t) if f.endswith(".py") else t)
    modes = {}
    for s in srcs:
        modes[s["mode"]] = modes.get(s["mode"], 0) + 1
    return os.path.join(dest, PAGE), modes, f"{len(missing)} not recorded: " + "; ".join(missing)


if __name__ == "__main__":  # rebuild only this copy from the last linked page
    import build_gallery as bg
    RK = [k for k, _ in bg.REGIONS]
    order = sorted(bg.runs.values(), key=lambda r: (RK.index(bg.region(r)), -(r["lat"] if r.get("lat") is not None else 0), r["clip"]))
    print(write(open(os.path.join(TMP, "gallery_build_linked.html")).read(), order, bg.manifest, sys.argv[1], bg.card_id))
