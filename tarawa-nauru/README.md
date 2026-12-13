**Launch:** [Tarawa to Nauru Measured Distance](https://alanspaceaudits.github.io/dual-pole/tarawa-nauru/Tarawa_Nauru_Measured_Distance.html)  

# Tarawa to Nauru: measured distance

The page measures the ground distance between the GNSS stations KIRI (Betio, Tarawa) and NAUR (Yaren, Nauru) in several ways: 6,350 daily positions (Nevada Geodetic Laboratory), raw RINEX pseudoranges and Doppler of 1 November 2026, Doppler zero crossings, measured local solar noon at Nauru (BSRN), flights, cables, and ping bounds from a probe in Guam. Section 2c holds an in-page GNSS simulator (`scripts/gnss_sim.js`). The results are set against the distance on the presenter's sheet.

## How it was built

Scripts run in number order: `01_gnss_baseline.py` (NGL daily positions), `02_traceroutes.py` (Globalping mtr), `03_adsb_nauru_airlines.py`, `04_nauru_solar_noon.py` and `04b_nauru_noon_envelope.py` (BSRN), `05_gnss_raw_spp.py` (single-point positions from raw RINEX), `06_sats_transits.py`, `07_figs.py`, `09_gnss_doppler_sim.py`, `10_gnss_sections.py`, `11_explorer_values.py`, then `08_build_page.py` (the page).

Paths in the scripts: `DOSSIER/` stands for the working folder the pages were built in, `TESTDATA/` for its parent, `WORK/` for a scratch folder and `TOOLS/` for other local tools. Set these before you run a script.

## Files

- `tarawa_nauru_everything.kml`: stations, segments and bounds for Google Earth.
- `figs/`: figures, station photos from the Geoscience Australia survey reports (CC BY 4.0), page screenshots.
- `data/`: NGL time series (`KIRI.txyz2`, `NAUR.txyz2`), the derived baseline, BSRN Nauru record, Globalping traces (`data/traces/`), ADS-B extracts, derived JSON.
- Raw RINEX of 1 November 2026: release asset `tarawa-nauru-rinex.tar.zst` ([download](https://github.com/AlanSpaceAudits/dual-pole/releases/download/data-v1/tarawa-nauru-rinex.tar.zst)).
- Network addresses in the traceroute and ping records are replaced by "[address removed]"; host names, hop numbers, ASNs and round-trip times are kept. The trace files are named by target network.

## Data sources

- Blewitt, G., Hammond, W. C., & Kreemer, C. (2018). Harnessing the GPS data explosion for interdisciplinary science. *Eos, 99*. https://doi.org/10.1029/2018EO104623 (Nevada Geodetic Laboratory IGS20 time series, accessed 11 December 2026)
- Geoscience Australia. (2026). *GNSS data archive: KIRI and NAUR daily RINEX, 1 November 2026* [Data set]. https://data.gnss.ga.gov.au
- Lal, A., Rattan, V., Kalouniviti, M., Begg, Z., Brown, N. J., & Thomas, B. R. (2022). *Pacific Sea Level and Geodetic Monitoring Project: Levelling & GNSS monitoring survey report, Tarawa, Kiribati, December 2019* (Record 2022/24). Geoscience Australia. https://d28rz98at9flks.cloudfront.net/146976/146976_00_0.pdf
- Lal, A., Rattan, V., Kalouniviti, M., Begg, Z., Brown, N. J., & Thomas, B. R. (2023). *Pacific Sea Level and Geodetic Monitoring Project: Levelling & GNSS monitoring survey report, Yaren, Nauru, October 2019* (Record 2023/21). Geoscience Australia. https://d28rz98at9flks.cloudfront.net/148872/148872_00_0.pdf
- Long, C. (2013). *Basic measurements of radiation at station Nauru Island (2003-06)* [Data set]. PANGAEA. https://doi.org/10.1594/PANGAEA.806845
- Globalping. (2026). *Measurements API (mtr and ping)* [Data set]. https://globalping.io
- adsb.lol. (2026). *globe_history_2026, 1 December 2026* [Data set]. GitHub. https://github.com/adsblol/globe_history_2026 (ODbL 1.0)

The page's own Sources section gives the full list.

## Credits

Station photos: Geoscience Australia survey reports (Lal et al., 2022, 2023), CC BY 4.0. Third-party material is used for non-commercial scientific review; rights holders can ask for removal (contact: see the repository owner's GitHub profile).

## Links

- Pages: https://alanspaceaudits.github.io/dual-pole/tarawa-nauru/Tarawa_Nauru_Measured_Distance.html
- Folder: https://github.com/AlanSpaceAudits/dual-pole/tree/main/tarawa-nauru

Stable anchors: rows, figures and tables carry fixed ids (listed in [`ANCHORS.json`](../ANCHORS.json)). `scripts/add_anchors.py` adds them after the page build, with the settings in `scripts/anchors_*.json`.
