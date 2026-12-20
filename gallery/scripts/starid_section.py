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
    REL = "https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/"
    vid = lambda f, poster, cap: f'<figure><video controls preload="none" playsinline style="width:100%;display:block" poster="{base}{poster}" src="{REL}{f}"></video><figcaption>{cap} <a href="{REL}{f}">download</a></figcaption></figure>'
    if os.path.exists(os.path.join(starid_dir, "orion_southpole_2018_2015", "README.md")):
        o = "orion_southpole_2018_2015/"
        out.append('<h3 id="sid-orion-films">Orion at the South Pole: the analysis films, 2019, 2018 and 2015</h3><p>Three fixed fisheye films by Robert Schwarz, each a full turn of the sky: 376°, 404° and 366°. '
                   "Two stars of Orion's belt, Alnitak and Alnilam, are detected just above the horizon in all three; in 2018 both stand out live in the film. Sirius keeps one height all the way round in each film: 16.66°, 16.74° and 16.72° (its catalogue latitude is 16.73° S), in all twelve directions. "
                   f'<a href="{base}{o}README.md">method and values</a></p>' + vid("Orion_26_Hours_South_Pole_2018_Dark.mp4", o + "orion_2018_dark.jpg", "South Pole, about 11 July 2018, 26 hours") + '<div class=g2>'
                   + vid("Orion_26_Hours_South_Pole_2018_Inverted.mp4", o + "orion_2018_inverted.jpg", "2018, inverted") + vid("Orion_24_Hours_South_Pole_2015_Dark.mp4", o + "orion_2015_dark.jpg", "South Pole, 17 to 18 May 2015, 24 hours") + '</div><div class=g2>'
                   + vid("Orion_25_Hours_South_Pole_Stars_Dark.mp4", "orion_southpole/orion_25h_dark.jpg", "South Pole, 2019, 25 hours") + vid("Orion_25_Hours_South_Pole_Stars_Inverted.mp4", "orion_southpole/orion_25h_inverted.jpg", "2019, inverted")
                   + f'</div><p class=m><a href="{REL}Orion_24_Hours_South_Pole_2015_Inverted.mp4">2015, inverted</a>. Footage: Robert Schwarz, <a href="https://vimeo.com/283200445">A day at the South Pole</a> (2018), <a href="https://vimeo.com/128852321">24h star trails</a> (2015), <a href="https://vimeo.com/347774393">24h fisheye footage</a> (2019).</p>')
    if os.path.exists(os.path.join(starid_dir, "orion_relay_2026", "README.md")):
        y = "orion_relay_2026/"
        out.append('<h3 id="sid-orion-relay">Orion from around the world: 12 cameras, 8 countries, 25 hours, December 2026</h3><p>Australia, Türkiye, Slovenia, Italy, South Africa, Spain, Chile and the United States hand Orion from camera to camera. The middle star of the belt is on camera the whole way: 4,760 frames show the belt, never more than 95 seconds apart. '
                   "Each camera is aimed with the other stars; Orion and Sirius, left out, keep step with them to a median of 8 km on the ground over 10,415 measurements. With each lens axis simply taken as straight up, all twelve cameras at a height of 30° are 6,007 to 7,356 km from the ground point on the globe; on the presenter's sheet, 6,415 to 38,518 km. "
                   f'<a href="{base}{y}README.md">cameras, owners, method and values</a> · <a href="../orion-circuit/Orion_Circuit_Sim.html"><b>Orion Circuit Sim</b>: the sky turning round the ball, with every measured ground point</a></p>' + vid("Orion_Never_Sets_12_Cameras_25_Hours.mp4", y + "orion_relay.jpg", "Each dot on the equator comes from one camera. Below: the same patch of sky from every camera") + '<div class=g2>'
                   + fig("../" + y + "relay_height_distance.jpg", "Twelve cameras: height against distance, globe and presenter's map") + fig("../orion_southpole_2018_2015/same_dates_chile.jpg", "Same dates as the South Pole films: Orion from La Silla, Chile") + '</div>' + fig("../" + y + "orion_belt_to_earth_belt.jpg", "From Orion's belt to the Earth's belt: the same star, 344.9 km of ground measured with rods in Ecuador, and a circumference of 39,821 km. Bouguer (1749), La Condamine (1751)") + '<p class=m>Footage: the camera owners named in the method page. La Silla: <a href="https://allsky-dk154.asu.cas.cz/raw/">Danish 1.54 m telescope all-sky archive</a>.</p>')
    if os.path.exists(os.path.join(starid_dir, "resolute_2017", "README.md")):
        r = "resolute_2017/"
        out.append('<h3 id="sid-resolute">Stars that never set: 25 hours at Resolute, Arctic Canada, 74.7° N, December 2017</h3><p>A fixed all-sky camera with the time in every frame. The Big Dipper, Cassiopeia, Capella, Vega and Deneb circle Polaris and stay above the horizon for the whole turn. '
                   'The camera is aimed with some of the stars; the others keep step with them to a median of 11 km on the ground. With the clock moved by 4 minutes no star of that group falls on its place (412 at the right time). '
                   "With the lens axis simply taken as straight up, every star at the same height is at the same distance on the globe: at 30°, 6,472 to 6,838 km. On the presenter's sheet the same stars are 6,017 to 11,972 km away. "
                   f'<a href="{base}{r}README.md">method and values</a></p>' + vid("Stars_That_Never_Set_Resolute_25_Hours_Dark.mp4", r + "resolute_dark.jpg", "Left: the sky. Right: the ground point of each star, worked out from the film; height against distance on the globe and on the presenter's map")
                   + '<div class=g2>' + vid("Stars_That_Never_Set_Resolute_25_Hours_Inverted.mp4", r + "resolute_inverted.jpg", "The same film, inverted") + fig("../" + r + "two_poles.jpg", "Star trails over a full turn, Arctic and South Pole: the two skies turn in opposite directions, each with its own stars that never set") + '</div>'
                   + fig("../" + r + "height_distance.jpg", "9,150 measured heights of 23 stars against the distance to each star's ground point") + '<p class=m>Data: University of Calgary, REGO, <a href="https://doi.org/10.11575/Z7X6-5C42">doi.org/10.11575/Z7X6-5C42</a></p>')
    if d.get("not_solved"):
        out.append('<p class=m><b>Not identified</b> (no match above the chance level): ' + "; ".join(f'{E(n["source"]["title"])} ({E(n["reason"])})' for n in d["not_solved"]) + '.</p>')
    out.append('</section>')
    return "".join(out)


