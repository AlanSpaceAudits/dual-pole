"""Star identification section of the gallery: every frame of starid.json (photo next to Stellarium, the same stars
labelled and joined) and any extra identification folders (e.g. iss_teide/). section(base) returns the HTML; base is the
path of the starid folder as seen from the gallery page. Links to gallery cards use the card ids of card_anchors.json."""
import html, json, os
E = html.escape
HERE = os.path.dirname(os.path.abspath(__file__))
CARD = {"MaunaKea_Hawaii_N19.8_Gemini_2004_Leonid": "card-maunakea-hawaii-n19-8-gemini-2004-leonid",
        "MaunaKea_Hawaii_N19.8_Gemini_2006_fulldome": "card-maunakea-hawaii-n19-8-gemini-2006-fulldome",
        "MaunaKea_Hawaii_N19.8_Gemini_2010_fisheye": "card-maunakea-hawaii-n19-8-gemini-2010-fisheye",
        "MaunaLoa_Hawaii_N19.5_ATLAS_2026_blind14": "card-blind14"}
PAGE = "Hawaii_Southern_Stars_Identification.html"


def section(base, starid_dir):
    d = json.load(open(os.path.join(starid_dir, "starid.json")))
    fig = lambda f, cap: f'<figure><a href="{base}img/{f}"><img loading="lazy" src="{base}img/{f}"></a><figcaption>{cap}</figcaption></figure>'
    out = ['<section class=card id="starid"><h2 style="margin-top:.2em">Star identification: footage next to Stellarium</h2>',
           '<p>Each frame below is matched star by star to the Yale Bright Star Catalogue: the camera and the sidereal time are fitted to the stars, '
           'and the same site and time are rendered in Stellarium. Left: the frame with the matched stars labelled by declination and joined in numbered '
           f'patterns. Right: Stellarium with the same stars and patterns. Full tables, every star and the method: <a href="{base}{PAGE}">star identification page</a>.</p>']
    for f in d["frames"]:
        c, s, fit = f["card"], f["source"], f["fit"]
        south = [x for x in f["stars"] if x.get("dec_j2000_deg", 0) < 0]
        sm = min(south, key=lambda x: x["dec_j2000_deg"]) if south else None
        name = s.get("title") or c
        links = f'<a href="{base}{PAGE}#{f["anchor"]}">identification</a>' + (f' · <a href="#{CARD[c]}">gallery card</a>' if c in CARD else "")
        stat = (f'{fit["matched"]} stars matched, RMS {fit["rms_px"]:.2f} px ({fit["rms_deg"]:.3f}°); '
                + (f'{len(south)} south of the celestial equator, down to {E(sm.get("name") or sm["bsc_name"])} ({sm["dec_j2000_deg"]:.2f}°).' if sm else 'the frame faces north; no matched star south of the celestial equator.'))
        out.append(f'<h3 id="sid-{E(c.replace(".", "p"))}">{E(name)}, {E(s.get("place", ""))}</h3><p>{stat} {links}</p>'
                   f'<div class=g2>{fig(c + "_linked_photo.webp", "The frame, stars identified")}{fig(c + "_linked_stellarium.webp", "Stellarium, same site and sidereal time")}</div>'
                   f'<div class=g2>{fig(c + "_photo_in_view.webp", "The frame")}{fig(c + "_stellarium_trails.webp", "Stellarium star trails over the same span")}</div>'
                   f'<p class=m>Credit: {E(s.get("author_credit", ""))}. {E(s.get("licence", ""))}. <a href="{E(s.get("url", ""))}">{E(s.get("url", ""))}</a></p>')
    iss = os.path.join(starid_dir, "iss_teide", "iss_teide.json")
    if os.path.exists(iss):
        j = json.load(open(iss)); sec = j.get("gallery", {})
        out.append(f'<h3 id="sid-iss-teide">{E(sec.get("title", "ISS passing Jupiter, Teide, 9 December 2021"))}</h3><p>{E(sec.get("summary", ""))} '
                   f'<a href="{base}iss_teide/README.md">method and values</a></p><div class=g2>'
                   + "".join(fig("../iss_teide/" + im, E(cap)) for im, cap in sec.get("figures", [])) + f'</div><p class=m>Credit: {E(sec.get("credit", ""))}</p>')
    if os.path.exists(os.path.join(starid_dir, "orion_southpole", "orion_southpole.json")):
        out.append('<h3 id="sid-orion-southpole">Orion for 25 hours, geographic South Pole, 2019</h3><p>A fixed fisheye points straight up at the geographic South Pole. The sky turns 376° about one point in 25.0 hours '
                   '(3,916 star matches, 0.43 px rms; at most 152 with the sky angle set wrong). Rigel circles 8° above the horizon and never sets: it is detected in 578 of 636 frames, in every direction. '
                   'With 508 frames lined up on the sky and averaged, two stars of Orion\'s belt show just above the horizon: Alnitak (2.2°) at 17 times the noise and Alnilam (1.5°) at 6.7 times; random spots at the same altitude reach 2.4 and 1.6. Mintaka (0.7°) is not detected. '
                   f'<a href="{base}orion_southpole/README.md">method and values</a></p>'
                   '<div style="position:relative;padding-top:56.25%"><iframe loading="lazy" src="https://player.vimeo.com/video/347774393" style="position:absolute;inset:0;width:100%;height:100%;border:0" allow="fullscreen; picture-in-picture" allowfullscreen title="24h fisheye footage, Robert Schwarz"></iframe></div><div class=g2>'
                   + fig("../orion_southpole/orion_25h_dark.jpg", "Hour 8: the sky with noise averaged and glow removed; right, Orion at its clearest and Orion live") + fig("../orion_southpole/orion_25h_inverted.jpg", "The same moment inverted")
                   + '</div>' + fig("../orion_southpole/orion_alignment.jpg", "The footage (left) against the star catalogue (right), same scale and lines: 35 of 43 stars match; slid sideways, at most 4 do; angles between stars agree to 0.07°") + fig("../orion_southpole/ground_paths.jpg", "Each star holds one height for 25 hours, so its ground point keeps one distance from the South Pole. Sirius: 8,155 km on the globe, steady to 12 km; on the presenter's map 8,720 to 16,871 km")
                   + '<p class=m>Footage: Robert Schwarz, "24h fisheye footage" (2019), played from Vimeo. <a href="https://vimeo.com/347774393">https://vimeo.com/347774393</a></p>')
    if d.get("not_solved"):
        out.append('<p class=m><b>Not identified</b> (no match above the chance level): ' + "; ".join(f'{E(n["source"]["title"])} ({E(n["reason"])})' for n in d["not_solved"]) + '.</p>')
    out.append('</section>')
    return "".join(out)


