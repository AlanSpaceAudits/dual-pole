**Launch:** [Dual-Pole Claim Tests](https://alanspaceaudits.github.io/dual-pole/claim-tests/Dual_Pole_Claim_Tests.html)  

# Dual-pole claim tests

The page sets five claims of the dual-pole presenter against measured data, one section each (`#claim1` to `#claim5`), with amendments A1 to A8. Claim 1: satellites (GPS pseudoranges, Doppler, DORIS, laser ranging). Claim 2: the Sun's daily change in declination from SURFRAD day lengths. Claim 3: the compass, from INTERMAGNET field vectors at 22 observatories. Claim 4: distances in the named zone near the 180° line. Claim 5: star trails, from footage run through the Star Trails app. Every quote has a timestamp link to the video.

## How it was built

Scripts: `01_satellites.py`, `02_sun.py`, `02b_equinox_computed.py`, `03_compass.py`, `05_pairs.py`, `06_slr.py`, then `09_build_page.py` (the page). `style.py` holds the figure style.

Paths in the scripts: `DOSSIER/` stands for the working folder the pages were built in, `TESTDATA/` for its parent, `WORK/` for a scratch folder and `TOOLS/` for other local tools. Set these before you run a script.

## Files

- `figs/`: page figures; `figs/sphere/` and `figs/split/`: Star Trails app renders used in claim 5.
- `data/`: derived JSON and CSV (`sat.json`, `sun.json`, `compass.json`, `pairs.json`, `slr.json`, `slr_passes.csv`, `equinox_computed.json`, `hemisphere_split/`).
- Raw downloads (SURFRAD, INTERMAGNET, ILRS normal points and site logs): release asset `claim-tests-raw.tar.zst` ([download](https://github.com/AlanSpaceAudits/dual-pole/releases/download/data-v1/claim-tests-raw.tar.zst)).
- Station rows link to the same station in the pair explorer; observatory rows link to the magnetic field globe.

## Data sources

- NOAA Global Monitoring Laboratory. (2026). *SURFRAD 1-minute radiation data, Fort Peck and Bondville, 2021 to 2025* [Data set]. https://gml.noaa.gov/grad/surfrad/
- INTERMAGNET. (2026). *One-minute geomagnetic data, 22 observatories* [Data set], via the British Geological Survey GIN web service. https://imag-data.bgs.ac.uk/GIN_V1/ (accessed 11 December 2026)
- International Laser Ranging Service. (2026). *Normal points (CRD v2), 20 satellites, 1 to 10 December 2026* [Data set]. EUROLAS Data Center (EDC), DGFI-TUM. ftp://edc.dgfi.tum.de/pub/slr/data/npt_crd_v2/ (accessed 11 December 2026)
- International DORIS Service. (2026). *Sentinel-6A RINEX DORIS data, 1 December 2026* [Data set]. ftp://doris.ign.fr/pub/doris/data/s6a/ (accessed 3 December 2026)
- Geoscience Australia. (2026). *GNSS data archive: daily RINEX of 21 Pacific stations, 1 November 2026, and broadcast navigation* [Data set]. https://data.gnss.ga.gov.au
- Hickson, P., & Richardson, E. H. (1998). A curvature-compensated corrector for drift-scan observations. *Publications of the Astronomical Society of the Pacific* (in press). arXiv:astro-ph/9806303. https://arxiv.org/abs/astro-ph/9806303
- Astropy Collaboration. (2022). The Astropy Project: Sustaining and growing a community-oriented open-source project and the latest major release (v5.0) of the core package. *The Astrophysical Journal, 935*(2), 167. https://doi.org/10.3847/1538-4357/ac7c74

The page's own Sources section gives the full list.

## Credits

Footage frames: credited on each figure in the page (ESO, CC BY 4.0; other owners used for non-commercial scientific review). Third-party material is used for non-commercial scientific review; rights holders can ask for removal (contact: see the repository owner's GitHub profile).

## Links

- Pages: https://alanspaceaudits.github.io/dual-pole/claim-tests/Dual_Pole_Claim_Tests.html
- Folder: https://github.com/AlanSpaceAudits/dual-pole/tree/main/claim-tests

Stable anchors: rows, figures and tables carry fixed ids (listed in [`ANCHORS.json`](../ANCHORS.json)). `scripts/add_anchors.py` adds them after the page build, with the settings in `scripts/anchors_*.json`.
