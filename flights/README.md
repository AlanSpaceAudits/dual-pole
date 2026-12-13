**Launch:** https://alanspaceaudits.github.io/dual-pole/flights/Pacific_Equator_Flights_ADSB.html

# Pacific equator flights (ADS-B)

## What it is

An interactive page and a data package for claim 3 of the follow-up review (*Dual-pole model: Follow-up claim tests*). The data are 170 flown flights from 29 November to 2 December 2026. Each flight has its two airports on opposite sides of the equator. Its fixes (gaps joined by a great circle) cross the equator between 90° E and 90° W. 162 of the flights also cross the 180° line.

For each flight the page and the JSON give these values:

- every airborne ADS-B fix as stored in the adsb.lol archive (measured)
- the airborne time, and the mean, cruise median and maximum broadcast ground speed (measured)
- the WGS84 geodesic between the airports and the speed it needs over the airborne time (computed, globe)
- the straight line between the same airports on the presenter's sheet, `proj(lat, lon)`, and the speed it needs (computed, sheet)
- the ratio of each needed speed to the broadcast cruise ground speed

The page has these views:

- **Flights**: a table of the 170 flights that you can sort and filter (route, date, sheet/GS ratio, callsign). Click a flight to see its track on an orthographic globe and on the presenter's sheet. The views show the equator, the 180° line and the equator band from 90° E to 90° W.
- **Playback**: a slider moves the aircraft along its fix times on both views.
- **Speed panel**: the broadcast ground speed, and the fix-to-fix speeds on the globe and on the sheet.
- **Raw-data panel**: the archive records of the flight, with the tar member, the byte offset and the sha256.
- **Other tabs**: route summary, claim 3 with H₁, H₀, conditions and outcome, "How this was computed", and data sources with screenshots, downloads and the steps to reproduce.

Deep links:

- `#flight-<callsign>-<yyyymmdd>` opens a flight, for example `#flight-ANZ10-20261129`.
- `#route-<ORIG>-<DEST>` opens a route, for example `#route-AKL-HNL`.
- `#tab-claim`, `#tab-how` and `#tab-sources` open those tabs.

## Files

| Path | Content |
|---|---|
| `Pacific_Equator_Flights_ADSB.html` | The page. One self-contained file: data, land outlines, sheet grid and screenshots are inline, with no network access. |
| `flights_adsb_data.json` | The data, self-describing: `_about`, `_fields`, `_fix_columns`, `_sources`, `_reproduce`, `routes`, `flights` (every fix). The page embeds the same bytes. |
| `data/raw/<day>/trace_full_<hex>.json.gz` | The 170 adsb.lol archive records used (8.9 MB in total). Each file has the same bytes as its tar member in the daily release. |
| `data/flights_adsb_raw.tar` | The same 170 files in one tar. |
| `data/archive_members.json` | For each record: tar member name, byte offset in the joined tar, size and sha256. Also the sha256 of each downloaded release part. |
| `data/archive_release_assets.json` | What GitHub publishes for the four releases: asset names, sizes, sha256 digests and URLs. |
| `data/airports_used.csv` | The OurAirports `airports.csv` lines used, unchanged. |
| `data/land.json` | Natural Earth 1:10m land outlines with names (admin-0 countries, minor islands, geography regions), built by `scripts/build_land.py`. |
| `data/borders.json` | Natural Earth 1:10m country boundary lines on land (`ne_10m_admin_0_boundary_lines_land` 5.1.0), simplified to 0.02° by `scripts/build_borders.py`. |
| `shots/` | Screenshots of the source pages and of the raw records that the page shows (`shots/web/` has the original captures). |

## How it was built

