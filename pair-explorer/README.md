**Launch:** [Pacific Pair Evidence Explorer](https://alanspaceaudits.github.io/dual-pole/pair-explorer/Pacific_Pair_Evidence_Explorer.html)  

# Pacific pair evidence explorer

An interactive page. Pick two Pacific places and see the evidence for the distance between them: GPS signals recorded at both stations (raw RINEX, 1 November 2026, 21 stations), Sentinel-6A DORIS passes, the survey distance, pings and routes, cables and flights. Each value is drawn on the globe, a flat disc, the dual-pole projection and the presenter's map. The Doppler view shows Doppler Kit renders of the raw Doppler. URL hash: `#pair=KIRI-NAUR` selects a pair; `#station-KIRI` selects a station as place A.

## How it was built

Scripts run in number order: `01_gnss_prep.py`, `02_land.py` (Natural Earth land), `03_evidence.py`, `06_rinex.py`, `07_dopplerkit.py`, `08_featured.py`, `09_passes.py`, `10_doppler_baseline.py`, `11_rangechange.py`, then `04_build.py` (the page, with `app.js` and `style.css`). `05_shots.sh` makes the screenshots in `shots/`.

Paths in the scripts: `DOSSIER/` stands for the working folder the pages were built in, `TESTDATA/` for its parent, `WORK/` for a scratch folder and `TOOLS/` for other local tools. Set these before you run a script.

## Files

- `data/`: the JSON the page embeds (GNSS solutions, passes, DORIS, evidence records, land).
- `shots/`: screenshots of the page used in the review papers.
- Network addresses in the ping records are replaced by "[address removed]".

## Data sources

- Geoscience Australia. (2026). *GNSS data archive: daily RINEX of 21 Pacific stations, 1 November 2026, and broadcast navigation* [Data set]. https://data.gnss.ga.gov.au
- International DORIS Service. (2026). *Sentinel-6A RINEX DORIS data, 1 December 2026* [Data set]. IGN data centre.
- Natural Earth. (2026). *1:10m physical vectors: land* [Data set]. https://www.naturalearthdata.com
- Globalping. (2026). *Measurements API (mtr and ping)* [Data set]. https://globalping.io
- TeleGeography. (2026). *Submarine cable map*. https://www.submarinecablemap.com

The page's own Sources section gives the full list.

## Credits

Land outlines: Natural Earth (public domain). Third-party material is used for non-commercial scientific review; rights holders can ask for removal (contact: see the repository owner's GitHub profile).

## Links

- Pages: https://alanspaceaudits.github.io/dual-pole/pair-explorer/Pacific_Pair_Evidence_Explorer.html
- Folder: https://github.com/AlanSpaceAudits/dual-pole/tree/main/pair-explorer

Stable anchors: rows, figures and tables carry fixed ids (listed in [`ANCHORS.json`](../ANCHORS.json)). `scripts/add_anchors.py` adds them after the page build, with the settings in `scripts/anchors_*.json`.
