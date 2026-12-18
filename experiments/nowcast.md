# Does better storm timing make harbor alerts more selective?

`status: unvalidated-hypothesis`

The [six-hour follow-up](trajectory.md) checks all eligible airport messages for late starts, matched background rates and the cost of extending watch windows.

**Keep the current warning rule.** Projecting radar echoes helped predict when a pressure change would reach shore. A correction trained on earlier years cut another **35 / 28** false messages without reducing notice in that replay. But almost every additional cancellation moved the modeled response just beyond the scoring window. A second calibration test lost an entire warning. Use the timing estimates for research, with no change to the reference.

Pairs show simulated **10 / 20 minute reporting delays** on overlapping cases. Never add them. The comparison is with the [original fading pressure field](evolution.md) unless specified. [First plan](nowcast-plan.md) · [Wind controls](nowcast-controls.md) · [Shuffle plan after the first results](nowcast-audit-plan.md) · [Calibration plan after the shuffle](nowcast-calibration-plan.md).

## What a missed warning looks like

Calumet Harbor recorded a 40.7 cm half-hour range on July 11, 2022. The qualifying start was 03:24 UTC. The original replay gave 54 / 44 minutes of notice. All three fits trained with 2022 held out removed that warning at both delays. No radar track passed the quality checks for this case. The correction still moved the arrival estimate from 40 / 30 minutes to 81 / 73 minutes in the model with radar motion. This is a failure of the general timing correction.

![Calumet Harbor water ranges compared with the simulated response before and after correcting arrival time](nowcast-window.svg)

Each point uses the half-hour beginning at the labeled minute. The upper panel shows the gauge. The lower panel shows a model score in centimeters with a separate, historically calibrated cutoff. The blue series ends at the last scored window. At the faster delay the corrected curve first passes the cutoff in the window starting 102 minutes after issue. The earlier-years-only calculation had **no training data in 2022** and used the original rule that year. It never faced this case with a correction active.

### Where the apparent savings went

After scoring, we extended the diagnostic by five six-minute steps. For every additional cancellation we checked half-hour ranges **starting 90 to under 120 minutes** after issue, immediately after the original 30 to under 90 minute window. Observations were complete in all these cases. No new alert rule was selected.

| Timing method | Additional cancellations including lost warnings | Modeled response passes cutoff in the next 30 min | Gauge later reaches 30 cm |
|---|---:|---:|---:|
| Radar blend | 5 / 3 | 5 / 3 | 0 / 0 |
| Year held out, including motion | 59 / 46 | 57 / 44 | 1 / 2 |
| Earlier years only, including motion | 35 / 28 | 34 / 26 | 1 / 1 |

The pressure waveform and storm speed stayed fixed. A later forecast can move the same modeled wave out of view. Two earlier-years-only cancellations at Calumet preceded later large motion, 35.1 cm on October 12, 2024 and 30.3 cm on April 27, 2026. Neither later range establishes a new event or its cause. [Every shifted case](../results/nowcast_horizon.csv).

## Identical clocks at nine harbors

March–November 2022–26 supplied 286,831 eligible harbor-hours and 312 distinct starts. Each requires 30 cm of motion in half an hour, a reversal of at least 15 cm within an hour and six hours of separation. A second check counts any 30 cm range, including continuing oscillations. False messages are scored against starts. These are gauge proxies with mixed causes. Precision divides distinct starts reached by all messages, including duplicates.

The primary parent uses archived v0.9 at Ludington and Holland and the plain 17 cm gauge elsewhere. The airport additions have already passed the [two-shore check](coherence.md) where applicable. We tested 891 / 842 remaining primary additions. Every retained alert keeps its issue minute. A lost or shortened lead fails the test.

| Schedule | Reached | At least 60 min | False | Precision | False per 720 h |
|---|---:|---:|---:|---:|---:|
| Plain gauge at all nine | 240 / 240 | 188 / 188 | 4,919 / 4,919 | 4.65 / 4.65% | 12.35 / 12.35 |
| Plain plus airport additions | 261 / 258 | 203 / 196 | 5,801 / 5,753 | 4.30 / 4.29% | 14.56 / 14.44 |
| Plain plus additions, original pressure | 261 / 258 | 203 / 196 | 5,775 / 5,731 | 4.32 / 4.31% | 14.50 / 14.39 |
| Plain plus additions, radar blend | 261 / 258 | 203 / 196 | 5,770 / 5,728 | 4.33 / 4.31% | 14.48 / 14.38 |
| Plain plus additions, earlier years with motion | 261 / 258 | 203 / 196 | 5,740 / 5,703 | 4.35 / 4.33% | 14.41 / 14.32 |
| Primary parent | 245 / 245 | 188 / 188 | 4,657 / 4,657 | 5.00 / 5.00% | 11.69 / 11.69 |
| Parent plus airport additions | 261 / 257 | 200 / 195 | 5,526 / 5,480 | 4.51 / 4.47% | 13.87 / 13.76 |
| Original pressure | 261 / 257 | 200 / 195 | 5,500 / 5,458 | 4.53 / 4.49% | 13.81 / 13.70 |
| Radar blend | 261 / 257 | 200 / 195 | 5,495 / 5,455 | 4.53 / 4.49% | 13.79 / 13.69 |
| All three inputs | 261 / 257 | 200 / 195 | 5,515 / 5,466 | 4.51 / 4.49% | 13.84 / 13.72 |
| Held year with motion | 260 / 256 | 200 / 195 | 5,442 / 5,413 | 4.56 / 4.51% | 13.66 / 13.59 |
| Earlier years with motion | 261 / 257 | 200 / 195 | 5,465 / 5,430 | 4.55 / 4.51% | 13.72 / 13.63 |

