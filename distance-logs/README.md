# Distance logs

Logged sea passages and one airline flight across the equator in the Pacific, with the distance and mean speed on the globe and on the presenter's sheet.

- `data.json`: values, sources and the definition of every variable.
- `TEMPLATE.jsonc`: the same structure with a comment on every variable.
- Two more passages are in `../slide-data/51_cargo_ship_pago_pago` (2026) and `../slide-data/52_ships_1943`.
- All 170 flights: `../flights/flights_adsb_data.json`.

| Vessel | From | To | Time (h) | Recorded (nmi) | Globe (nmi) | Sheet (nmi) | Globe (kt) | Sheet (kt) |
|---|---|---|---|---|---|---|---|---|
| U.S. Atlantic Fleet (16 battleships) | Honolulu | Auckland | 408 | 3870 | 3,820 | 18,354 | 9.4 | 45.0 |
| Hokule'a (sailing canoe) | Honolua Bay, Maui | Mataiva | 744 |  | 2,205 | 19,624 | 3.0 | 26.4 |
| Magnitude 80 (racing yacht) | Los Angeles (harbour) | Pointe Venus, Tahiti | 274.22 | 3571 | 3,557 | 18,161 | 13.0 | 66.2 |

AAL73, Los Angeles to Sydney:

| Date (UTC) | Airborne (min) | Globe (km) | Sheet (km) | Globe (km/h) | Sheet (km/h) |
|---|---|---|---|---|---|
| 2026-11-29 | 871.8 | 12061 | 32686 | 830 | 2250 |
| 2026-11-30 | 897.3 | 12061 | 32686 | 806 | 2186 |
| 2026-12-01 | 861.9 | 12061 | 32686 | 840 | 2275 |
| 2026-12-02 | 847.3 | 12061 | 32686 | 854 | 2315 |

Globe: shortest path on a sphere. Sheet: straight line on the presenter's sheet at its own scale. Speeds are means over the whole trip.

## Sources

1. Naval History and Heritage Command. Itinerary of the Great White Fleet. https://www.history.navy.mil/research/histories/ship-histories/the-great-white-fleet/itinerary-of-the-great-white-fleet.html
2. Finney, B. 1976: Hawai'i to Tahiti and back. Polynesian Voyaging Society. https://archive.hokulea.com/holokai/1976/ben_finney.html
3. Transpacific Yacht Club. (2008). Tahiti Race wrap-up. https://transpacyc.com/news/article/tahiti-race-wrap-up
4. adsb.lol. (2026). globe_history_2026: daily readsb archives, 29 November to 2 December 2026 (ODbL 1.0). https://github.com/adsblol/globe_history_2026
5. The presenter's sheet, digitised: doris-sim/data/presenter_grid.json in this repository.
