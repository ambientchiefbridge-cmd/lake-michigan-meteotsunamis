# Can the other shore help a watch end on time?

[Interactive report](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.7.0/Crossing.html) · [Input archive and audits](DATA.md#cross-lake-observations--v070) · [Every Michigan start](../results/crossing_events.csv) · [Watch timing](../results/fading_regional_renewals.csv)

**An upstream gauge was a poor trigger for new alarms.** An exploratory rule used it instead to protect existing flags when recent local motion faded. By keeping the original watch expiration, this rule removed 339 false hourly flags (4.52%) and 24 false watches (0.88%) across two Michigan harbors. All 160 hourly detections and 168 watch detections retained their original lead. These are overlapping ways of counting alerts and cannot be added together.

These results come from previously examined test periods. The model still missed 63 of 223 starts on the hourly clock. A gauge-only transfer to Wisconsin lost two hourly detections. This research measures rapid gauge swings, which can have multiple causes. It does not establish safe conditions at a beach or provide an operational warning.

## How the comparison changed

1. [Original plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/58812fe/docs/CROSSING_PLAN.md) tested direct travel, timing controls, additions and confirmation on the existing regional model. No rule satisfied all the requirements.
2. [Exploratory fading test](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/4622d56/docs/FADING_PLAN.md) followed the primary results. The test included Wisconsin as a target for the first time. Suppressing only repeats preserved the entire Michigan watch schedule by design.
3. [Renewal and expiration](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/07aad58/docs/RENEWAL_PLAN.md) followed inspection of the timing failures. This is where the 339 and 24 figures came from.
4. [Frozen code and additional check](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/tree/7346b3a) preceded acquisition of March and November 2000–09. Those results are reported separately below.

## Which flags can be removed?

Keep the [regional radar and gauge rule](PROPAGATION.md) running on the original clock. The local movement measure is the greatest 30-minute water-level range in the three hours ending six minutes before issue. Never remove a radar depth match or a flag with at least 30 cm of prior movement. A prior crossing can itself preclude a new start under the [outcome definition](METHODS.md). Taking credit for removing these hours would overstate progress.

- **Between openings**, remove a repeat only when the last hour's maximum 30-minute range is both under 10 cm and less than half the three-hour maximum, and both opposite-shore histories are fully observed and below their thresholds.
- **At an opening**, preserve the first watch after any break. Consider suppression only exactly three hours after a parent opening. Also require the last two hours' maximum to be under 15 cm, and require both remote histories shifted one hour earlier to be complete and below threshold as well.
- **On a restart**, issue at the first retained flag, with no backdating. End at the original three-hour expiration. A restart after one or two hours therefore covers two hours or one hour. Score only starts 30 to under 30 plus the remaining duration in minutes after issue. An opening in an incomplete parent window stays censored.

Of the 339 removed hourly flags, **309 were repeats**. All 30 skipped renewals had been false watches. Six reopened, four for one hour and two for two hours. The resulting 24 fewer false watches reflect real changes in message count under this clock. Restarting a full three hours would remove three more false watches but reduce notice by 120 minutes on 9 April 2001 and 60 minutes on 20 June 2009 at Ludington. Three other watches would move earlier. No mean lead can show all five changes.

| Michigan rule | False hours | Hourly hits | ≥60 min | False watches | Watch hits | Watches lost / delayed |
|---|---:|---:|---:|---:|---:|---:|
| Regional | 7,503 | 160 | 71 | 2,730 | 168 | 0 / 0 |
| Local fading, repeats only | 6,873 | 154 | 68 | 2,730 | 168 | 0 / 0 |
| Add hour-old protection | 7,189 | 157 | 69 | 2,730 | 168 | 0 / 0 |
| Add direct protection instead | 7,194 | 160 | 71 | 2,730 | 168 | 0 / 0 |
| Direct protection at all flags | 7,100 | 160 | 71 | 2,665 | 167 | 1 / 4 |
| Renewal filter alone, fixed expiration | 7,473 | 160 | 71 | 2,706 | 168 | 0 / 0 |
| Both filters, fresh three hours | 7,164 | 160 | 71 | 2,703 | 168 | 0 / 2 |
| Both filters, fixed expiration | 7,164 | 160 | 71 | 2,706 | 168 | 0 / 0 |

[All fading tests](../results/fading_regional_counts.csv) · [Watch restart comparisons](../results/fading_regional_schedule.csv) · [Hour-by-hour fading decisions](../results/fading_regional_audit.csv)

The direct filter kept all eight detections at risk from the unprotected local fading test. Six had positive signals on complete histories. The two others had incomplete records, one with a positive signal. Requiring complete data before suppressing matters. Direct protection at all flags lost the 102-minute watch for 18 April 2002 at Ludington, despite keeping every hourly hit.

| Original Michigan panels | Eligible hours | Starts | Hourly hits | False hours saved | False watches saved |
|---|---:|---:|---:|---:|---:|
| April–October 2022–26 | 48,989 | 67 | 48 | 122 | 11 |
| March and November 2010–26 | 46,813 | 23 | 13 | 74 | 4 |
| April–October 2000–09 | 87,441 | 117 | 86 | 143 | 9 |
| Summers 1998–99, Ludington only | 7,299 | 16 | 13 | 0 | 0 |
| **Distinct evaluation hours** | **190,542** | **223** | **160** | **339** | **24** |
| Calibration months, April–October 2010–21 | 114,840 | 71 | 56 | 165 | 7 |

Ludington supplied 210 of 223 evaluation swings, 328 of the 339 false-hour savings and 23 of the 24 false-watch savings. Holland had only 13 swings and seven regional hourly catches. No joint coverage at the two Wisconsin sources in 1998–99 meant no suppression. Baseline and final schedules each left 21 incomplete Michigan watches out of the false counts. These panels differ from the [v0.6 rolling analysis](DYNAMIC.md), which includes some calibration years.

Five thousand [paired resamples](../results/fading_regional_resampled.csv) of the 29 calendar years, keeping both ports and all test months of a year together, gave a middle 95% range of 202–496 false hours and 12–38 false watches removed. These ranges describe variation in fixed historical decisions. They omit model selection, threshold variability and possible misses outside the archive. Resampling zero observed losses cannot measure the true probability of a future loss.

## Does the travel time itself help?

We approximated direct travel using the [NOAA lake depth grid](https://www.ncei.noaa.gov/products/great-lakes-bathymetry). Sum distance divided by √(9.81 × depth) along each line, using a 5 m floor. The four routes range from 102 to 215 km and 67 to 130 minutes. Three and nine land samples occur near the Ludington route endpoints. None occur beyond the first and last 5 km. These lines ignore refraction, reflections, wind forcing and harbor geometry. A [documented Lake Michigan event](https://repository.library.noaa.gov/view/noaa/76496) also illustrates how atmospheric forcing can accompany a traveling water signal.

For each 12-minute change with three valid observations, project its midpoint by the estimated travel time. Use only projections 30 to under 90 minutes ahead, with observations through issue minus six minutes. Apply the training 99th percentiles of absolute changes, 12.3 cm at Milwaukee and 15.7 cm at Kewaunee. A single observed positive can support an addition. Missing data cannot support removal. The comparison on the same shore uses the latest hour at the other Michigan site. [Route diagnostics](../results/crossing_routes.csv) · [Calibration](../results/crossing_thresholds.csv) · [Timing code](../study/crossing.py)

| Primary Michigan comparisons | False hours | New / lost hourly hits | New / lost ≥60 min | False watches | Watches lost / delayed |
|---|---:|---:|---:|---:|---:|
| Direct signal plus ≥10 cm local | 11,192 | 20 / 0 | 12 / 0 | 4,505 | 1 / 19 |
| One hour older | 11,197 | 21 / 0 | 14 / 0 | 4,492 | 1 / 25 |
| One day older | 10,968 | 12 / 0 | 7 / 0 | 4,420 | 0 / 12 |
| Swapped route times | 10,986 | 21 / 0 | 15 / 0 | 4,403 | 2 / 25 |
| Extra 12 minutes of data delay | 10,845 | 19 / 0 | 11 / 0 | 4,371 | 1 / 16 |
| 10 m floor | 11,114 | 20 / 0 | 12 / 0 | 4,472 | 1 / 19 |
| Require confirmation on weak flags | 7,315 | 0 / 3 | 0 / 1 | 2,651 | 1 / 6 |
| Confirm and add | 11,004 | 20 / 3 | 12 / 1 | 4,439 | 2 / 21 |

The weak-flag confirmation rule required a remote signal on flags below 19 cm without a radar depth match, conditional on complete data. It lost three Ludington catches, all in 2022–26. The direct addition recovered 12 starts in that period at the cost of 1,301 extra false hours. Across the original evaluation periods, its 20 additional hourly detections cost 3,689 false hours, about 184 per extra hit. It also advanced 29 existing watches and delayed 19. [All comparisons](../results/crossing_counts.csv) · [Changes by year](../results/crossing_annual.csv) · [Paired resampling](../results/crossing_bootstrap.csv) · [Decision ledger](../results/crossing_flags.csv)

Both Wisconsin histories were complete in 165,535 of 190,542 hours but for only 148 of 223 swings. Among complete hours, the direct signal preceded 97 starts in 10,337 positive hours (0.94%) versus 51 in 155,198 remaining hours (0.033%). Much of this association repeats what the local gauge already says. On identical eligible hours outside regional flags, with at least 10 cm of local motion and complete histories for both timings, direct timing found 14 of 40 starts versus 16 using the hour-old signal. Swapping travel times found 17 versus 15 on their common sample. The data support an association with active conditions, with little evidence that the exact route is essential for new detections. [Matched comparisons](../results/crossing_controls.csv)

## Reversing the direction

A [19 cm gauge-only comparison on the Michigan shore](../results/fading_east_schedule.csv) removed 328 false hours and 17 false watches while retaining all 138 hourly and 148 watch detections in the original test periods. It lost one hourly catch in calibration. This comparison lacks the radar protection of the original regional rule.

Using the same gauge-only rule with [Wisconsin as the target](../results/fading_west_schedule.csv) covered 193,929 test hours and 284 starts. The fixed-expiration variant removed 261 false hours and 16 false watches. It kept all 209 watch detections and all 90 hourly detections with at least an hour of notice. **It lost two of 206 hourly catches**, a 30-minute lead at Kewaunee on 1 August 2002 and a 36-minute lead at Milwaukee on 9 June 2008. It also lost a 132-minute Kewaunee watch in the calibration period on 29 August 2018. [Individual starts](../results/fading_west_renewals.csv)

On the [matched Wisconsin gauge-only addition test](../results/fading_west_controls.csv), direct timing detected 36 of 61 addable starts versus 27 an hour earlier. That result deserves investigation with independent storm tracks. The lake responds to shared weather in both directions. These comparisons cannot identify a single wave traveling between gauges.

## Additional check after the code was frozen

The [locked comparison](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/7346b3a/docs/CROSSING_CHECK.md) used 80 newly requested station-months and 1,854 regional radar checks for March and November 2000–09. These months are earlier than calibration. Several years overlap prior test panels in other months. The data are new to this test, with no assurance of independence between storms.

| Additional Michigan hours | Hours | Starts | Hourly hits retained | False hours before → after | Watch hits retained | False watches before → after |
|---|---:|---:|---:|---:|---:|---:|
| March | 13,379 | 11 | 7/7 | 535 → 494 | 8/8 | 202 → 194 |
| November | 12,810 | 13 | 7/7 | 415 → 392 | 10/10 | 144 → 143 |
| **Both months** | **26,189** | **24** | **14/14** | **950 → 886** | **18/18** | **346 → 337** |

**The frozen rule removed 64 false hours (6.74%) and nine false watches (2.60%).** It kept all seven hourly detections with at least 60 minutes of notice. All paired leads were unchanged. The 55 repeat flags and nine skipped renewals were at Ludington. No skipped watch reopened, so the restart policies tied here. Four incomplete watches remained censored. The original hourly rule missed 10 of 24 starts. Holland had no eligible swing starts in 12,350 hours, giving no evidence about detection at that site.

Only **one** of the 14 detected starts was vulnerable to the local fading screen. At 02:00 UTC on 5 November 2003, Ludington’s observed range had fallen from a three-hour maximum of 23.7 cm to 8.3 cm in the last hour. Neither direct source was above threshold. It was a renewal with a two-hour maximum of 20.8 cm and a positive hour-old source window. Either condition kept the 30-minute detection. No detection here depended exclusively on the timed cross-lake signal. The new data support the combined schedule, with little information about which ingredient is essential.

The direct source windows were fully observed in 20,918 of 26,189 hours and for 18 of 24 starts. Radar was missing for 38 of 1,854 active hours. The existing regional fallback applied. In the separate gauge-only comparisons, Michigan saved 60 false hours and eight false watches, while Wisconsin saved 39 false hours and four false watches across 25,163 hours. The latter kept 19 hourly and 20 watch detections out of 28 starts.

[All checks by month and harbor](../results/crossing_check_counts.csv) · [Source completeness](../results/crossing_check_coverage.csv) · [Every vulnerable flag and start](../results/crossing_check_fade.csv) · [Individual leads and skipped renewals](../results/crossing_check_audit.csv)

## Reproducing the comparison

Run `python -m study.replay` and `python -m unittest discover -s tests -v` as described in the [README](../README.md). The full replay includes [timing](../study/crossing_replay.py), [fading](../study/fading.py), [expiration](../study/renewals.py), [new months](../study/crossing_check.py) and the [interactive report](../study/crossing_report.py). In the schedule tables `combined_slot` is the revised rule, `combined_full` restarts for three hours and `renew_slot` removes no between-opening repeats. In the earlier crossing tables `direct` adds a signal. In fading tables `direct` protects fading flags. For timing comparisons `addable` means at least 10 cm local movement outside original flags.

The archive keeps only hours eligible under the historical completeness checks. Future completeness would be unknown during a live replay. Watch timing can also depend on an earlier hour excluded by this mask. All times are UTC. The next test should use an independently logged stream with actual receipt times, score gaps without advance knowledge of availability and compare the fixed schedule with and without direct timing on the same storms.
