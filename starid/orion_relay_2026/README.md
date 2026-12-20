# Orion never sets on the world: 12 cameras, 25 hours

On 15 to 16 December 2026 twelve fixed all-sky cameras in eight countries had Orion in view one after another. From 15 December 11:12 UT to 16 December 12:18 UT Alnilam, the middle star of the belt, is detected 1,090 times. The longest gap with no detection is 6.4 minutes (15 December 17:55 UT, between Australia and Türkiye).

Video: [Orion never sets, 12 cameras, 25 hours](https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/Orion_Never_Sets_12_Cameras_25_Hours.mp4).

| Camera | Owner | Source | Lens fit, deg rms | Orion and Sirius measurements | Ground point off, median km |
|---|---|---|---|---|---|
| Mortlake, Australia | BeanixRising.au | https://myallsky.cloud/allsky/ | 0.11 | 869 | 17 |
| Mount Burnett, Australia | Mt Burnett Observatory Inc | https://allsky.mbo.org.au/allsky/ | 0.17 | 920 | 21 |
| Beypazari, Ankara, Türkiye | Emre Ozden | https://www.ozdensobs.com/allsky/ | 0.17 | 526 | 17 |
| Malo Lipje, Slovenia | Jurij Stare | https://allsky.krneki.ws | 0.10 | 566 | 18 |
| Serramanna, Sardinia, Italy | Samuele Pinna | https://allskycameraproject.com/allsky/ | 0.10 | 325 | 8 |
| Sutherland, South Africa | ATLAS, University of Hawaii | https://fallingstar.com/weather/sth/ | 0.04 | 978 | 3 |
| Santiago del Teide, Tenerife, Spain | Deep Sky Teide | http://87.223.122.214/allsky/ | 0.08 | 798 | 11 |
| El Sauce, Chile | ATLAS, University of Hawaii | https://fallingstar.com/weather/chl/ | 0.05 | 928 | 4 |
| Hobbs Observatory, Wisconsin, USA | Chippewa Valley Astronomical Society | https://allsky.cvastro.org | 0.07 | 614 | 10 |
| GMARS, Landers, California, USA | MMX | https://allsky.short-circuit.org | 0.10 | 753 | 9 |
| Haleakala, Hawaii, USA | ATLAS, University of Hawaii | https://fallingstar.com/weather/hko/ | 0.05 | 886 | 4 |
| Mauna Loa, Hawaii, USA | ATLAS, University of Hawaii | https://fallingstar.com/weather/mlo/ | 0.10 | 968 | 11 |

The video and the [Orion Circuit Sim](../../orion-circuit/README.md) add the second night of Mortlake: from 16 December 11:00 UT the first camera has Orion again, which closes the circuit (Alnilam detected in 113 of 147 frames to 13:20 UT, 904 measurements of Orion and Sirius, median 20 km). The table and the results use the first night only.

Eight of the cameras were found on the public Allsky map, https://www.thomasjacquin.com/allsky-map/.

## Method

1. Time: the clock printed in the picture, read from 23 to 36 frames of each film, or the time stamp of the image file (ATLAS).
2. Lens: one camera model for each site, fitted to catalogue stars to magnitude 3.3. Orion, Sirius and their neighbours (right ascension 66 to 110 degrees, declination -24 to 24) are left out of every fit.
3. Orion: each of seven stars of Orion and Sirius is looked for in about 120 frames of each camera. Its pixel is turned into height and bearing, corrected for refraction, and into a ground point.
4. Comparison with the catalogue ground point for that time.

## Results

- 9,131 measurements. Median miss of the ground point 9 km, 90 percent within 28 km.
- Height against distance: on the globe all cameras and stars lie on one line. At 30 degrees the 152 measurements from 12 cameras are 6,542 to 6,747 km from the ground point. On the presenter's sheet the same measurements are 6,415 to 38,644 km away.

The search window for each star is 4 pixels round its expected place (about 0.5 to 0.7 degrees), so a miss cannot be larger than about 80 km. Clock check on nine cameras: at the right time Alnilam is detected in 1,156 of 1,423 frames over all twelve cameras; with the clock moved by 40 minutes a spot is found at its expected place in 4 of 264. With the clock moved by 10 minutes the number of matched stars in the lens fits falls from between 540 and 1,252 to between 2 and 75.

Files: `orion_relay_2026.json`, `orion_relay.jpg`, `relay_height_distance.jpg`, `scripts/` (cam, clock, fit, meas, gap, crop, relay, fig). The scripts read a local folder `data/`.
