**Launch:** [Star Trails before-and-after gallery](https://alanspaceaudits.github.io/dual-pole/gallery/Star_Trails_Before_After_Gallery.html)

# Star Trails: before and after, every footage

One page with every star-trail footage run through the Star Trails app (v0.2.7). There are 169 footage cards. Each card shows:

- the footage as recorded (one original frame, and the stacked trails),
- the declination layout made from the one rotation the app found in the footage,
- a "drifting sky" control drawn from the same footage, in which each star moves 0.25° away from the celestial equator for each degree it turns,
- the same two pictures in a 360 frame (azimuth across, altitude up),
- the numbers of the run: listed latitude and longitude, latitude from the stars, rotation found, rotation-test miss, trail slope and the app verdict.

The page also has montages by region, a table of all footage, and a card for the SDSS Stripe 82 drift-scan test (full analysis in [`../sdss-stripe82/`](../sdss-stripe82/)).

## Files

| File | Content |
|---|---|
| `Star_Trails_Before_After_Gallery.html` | The gallery page |
| `index.html` | Redirect to the gallery page |
| `img/` | Pictures, WebP, 1000 px wide at most; `img/thumb/` holds the montage tiles |
| `card_anchors.json` | One entry per card: anchor id, card number, name, site, listed latitude and longitude, source name, original online location and licence |
| `scripts/` | The build scripts |

## Linking to a card

Every card has two anchors: `#c<number>` (card number on the page) and `#card-<key>` (the footage key in lower case, with other characters as `-`). The `#card-` anchors do not change when cards are added. `card_anchors.json` lists them. Example: `Star_Trails_Before_After_Gallery.html#card-eso4k`.

## Source player

No footage is copied into this repository. Each card shows its source name, the original online location and the licence or credit line. The source button plays or opens the original:

- Videos published on YouTube play in YouTube's own embedded player, from the start of the segment the app used. A "Watch on YouTube" link is next to it.
- ESO videos (CC BY 4.0) play from ESO's own file server (the preview file listed on the ESO video page), with the ESO credit line and a link to the video page.
- For the other sources (camera archive pages, photo pages, observatory pages) the button opens the page the footage or photo was taken from.
- Cards whose original online location is not recorded say "original source location not recorded".

## How it was built

1. Each footage was run through the Star Trails app v0.2.7. Each run saves a results file and its images (stack, declination layout, 360 frame).
2. `scripts/build_gallery.py` reads the saved runs, draws the drifting-sky control and the circles of fixed declination, and writes the page with `img/` links.
3. `scripts/web_player.py` adds the source buttons and the player. `scripts/lightbox.html` is the full-size picture viewer.
4. `scripts/make_repo_site.py` writes this folder: every picture as its own WebP file, the source line and button of each card, `card_anchors.json`, and links to `../sdss-stripe82/` for the SDSS loops.
5. `scripts/make_standalone.py` (single-file page) and `scripts/local_player.py` (player for the original files on the build computer) make the two local versions. They are not part of this folder.

The scripts read their paths from environment variables: `STAR_TRAILS_TESTDATA` (folder with the saved app runs), `STAR_TRAILS_POOL_MANIFEST` (footage list with site, latitude, longitude, source and licence), `STAR_TRAILS_EQUATOR_CATALOG` (catalogue of the stacked photos), `STAR_TRAILS_BLIND_DIR` (blind-test source list), `GALLERY_TMP` (work folder) and `GALLERY_REPO` (output folder for this copy). Run `python3 build_gallery.py` in the scripts folder. The saved app runs and the original footage are not in this repository.

Listed longitude: from the footage list for the pool footage, from the photo catalogue for the stacked photos, and from the site for named observatories and places (La Silla, Paranal, VERITAS at the Fred Lawrence Whipple Observatory, Greendale Observatory, Delicate Arch, Crater Lake). Blind-test clips, photos without a stated place and footage without a stated place show "not listed".

## Data sources

- European Southern Observatory. (n.d.). *ESO public videos: fulldome and time-lapse footage* [Video]. CC BY 4.0. https://www.eso.org/public/videos/ (per-video credit lines are on each card and in the player)
- Stacked star-trail photos from Wikimedia Commons, Flickr, Zenodo, TWAN and APOD, each with its author, title, licence and page on its card (for example: Paulomelo.adv. (2016). *Startrail em Aguas Claras - DF* [Photograph]. Wikimedia Commons. CC BY-SA 4.0).
- NOIRLab. (2026). *Weather webcams: time-lapse videos* [Video]. https://noirlab.edu/science/observing-noirlab/weather-webcams/time-lapse
- Los Angeles Astronomical Society. (2026). *Lockwood all-sky camera* [Video]. https://laas.org/lockwoodweather
- Swedish Institute of Space Physics. (2026). *Kiruna digital all-sky camera* [Image sequence]. https://www.irf.se/alis/allsky/krn/
- AllSkyKamera. (2026). *AllSkyKamera network all-sky camera videos* [Video]. https://www.allskykamera.space
- VERITAS Collaboration. (2026). *VERITAS all-sky camera, Fred Lawrence Whipple Observatory* [Image sequence]. https://veritas.sao.arizona.edu
- Brady, V. (2017). *Astro Arches 360: Nocturnal time-lapse video* [Video]. YouTube. https://www.youtube.com/watch?v=nB7XiD4e6TA
- Brummel, E. (2020, November 3). *Crater Lake: Stabilized sky timelapse, visualization of Earth's rotation, 4K* [Video]. YouTube. https://youtu.be/zRTJ5ISmVXE
- *Night sky time lapse on November 6, 2026* [Video]. (2026, November 9). YouTube. https://www.youtube.com/watch?v=aurMo8zaLdI
- Hickson, P., & Richardson, E. H. (1998). A curvature-compensated corrector for drift-scan observations. *Publications of the Astronomical Society of the Pacific* (in press). arXiv:astro-ph/9806303. https://arxiv.org/abs/astro-ph/9806303
- Abdurro'uf, et al. (2022). The seventeenth data release of the Sloan Digital Sky Surveys: Complete release of MaNGA, MaStar, and APOGEE-2 data. *The Astrophysical Journal Supplement Series, 259*, 35. https://doi.org/10.3847/1538-4365/ac4414 (SDSS card images)
- Aether Cosmology Research Group. (2026). *Star Trails app* (Version 0.2.7) [Computer software]. https://github.com/AlanSpaceAudits/star-trails

The full list of footage sources is in the References section at the end of the page. Each card names its own source.

## Licence of third-party material

Frames, stacks and reprojections of third-party footage and photos are shown for non-commercial scientific review, with the credit of each source. The footage stays the property of its owners. No video is copied into this repository; videos play from their original online location. Rights holders can request removal by email.

Contact: see the repository owner's GitHub profile.
