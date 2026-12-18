# Can a forecast identify pressure jumps that survive a lake crossing?

`status: unvalidated-hypothesis`

**The airport readings can rank likely crossings. Their value for canceling water alerts is modest.** At Ludington, Holland and Port Inland, the two-shore score removed 10 of 304 extra false alerts in 2022–26 without shortening any warning. At the slower data setting it saved eight of 315, again with no lead loss. Randomly removing the same number in comparable groups would preserve every improved lead about 70% and 90% of the time. The reference stays unchanged.

[Pre-scoring plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/b15d8f4/experiments/coherence-plan.md) · [Instrument comparisons](../results/coherence_tracks.csv) · [Forecast scores](../results/coherence_predictions.csv) · [Every alert](../results/coherence_messages.csv) · [Individual lead times](../results/coherence_leads.csv)

The [pressure-work experiment](energy.md) follows these forecasts into the lake and tests the effect of water depth, speed, direction and harbor resonance on warning decisions.

## What counts as a crossing?

The [20-airport model](upstream.md) estimates direction, speed, pressure sign and arrival time from stations upstream. Its fitted front must have support from at least four airports. Independently, project that front back from its target to [Kewaunee MET](https://www.ndbc.noaa.gov/station_history.php?station=KWNW3) and [Port Washington](https://www.ndbc.noaa.gov/station_history.php?station=PWAW3) in Wisconsin. Take the station nearer the projected line among those within 100 km of it and 15–180 minutes upstream. Keep that selection even when its data are missing. The window for each station is the predicted time plus or minus 15 minutes.

1. Take the largest one-step change in the predicted direction in each window. Require every reading in the band and the reading immediately before it. The step must exceed 0.9 hPa on both shores. NOAA gauge pressure has a six-minute step, while the NDBC archives use ten minutes here. These thresholds have different rates of change.
2. Require eastern amplitude at least half the western amplitude, western peak first and observed transit within 15 minutes of the projected time. This is the two-shore label. Matching two observations cannot by itself establish continuity across open water.
3. Where available, check an independent [southern](https://www.ndbc.noaa.gov/station_page.php?station=45007) or [northern](https://www.ndbc.noaa.gov/station_page.php?station=45002) midlake buoy within 100 km of the line, with a predicted time strictly between the shore times. The nearer eligible buoy is selected before reading its data. This is an extra check on the label. No buoy enters a warning decision.

The western peak may have occurred before issue. At ten-minute airport age, ten of 15 recent matches at the three harbors already had their western peak by the airport cutoff. The eastern arrival is always forecast 30–85 minutes ahead. Neither shore enters either learned score. Only the separate western veto reads the western barometer at decision time.

## Pressure evidence

We tested the three harbors in 2022–26 and held [Muskegon](https://www.ndbc.noaa.gov/station_history.php?station=MKGM4) out of all model fitting and calibration. Muskegon provides an atmospheric test only. At nominal delay 997 of 1,534 forecasts at the three harbors had eligible paths and 878 had complete pressure on both shores. Muskegon had 522 eligible paths among 561 forecasts and 392 complete comparisons.

| Target and minimum data age | Strong pairs / complete | Strong pairs / strong western steps | AUC for all pairs | AUC given a strong western step |
|---|---:|---:|---:|---:|
| Three harbors, 10 min | 15 / 878 | 15 / 213 | 0.816 | 0.735 |
| Muskegon, 10 min | 18 / 392 | 18 / 115 | 0.799 | 0.753 |
| Three harbors, 20 min | 21 / 878 | 21 / 228 | 0.703 | 0.611 |
| Muskegon, 20 min | 18 / 384 | 18 / 112 | 0.792 | 0.722 |

ROC AUC measures how often the score ranks a match above a nonmatch, counting ties as half. Restricting to strong western steps asks the harder survival question. The two-shore score's nominal average precision was 11.8% at the three sites and 30.0% at Muskegon. Omitting each year in turn gave AUC ranges of 0.767–0.857 and 0.768–0.839. Conditional on a strong western jump these ranges were 0.669–0.762 and 0.722–0.780. The scores are weak guides to absolute probabilities. At Muskegon the model predicted a mean 1.85% against 4.59% observed.

**Simpler features were competitive.** A model trained to predict just the eastern pulse using the old nine weather variables ranked two-shore matches with AUC 0.896 at the three sites and 0.839 at Muskegon. Adding waveform and geometry features to that model yielded 0.883 and 0.824. For the eastern pulse itself, the two versions scored 0.782 and 0.786 at the three sites and 0.715 and 0.707 at Muskegon. The extra waveform detail did not consistently improve ranking. The simpler score was a forecast comparison only. [Skill by site, period and year omission](../results/coherence_skill.csv)

**Timing controls.** On the same 832 complete triplets at nominal delay, the three sites had four matches an hour early, 14 on time and 14 an hour late. The two-shore score ranked the on-time cases better, with AUC 0.808 versus 0.507 early and 0.487 late. Muskegon's 353 triplets gave 4, 18 and 6 matches respectively. These shifts can capture the same weather system. At the three sites 162 complete nominal comparisons included buoy pressure. None of the 15 paired hits had that extra record. At Muskegon two of 18 hits had buoy coverage and one also cleared the buoy threshold. [Observation counts](../results/coherence_counts.csv)

For example, on May 24, 2024 the 20-minute replay issued a Muskegon forecast at 18:55 UTC for a drop at 20:15. Port Washington recorded a 1.7 hPa drop ending at 18:20, buoy 45007 a 1.1 hPa drop at 19:20 and Muskegon a 1.0 hPa drop at 20:10. The first instrument's full forecast window was still unavailable at issue under this delay. The geographically separated instruments sample different parts of a possible broad front.

## What happened to the warnings?

We filtered only the [previous airport additions](response.md). Every underlying gauge or archived warning still goes out at its original time. A benchmark success is a new qualifying start with advance notice. A 30 cm half-hour range can also occur during continuing movement. We tracked both outcomes. Neither establishes the cause of the swing or a shoreline impact.

The primary schedules at Ludington and Holland are archived v0.9, with the 17 cm gauge at Port Inland. All nominal results below use the same 94,738 eligible harbor-hours, 95 starts and ten-minute airport delay. Precision counts distinct starts per message, including duplicates in the denominator.

| Schedule | Reached | ≥60 min | Extra false | Total false | Precision | False / 720 h |
|---|---:|---:|---:|---:|---:|---:|
| Parent only | 72 | 50 | 0 | 1,283 | 5.31% | 9.75 |
| Previous airport additions | 78 | 56 | 304 | 1,587 | 4.67% | 12.06 |
| Eastern pulse score | 78 | 56 | 295 | 1,578 | 4.70% | 11.99 |
| Two-shore score | 78 | 56 | 294 | 1,577 | 4.70% | 11.99 |
| Withhold only if both scores reject | 78 | 56 | 304 | 1,587 | 4.67% | 12.06 |
| Veto on a weak western reading | 77 | 55 | 251 | 1,534 | 4.76% | 11.66 |

Of 315 previous additions, 213 had an eligible path. The two-shore filter kept all six new detections and five earlier warnings. Eight false alerts removed were at Ludington, one at Holland and one at Port Inland. All ten lacked a matching pressure pair and the largest half-hour range was 23.3 cm. Omitting a year saved 6–10 false alerts at nominal delay and 5–7 with older reports. With 20-minute data the prior schedule reached 77 starts, 54 with an hour of notice. The eastern model saved nine, the two-shore model eight and the joint rule zero, preserving every lead. Delayed inputs can select different fronts. Compare within each delay.

**The western veto failed.** Of the 315 additions only 71 had an entire western window already available at nominal delay. Withholding alerts after a weak reading there removed 53 false alerts and the 66-minute warning of a Port Inland start at 14:06 UTC on April 20, 2023. Port Washington had no matching rise. Local pressure was unavailable. Water moved 47.4 cm in a half hour. The slower replay selected Kewaunee, with a 1.3 hPa rise, and retained a 51-minute warning. The slower veto saved 43 false messages with no recent losses but shortened a Holland warning in 2013. We did not combine the two delays.

**A pressure match is a poor substitute for the water target.** Among the 845 nominal comparisons with water outcomes, two of 13 strong pairs and 44 of 832 other cases preceded a 30 cm range. Just 190 of those 845 were previous airport alerts. Among those 190, neither of the two strong pairs preceded a large range and all seven large ranges lacked the strict pressure match. Requiring later confirmation could miss the cases of greatest interest.

## Other comparisons

* Plain 17 cm at all three sites reached 67 starts with 1,545 false messages (4.16%, 11.74 per 720 hours). With airports it reached 78 with 1,864 false (4.01%, 14.17). The two-shore score kept 78 with 1,852 false (4.04%, 14.08). [Scores including v0.7, annual results and omissions](../results/coherence_scores.csv)
* Across all nine sites the policy left six targets untouched. At nominal delay the total fell from 5,536 to 5,526 false messages with all 261 detections and 200 leads of at least an hour preserved. The 3.29% reduction in the three sites' extra false alerts represents 0.18% of all false messages across the nine. At twenty minutes, totals fell from 5,488 to 5,480 with 257 starts reached.
* The April–October 2000–09 backward check used the two Michigan sites. The plain gauge reached 94 of 117 starts with 1,678 false alerts (5.30%, 13.82 per 720 hours). The previous airport rule reached 98 with 1,788 false (5.19%, 14.72). The two-shore score kept all leads and removed five false (5.21%, 14.68). At twenty minutes it saved three without a loss. The archive had zero nominal strong pairs in 295 complete comparisons. These warning results cannot establish physical forecast skill there.
* Random comparisons redistribute the retained count within harbor, year, rule, delay and prior water bands, sampling without replacement. We count both lost and shortened leads. The nominal probability of preserving all improved leads at the same retention counts is 0.700. At twenty minutes it is 0.904. The small gains, shared storms and rarity of strong pairs leave the improvement uncertain.

## Reproduction

After the [response replay](response.md) run `python -m experiments.coherence`, `python -m experiments.coherence_test` and `python -m unittest discover -s tests -v`. The archived grids support offline replay. Optional source checks use `python -m experiments.coherence_data --download` and the [buoy archive](../docs/DATA.md). The new [NDBC manifest](../data/coherence_sources.csv) contains 47 retrieved files and 13 absent requests, including June–November 2026 at Muskegon. The [pressure loader](coherence_data.py) keeps only exact ten-minute ticks with valid pressure and no duplicate instant. No gap filling.

* [Timing and features](coherence.py) check each supporting pressure change against the original airport grids. Added inputs measure change in mean strength between early and late supporters, lateral width and centering, average pairwise cosine of aligned 30-minute pressure increments, profile completeness, supporting fraction and observable station count. [Muskegon forecasts](../results/coherence_muskegon.csv) use the frozen geometry.
* [Model fitting](coherence_test.py) uses standardized ridge logistic regression with unit penalty and an unpenalized intercept. The two eastern arrival models use 3,148 nominal 2010–18 forecasts with 144 positives. The paired model uses 1,934 complete comparisons with 28 positives. For the expanded eastern and paired models use the smallest fitted scores among 31 and 25 protected 2010–21 additions respectively, including both delays. A protected addition improved a warning or contained a large range. Ineligible paths cannot trigger the paired filter. The independent western veto can reject only if the entire window ends by the assumed observation cutoff. [Coefficients and thresholds](../results/coherence_models.csv)
* Forecast skill uses only available comparisons. The held-out years are 2022–26. Year omissions keep the fit fixed. In the CSV files `three` pools the three harbors, `pair` in the schedule table groups Ludington and Holland, and `same` is the strong two-shore match. Strength is signed toward the predicted change. Peak minutes are relative to issue. A blank means unavailable. Data age is simulated, and neither actual delivery time nor an uninterrupted wave path is known.