def inject(page, base, starid_dir):
    """Put the section after the SDSS section, a Jump-to link, and a link on each identified card. Rerunnable."""
    import re
    page = re.sub(r'<section class=card id="starid">.*?</section>', '', page, flags=re.S)
    i = page.index('<section class=card id="sdss82">'); j = page.index('</section>', i) + len('</section>')
    page = page[:j] + section(base, starid_dir) + page[j:]
    nav = '<span><a href="#starid">Star identification (Stellarium)</a></span><span><a href="#sdss82">SDSS Stripe 82</a></span>'
    if 'href="#starid"' not in page.split('<nav class=legend>')[1].split('</nav>')[0]:
        page = page.replace('<nav class=legend><b>Jump to</b>', '<nav class=legend><b>Jump to</b>' + nav, 1)
    if 'id="sid-iss-teide"' in page and 'href="#sid-iss-teide"' not in page.split('<nav class=legend>')[1].split('</nav>')[0]:
        page = page.replace('<span><a href="#starid">Star identification (Stellarium)</a></span>', '<span><a href="#starid">Star identification (Stellarium)</a></span><span><a href="#sid-iss-teide">ISS passing Jupiter (Teide)</a></span>', 1)
    if 'id="sid-orion-southpole"' in page and 'href="#sid-orion-southpole"' not in page.split('<nav class=legend>')[1].split('</nav>')[0]:
        page = page.replace('<span><a href="#starid">Star identification (Stellarium)</a></span>', '<span><a href="#starid">Star identification (Stellarium)</a></span><span><a href="#sid-orion-southpole">Orion for 25 hours (South Pole)</a></span>', 1)
    for card, cid in CARD.items():
        m = re.search(rf'<h3><span class=anc id="{cid}"></span>.*?</h3>', page, re.S)
        link = f'<p class="sidlink"><a href="#sid-{card.replace(".", "p")}">Star identification: this frame next to Stellarium</a></p>'
        if m and link not in page:
            page = page[:m.end()] + link + page[m.end():]
    if "claim_panel.js" not in page:  # Claim and test panel (shared/)
        page = page.replace("</body>", '<script src="../shared/claims_data.js"></script><script src="../shared/claim_panel.js" data-key="gallery"></script>' + "</body>", 1)
    return page
