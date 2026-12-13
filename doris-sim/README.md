**Launch:** [Pacific Distance Measurements Simulator](https://alanspaceaudits.github.io/dual-pole/doris-sim/Pacific_Distance_Measurements_Simulator.html)  

# Pacific distance measurements simulator (DORIS pass simulator)

An interactive page built on one day of Sentinel-6A DORIS data (1 December 2026, 57 beacons). It plays the passes over the globe, a flat disc, the dual-pole projection and the presenter's map, and gives the speed each map needs for each measured segment between beacons. Other tabs show laser ranging, pings, flights, flown ADS-B tracks, ground pressure records and the raw RINEX DORIS file. URL options: `#p=globe|disc|dualpole|presenter`, `&t=<seconds of day UTC>`.

## How it was built

See `scripts/BUILD_NOTES.txt`. Order: `digitise_rings.py`, `digitise_meridians.py`, `build_presenter_grid.py`, `prep_doris.py`, `prep_gpsdop.py`, `prep_public.py`, `build_page.py` (with `app.js`, `app_live.js`, `app_public.js`, `style.css`). This copy keeps the data files beside the page (`data/*.js`, `img/`) so that no file is over 50 MB.

Paths in the scripts: `DOSSIER/` stands for the working folder the pages were built in, `TESTDATA/` for its parent, `WORK/` for a scratch folder and `TOOLS/` for other local tools. Set these before you run a script.

## Files

- `data/rawfiles.js`: the primary files the page shows (gzip, base64), each with its source URL, access date and licence. Network addresses in ping records and saved web pages are replaced by "[address removed]"; ping record files are named `gp_target_NN.json`; contact paths in third-party records are removed.
- `data/raw_rinex.js`: the whole RINEX DORIS file of the day.

## Data sources

- International DORIS Service. (2026). *Sentinel-6A RINEX DORIS data, 1 December 2026* [Data set]. ftp://doris.ign.fr/pub/doris/data/s6a/ (accessed 3 December 2026)
- CelesTrak. (2026). *Sentinel-6A element set, NORAD 46984* (accessed 3 December 2026). https://celestrak.org
- International Laser Ranging Service. (2026). *Sentinel-6A normal points, 23 November to 2 December 2026* [Data set]. https://ilrs.gsfc.nasa.gov
- Globalping. (2026). *Measurements API (ping)* [Data set]. https://globalping.io
- OurAirports. (2026). *airports.csv* [Data set]. Public domain. https://davidmegginson.github.io/ourairports-data/airports.csv

The page's own Sources section gives the full list.

## Credits

Saved web pages and third-party records are embedded for non-commercial scientific review, each with its source URL. Third-party material is used for non-commercial scientific review; rights holders can ask for removal (contact: see the repository owner's GitHub profile).

## Links

- Pages: https://alanspaceaudits.github.io/dual-pole/doris-sim/Pacific_Distance_Measurements_Simulator.html
- Folder: https://github.com/AlanSpaceAudits/dual-pole/tree/main/doris-sim

Stable anchors: rows, figures and tables carry fixed ids (listed in [`ANCHORS.json`](../ANCHORS.json)). `scripts/add_anchors.py` adds them after the page build, with the settings in `scripts/anchors_*.json`.