def sizes(page, page_dir):
    """Give every local picture its size, so that the page keeps its length while pictures load and links to a section land on it."""
    import re
    from PIL import Image
    seen = {}
    def f(m):
        tag = re.sub(r' (width|height)="\d+"', "", m[0]); src = re.search(r'src="([^"]+)"', tag)
        if not src or "//" in src[1]: return tag
        q = os.path.join(page_dir, html.unescape(src[1]))
        if q not in seen: seen[q] = Image.open(q).size if os.path.exists(q) else None
        return tag if not seen[q] else tag.replace("<img", f'<img width="{seen[q][0]}" height="{seen[q][1]}"', 1)
    page = re.sub(r"<img\b[^>]*>", f, page)
    css = '<style id="sizecss">img{height:auto}video{aspect-ratio:16/9}</style>'
    js = ('<script id="hashfix">(()=>{let go=true;["wheel","touchstart","keydown","mousedown"].forEach(e=>addEventListener(e,()=>go=false,{once:true,passive:true}));'
          'const f=()=>{const e=go&&location.hash&&document.getElementById(decodeURIComponent(location.hash.slice(1)));if(e&&Math.abs(e.getBoundingClientRect().top)>40)e.scrollIntoView()};'
          'addEventListener("hashchange",()=>go=true);[100,400,900,1600,2600,4000,6000].forEach(t=>setTimeout(f,t))})()</script>')
    page = re.sub(r'<style id="sizecss">.*?</style>|<script id="hashfix">.*?</script>', "", page, flags=re.S)
    return page.replace("</head>", css + "</head>", 1).replace("</body>", js + "</body>", 1)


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
    if 'id="sid-resolute"' in page and 'href="#sid-resolute"' not in page.split('<nav class=legend>')[1].split('</nav>')[0]:
        page = page.replace('<span><a href="#sid-orion-southpole">Orion for 25 hours (South Pole)</a></span>', '<span><a href="#sid-orion-southpole">Orion for 25 hours (South Pole)</a></span><span><a href="#sid-orion-films">Orion films 2015, 2018, 2019</a></span><span><a href="#sid-resolute">Stars that never set (Arctic)</a></span>', 1)
    if 'id="sid-orion-relay"' in page and 'href="#sid-orion-relay"' not in page.split('<nav class=legend>')[1].split('</nav>')[0]:
        page = page.replace('<span><a href="#sid-resolute">', '<span><a href="#sid-orion-relay">Orion around the world (12 cameras)</a></span><span><a href="#sid-resolute">', 1)
    for card, cid in CARD.items():
        m = re.search(rf'<h3><span class=anc id="{cid}"></span>.*?</h3>', page, re.S)
        link = f'<p class="sidlink"><a href="#sid-{card.replace(".", "p")}">Star identification: this frame next to Stellarium</a></p>'
        if m and link not in page:
            page = page[:m.end()] + link + page[m.end():]
    if "claim_panel.js" not in page:  # Claim and test panel (shared/)
        page = page.replace("</body>", '<script src="../shared/claims_data.js"></script><script src="../shared/claim_panel.js" data-key="gallery"></script>' + "</body>", 1)
    return sizes(page, os.path.join(os.path.dirname(HERE)))
