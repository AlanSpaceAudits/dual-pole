**Launch:** [Australia and Africa Size Test](https://alanspaceaudits.github.io/dual-pole/australia-africa/Australia_Africa_Size_Test.html)  
**Launch:** [VLBI Delays and Horizon Test](https://alanspaceaudits.github.io/dual-pole/australia-africa/VLBI_Delays_and_Horizon_Test.html)  

# Australia and Africa: size test and VLBI test

Two pages. The size test sets the presenter's statements on Australia and Africa (a fixed distance multiple k on his map; measurements work out except in the anomalous areas) against areas, GNSS baselines, the Sun's timing, DORIS and laser speeds, survey angle excess, and VLBI lengths. The VLBI page fits baselines from raw VLBI delays (sessions AUM017 and RV141, 7 July 2020), compares them with the published solution, and finds where VLBI and GNSS signals stop at the horizon.

## How it was built

Scripts in number order: `01_fetch.py`, `02_areas.py`, `03_drawn.py`, `04_fetch_bsrn.py`, `05_gnss_widths.py`, `06_sun.py`, `07_doris.py`, `08_excess.py`, `09_build_page.py` (size test page), `10_kml.py`, `11_vlbi_north.py`, `12_vlbi_extract.py`, `13_vlbi_fit.py`, `14_gnss_horizon.py`, `15_slr_elev.py`, `16_vlbi_horizon_figs.py`, `17_build_vlbi_page.py` (VLBI page). `common.py` holds shared code.

Paths in the scripts: `DOSSIER/` stands for the working folder the pages were built in, `TESTDATA/` for its parent, `WORK/` for a scratch folder and `TOOLS/` for other local tools. Set these before you run a script.

## Files

- `australia_africa_stations_triangles.kml`, `vlbi_stations.kml`: Google Earth files.
- `data/`: derived JSON and CSV for tests 1 to 9; `data/README.txt`: every raw file with its URL and access date; `data/published_README.txt`: the published sources used; `data/opar/`: IVS OPAR solution opa2026c (baselines and stations).
- Published papers and saved web pages: [`../sources/`](../sources/).
- Raw downloads (BSRN, NGL, RINEX, VLBI sessions, Natural Earth): release asset `australia-africa-raw.tar.zst` ([download](https://github.com/AlanSpaceAudits/dual-pole/releases/download/data-v1/australia-africa-raw.tar.zst)).

## Data sources

- Lovell, J. E. J., McCallum, J. N., Reid, P. B., et al. (2013). The AuScope geodetic VLBI array. *Journal of Geodesy, 87*, 527-538. https://doi.org/10.1007/s00190-013-0626-2
- Paris Observatory Geodetic VLBI Center. (2026). *IVS OPAR solution opa2026c: baseline and station time series* [Data set]. https://ivsopar.obspm.fr (accessed 11 December 2026)
- Intergovernmental Committee on Surveying and Mapping. (2021). *Geocentric Datum of Australia 2020 technical manual* (Version 1.7).
- Gill, D. (1906). On the origin and progress of geodetic survey in South Africa, and of the African arc of meridian. In *Report of the 75th Meeting of the British Association for the Advancement of Science, South Africa, 1905* (pp. 228-248).
- Blewitt, G., Hammond, W. C., & Kreemer, C. (2018). Harnessing the GPS data explosion for interdisciplinary science. *Eos, 99*. https://doi.org/10.1029/2018EO104623
- Driemel, A., Augustine, J., Behrens, K., Colle, S., Cox, C., Cuevas-Agulló, E., et al. (2018). Baseline Surface Radiation Network (BSRN): Structure and data description (1992-2017). *Earth System Science Data, 10*, 1491-1501. https://doi.org/10.5194/essd-10-1491-2018
- Natural Earth. (2026). *1:10m cultural vectors: Admin 0, countries* [Data set]. https://www.naturalearthdata.com

The page's own Sources section gives the full list.

## Links

- Pages: https://alanspaceaudits.github.io/dual-pole/australia-africa/Australia_Africa_Size_Test.html
- Pages: https://alanspaceaudits.github.io/dual-pole/australia-africa/VLBI_Delays_and_Horizon_Test.html
- Folder: https://github.com/AlanSpaceAudits/dual-pole/tree/main/australia-africa

Stable anchors: rows, figures and tables carry fixed ids (listed in [`ANCHORS.json`](../ANCHORS.json)). `scripts/add_anchors.py` adds them after the page build, with the settings in `scripts/anchors_*.json`.
