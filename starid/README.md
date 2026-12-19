**Launch:** [Hawaii Southern Stars Identification](https://alanspaceaudits.github.io/dual-pole/starid/Hawaii_Southern_Stars_Identification.html)

# Hawaii southern stars: catalogue identification

## What it is

The stars in star-trail footage from Maunakea, Hawaii, identified one by one against the Yale Bright Star Catalogue. For each frame the camera (pointing, lens rule, focal length, distortion) and the local sidereal time are fitted to the stars. Each matched star has its measured and computed place in pixels and in altitude and azimuth, and the place Stellarium gives for the same site and sidereal time. It is used by claim 2 of the follow-up review (*Dual-pole model: Follow-up claim tests*).

Deep links: `#starid-<card>` opens a frame, `#star-<card>-<name>` a star (dots in the card name are written as "p"), for example `#star-MaunaKea_Hawaii_N19p8_Gemini_2006_fulldome-antares`.

## Files

- `Hawaii_Southern_Stars_Identification.html`: the page.
- `starid.json`: every frame, the fitted camera, the matched stars, the named-star table and the Stellarium comparison. Its `conventions` block defines each field.
- `img/`: annotated frames, Stellarium renders and side-by-side comparisons.
- `scripts/`: the identification pipeline (`sid_run.py` runs it). Paths come from environment variables: `FOOTAGE` (the source images), `WORK` (working folder), `BSC_CSV` (the catalogue as CSV).

## Sources

- Hoffleit, D., & Warren, W. H., Jr. (1991). *The Bright Star Catalogue* (5th rev. ed.) [Data set]. Yale University Observatory.
- Stellarium contributors. (2026). *Stellarium* [Computer software]. https://stellarium.org
- International Gemini Observatory/NOIRLab/NSF/AURA. Star trail and LGS from Gemini North (geminiann06026i). Licence: CC BY 4.0. https://commons.wikimedia.org/wiki/File%3AStar_trail_and_LGS_from_Gemini_North_%28geminiann06026i%29.jpg
- International Gemini Observatory/NOIRLab/NSF/AURA. The Path to Observation (iotw2448a). Licence: CC BY 4.0. https://commons.wikimedia.org/wiki/File%3AThe_Path_to_Observation_%28iotw2448a%29.jpg
- Ed Dunens (Flickr). Star Trails (Subaru and Keck). Licence: CC BY 2.0. https://www.flickr.com/photos/40883175@N06/10549839483/
- International Gemini Observatory/NOIRLab/NSF/AURA. Leonid Meteor Shower over Maunakea. Licence: CC BY 4.0. https://commons.wikimedia.org/wiki/File%3ALeonid_Meteor_Shower_over_Maunakea_%28gemini-20080212-startrailleonid1%29.jpg (identified: 68 trail ends, RMS 3.04 px)
- NOIRLab/AURA/NSF. Star Trails over Maunakea (Subaru observing run). Licence: CC BY 4.0. https://commons.wikimedia.org/wiki/File%3AStar_Trails_over_Maunakea_%2801172016-295-Subaru-Observing-Run-CC%29.jpg (not solved: long straight trails in a moonlit sky)
- International Gemini Observatory/NOIRLab/NSF/AURA. Laser and Star Trails over Gemini North (gemini1101c). Licence: CC BY 4.0. https://commons.wikimedia.org/wiki/File%3ALaser_and_Star_Trails_over_Gemini_North_%28gemini1101c%29.jpg (identified: 14 trail ends and 60 whole trails, RMS 2.10 px)
- International Gemini Observatory/Joy Pollard. Maunakea Star Trails Over Gemini North's Photo Voltaic Panels. Licence: CC BY 4.0. https://commons.wikimedia.org/wiki/File%3AMaunakea_Star_Trails_Over_Gemini_North%27s_Photo_Voltaic_Panels_%28gemini-gn-pv-tl-star-trails-dark-fin%29.jpg (not solved: dense, overlapping trails around the north celestial pole)
- International Gemini Observatory/NOIRLab/NSF/AURA. Star Trails Above Gemini North (iotw2506a). Licence: CC BY 4.0. https://commons.wikimedia.org/wiki/File%3AStar_Trails_Above_Gemini_North_%28iotw2506a%29.jpg (not solved: dense, overlapping trails around the north celestial pole)
- NOIRLab/NSF/AURA. Stars Swirl above Gemini North. Licence: CC BY 4.0. https://commons.wikimedia.org/wiki/File%3AStars_Swirl_above_Gemini_North_%285D-54206-seq-CC5%29.jpg (not solved: short dashes of nearly equal brightness; no match above the chance level)
- Kyle Nishioka (Flickr). Kaena Point Star Trails. Licence: CC BY 2.0. https://www.flickr.com/photos/55254782@N00/7772179764/ (not solved: dense, overlapping trails over the whole sky region)
- ATLAS. (2026). ATLAS MLO all-sky colour frames, night 61371 [Image sequence]. ATLAS project, University of Hawaii. https://fallingstar.com/weather/mlo/nn.html?nn=61371 (used for non-commercial scientific review) (identified: 245 star images, RMS 0.33 px, 61 south of the celestial equator)
- Kyle Nishioka (Flickr). Mokuleia Star Trails 3. Licence: CC BY 2.0. https://www.flickr.com/photos/55254782@N00/8470456868/ (not solved: saturated trails of nearly equal brightness, broken into short pieces; no match above the chance level)

Images are used for non-commercial scientific review with the credits above.
