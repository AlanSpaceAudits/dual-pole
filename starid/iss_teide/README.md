# ISS pass beside Jupiter, Las Canadas del Teide, 9 December 2021

Source video: "Timelapse del paso de la ISS junto a Jupiter el 9 de diciembre de 2021", IAC Astrofisica, YouTube olRBeAxRku8 (1920x1080, 25 fps, 20.6 s). Video credit: D. Lopez / IAC.

## Method

1. Frames. All 516 video frames were extracted. In the ISS segment each exposure fills two video frames (new exposures on odd frame numbers). The ISS appears as one short dash per exposure in frames 187 to 335 (75 exposures). The centroid of each dash (mid-exposure position) was measured from the frame minus its neighbours.
2. Camera fit. A mean of 13 exposures (frames 277 to 301) was matched to the Yale Bright Star Catalogue (apparent places of date, refraction at 785 hPa) and to Jupiter and Saturn (JPL DE421). The lens rule is equisolid with two radial terms. The fit matches 442 stars and 2 planets with an rms of 0.32 px (0.035 deg for the stars). The optical centre lies at (955.7, 267.8) px, above the frame centre; the lens axis points to azimuth 200.34 deg, altitude 70.01 deg, roll 1.12 deg; f = 597.8 px.
3. Orbit. The ISS two-line element set is taken from CelesTrak active.txt as archived by the Internet Archive on 2021-12-07 14:07:27 UTC:
   https://web.archive.org/web/20211207140727/https://celestrak.com/NORAD/elements/active.txt

       ISS (ZARYA)
       1 25544U 98067A   21341.36710411  .00002595  00000+0  55357-4 0  9993
       2 25544  51.6433 206.4142 0004124 281.1247 251.3870 15.48944880315432

   Epoch 2021-12-07 08:48:37.8 UTC (2.45 days before the pass). Propagation with SGP4 (Skyfield).
4. Clock and site. The 75 dash centroids were fitted with four free parameters: the mid-exposure time of frame 187, the exposure interval, and the site latitude and longitude (ISS parallax). The elevation is held at 2150 m. With the site held at Teide Observatory (28.30 N, 16.51 W, 2390 m) the track is offset by 0.7 to 1.2 deg across the whole pass (rms 9.6 px); the fitted site removes this offset.
5. Stellarium. Stellarium 26.3 rendered the same site, time (frame 289) and lens axis in the equal-area projection. The render was resampled into the fitted camera geometry. The Satellites plugin loaded the same TLE, but Stellarium did not display the ISS in the headless run, so the ISS track in the Stellarium image is the SGP4 computation, overlaid and marked as computed.

## Results

- Site (fitted): 28.2218 N, 16.6665 W (1 sigma 0.006 deg each), elevation 2150 m (held). This is on the floor of Las Canadas caldera, about 18 km WSW of Teide Observatory.
- Clock: mid-exposure UTC of frame k (odd, 187 to 335) = 19:29:09.15 + (k - 187)/2 x 3.998 s (1 sigma 0.12 s and 0.0008 s). Time-lapse factor 50. Video time v maps to 19:29:09.15 + (v - 7.44 s) x 49.97.
- Pass at the fitted site: rise 19:26:55 UTC (az 309.6), culmination 19:32:17 UTC (alt 42.4, az 230.5), Earth-shadow entry 19:36:33 UTC (alt 4.3), set 19:37:36 UTC.
- In the video the ISS is visible from frame 187 (19:29:09, alt 10.6, az 302.5, edge of the image circle) to frame 335 (19:34:05, alt 21.5, az 169.7). After frame 335 the computed position lies behind the rock silhouette at the lower left.
- Closest approach to Jupiter (computed): 19:32:34.15 UTC, separation 0.016 deg (0.9 arcmin), ISS at alt 41.2, az 214.5, range 615 km. This falls in the exposure of frame 289 (mid-time 19:32:33.04), whose dash crosses Jupiter.
- Track residuals, video vs computed (75 exposures): rms 0.049 deg, median 0.020 deg, max 0.27 deg (frame 289, dash overlapping Jupiter). Without frame 289: rms 0.038 deg, max 0.17 deg. Cross-track rms 0.013 deg.
- Stellarium vs computed: geometric alt/az of Jupiter, Saturn, Moon, Venus and seven bright stars agree within 1.6 arcsec. Planet positions in the raw render lie within 3 px of the projection model.

## Files

- iss_teide_side_by_side.jpg: video stack (left) and Stellarium render with the computed ISS track (right).
- iss_teide_stack.jpg: lighten stack of frames 183 to 341.
- iss_teide_overlay.jpg: computed track, computed positions per exposure and measured centroids on the stack, with planet and star labels.
- iss_teide_stellarium.jpg: Stellarium render in the camera geometry with the computed track.
- iss_teide.json: site, camera fit, TLE with source and epoch, clock fit, pass times, closest approach, per-exposure residuals, Stellarium check, credits.

## Credits

Video: D. Lopez / IAC. Orbital elements: CelesTrak, archived copy from the Internet Archive. Ephemeris: JPL DE421. Stars: Yale Bright Star Catalogue, 5th revised ed. Software: Skyfield, sgp4, pyerfa, OpenCV, Stellarium 26.3.
