# Slide data

The data behind each slide of the film, one folder per slide, in film order.

- `data.json`: the values and tables. `_about` gives the content and the sources. `_fields` defines every variable.
- `TEMPLATE.jsonc`: the same structure with a comment on every variable: meaning, unit and kind.

Kinds of value: **measured**, read from footage, an instrument or a tracking record; **source**, given in the cited source; **computed**, worked out from the other values with the stated rule; **definition**, a name, a constant or a choice.

The presenter's sheet is the digitised grid in `doris-sim/data/presenter_grid.json`. Latitude is north positive, longitude is east positive.

| Folder | Content |
|---|---|
| [`01_cameras_120E_to_120W`](01_cameras_120E_to_120W/) | Angle between Betelgeuse and Rigel from the four cameras between 120 E and 120 W. |
| [`02_orion_past_90W`](02_orion_past_90W/) | The same angle while Orion moves from 90 W to 180, next to the widening the dual-pole map gives. |
| [`03_telescope_105W_to_139W`](03_telescope_105W_to_139W/) | Two stars measured on three nights with the SDSS telescope camera while the sky point overhead was at three longitudes. |
| [`04_straight_trails_push`](04_straight_trails_push/) | The rule used to push the star trails of one photo. |
| [`05_distance_from_celestial_equator`](05_distance_from_celestial_equator/) | Distance of Betelgeuse and Rigel from the celestial equator in every frame. |
| [`06_picture_length_and_angle`](06_picture_length_and_angle/) | Length on the picture and angle in the sky for the same two stars in the same frames. |
| [`07_linked_video_paranal`](07_linked_video_paranal/) | Angles between northern and southern stars in a time-lapse from Paranal, Chile (70 W). |
| [`08_linked_video_delicate_arch`](08_linked_video_delicate_arch/) | Angles between northern and southern stars in a 360 degree panorama time-lapse from Delicate Arch, Utah (109.5 W). |
| [`09_tonga_175W`](09_tonga_175W/) | Angles between northern and southern stars in a time-lapse from Tongatapu, Tonga (175 W). |
| [`10_orion_25_hours`](10_orion_25_hours/) | Angle between Betelgeuse and Rigel over 25 hours, 12 cameras. |
| [`11_star_pair_named`](11_star_pair_named/) | The star pair, the angle and the longitudes of the camera test. |
| [`12_parallel_summary`](12_parallel_summary/) | The three measurements shown side by side. The full tables are in the folders of the three slides. |
| [`13_definition_sunk_cost`](13_definition_sunk_cost/) | The quoted definition. |
| [`14_arc_to_distance`](14_arc_to_distance/) | Degrees of star altitude as distance on the ground. |
| [`15_sun_yearly_path`](15_sun_yearly_path/) | Position of the Sun against the celestial equator through one year. |
| [`16_sun_and_orion_belt`](16_sun_and_orion_belt/) | Angle between the Sun and Orion's belt on March 21. |
| [`17_sky_results`](17_sky_results/) | Results of the sky tests, one line each. |
| [`18_one_longitude_two_places`](18_one_longitude_two_places/) | The point 0 latitude, 160 W on a globe and on the presenter's sheet. |
| [`19_tarawa_nauru_1943`](19_tarawa_nauru_1943/) | Tarawa to Nauru in the 1943 landing plans. |
| [`20_sea_cable_route`](20_sea_cable_route/) | The East Micronesia Cable System that lands at both islands. |
| [`21_sea_cable_contract`](21_sea_cable_contract/) | The cable length in the contract papers. |
| [`22_ping_from_guam`](22_ping_from_guam/) | Round-trip times from Guam and the longest distance light can cover in them. |
| [`23_flight_nauru_tarawa`](23_flight_nauru_tarawa/) | Two flights of Nauru Airlines RON23, Nauru to Tarawa. |
| [`24_gps_what_is_sent`](24_gps_what_is_sent/) | What one GPS satellite sends and what a station measures. |
| [`25_gps_raw_delays`](25_gps_raw_delays/) | Raw delays of the same satellites at both islands, same time stamp. |
| [`26_gps_four_unknowns`](26_gps_four_unknowns/) | The equation solved at each station. The drawing has no scale. |
| [`27_gps_correction_steps`](27_gps_correction_steps/) | Straight-line distance Tarawa to Nauru after each correction. |
| [`28_laser_ranging`](28_laser_ranging/) | Laser distances to satellites next to the broadcast orbit, 1 November 2026. |
| [`29_gps_upper_limit`](29_gps_upper_limit/) | Longest possible Tarawa to Nauru distance from two raw distances to one satellite. |
| [`30_station_positions_subtracted`](30_station_positions_subtracted/) | Distance from the daily positions of the two stations, 29 July 2018. |
| [`31_baseline_every_day`](31_baseline_every_day/) | Straight-line distance Tarawa to Nauru for every day with data from both stations. |
| [`32_island_flight_track`](32_island_flight_track/) | One flight of T3-AKR from Tarawa across the equator, 23 December 2026 (Tarawa time). |
| [`33_island_flights_13_days`](33_island_flights_13_days/) | Island flights of T3-AKR, 12 to 24 December 2026. |
| [`34_timetables_and_fuel`](34_timetables_and_fuel/) | Tarawa to Tabiteuea North by timetable, and the reach of a Twin Otter. |
| [`35_flights_170`](35_flights_170/) | 170 flights across the equator in the Pacific, four days. The full reports are in flights/ in this repository. |
| [`36_qf73_speed`](36_qf73_speed/) | Average speed QF73 needs on each surface. |
| [`37_australia_area`](37_australia_area/) | Area of Australia on the globe and on the presenter's sheet. |
| [`38_railway_length`](38_railway_length/) | The Trans-Australian Railway, measured and drawn on both surfaces. |
| [`39_rail_weight_math`](39_rail_weight_math/) | How far the rail goes. |
| [`40_railway_on_google_earth`](40_railway_on_google_earth/) | The track as drawn in Google Earth. |
| [`41_rail_heads_by_date`](41_rail_heads_by_date/) | Position of the two rail heads by date. |
| [`42_long_straight`](42_long_straight/) | The straight section of the track. |
| [`43_railway_by_section`](43_railway_by_section/) | Five sections by milepost. |
| [`44_first_train_1917`](44_first_train_1917/) | The guard's running sheet of 22 October 1917. |
| [`45_timetable_1961_example`](45_timetable_1961_example/) | One leg worked from the printed times. |
| [`46_timetable_1961_all_legs`](46_timetable_1961_all_legs/) | Express No. 75, all legs, Port Augusta to Kalgoorlie, 1961. |
| [`47_timetables_1951_to_1978`](47_timetables_1951_to_1978/) | The printed times behind the eight-record chart. |
| [`48_eight_records_1917_to_1978`](48_eight_records_1917_to_1978/) | Average speed on the same 257 miles in eight records. |
| [`49_sydney_broken_hill_2026`](49_sydney_broken_hill_2026/) | The Indian Pacific, Sydney to Broken Hill. |
| [`50_railways_across_australia`](50_railways_across_australia/) | Rail length next to the straight line, both ways across the country. |
| [`51_cargo_ship_pago_pago`](51_cargo_ship_pago_pago/) | NPDL California, Pago Pago to Los Angeles, November 2026. |
| [`52_ships_1943`](52_ships_1943/) | Ship movements to Tarawa, November 1943. |
| [`53_four_equidistant_places`](53_four_equidistant_places/) | Four places on a globe that are all the same distance apart. |
| [`54_flat_map_of_a_flat_surface`](54_flat_map_of_a_flat_surface/) | Example: a flat surface in metres and its flat map in centimetres. |
| [`55_eight_star_timed_pairs`](55_eight_star_timed_pairs/) | Eight pairs of cities timed with one star each, by telegraph. |
| [`56_angle_time_distance`](56_angle_time_distance/) | Detroit to Duluth, 1871: time to angle to distance. |
| [`57_pairs_on_two_surfaces`](57_pairs_on_two_surfaces/) | The eight pairs on a curved surface and on the presenter's flat sheet. |
| [`58_common_factor`](58_common_factor/) | Sheet length divided by globe length for the eight pairs. |
| [`59_peeling_half_a_globe`](59_peeling_half_a_globe/) | Pole to equator arc and equator length on the globe and on a flat circle. |
| [`60_ground_under_one_star_hour`](60_ground_under_one_star_hour/) | Ground under one star hour (15 degrees) of sky at each latitude. |
| [`61_hypotheses`](61_hypotheses/) | The claim tested in each numbered test, as H1 and H0. Each test tries to falsify H0. |
