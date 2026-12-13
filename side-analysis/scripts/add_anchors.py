"""Adds stable HTML ids to a built page: station/site rows (#station-CODE, #obs-IAGA, #doris-CODE, #slr-CODE, #vlbi-NAME,
#run-RUN), and every figure and table (#fig-<section>-<n>, #tab-<section>-<n>). Rows link to the same station on other pages
where given. Adds a :target highlight. Usage: add_anchors.py PAGE CONFIG.json (writes PAGE in place, prints the ids)."""
import json, re, sys

def masked_spans(t):
    return [(m.start(), m.end()) for m in re.finditer(r"<script\b.*?</script>|<style\b.*?</style>", t, re.S)]

def inside(pos, spans):
    return any(a <= pos < b for a, b in spans)

def cell_text(s):
    return re.sub(r"<[^>]+>", "", s).replace("&nbsp;", " ").strip()

def add_row_ids(t, codes, prefix, link=None, first_only=True):
    """Give the first table row whose first cell starts with CODE the id prefix-CODE (any cell as a fallback)."""
    used = set(a or b for a, b in re.findall(r'\bid=(?:"([^"]+)"|([\w.:-]+))', t))
    pairs = [(c, c) if isinstance(c, str) else (c[0], c[1]) for c in codes]
    for pass_ in ("first", "any"):
        spans = masked_spans(t)
        out, pos = [], 0
        for m in re.finditer(r"<tr\b([^>]*)>(.*?)</tr>", t, re.S):
            if inside(m.start(), spans) or "id=" in m.group(1):
                continue
            cells = re.findall(r"<td\b[^>]*>(.*?)</td>", m.group(2), re.S)
            if not cells:
                continue
            texts = [cell_text(c) for c in (cells[:1] if pass_ == "first" else cells)]
            hit = next((c for c, lab in pairs if f"{prefix}-{c}" not in used and any(re.match(rf"{re.escape(lab)}(?:\s*\(|\s*$|\s*,|\s+[A-Z][a-z])", x) for x in texts)), None)
            if not hit:
                continue
            aid = f"{prefix}-{hit}"; used.add(aid)
            row = m.group(0).replace("<tr", f'<tr id="{aid}"', 1)
            if link and hit in link.get("codes", [hit]) and hit == dict(pairs)[hit]:
                href = link["href"].format(code=hit)
                row = re.sub(rf"(<td\b[^>]*>(?:<b>)?){re.escape(hit)}\b", rf'\1<a href="{href}" title="Open {hit} on the linked page">{hit}</a>', row, 1)
            out.append(t[pos:m.start()]); out.append(row); pos = m.end()
        out.append(t[pos:]); t = "".join(out)
    return t

def add_block_ids(t, codes, prefix):
    """Fallback: the first heading, paragraph or figure without an id that names CODE gets the id prefix-CODE."""
    for c in codes:
        used = set(a or b for a, b in re.findall(r'\bid=(?:"([^"]+)"|([\w.:-]+))', t))
        if f"{prefix}-{c}" in used:
            continue
        spans = masked_spans(t)
        for m in re.finditer(r"<(h[1-4]|p|figure)\b([^>]*)>(.*?)</\1>", t, re.S):
            if inside(m.start(), spans) or "id=" in m.group(2) or not re.search(rf"\b{re.escape(c)}\b", cell_text(m.group(3))):
                continue
            t = t[:m.start()] + f'<{m.group(1)} id="{prefix}-{c}"' + t[m.start() + 1 + len(m.group(1)):]
            break
    return t

def add_fig_tab_ids(t):
    spans = masked_spans(t)
    sec, count, out, pos = "top", {}, [], 0
    for m in re.finditer(r'<(h[1-4]|section|figure|table)\b([^>]*)>', t):
        if inside(m.start(), spans):
            continue
        tag, attrs = m.group(1), m.group(2)
        idm = re.search(r'\bid="?([\w.:-]+)', attrs)
        if tag in ("h1", "h2", "h3", "h4", "section"):
            if idm: sec = idm.group(1)
            continue
        if idm:
            continue
        k = ("fig" if tag == "figure" else "tab"); count[(k, sec)] = count.get((k, sec), 0) + 1
        aid = f"{k}-{sec}-{count[(k, sec)]}"
        out.append(t[pos:m.start()]); out.append(f'<{tag} id="{aid}"{attrs}>'); pos = m.end()
    out.append(t[pos:]); return "".join(out)

CSS = "<style>:target{outline:2px solid #ffc428;outline-offset:2px;scroll-margin-top:4em}tr:target>td{background:rgba(255,196,40,.18)}</style>"

def main(page, cfg):
    t = open(page, encoding="utf-8").read()
    for r in cfg.get("rows", []):
        t = add_row_ids(t, r["codes"], r["prefix"], r.get("link"))
    for r in cfg.get("blocks", []):
        t = add_block_ids(t, r["codes"], r["prefix"])
    t = add_fig_tab_ids(t)
    if CSS not in t:
        t = t.replace("</head>", CSS + "</head>", 1)
    for a, b in cfg.get("replace", []):
        assert a in t, f"patch target not found: {a[:60]}"
        t = t.replace(a, b, 1)
    if cfg.get("tail_js") and cfg["tail_js"] not in t:
        t = t.replace("</body>", "<script>" + cfg["tail_js"] + "</script></body>", 1)
    open(page, "w", encoding="utf-8").write(t)
    spans = masked_spans(t)
    return [m.group(1) or m.group(2) for m in re.finditer(r'\sid=(?:"([^"]+)"|([\w.:-]+))', t) if not inside(m.start(), spans)]

if __name__ == "__main__":
    ids = main(sys.argv[1], json.load(open(sys.argv[2])))
    print(json.dumps(ids))
