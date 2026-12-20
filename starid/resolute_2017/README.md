# Stars that never set: 25 hours at Resolute, Canada

Data: University of Calgary, REGO all-sky imager, Resolute Bay (74.733 N, 94.900 W), https://doi.org/10.11575/Z7X6-5C42. Run: 20 December 2017 20:00 UT to 21 December 21:00 UT, one file every 3 minutes, 501 files of 20 exposures of 2 s, 630 nm filter, time in each file. `source_files.csv` lists every file with its address, size and SHA-256. `scripts/get.py` downloads them from the university (2.7 GB).

Videos: [dark](https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/Stars_That_Never_Set_Resolute_25_Hours_Dark.mp4), [inverted](https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/Stars_That_Never_Set_Resolute_25_Hours_Inverted.mp4).

## Method

1. Average the 20 exposures of each file and find each star brighter than magnitude 3.35 near its expected place (26,731 detections).
2. Turn the pixel into bearing and height with the calibration file that the university publishes for this camera (valid from 1 March 2017).
3. Refine that calibration with a smooth correction fitted to 19,945 detections. The Big Dipper, Capella, Vega and Deneb are left out of the fit.
4. Correct the height for refraction. Work out the ground point from the height, the bearing and the position of the camera.
5. Compare with the catalogue position (Hipparcos, moved to the date) and the clock.

## Results

- The sky turns 376 degrees. Capella, Vega and Deneb are detected in 501 of 501 files. The Big Dipper, Cassiopeia, Capella, Vega and Deneb stay above the horizon at their lowest point.
- Ground points of the stars left out of the fit: median 11 km from the catalogue ground point. With the published calibration and no refinement: 134 km over all stars.
- Clock check, every tenth file: 412 images of the left-out stars fall within 0.3 degrees of their place at the right time, 0 with the clock moved by 4 minutes or more.
- Height against distance, 9,150 heights of 23 stars: on the globe all lie on one line (median miss 6 km, largest 63 km). On the presenter's sheet, stars at 30 degrees are 6,025 to 12,742 km from the camera (globe: 6,602 to 6,763 km).

Not used: Megrez is detected in 32 files only. Arcturus, Aldebaran, Regulus and Betelgeuse are lost in the glow near the horizon before their lowest point.

Files: `resolute_2017.json` (every measurement), `resolute_dark.jpg`, `resolute_inverted.jpg`, `height_distance.jpg`, `two_poles.jpg`, `scripts/` (get, rb, track, dist, ctl, chart, still, rv). The scripts read a local folder `data/`.
