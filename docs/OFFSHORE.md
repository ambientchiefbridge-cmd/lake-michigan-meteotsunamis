# Can offshore weather preserve notice while reducing false alarms?

[Interactive report](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.2.0/Offshore.html) · [Original analysis plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/9ab1447/docs/OFFSHORE_PLAN.md) · [All scores](../results/offshore_results.csv) · [Flag ledger](../results/offshore_flags.csv)

**The primary buoy-plus-radar experiment fell short.** It removed 648 recent false hourly flags but lost six of 25 original detections, including two of the five with at least an hour of notice. A secondary radar comparison retained more detections. Moving that radar test 120 km west gave similar results. The evidence for a specifically offshore mechanism remains weak.

## What counts as success?

The reference is the v0.1.0 hybrid, which flags a 17 cm gauge range, or a range of at least 15 cm with compatible radar motion and lake depth. The new rules only filter those flags. Every retained detection has its original issue time. The goals were to retain at least 90% of existing detections **and** 90% of existing detections with at least 60 minutes of lead, while reducing false hourly flags.

We picked the highest whole-centimetre cutoff from 17 to 25 that met both targets on 2012–21. We then applied it unchanged to 2022–26. Both periods were previously studied for other questions. All years include May–September only. The [base methods](METHODS.md) describe outcome construction and the 30 to under 90 minute lead window. Counts represent positive hours. A single storm can generate repeated flags.

## Results in the later period

There were 17,684 eligible checks and 33 large swings. The baseline missed eight. The new rules cannot recover those eight.

| Evidence used to keep marginal flags | Fallback | False flags | Reduction | Caught | ≥60 min | Median lead |
|---|---:|---:|---:|---:|---:|---:|
| Original model | 17 cm | 1,496 | — | 25 | 5 | 42 min |
| Buoy or lake radar, primary | 22 cm | 848 | 43.3% | 19 | 3 | 42 min |
| Buoys | 22 cm | 788 | 47.3% | 18 | 3 | 39 min |
| Open-water radar | 19 cm | 1,100 | 26.5% | 24 | 5 | 42 min |
| Raised cutoff control for open-water radar | 19 cm | 1,070 | 28.5% | 22 | 5 | 45 min |
| Either radar region, exploratory | 19 cm | 1,116 | 25.4% | 25 | 5 | 42 min |

**Most of the reduction came from raising the gauge cutoff.** Relative to the same 19 cm rule without the new weather evidence, the over-water screen reinstated two catches and 30 false flags. It recovered starts on July 29, 2023 and May 17, 2026, with 30 and 42 minutes of lead. Both had a sharp local pressure change near onset, evaluated separately after scoring. The August 6, 2024 start with 42 minutes of notice was missed. With 1,100 false flags for 24 detections, 97.9% of the screen’s positive hours were false.

The primary variant kept 27/29 training detections, including 14/15 hour-ahead detections. It missed both targets in the later period even though its median lead was unchanged. Requiring a buoy signal on every observed flag was particularly costly. It retained only four of the 25 recent hits with the original rule used during gaps.

## Is the location over water important?

The additional radar test can change only a flag with a prior gauge range from 17 to under 19 cm and no original radar-depth support. There were 2,193 such checks across 1998–2026. The location comparison uses the 2,185 with both frames available, including just 11 swings. The second region is an identical footprint shifted 1.50° of longitude west into Wisconsin.

| Region | Age of extra frame | Swings recovered out of 11 | Extra false flags |
|---|---:|---:|---:|
| Lake | 10 min | 5 | 210 |
| Wisconsin | 10 min | 4 | 230 |
| Lake | 30 min | 3 | 234 |
| Wisconsin | 30 min | 4 | 231 |
| Either, exploratory | 10 min | 7 | 350 |

In 2022–26 the two regions individually yielded precisely the same totals at ten minutes, but each rescued one case the other missed. Keeping flags supported by either region was tested **after seeing those differences**. Across all 29 summers this exploratory rule retained 130/134 detections and 55/57 hour-ahead catches, with 6,295 false flags versus 8,122 originally. These totals preserve original flags when a required frame was missing. The extra evidence was never used to change alert times. [Location and delay comparisons](../results/offshore_location.csv)

## Strength and limitations

The lake rule also retained 76/80 detections and 35/37 hour-ahead catches in 1998–2011, reducing false flags from 4,480 to 3,476. Its 19 cm cutoff was selected in eight of ten leave-one-training-summer-out runs. Omitting 2018 or 2019 raised the cutoff and reduced later retention below target. The [season resampling](../results/offshore_seasons.csv) holds cutoffs fixed and cannot account for this selection uncertainty. Five recent hour-ahead catches provide limited evidence. [Training sensitivity](../results/offshore_omission.csv)

Use the dual-region result as a hypothesis for a future test at an unexamined harbor or season. A radar echo can mark precipitation associated with a disturbance, but it cannot measure the pressure or wind stress applied across the lake. Buoy readings are spatially sparse. Signals can pass between reports or outside the network. This work measures large gauge swings and cannot establish a confirmed meteotsunami, hazard arrival time or operational warning performance.

## Input rules

- Five [NDBC](https://www.ndbc.noaa.gov/faq/measdes.shtml) archives were queried for 2012–26. Sites were [Ludington 45024](https://www.ndbc.noaa.gov/station_history.php?station=45024), [Muskegon 45161](https://www.ndbc.noaa.gov/station_history.php?station=45161), [Holland 45029](https://www.ndbc.noaa.gov/station_history.php?station=45029), [North Michigan 45002](https://www.ndbc.noaa.gov/station_history.php?station=45002) and [South Michigan 45007](https://www.ndbc.noaa.gov/station_history.php?station=45007). Four had eligible hours. Muskegon never met the cadence and completeness criteria. A numerical threshold for that station has no evidentiary value.
- Only observations at 60, 50, 40, 30, 20 and 10 minutes before issue were used. Require at least four complete wind direction, speed and pressure triplets, one of them within 20 minutes, and two adjacent ten-minute pairs. No interpolation. Any available station can supply support through a 1 hPa absolute pressure change in ten minutes, 10 m/s wind, or a 5 m/s change in the wind vector in ten minutes. The delayed variant moves only the buoy inputs 20 minutes earlier.
- The new radar footprint covers water at least 10 m deep, 10–120 km west and within 75 km north or south of Ludington. Require 100 km² at or above 35 dBZ in the frame ten minutes before issue. Reject late frames when creation metadata are available. The 30-minute comparison shifts this additional frame alone. True reporting delays and some historical coverage gaps are unknown.
- Adaptive rules keep a baseline flag if the original radar-depth screen passes, the new evidence is positive, the fallback threshold is met, or required data are unavailable. The primary rule accepts either buoy or lake support and permits suppression only if both are observable. In 2022–26 this was possible on 1,495/1,521 baseline flags. The observed-flags subset is conditional on a baseline alert, so monthly rates are reported only on full clocks.
- [Threshold sweeps](../results/offshore_thresholds.csv), [coverage](../results/offshore_coverage.csv), [yearly counts](../results/offshore_annual.csv) and [input audit instructions](DATA.md) accompany the study.
