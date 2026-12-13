**Launch:** [SDSS Stripe 82 Parallel Trails Test](https://alanspaceaudits.github.io/dual-pole/sdss-stripe82/SDSS_Stripe82_Parallel_Trails_Test.html)  

# SDSS Stripe 82: drift-scan test of parallel star trails at the celestial equator

The page measures stars in 162 raw drift-scan frames of SDSS Stripe 82 (five nights, 1998 to 2002, declination -1.27° to +1.27°). It measures star shape (elongation), the column of each star in five filters, and the crossing time north and south of the celestial equator. It sets the results against two divergence models: the presenter's sheet and a drifting-sky rule (0.25° per degree turned).

## How it was built

1. `scripts/download.py`: raw idR frames and asTrans files from the SDSS DR17 Science Archive Server.
2. `scripts/measure.py`: star detection and shape, positions in each filter.
3. `scripts/analyze.py`: rates, elongation against declination, cross-scan drift, model predictions.
4. `scripts/figs.py`: figures in `figs/`.
5. `scripts/render_videos.py`: the two 1080p videos and the loops in `video/`.
6. `scripts/build_page.py`: the page.

Paths in the scripts: `DOSSIER/` stands for the working folder the pages were built in, `TESTDATA/` for its parent, `WORK/` for a scratch folder and `TOOLS/` for other local tools. Set these before you run a script.

## Files

- `video/SDSS_Stripe82_Drift_Scan_Raw_Data.mp4` (77 s, 1080p): time-lapse from the raw strip.
- `video/SDSS_Stripe82_If_Dual_Pole_Were_True.mp4` (86 s, 1080p): the same stars moved by the two divergence models.
- `video/*_loop.mp4`, `video/*_poster.jpg`: short loops shown in the page.
- `figs/`: page figures; `figs/site/`: photos of the telescope, camera and site, with licences in `figs/site/README.txt`.
- `data/`: derived tables (`stars.csv`, `stars_pos.csv`, `point_r.csv`, `matches.csv`, `results.json`); `data/raw_download_list.txt`: every raw file and its URL.
- Raw frames: release asset `sdss-stripe82-raw-frames.tar.zst` ([download](https://github.com/AlanSpaceAudits/dual-pole/releases/download/data-v1/sdss-stripe82-raw-frames.tar.zst)).

## Data sources

- Abdurro'uf, et al. (2022). The seventeenth data release of the Sloan Digital Sky Surveys: Complete release of MaNGA, MaStar, and APOGEE-2 data. *The Astrophysical Journal Supplement Series, 259*, 35. https://doi.org/10.3847/1538-4365/ac4414
- Sloan Digital Sky Survey. (2021). *SDSS DR17 Science Archive Server* [Data set]: photo/data (idR raw frames) and photo/redux/301 (asTrans). https://data.sdss.org/sas/dr17/ (accessed 11 December 2026)
- Gunn, J. E., Carr, M., Rockosi, C., Sekiguchi, M., et al. (1998). The Sloan Digital Sky Survey photometric camera. *The Astronomical Journal, 116*, 3040-3081. arXiv:astro-ph/9809085
- Gunn, J. E., Siegmund, W. A., Mannery, E. J., Owen, R. E., et al. (2006). The 2.5 m telescope of the Sloan Digital Sky Survey. *The Astronomical Journal, 131*, 2332-2359. arXiv:astro-ph/0602326

The page's own Sources section gives the full list.

## Credits

Images and frames: Sloan Digital Sky Survey (SDSS DR17), CC BY 4.0. Site photos: see `figs/site/README.txt`. Third-party material is used for non-commercial scientific review; rights holders can ask for removal (contact: see the repository owner's GitHub profile).

## Links

- Pages: https://alanspaceaudits.github.io/dual-pole/sdss-stripe82/SDSS_Stripe82_Parallel_Trails_Test.html
- Folder: https://github.com/AlanSpaceAudits/dual-pole/tree/main/sdss-stripe82

Stable anchors: rows, figures and tables carry fixed ids (listed in [`ANCHORS.json`](../ANCHORS.json)). `scripts/add_anchors.py` adds them after the page build, with the settings in `scripts/anchors_*.json`.
