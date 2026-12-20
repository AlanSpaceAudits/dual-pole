# Orion at the geographic South Pole, 2018 and 2015

Footage: Robert Schwarz, "A day at the South Pole" (2018), https://vimeo.com/283200445, and "24h star trails" (May 2015), https://vimeo.com/128852321. Copyright Robert Schwarz. The original films are not copied here. The first film of this series (2019) is in [orion_southpole](../orion_southpole/README.md).

Videos: 2018 [dark](https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/Orion_26_Hours_South_Pole_2018_Dark.mp4), [inverted](https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/Orion_26_Hours_South_Pole_2018_Inverted.mp4); 2015 [dark](https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/Orion_24_Hours_South_Pole_2015_Dark.mp4), [inverted](https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/Orion_24_Hours_South_Pole_2015_Inverted.mp4); 2019 [dark](https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/Orion_25_Hours_South_Pole_Stars_Dark.mp4), [inverted](https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/Orion_25_Hours_South_Pole_Stars_Inverted.mp4).

Method: stars found in 48 frames are matched to the Hipparcos catalogue with one camera (centre, scale, radial term, tilt) and one steady turn of the sky.

| | 2018 | 2015 |
|---|---|---|
| Matches, rms | 4,050, 0.59 px of 1080p | 4,123, 0.54 px of 720p |
| Most matches with the sky angle set wrong (30 trials) | 144 | 142 |
| Sky turned | 404 degrees, 26.8 h | 366 degrees, 24.3 h |
| Date from the planets in the frame | about 11 July 2018 (Mars, Jupiter, Saturn) | 17 to 19 May 2015 (Saturn) |
| Sirius, height = latitude of the ground path (catalogue 16.73 S) | 16.74, scatter 0.10, 63 of 63 slices | 16.72, scatter 0.07, 54 of 54 slices |
| Rigel (catalogue 8.18 S) | 8.09, 60 of 63 slices | 7.96, 50 of 54 slices |
| Alnitak, two-hour average (largest empty spot) | 14.50 (0.16), hours 21 to 23 | 7.65 (0.13), hours 2 to 4 |
| Alnilam, two-hour average (largest empty spot) | 6.94 (0.17) | 2.30 (0.10) |

Sirius and Rigel are measured in all twelve 30-degree sectors of direction in both films. Mintaka is not detected. The heights use a lens calibration without Orion and its neighbours. Within 10 degrees of the horizon the 2015 heights read 0.2 to 0.4 degrees low and the 2018 heights 0.1 to 0.25 degrees low.

Files: `orion_2018_2015.json`, `orion_2018_dark.jpg`, `orion_2018_inverted.jpg`, `orion_2015_dark.jpg`, `scripts/` (base, fit, meas, date, render3). The scripts read a local folder `data/`.

Same dates from Chile: the all-sky camera of the Danish 1.54 m telescope at La Silla (29.26 S, 70.74 W), https://allsky-dk154.asu.cas.cz/raw/, 09:10 to 10:52 UT on 11 July 2018 and 22:37 to 23:57 UT on 18 May 2015. Lens fits: 2,835 and 3,447 matches, 0.42 and 0.41 px rms. All three belt stars are detected. Chart: `same_dates_chile.jpg`. Scripts: `scripts/lasilla_*.py`, `scripts/same.py`.