1. `scripts/stream_filter.py` read each daily release of adsb.lol `globe_history_2026` as one tar stream (parts `.aa` and `.ab` joined) and kept the Pacific records unchanged. `scripts/run_days.sh` is the download loop.
2. The follow-up script `c3_flights.py` (`papers/followup/scripts/`) selected the 170 flights and wrote `c3_flights.json`.
3. `scripts/verify_archive.py` streamed the four releases again on 13 December 2026. The sha256 of each part is the same as the digest that GitHub publishes. The sha256 of each of the 170 records in the tar is the same as the sha256 of the file in `data/raw/`.
4. `scripts/fetch_release_meta.py` saved the GitHub release metadata.
5. `scripts/build_data.py` rebuilds each flight from its raw record with the same flight split as `c3_flights.py`. It checks every summary number against `c3_flights.json`, then computes the fix-to-fix values and writes the JSON, the raw copies and the tar.
6. `scripts/shots_sources.sh` takes the source page screenshots (headless Chromium, not signed in). `scripts/build_page.py` makes the raw-record views and the page. `scripts/shots_page.sh` takes screenshots of the page views for checks.

Run order:

```
python3 -I scripts/fetch_release_meta.py
python3 -I scripts/verify_archive.py <YYYY-MM-DD> hexes.json out.json   # one run for each day; merge into data/archive_members.json
python3 -I scripts/build_data.py
sh scripts/shots_sources.sh
python3 -I scripts/build_land.py <folder with the Natural Earth GeoJSON files>
python3 -I scripts/build_borders.py ne_10m_admin_0_boundary_lines_land.zip
python3 -I scripts/build_page.py
```

Libraries: pyproj (WGS84 geodesic, Karney 2013), NumPy, Pillow. The presenter's sheet projection is `doris_sim/scripts/presenter_proj.py` with `doris_sim/data/presenter_grid.json`. The land outlines are from Natural Earth 1:10m, through the pair explorer's `land.json`.

## Reproduce from the archive

```
D=2026.11.29
B=https://github.com/adsblol/globe_history_2026/releases/download/v$D-planes-readsb-prod-0/v$D-planes-readsb-prod-0.tar
curl -LO $B.aa; curl -LO $B.ab; sha256sum v$D-planes-readsb-prod-0.tar.a?     # compare with data/archive_release_assets.json
cat v$D-planes-readsb-prod-0.tar.aa v$D-planes-readsb-prod-0.tar.ab | tar -xf - ./traces/d1/trace_full_c820d1.json
sha256sum traces/d1/trace_full_c820d1.json                                       # equals data/raw/2026-11-29/trace_full_c820d1.json.gz
```

## Sources

- adsb.lol. (2026). *globe_history_2026: daily readsb archives, 29 November to 2 December 2026* [Data set]. GitHub. ODbL 1.0. https://github.com/adsblol/globe_history_2026
- OurAirports. (2026). *airports.csv* [Data set]. Public domain. https://davidmegginson.github.io/ourairports-data/airports.csv (accessed 2 December 2026)
- Karney, C. F. F. (2013). Algorithms for geodesics. *Journal of Geodesy, 87*(1), 43–55. https://doi.org/10.1007/s00190-012-0578-z
- pyproj contributors. (2026). *pyproj* (Version 3.8.0) [Computer software]. https://pyproj4.github.io/pyproj/
- National Imagery and Mapping Agency. (2000). *Department of Defense World Geodetic System 1984: Its definition and relationships with local geodetic systems* (NIMA TR8350.2, 3rd ed., amendment 1). https://earth-info.nga.mil/
- Aether Cosmology Research Group. (2026). *A measurement review of the dual-pole flat Earth model's key claims* [Review, 11 December 2026], section 1.4. https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Review.pdf
- Aether Cosmology Research Group. (2026). *Dual-pole model: Follow-up claim tests* [Review], claim 3. https://alanspaceaudits.github.io/dual-pole/papers/Dual_Pole_Claims_Followup.pdf
- New Perspective. (2026, December 13). *Dual Pole Friday Night: "Model" Misinterpretations, Nuh-uhs/Hate, Star Trails, Distances & Pac Man* [Video]. YouTube. https://www.youtube.com/watch?v=foIN7Sh8Lvc

ADS-B data: adsb.lol, Open Database License 1.0. Land: Made with Natural Earth.
