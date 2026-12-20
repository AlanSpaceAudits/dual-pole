# Orion Circuit Sim

Launch: https://alanspaceaudits.github.io/dual-pole/orion-circuit/Orion_Circuit_Sim.html

The celestial sphere turns east to west round a still ball, once every 23 h 56 min. Under the three stars of Orion's belt their ground points travel round the ball. Coloured dots are ground points worked out from the height, bearing and clock of 12 real cameras, 15 December 2026 11:12 UT to 16 December 12:12 UT. The panel shows each camera's picture of Orion and its local time.

- The circuit closes after 360 degrees, 23 h 56 min after the start, at 16 December 11:08 UT. The first camera, Mortlake in Australia, has Orion again on its second night from 11:00 UT.
- 3,421 measurements of Alnitak, Alnilam and Mintaka, median miss 10 km from the ground points that the sim computes from the star catalogue. `selftest()` in the browser console repeats the comparison.
- The sky shell is drawn at 2.05 ball radii. It shows directions, not distances.

Cameras, owners and method: [starid/orion_relay_2026](../starid/orion_relay_2026/README.md). Stars: Hipparcos (ESA, 1997), moved to the date. Constellation lines: Stellarium modern sky culture (CC BY-SA 4.0). Land: Natural Earth.

Files: `data.js` (cameras, measurements, land), `img/` (pictures of each camera), `scripts/simdata.py`.
