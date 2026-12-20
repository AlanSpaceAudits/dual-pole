# Orion for 25 hours at the geographic South Pole

Footage: Robert Schwarz, "24h fisheye footage" (posted 12 July 2019), https://vimeo.com/347774393. Copyright Robert Schwarz. The original film is not copied here. Analysis videos: [dark](https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/Orion_25_Hours_South_Pole_Stars_Dark.mp4), [inverted](https://github.com/alanspaceaudits/dual-pole/releases/download/star-films-v1/Orion_25_Hours_South_Pole_Stars_Inverted.mp4).

Method: stars found in 49 frames are matched to the Hipparcos catalogue with one camera (centre, scale, radial term, tilt) and one steady turn of the sky: 3,916 matches, 0.43 px rms. With the sky angle set wrong (40 trials) at most 152 match.

Results: the sky turns 376.2 degrees about one point, 25.0 hours. Rigel (altitude 8.3 degrees) is detected in 578 of 636 frames, in all twelve 30-degree sectors of direction. 508 frames lined up on the sky and averaged show Alnitak (2.2 degrees) at 17.4 and Alnilam (1.5 degrees) at 6.7 times the noise; the largest value of 33 to 34 random spots at the same altitude is 2.4 and 1.6. Mintaka (0.7 degrees) is not detected. Altitudes include refraction.

Alignment: in the average of hours 1 to 3 (406 frames), 35 of 43 catalogue stars to magnitude 4.6 around Orion, Lepus and Canis Major fall on a spot in the footage; with the pattern slid sideways at most 4 do. The angles between the matched stars agree with the catalogue to 0.07 degrees rms (595 pairs). Chart: `orion_alignment.jpg`.

Ground paths: at the South Pole the height of a star equals the latitude its ground point follows. With the lens calibrated on stars away from Orion and its neighbours (3,372 matches), the measured latitudes are Sirius 16.66 S (catalogue 16.73), Saiph 9.44 (9.66), Rigel 7.94 (8.18), Alnitak 1.60 (1.93). Within 10 degrees of the horizon the heights read 0.2 to 0.35 degrees low. Sirius is measured in all 70 time slices and all 12 directions with a scatter of 0.10 degrees, one distance of 8,155 km from the South Pole steady to 12 km on the globe; on the presenter's sheet that path runs from 8,720 to 16,871 km from the pole. Heights are counted from the centre of the turn, taken as straight up. The lens axis is 4.9° from it, 540 km on the globe; the path on the sheet swings by 8,138 km. Chart: `ground_paths.jpg`.

Values: `orion_southpole.json`. Scripts: `scripts/` (solve, joint, orion, check, span, geo, geofig, joint_lo, gpcirc, gpbelt, gpfig).
