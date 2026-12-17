# Can an extra observation recover a missed swing?

[Explore the 45 rules and four pressure traces](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.8.0/Recovery.html) · [Data and reproduction](DATA.md#pressure-and-gauge-recovery--v080) · [All primary outcomes](../results/recovery_counts.csv) · [All follow-ups](../results/shore_counts.csv)

**Keep the [v0.7 watch schedule](CROSSING.md) as the reference.** No rule reached a new start without adding false messages. The original pressure-plus-water test gave two new detections for 236 false messages. The most promising follow-up paired a four-airport pressure track with a separate large pressure change, independent of the Wisconsin water level. It recovered four starts at the cost of **22 extra false messages**, or 5.5 per new detection.

This last rule is exploratory. Its 2,728 false messages narrowly beat the older regional count of 2,730, with a margin that vanished at Holland and in the recent period. The observational record has already informed several research choices. A genuinely new test would need to log receipt times and outcomes prospectively.

## The starting point

The evaluation covers 190,542 eligible harbor-hours and 223 starts at Ludington and Holland. An [hourly flag](METHODS.md) is credited if a qualifying swing begins 30 to under 90 minutes later. A watch can cover up to three consecutive windows. The 63 hourly misses include **eight starts with a prior successful watch**. That leaves 55 without either kind of notice. The primary test asks whether we can reach those 55.

| Same evaluation hours | Hourly hits | Hits ≥60 min | False hours | Starts reached by a message | False messages |
|---|---:|---:|---:|---:|---:|
| Older regional model | 160 | 71 | 7,503 | 168 | 2,730 |
| Fixed expiration, v0.7 | 160 | 71 | 7,164 | 168 | 2,706 |
| v0.7 + primary pressure and water rule | 162 | 72 | 7,422 | 170 | 2,942 |
| v0.7 + held-out pressure reading | 164 | 72 | 7,187 | 172 | 2,728 |

A supplemental flag gets one hour of validity only. It never changes an existing watch. If there is an active watch, including an incomplete one, the hourly comparison still counts the flag but no separate message goes out. Each total in the final column counts the original false watches plus any false one-hour supplements. These messages have different durations. The 21 unscored watches remain unscored. All prior leads are preserved by construction. For the held-out rule, 27 extra hourly flags become 26 supplemental messages. Four are credited and 22 are false.

## What the two signals contribute

The [primary plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/53a2243/docs/RECOVERY_PLAN.md) was published before joint scoring. We used the existing [pressure tracker](PROPAGATION.md) and [water travel windows](CROSSING_PLAN.md). Candidates are outside the original regional flags and require a 10 cm local 30-minute range in the previous three hours unless otherwise specified.

Only 26 of the 63 misses met the airport coverage requirement. Thirteen of those 26 had a pressure track, three also had a qualifying remote water change and two passed the local floor. Thirty-seven lacked adequate airport coverage, including 26 in the 2000–09 archive. In 1998–99 there was no airport input. The inability to assess a track cannot be interpreted as an absence of weather forcing.

| Add-on | New hourly hits | Extra false hours | Newly reached | Newly reached ≥60 min | False supplements |
|---|---:|---:|---:|---:|---:|
| Pressure track | 11 | 569 | 10 | 5 | 528 |
| Wisconsin water change | 20 | 3,689 | 16 | 11 | 3,370 |
| Both signals | 2 | 258 | 2 | 1 | 236 |
| Both, four supporting airports | 2 | 90 | 2 | 1 | 84 |
| Both, require a radar depth match | 1 | 86 | 1 | 0 | 82 |
| Both, agree at source and target | 1 | 31 | 1 | 1 | 28 |
| Both, reverse the airport timing | 2 | 216 | 2 | 1 | 198 |
| Both, water trace one hour older | 5 | 204 | 4 | 2 | 186 |
| Both, additional reporting delay | 2 | 211 | 2 | 1 | 198 |

The two primary gains were at Holland, on 20 September 2022 with 54 minutes of notice and 19 April 2023 with 78 minutes. Reversing station order also recovered both. With [the same complete histories](../results/recovery_matched.csv), 14,834 eligible nonregional hours contained 22 addable starts. The direct test caught two with 250 false hours. The hour-old control caught five with 199. This provides little support for precise lake travel timing.

The delayed comparison withholds another 20 minutes of airport reports and 12 minutes of Wisconsin gauge data. The radar comparison uses new or previously cached IEM frames on 481 candidate hours with 10 to under 15 cm of local movement across all periods. Radar confirmed 168. Two missing and two late records could not confirm. A positive radar depth match at 15 cm or above would already be a regional flag.

[Every original hourly miss and lead](../results/recovery_events.csv) · [All additive decisions](../results/recovery_candidates.csv) · [Calendar-year resampling](../results/recovery_resamples.csv)

## Direct pressure records and the Milwaukee control

The [follow-up plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/531e01d/docs/SHORE_PRESSURE_PLAN.md) requested pressure near the Wisconsin gauges. The water-level station IDs lacked this product. We [specified the station substitutions](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/e030ba2/docs/SHORE_PRESSURE_PLAN.md) before matching. [Kewaunee MET](https://www.ndbc.noaa.gov/station_page.php?station=KWNW3) is about 430 m from the water gauge. The [Milwaukee airport](https://mesonet.agron.iastate.edu/request/asos/1min.phtml) is about 6 km from the Milwaukee gauge and is a proxy.

At Kewaunee, pairing a 1 hPa change with a qualifying local water change within 12 minutes recovered no starts for 73 false supplements. Adding the Milwaukee proxy reached three for 156. One came from outside adequate airport network coverage. On [complete paired histories](../results/shore_matched.csv), the two-site test and the one-hour-old version each caught two starts, for 106 and 103 false hours respectively.

A stronger pressure reading helped more without the remote water requirement. Requiring at least four supporting airports and an additional same-sign pressure change of at least 2 hPa at either site reached four starts for 26 false messages. **The original fit included Milwaukee airport for three of these four cases.** The [next plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/65604f2/docs/INDEPENDENT_PRESSURE_PLAN.md) removed this overlap before rescoring.

- To confirm with Milwaukee, remove its entire station history before the template search. Require five of the remaining six airports to have adequate coverage and at least four to support the fitted track. To confirm with Kewaunee MET, use the original seven airports. Separate instruments may still observe the same storm.
- For Milwaukee, require a ten-minute pressure change with three observations ending at least ten minutes before issue. For Kewaunee, require three observations spanning 12 minutes through issue minus six minutes. The change must have the same sign as the fitted front and its midpoint plus nominal travel time must fall 30 to under 90 minutes ahead. This particular rule does not also require agreement with the template ETA. A shared storm can change pressure at multiple stations. The [April 2018 case study](https://repository.library.noaa.gov/view/noaa/76496) describes a possible mechanism, without attributing the events here.
- No actual post-issue pressure, water or radar readings select a candidate. The retrospective eligible clock still depends on future data completeness. The report uses nominal observation cutoffs and cannot establish operational lead time.

### Four additional starts on the original test periods

| Harbor | Start UTC | Lead | Confirming observation | Change | Other airports |
|---|---|---:|---|---:|---:|
| Ludington | 2009-08-09 23:18 | 78 min | Milwaukee airport | −3.25 hPa | 4 |
| Holland | 2022-09-20 15:54 | 54 min | Kewaunee MET | −2.00 hPa | 4 |
| Ludington | 2025-03-15 07:48 | 48 min | Milwaukee airport | +2.40 hPa | 4 |
| Holland | 2026-04-27 19:30 | 30 min | Milwaukee airport | −7.35 hPa | 5 |

The September 2022 reading sits exactly on the inclusive cutoff. The April 2026 event is at the earliest eligible lead. The [raw-source audit](../study/recovery_evidence.py) checks the pressure change, each supporting airport’s sign and magnitude, and the exclusion of Milwaukee from the fit whenever it confirms. An observed water-level swing does not by itself identify a meteotsunami or a dangerous beach arrival.

| Follow-up | Newly reached | False supplements | False messages saved vs older regional |
|---|---:|---:|---:|
| Four airports plus separate pressure | 4 | 22 | 2 |
| Three airports plus separate pressure | 4 | 34 | −10 |
| Separate pressure one hour older | 0 | 20 | 4 |
| Opposite sign | 1 | 7 | 17 |
| Milwaukee alone, excluded from fit | 3 | 12 | 12 |
| Kewaunee alone | 1 | 10 | 14 |

These comparisons use the same settings in both harbors. The four-support result added 14 false messages at Ludington and eight at Holland. Relative to the regional rule this means nine fewer at Ludington but seven more at Holland. The pressure measurement is held out of the spatial fit. These calendar periods have been examined before, and the follow-up rules were motivated by their outcomes.

| Period | Hours | Previously unwarned | Reached | False supplements | Saved vs regional |
|---|---:|---:|---:|---:|---:|
| April–October 2022–26 | 48,989 | 17 | 2 | 14 | −3 |
| March and November 2010–26 | 46,813 | 8 | 1 | 2 | 2 |
| April–October 2000–09 | 87,441 | 25 | 1 | 6 | 3 |
| Summers 1998–99 | 7,299 | 3 | 0 | 0 | 0 |
| **Original test periods** | **190,542** | **55** | **4** | **22** | **2** |
| Separate March and November 2000–09 | 26,189 | 6 | 0 | 1 | 8 |
| Calibration months 2010–21 | 114,840 | 12 | 1 | 26 | −19 |

Five thousand [paired calendar-year resamples](../results/shore_resamples.csv) keeping both ports together gave middle 95% ranges of one to eight added starts, eight to 39 false supplements, and **ten more to fourteen fewer** false messages than the regional baseline. These ranges describe historical variation conditional on a selected rule. They do not include uncertainty from inspecting many models. The observed two-message advantage is too small to establish a reliable reduction. We would keep the separate pressure rule in a research log and test it on new storms with measured receipt times before considering any change in alerting.

## Reproduction and field guide

Use the [standard offline replay](../README.md#reproduce-the-study). The targeted commands `python -m study.recovery` and `python -m study.recovery_report` rebuild just this experiment from the existing v0.7 inputs and outputs. See the [new data audit](DATA.md#pressure-and-gauge-recovery--v080).

- [Joint decisions](../study/recovery.py), [pressure tracks and arrivals](../study/recovery_features.py), [local pressure tests](../study/shore.py) and [paired outcomes](../results/shore_events.csv) expose every condition. `joint` is the primary addition. `coupled` requires the same water change to agree with estimated front passage and the projected arrival. `kwn` uses Kewaunee alone and `pair` allows either location. `pair_air_strong` can reuse Milwaukee in the fit. `independent` excludes it when it confirms. `independent_three` lowers the required support to three.
- [Every follow-up candidate](../results/shore_candidates.csv) includes supplemental eligibility, lead, source changes and supporting airports. In both ledgers `active` means an open v0.7 watch at issue. `new_hits` counts hourly additions, while `new_reached` counts added starts outside active watches. A positive `net_messages_saved` means fewer false messages than the original regional rule. Negative values mean more.
- The [annual tables](../results/shore_annual.csv) include zero-hit years. The [matched tables](../results/shore_matched.csv) compare the local pressure and water rules against the original joint rule on the same complete local source windows. The full replay assembles all eligible hours, flags missing evidence and checks the 318 baseline event leads across all periods against the previous ledgers.
