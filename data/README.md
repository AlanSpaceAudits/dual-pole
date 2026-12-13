# Data

Every data set used by the pages in this repository: what it is, where it comes from, when it was accessed, and where it is kept. Small and derived data sit in the folder of the page that uses them. Large raw downloads are GitHub release assets (tag `data-v1`):
`https://github.com/AlanSpaceAudits/dual-pole/releases/download/data-v1/<name>`. Unpack with `zstd -d <name> -c | tar -xf -`. Sizes and SHA-256 sums are in the release notes.

| Data set | Source (URL) | Accessed | Where |
|---|---|---|---|
| SDSS DR17 raw idR drift-scan frames, runs 94, 125, 1755, 3360, 3384; asTrans astrometry | https://data.sdss.org/sas/dr17/ | 11 December 2026 | release asset `sdss-stripe82-raw-frames.tar.zst` (569 MB); file list `sdss-stripe82/data/raw_download_list.txt` |
| SDSS Stripe 82 star measurements (derived) | this repository, `sdss-stripe82/scripts/` | built 11 December 2026 | `sdss-stripe82/data/` |
| Nevada Geodetic Laboratory IGS20 daily positions, KIRI and NAUR (txyz2) | https://geodesy.unr.edu | 11 December 2026 | `tarawa-nauru/data/KIRI.txyz2`, `NAUR.txyz2`; baseline `tarawa-nauru/data/gnss_baseline.csv` |
| Geoscience Australia GNSS archive, daily RINEX 3.04 (30 s), 1 November 2026: KIRI, NAUR and broadcast navigation | https://data.gnss.ga.gov.au | December 2026 | release asset `tarawa-nauru-rinex.tar.zst` (35 MB) |
| Geoscience Australia GNSS archive, daily RINEX of 21 Pacific stations, 1 November 2026 (as used by the pair explorer, reduced to JSON) | https://data.gnss.ga.gov.au | December 2026 | `pair-explorer/data/gnss.json`, `rinex.json`, `passes.json` |
| BSRN Nauru radiation, June 2003 | https://doi.org/10.1594/PANGAEA.806845 | 11 December 2026 | `tarawa-nauru/data/bsrn_NAU_2003-06_PANGAEA.806845.txt` |
| Globalping mtr and ping measurements to Tarawa and Nauru hosts (addresses removed) | https://globalping.io | 11 December 2026 | `tarawa-nauru/data/traces/`; ping records inside `doris-sim/data/rawfiles.js` |
| adsb.lol daily archive extracts (Nauru Airlines and polar flights) | https://github.com/adsblol/globe_history_2026 (ODbL 1.0) | 3 to 13 December 2026 | `tarawa-nauru/data/adsb/`; `doris-sim/data/rawfiles.js`; release asset `followup-raw.tar.zst` |
| Sentinel-6A RINEX DORIS data, 1 December 2026; IDS site list; element set | ftp://doris.ign.fr/pub/doris/data/s6a/ ; https://celestrak.org | 3 December 2026 | `doris-sim/data/raw_rinex.js`, `doris_data.js`; `pair-explorer/data/doris.json` |
| ILRS normal points (CRD v2), 20 satellites, 1 to 10 December 2026; Sentinel-6A normal points from 23 November; ILRS site logs | ftp://edc.dgfi.tum.de/pub/slr/ ; https://ilrs.gsfc.nasa.gov | 11 December 2026 | derived `claim-tests/data/slr.json`, `slr_passes.csv`; raw in release asset `claim-tests-raw.tar.zst` |
| NOAA SURFRAD 1-minute irradiance, Fort Peck and Bondville, 2021 to 2025 | https://gml.noaa.gov/grad/surfrad/ | December 2026 | derived `claim-tests/data/sun.json`; raw in release asset `claim-tests-raw.tar.zst` |
| INTERMAGNET one-minute magnetic data, 22 observatories (IAGA-2002), via BGS GIN | https://imag-data.bgs.ac.uk/GIN_V1/ | 11 to 13 December 2026 | `magnetic-globe/data/raw/`, derived `claim-tests/data/compass.json`, `magnetic-globe/magnetic_field_globe_data.json`; raw also in `claim-tests-raw.tar.zst` |
| IGRF-14 coefficients (igrf14coeffs.txt) | https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt | 13 December 2026 | model values in `magnetic-globe/data/model.json` |
| Star Trails app runs of 169 footage (results, layouts, sphere renders) | Star Trails app v0.2.7, https://github.com/AlanSpaceAudits/star-trails | December 2026 | `claim-tests/figs/`, `claim-tests/data/hemisphere_split/`, and the gallery |
| BSRN monthly files (Alice Springs, Cocos Island, Darwin, De Aar, Tamanrasset), July to December 2018 | PANGAEA, one DOI per file (listed in `australia-africa/data/README.txt`) | 11 December 2026 | release asset `australia-africa-raw.tar.zst` (151 MB) |
| NGL daily positions, IGS and GA RINEX of 1 November 2026 for Australia and Africa | https://geodesy.unr.edu ; https://igs.bkg.bund.de ; https://data.gnss.ga.gov.au | 11 December 2026 | release asset `australia-africa-raw.tar.zst`; derived `australia-africa/data/` |
| VLBI sessions AUM017 and RV141 (vgosDB, schedules, station logs, reports) | Paris Observatory IVS data centre, https://ivsopar.obspm.fr | 12 December 2026 | release asset `australia-africa-raw.tar.zst`; extracted `australia-africa/data/vlbi_obs_aum017_rv141.csv` |
| IVS OPAR solution opa2026c, baseline and station time series | https://ivsopar.obspm.fr/baselines/ ; https://ivsopar.obspm.fr/stations/ | 11 December 2026 | `australia-africa/data/opar/` |
| Natural Earth land and country outlines (1:10m, 1:110m) | https://www.naturalearthdata.com (public domain) | December 2026 | embedded in the pages; `pair-explorer/data/land.json`; raw in release assets |
| OurAirports airports.csv | https://davidmegginson.github.io/ourairports-data/airports.csv (public domain) | 2 December 2026 | `doris-sim/data/rawfiles.js`; release asset `followup-raw.tar.zst` |
| Follow-up review raw downloads (Nominatim lookups, adsb.lol extracts, saved flight-record pages, NGL tenv3 and steps file) | listed in the review's references | 2 to 13 December 2026 | release asset `followup-raw.tar.zst` (59 MB); derived data in `papers/` |
| adsb.lol daily archives 29 November to 2 December 2026: 170 flights across the equator in the Pacific (trace files with tar member, offset and sha256) | https://github.com/adsblol/globe_history_2026 (ODbL 1.0) | December 2026 | `flights/data/raw/`; derived `flights/flights_adsb_data.json` |
| Yale Bright Star Catalogue (5th rev. ed.) matches and Stellarium places for Maunakea star-trail frames | Hoffleit & Warren (1991); Stellarium | December 2026 | `starid/starid.json` |

## Notes

- In saved web pages, ping and traceroute records, network addresses are replaced by "[address removed]" and contact email addresses by "[email removed]". Host names, hop numbers, ASNs and timings are kept. Other files are as downloaded.
- Each page folder has its own README with the build order of its scripts.
- Access dates and per-file URLs for the Australia and Africa data: `australia-africa/data/README.txt`; for the SDSS frames: `sdss-stripe82/data/raw_download_list.txt`; for Tarawa and Nauru: `tarawa-nauru/data/accessed.txt`.
