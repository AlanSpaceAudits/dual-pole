"""Make the gallery one self-contained HTML: every image referenced by the linked page is re-encoded once (WebP, 1000 px)
and embedded; at load each is turned into a blob URL and shared by its montage tile, card picture and full-size view."""
import base64, io, json, os, re, sys
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.environ["GALLERY_TMP"], "gallery_build_linked.html")  # written by build_gallery.py; img/ paths resolve against HERE
OUT = os.path.join(HERE, "Star_Trails_Before_After_Gallery.html")
W, Q = 1000, 55
_CACHE = {}


def main():
    open(OUT, "w").write(convert(open(SRC).read()))
    print(round(os.path.getsize(OUT) / 1e6, 1), "MB ->", OUT)


def convert(page):
    """The same page with every img/ picture embedded once (WebP) and shared through blob URLs."""
    paths = sorted(set(re.findall(r'(?:src|href)="(img/[^"]+\.(?:jpg|jpeg|png))"', page)))
    key = {}
    data = {}
    for p in paths:
        full = p.replace("img/thumb/", "img/")  # a tile uses the same picture as its full view
        if full not in data:
            if full not in _CACHE:  # one encode per picture per build, shared by every page made from it
                im = Image.open(os.path.join(HERE, full)).convert("RGB")
                im.thumbnail((W, W * 3))
                b = io.BytesIO(); im.save(b, "WEBP", quality=Q, method=4)
                _CACHE[full] = base64.b64encode(b.getvalue()).decode()
            data[full] = _CACHE[full]
        key[p] = full
    ids = {f: f"i{n}" for n, f in enumerate(sorted(data))}
    page = re.sub(r'src="(img/[^"]+)"', lambda m: f'data-ks="{ids[key[m.group(1)]]}"' if m.group(1) in key else m.group(0), page)
    page = re.sub(r'href="(img/[^"]+)"', lambda m: f'href="#" data-kh="{ids[key[m.group(1)]]}"' if m.group(1) in key else m.group(0), page)
    store = "<script>const IMGS={" + ",".join(f'"{ids[f]}":"{d}"' for f, d in data.items()) + "};</script>"
    loader = """<script>
(() => {
  const url = {};
  const get = k => { if (!url[k]) { const s = atob(IMGS[k]); const a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); url[k] = URL.createObjectURL(new Blob([a], {type: 'image/webp'})); } return url[k]; };
  document.querySelectorAll('a[data-kh]').forEach(a => { a.href = '#img-' + a.dataset.kh; });
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.src = get(e.target.dataset.ks); io.unobserve(e.target); } }), {rootMargin: '800px'});
  document.querySelectorAll('img[data-ks]').forEach(i => io.observe(i));
  window.__imgURL = get;
})();
</script>"""
    page = page.replace("</body></html>", store + loader + "</body></html>")
    # lightbox: links to embedded pictures open from the embedded store
    page = page.replace("let url = a ? a.getAttribute('href') : img ? img.getAttribute('src') : null;",
                        "let url = a ? a.getAttribute('href') : img ? img.getAttribute('src') : null;\n    if (a && a.dataset.kh) url = window.__imgURL(a.dataset.kh) + '#.webp';\n    else if (img && img.dataset.ks && !a) url = window.__imgURL(img.dataset.ks) + '#.webp';")
    assert "window.__imgURL(a.dataset.kh)" in page, "lightbox hook not found"
    left = re.findall(r'(?:src|href)="img/', page)
    assert not left, f"{len(left)} links to img/ remain"
    return page


if __name__ == "__main__":
    main()
