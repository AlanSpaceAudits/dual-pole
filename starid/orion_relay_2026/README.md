# Orion never sets on the world: 12 cameras, 25 hours

On 15 to 16 December 2026 twelve fixed all-sky cameras in eight countries had Orion in view one after another. From 15 December 11:12 UT to 16 December 12:12 UT the belt is on camera the whole way: 4,760 frames show at least one of its three stars, and two of them are never more than 95 seconds apart, the pace of the cameras. Every frame was measured (every third for Serramanna). A sighting counts only if the camera measures well at that moment: the misses within 6 minutes have a median under 40 km. This removes false spots in dawn light and behind trees. For 61 minutes in all, mostly 15 December 16:46 to 18:09 UT, one camera alone has the belt: Mortlake, then Ankara, which has it in every frame. `scripts/dense.py`, `scripts/clean.py`, `scripts/count.py`.

Video: [Orion never sets, 12 cameras, 25 hours](https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/Orion_Never_Sets_12_Cameras_25_Hours.mp4).

| Camera | Owner | Source | Lens fit, deg rms | Orion and Sirius measurements | Ground point off, median km |
|---|---|---|---|---|---|
| Mortlake, Australia | BeanixRising.au | https://myallsky.cloud/allsky/ | 0.11 | 1759 | 20 |
| Mount Burnett, Australia | Mt Burnett Observatory Inc | https://allsky.mbo.org.au/allsky/ | 0.16 | 807 | 19 |
| Beypazari, Ankara, Türkiye | Emre Ozden | https://www.ozdensobs.com/allsky/ | 0.06 | 654 | 5 |
| Malo Lipje, Slovenia | Jurij Stare | https://allsky.krneki.ws | 0.09 | 547 | 10 |
| Serramanna, Sardinia, Italy | Samuele Pinna | https://allskycameraproject.com/allsky/ | 0.09 | 308 | 7 |
| Sutherland, South Africa | ATLAS, University of Hawaii | https://fallingstar.com/weather/sth/ | 0.04 | 978 | 3 |
| Santiago del Teide, Tenerife, Spain | Deep Sky Teide | http://87.223.122.214/allsky/ | 0.08 | 877 | 8 |
| El Sauce, Chile | ATLAS, University of Hawaii | https://fallingstar.com/weather/chl/ | 0.05 | 924 | 4 |
| Hobbs Observatory, Wisconsin, USA | Chippewa Valley Astronomical Society | https://allsky.cvastro.org | 0.07 | 703 | 7 |
| GMARS, Landers, California, USA | MMX | https://allsky.short-circuit.org | 0.10 | 1049 | 9 |
| Haleakala, Hawaii, USA | ATLAS, University of Hawaii | https://fallingstar.com/weather/hko/ | 0.05 | 864 | 3 |
| Mauna Loa, Hawaii, USA | ATLAS, University of Hawaii | https://fallingstar.com/weather/mlo/ | 0.10 | 945 | 11 |

From 16 December 11:00 UT the first camera, Mortlake, has Orion again on its second night, which closes the circuit. Its two nights are counted together in the table.

Belt shape: in every frame the angles between Alnitak, Alnilam and Mintaka are measured with each lens model (fitted without Orion). Over more than 4,500 frames for each pair the median differs from the catalogue by +0.018, -0.007 and +0.010 degrees; 95 percent of the half-hour medians are within 0.05 degrees. In pixels the end-to-end pair changes by up to 2.6 times. Chart: `belt_angles.jpg`; values in `orion-circuit/belt.js`; scripts `belt_sep.py`, `belt_sum.py`, `belt_fig.py`.

Eight of the cameras were found on the public Allsky map, https://www.thomasjacquin.com/allsky-map/.

## Method

1. Time: the clock printed in the picture, read from 28 to 36 frames of each film, or the time stamp of the image file (ATLAS).
2. Lens: one camera model for each site, fitted to catalogue stars to magnitude 3.3. Orion, Sirius and their neighbours (right ascension 66 to 110 degrees, declination -24 to 24) are left out of every fit.
3. Orion: each of seven stars of Orion and Sirius is looked for in about 120 frames of each camera. Its pixel is turned into height and bearing, corrected for refraction, and into a ground point.
4. Comparison with the catalogue ground point for that time.

## Results

- 10,415 measurements. Orion and Sirius against the rest of the sky: median 8 km on the ground, 90 percent within 25 km. The direction of each camera is set with the other stars at its known position. The figure therefore shows that the left-out stars keep step with the rest of the sky; it is not an independent measurement of the ground points.
- Height against distance, with the lens axis of each camera taken as straight up so that no map position sets the vertical (tilts of 0.3 to 6.0 degrees): on the globe all cameras and stars lie on one line, half within 0.9 degrees, the largest difference 6.1 degrees. At 30 degrees the 190 measurements from 12 cameras are 6,007 to 7,356 km from the ground point on the globe and 6,415 to 38,518 km on the presenter's sheet.
- Circumference: one turn takes 23 h 55.6 min at Mortlake. Bouguer and La Condamine (Ecuador, 1736 to 1743) used the same star, Alnilam, over 344.9 km measured with rods and triangles: 56,753 toises for one degree, 39,821 km for 360. Page images: La Condamine (1751), p. 130; Bouguer (1749), p. 272. Chart: `orion_belt_to_earth_belt.jpg` (scans of the original pages) and `orion_belt_to_earth_belt_en.jpg` (English translation made here, set line for line on the paper of the original; type: IM Fell English, SIL Open Font License). 170 flights (speed times time over the angle between the airports): median 40,700 km, `scripts/planes.py`.

The search window for each star is 4 pixels round its expected place (about 0.5 to 0.7 degrees), so a miss cannot be larger than about 80 km. Clock check on nine cameras: at the right time Alnilam is detected in 1,340 of 1,581 frames over all twelve cameras; with the clock moved by 40 minutes a spot is found at its expected place in 4 of 264. With the clock moved by 10 minutes the number of matched stars in the lens fits falls from between 669 and 1,353 to between 2 and 55.

Files: `orion_relay_2026.json`, `orion_relay.jpg`, `relay_height_distance.jpg`, `scripts/` (cam, clock, fit, meas, dense, count, crop, relay, level, fig2, planes, circ). The scripts read a local folder `data/`.
