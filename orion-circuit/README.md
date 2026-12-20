# Orion Circuit Sim

Launch: https://alanspaceaudits.github.io/dual-pole/orion-circuit/Orion_Circuit_Sim.html

The celestial sphere turns east to west round a still ball, once every 23 h 56 min. Under the three stars of Orion's belt their ground points travel round the ball. Coloured dots show where 12 real cameras put the stars, from their pictures and clocks (each camera is aimed with other stars), 15 December 2026 11:12 UT to 16 December 12:12 UT. The panel shows each camera's picture of Orion and its local time.

- The circuit closes after 360 degrees, 23 h 56 min after the start, at 16 December 11:08 UT. The first camera, Mortlake in Australia, has Orion again on its second night from 11:00 UT.
- 3,616 measurements of Alnitak, Alnilam and Mintaka, median miss 8 km from the ground points that the sim computes from the star catalogue. `selftest()` in the browser console repeats the comparison.
- The sky shell is drawn at 2.05 ball radii. It shows directions, not distances.

Click a camera to open its full source film at the sim's moment. The outline on the film is the patch of sky that the panel shows. Amateur cameras: the owner's file, unchanged. ATLAS cameras: the published frames joined into a film, unedited. The films are in the release [relay-films-v1](https://github.com/alanspaceaudits/dual-pole/releases/tag/relay-films-v1).

"How big is the ball?" below the sim works out the circumference in two ways: Ecuador, 1736 to 1743 (Bouguer, La Condamine: the middle star of the belt and 344.9 km measured with rods, 39,821 km), and 170 flights (speed times time times 360 over the angle between the airports, median 40,719 km). Any flight can be chosen and shown on the ball. Data: `size.js`.

Cameras, owners and method: [starid/orion_relay_2026](../starid/orion_relay_2026/README.md). Stars: Hipparcos (ESA, 1997), moved to the date. Constellation lines: Stellarium modern sky culture (CC BY-SA 4.0). Land: Natural Earth.

Files: `data.js` (cameras, measurements, land), `films.js` (clock and patch outline of each film), `img/` (pictures of each camera), `scripts/simdata.py`.