## Timing against instruments

[Big Sable Point](https://www.ndbc.noaa.gov/station_history.php?station=BSBM4) and [St. Joseph](https://www.ndbc.noaa.gov/station_history.php?station=SJOM4) were excluded from the original fits. Their outcomes were examined in previous research. Of 737 / 709 predictions in 2022–25, 360 / 340 had complete pressure coverage. Of these, 117 / 115 had a same-sign ten-minute jump above 0.9 hPa ending 30–120 minutes after issue. We target the largest such jump and take the first tie. Timing is conditional on a jump. A particular echo and a particular jump may come from different systems.

The water target is the actual start for the **22 / 19** primary additions that improved notice. These results compare predicted front passage to water onset. The windows themselves favor midpoints. A constant time is a useful control. The table gives mean absolute error in minutes and counts within 15 minutes at issue.

| Input | Pressure error | Within 15 | Water error | Within 15 |
|---|---:|---:|---:|---:|
| Original airport | 30.56 / 29.57 | 40 / 43 | 21.91 / 23.95 | 9 / 6 |
| Radar blend | 26.07 / 26.89 | 50 / 49 | 21.05 / 16.74 | 9 / 9 |
| Wind | 30.58 / 29.57 | 33 / 35 | 21.41 / 23.79 | 9 / 7 |
| Pressure correction | 30.48 / 29.56 | 35 / 36 | 21.59 / 24.00 | 9 / 6 |
| Radar and wind | 26.77 / 27.03 | 42 / 46 | 21.41 / 17.68 | 8 / 10 |
| Radar and pressure | 26.94 / 27.23 | 44 / 46 | 21.18 / 18.79 | 9 / 9 |
| Wind and pressure | 30.56 / 29.60 | 34 / 36 | 21.45 / 23.89 | 9 / 7 |
| All three | 27.43 / 27.43 | 42 / 41 | 21.41 / 19.16 | 8 / 9 |
| Fixed 60 minutes | 25.34 / 24.57 | 47 / 48 | 11.41 / 14.16 | 16 / 11 |
| Fixed 75 minutes | 22.05 / 22.35 | 49 / 43 | 13.86 / 16.84 | 13 / 9 |
| Held year with motion | 21.49 / 21.44 | 43 / 55 | 14.18 / 16.05 | 15 / 11 |

**Radar.** The airport estimate was 21.84 / 22.78 minutes early on average. Radar reduced absolute pressure error by 4.49 / 2.68 minutes. Paired 95% block intervals were 2.30–6.76 / 0.05–5.94. Leaving out each year kept 3.28–5.49 / 1.15–3.83 minutes of improvement. At the longer delay Big Sable Point worsened by 0.82 minutes and St. Joseph improved by 5.47. Neither station beat fixed 60 at either delay.

**Pressure updates.** Every five minutes through +30, we refit using newly available upstream pressure while freezing radar and wind. At +30, 69 / 61 pressure-only estimates changed and their mean absolute error improved by 0.44 / 0.43 minutes over their own issue estimates (intervals 0.23–0.68 / 0.18–0.71). With all inputs the improvement was 0.17 / 0.18 minutes and both intervals crossed zero. Later corrections cannot prevent a message already issued. [All seven times and paired intervals](../results/nowcast_arrivals.csv) · [Observed targets](../results/nowcast_targets.csv).

**Shuffle.** We permuted usable radar times within site, delay and three-month season 10,000 times, preserving availability. We shuffled observed timing cases separately from the full primary warning sample. Shuffled pressure errors averaged 29.40 / 28.97 minutes. Just 0.05% / 0.89% did as well as the real radar blend. For water timing, all draws did at least as well, with little room to permute 9 / 13 usable estimates. Replaying the pressure model at every possible integer arrival gave 28.95 / 23.75 average false removals under shuffling. In 13.30% / 23.94% of draws the shuffle matched or exceeded 31 / 25 while preserving all leads and large ranges. These are exploratory diagnostics. Storms can affect multiple forecasts. [Shuffle results](../results/nowcast_audit_null.csv).

## How much did motion add after calibration?

For each delay, fit ordinary least squares to the observed pressure arrivals only. Compare a constant, then a constant plus original airport time and radar availability, then add the raw radar arrival minus 75 minutes when available. Round and clip to 30–100 minutes. Hold out entire years across both sites, then repeat with only earlier years. Neither fit uses any water labels. The calibration exercise follows the initial tests on these data.

| Test | Pressure cases | Original | Fixed 75 | Fitted constant | Airport and radar availability | Also use radar motion |
|---|---:|---:|---:|---:|---:|---:|
| Held year 2022–25 | 117 / 115 | 30.56 / 29.57 | 22.05 / 22.35 | 22.21 / 22.69 | 22.20 / 21.37 | 21.49 / 21.44 |
| Earlier years only 2023–25 | 77 / 76 | 31.62 / 30.53 | 20.65 / 21.97 | 20.74 / 22.18 | 20.62 / 20.72 | 20.26 / 20.57 |

Errors are minutes. In the forward comparison, motion added 0.36 / 0.16 minutes of improvement over knowing availability, with intervals −1.06 to 1.41 / −0.18 to 0.58. The held-year differences were +0.71 / −0.07 minutes. On 18 / 15 later water starts, forward motion errors were 12.22 / 15.93 minutes versus 10.78 / 14.13 at fixed 60. For all error intervals we resampled 10,000 sets of month-year blocks across sites, drawing years within calendar month and holding forecasts fixed.

For 2026, both approaches train on the 2022–25 barometers. Of the forward replay's extra 35 / 28 false removals, 20 / 18 came from 2026. Only **4 / 0** of the total saving came from adding motion to airport time and radar availability. The general tendency to predict a later time accounts for most of the change. [Fits and training years](../results/nowcast_calibration_fits.csv) · [Timing errors](../results/nowcast_calibration_arrivals.csv) · [Every lead](../results/nowcast_calibration_leads.csv).

## All 20 warning comparisons

Eight subsets including the original, two wind decompositions and one agreement rule were followed by three timing controls and six calibration screens. Two delays, both primary and plain-gauge schedules. No water cutoff search. Here **saved** compares to the unfiltered 5,526 / 5,480 false messages after airport and two-shore processing. Omit one year gives the range over five removals of an evaluation year with forecasts frozen. Random retention gives the exact probability of preserving all improved leads when dropping the same counts within harbor, year, delay, schedule and prior-motion band. The three held-year fits each lost the Calumet start and removed one large range per delay. All other rows preserved every minute and every large range.

| Screen | Saved | Omit one year | Random retention | Lost starts |
|---|---:|---:|---:|---:|
| Original pressure | 26 / 22 | 17–24 / 14–21 | 31 / 64% | 0 / 0 |
| Radar | 31 / 25 | 21–28 / 17–24 | 30 / 64% | 0 / 0 |
| Wind timing and stress | 10 / 13 | 5–10 / 7–13 | 78 / 71% | 0 / 0 |
| Pressure timing | 26 / 21 | 17–24 / 13–20 | 31 / 68% | 0 / 0 |
| Radar and wind | 11 / 14 | 6–11 / 8–14 | 78 / 71% | 0 / 0 |
| Radar and pressure | 27 / 23 | 18–25 / 15–22 | 31 / 68% | 0 / 0 |
| Wind and pressure | 11 / 14 | 6–11 / 8–14 | 78 / 71% | 0 / 0 |
| All three | 11 / 14 | 6–11 / 8–14 | 78 / 71% | 0 / 0 |
| Stress only | 10 / 13 | 5–10 / 7–13 | 78 / 71% | 0 / 0 |
| Wind timing only | 26 / 22 | 17–24 / 14–21 | 31 / 64% | 0 / 0 |
| Original and all three agree to cancel | 8 / 10 | 4–8 / 6–10 | 78 / 77% | 0 / 0 |
| Ignore radar peaks at 0 and 120 | 28 / 23 | 19–26 / 15–22 | 30 / 64% | 0 / 0 |
| Substitute 60 for usable radar | 27 / 22 | 18–25 / 14–21 | 31 / 64% | 0 / 0 |
| Substitute 75 for usable radar | 27 / 23 | 18–25 / 15–22 | 31 / 64% | 0 / 0 |
| Held year, constant | 79 / 62 | 53–75 / 37–58 | 6 / 31% | 1 / 1 |
| Held year, availability | 81 / 65 | 53–78 / 39–61 | 7 / 29% | 1 / 1 |
| Held year, motion | 84 / 67 | 55–80 / 41–63 | 7 / 27% | 1 / 1 |
| Earlier years, constant | 58 / 48 | 32–54 / 23–44 | 11 / 42% | 0 / 0 |
| Earlier years, availability | 57 / 50 | 29–54 / 24–46 | 11 / 40% | 0 / 0 |
| Earlier years, motion | 61 / 50 | 32–57 / 24–46 | 11 / 40% | 0 / 0 |

The 120-minute radar boundary explains 3 / 2 of the 5 / 3 extra radar cancellations. All 2 / 1 remaining gains disappear when 2022 is omitted. Wind stress alone restored 18 / 12 false alerts and canceled 2 / 3 new ones. The three-input screen increased false alerts by 15 / 8 over the original. [Direct results](../results/nowcast_scores.csv) · [Controls](../results/nowcast_audit_scores.csv) · [Calibration](../results/nowcast_calibration_scores.csv). All include annual breakdowns and the exact plain comparator.

## Inputs and reproducibility

* [IEM radar](https://mesonet.agron.iastate.edu/docs/nexrad_mosaic/) supplied 1,678 of 1,682 scheduled N0R frames. Four were unavailable on April 2, 2026. We pooled 4 × 4 pixels using the [N0R palette](https://mesonet.agron.iastate.edu/GIS/rasters.php?rid=1). Use the latest frame on the :10, :30, :50 UTC schedule at or before the observation cutoff and its predecessor 20 minutes earlier. Reject either generation time after cutoff. Cross-correlate echoes 10–210 km west and within 100 km north or south. Require eastward 5–45 m/s motion, correlation at least 0.45 and 100 km² of echoes at least 35 dBZ within 30 km of the target. Project to the first maximum area every five minutes from 0 through 120, accounting for image age. Only 261 / 261 primary messages had usable motion. The rest were off path or below area (515 / 467), weak (63 / 64), empty (46 / 44), late (4 / 3) or missing (2 / 3). [Manifest](../data/nowcast_radar_sources.csv).
* [Airport observations](https://mesonet.agron.iastate.edu/request/asos/1min.phtml) supplied 6,342,874 valid wind vectors from 20 sites across 45 months. Estimate [surface stress](https://repository.library.noaa.gov/view/noaa/49337) as 1.225 × 0.0013 × speed × velocity in SI units. The constant drag and use of land winds over the lake are assumptions. Add the negative divergence of east and north stress divided by water density in the linear shallow-water solver. Use the original six spatial weights, local oscillators and 91 speed-heading pairs. The 546 pressure and 1,092 stress responses retained the original 0.16234 cm model floor. Wind forcing used at least one station on every primary message. [Wind manifest](../data/nowcast_wind_sources.csv) · [Flux checks](../results/nowcast_flux.csv) · [Related Great Lakes study](https://www.nature.com/articles/s41598-019-38716-2).
* For timing, search fully observed ±20 minute windows around each airport's expected passage for the strongest ten-minute wind stress change of at least 0.05 Pa or same-sign pressure jump of at least 0.75 hPa. Fit a regularized plane to time residuals at two or more airports. Cap corrections at ±20 minutes. Wind supplied a correction on 697 / 649 messages and pressure on 857 / 804 at issue. Average the original time with available component estimates, round and clip to 30–100 minutes. Missing components contribute no correction. No target readings enter the issue forecast. Generation and nominal observation times cannot establish real-time receipt, and composites can contain older scans.
* The replay [checks](../tests/test_nowcast.py) include exact agreement with all 1,804 original unique harbor ranges, future-observation corruption, radar direction, zero overlap, a pressure gradient balancing wind stress and the lost Calumet lead. The atmospheric sample adds 1,446 unique forecasts. [Motion and coverage](../results/nowcast_motion.csv) · [22,750 timing records](../results/nowcast_timing.csv) · [Modeled ranges](../results/nowcast_ranges.csv).

Run from the repository root with the dependencies in `requirements.txt`. The archived inputs and earlier experiment tables are included. The first command builds the local response bank used below.

```bash
python -m experiments.nowcast
python -m experiments.nowcast_test
python -m experiments.nowcast_audit
python -m experiments.nowcast_calibration
python -m experiments.nowcast_window
python -m unittest discover -s tests -p test_nowcast.py -v
git diff --exit-code -- 'results/nowcast_*.csv' experiments/nowcast-window.svg
```

Optional source verification uses `python -m experiments.nowcast_data wind --download` and the same command with `radar`. They compare the source hashes and reduced arrays to the recorded inputs. No network request is needed for the replay.

The most useful next validation would independently timestamp the same front at successive over-water sensors and coastal gauges, retain non-arrivals, and track the response beyond the original warning horizon. The present results do not justify suppressing a warning based on the revised time.
