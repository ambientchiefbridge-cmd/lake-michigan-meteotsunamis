# Does a moving period buy more notice?

[Download the interactive replay](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.6.0/Dynamic.html) · [Primary plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/dd57d14/docs/DYNAMIC_PLAN.md) · [Locked fits](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/tree/f3bc4df/results) · [Additional experiment](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/f152cf3/docs/CONTINUATION_PLAN.md) · [Source audits](DATA.md)

**Updating the estimated period at each check did little.** The moving model removed five more false hours than the fixed v0.5 model in 2022–26. A single shift to each harbor’s training average produced identical decisions. The newly collected March and November records then exposed a missed 84-minute detection in both models.

The more useful finding was that an hour classified as false can open a successful three-hour watch. A separate test that recognized continuing oscillations reduced false hours, but it eliminated a 138-minute watch. We would keep the original regional schedule for research and separately mark potentially redundant updates. These tests do not support suppressing public warnings.

## Two clocks give different answers

The regional parent is the [v0.3 radar and gauge rule](PROPAGATION.md). Each hourly flag gets credit for a qualifying swing starting 30 to under 90 minutes later. A three-hour watch covers starts 30 to under 210 minutes later and suppresses repeat messages during its three hours. Changing one flag can move later watch start times. The archive clock measures lead to an observed gauge swing, with no guarantee of weather attribution, hazard arrival time or live data availability.

The following totals count each harbor-hour once. They use annual refits from 2016–26, the two earlier 2000–09 panels, March and November 2010–26, and an additional Ludington summer check in 1998–99. They exclude the overlapping fixed 2022–26 replay. Some panels apply the fitted model to earlier years. These are descriptive totals over 246,595 distinct eligible hours and 265 qualifying swings.

| Method | False hours | Hourly catches | ≥60 min | False watches | Watch catches | Watches delayed vs regional |
|---|---:|---:|---:|---:|---:|---:|
| Original regional | 9,224 | 190 | 86 | 3,377 | 198 | 0 |
| Fixed v0.5 | 8,994 | 188 | 84 | 3,310 | 197 | 2 |
| Moving period | 8,976 | 188 | 84 | 3,307 | 197 | 2 |
| Constant training average | 8,973 | 188 | 84 | 3,307 | 197 | 2 |
| Fixed v0.5 plus continuation | 8,821 | 188 | 84 | 3,293 | 196 | 4 |
| Same, keeping watch starts | 8,945 | 189 | 85 | 3,377 | 198 | 0 |
| Standalone continuation | 9,051 | 190 | 86 | 3,359 | 197 | 3 |
| Standalone, keeping watch starts | 9,093 | 190 | 86 | 3,377 | 198 | 0 |

The last row removed **131 repeat false hours (1.42%)** and preserved all 190 original hourly hits, including all 86 with an hour of notice. Every removed hour was at Ludington. The method leaves all watch openings in place by construction, so the number of false watches stays the same. It also leaves the parent’s 75 missed swings unresolved. It has 99 more false hours than the fixed model, which missed two additional hourly detections.

The continuation comparisons, the rule preserving openings and the 1998–99 stress test were exploratory. The last row was devised after observing failures. It needs independent validation. The 1998–99 archive has no eligible Holland hours and lacks the airport history required to suppress a flag under the standalone continuation rule. The older two-hour filter still acts on those years.

[Every hourly result](../results/dynamic_counts.csv) · [Starts with original leads](../results/dynamic_events.csv) · [Watch counts](../results/dynamic_watches.csv) · [Watch leads](../results/dynamic_watch_leads.csv)

## What changed in the new seasons?

After publishing the coefficients, we scored March and November at both ports for the first time. The 46,813 eligible hours contained 23 qualifying swings. The seasons are new, and some calendar years overlap the training years. We assigned the April settings to March and the October settings to November as planned.

| Seasonal test | Swings | Regional catches | Regional false | Fixed false | Moving false | Moving catches |
|---|---:|---:|---:|---:|---:|---:|
| March | 19 | 12 | 743 | 727 | 728 | 12 |
| November | 4 | 1 | 304 | 279 | 271 | 0 |
| Total | 23 | 13 | 1,047 | 1,006 | 999 | 12 |

Both fixed and moving scores removed the only regional November detection, at Ludington on **17 November 2013**. The 21:00 UTC check had a preceding range of 15.4 cm and an 84-minute lead to the 22:24 start. The two-hour check kept it. A standalone wave test would also have kept it. At Holland there were four March swings and no qualifying November swings.

### How much did the changing period itself help?

All score rows below use the same conservative training policy and the two-hour check. Each score was refitted with its own cutoff. The first two rows overlap and should be compared separately.

| Panel | Fixed false | Constant training average | Moving false | Moving catches / regional | ≥60 min kept |
|---|---:|---:|---:|---:|---:|
| Fixed 2022–26 | 2,045 | 2,040 | 2,040 | 48/48 | 20/20 |
| Annual refits 2016–26 | 3,720 | 3,718 | 3,717 | 78/78 | 35/35 |
| Summers 2000–09 | 2,676 | 2,669 | 2,671 | 60/60 | 27/27 |
| April and October 2000–09 | 1,017 | 1,014 | 1,014 | 26/26 | 9/9 |
| March and November 2010–26 | 1,006 | 997 | 999 | 12/13 | 7/8 |
| Summers 1998–99 | 575 | 575 | 575 | 12/13 | 6/7 |

In the fixed recent replay, using level alone saved five hours, preceding motion alone saved four and heading alone saved seven, relative to v0.5. All kept 48/48. Reversing the joint frequency shift saved eight and lost a catch. Original usable headings covered 421/2,451 rankable training flags at Ludington and 185/513 at Holland. Missing directions contribute zero after centering.

The moving model estimated a central 90% range of 55.56–57.10 minutes for Ludington and 26.02–26.18 minutes for Holland on recent rankable flags. At Ludington the moving fit explained an average 43.35% of detrended variation compared with 43.19% using the constant training average. At Holland the corresponding values were 4.91% and 4.92%. A short record can reflect several motions. These estimates cannot identify a physical harbor mode.

Five thousand paired resamples of calendar years, with ports kept together, gave a middle 95% range of 1 to 9 additional false hours saved by the moving fit over v0.5 in the five recent years. With annual refits that range ran from four more to eleven fewer false hours. Resampling fixed decisions does not cover training variability. Dropping one training year at a time, the moving model preserved every recent hourly catch in 8/12 fits versus 10/12 for the fixed model. No omitted-year fit was selected for publication as a replacement.

[Period diagnostics](../results/dynamic_periods.csv) · [Year resampling](../results/dynamic_paired.csv) · [Training-year deletions](../results/dynamic_stability.csv)

## A different test for continuing oscillations

After examining the earlier period comparisons, we specified a waveform test before scoring the new months. An existing wave must explain both the first two hours and the last hour of observed motion. The screen also requires non-increasing movement, no strong radar echo, no detected airport pressure track and a local pressure change below the stated limit. Missing evidence prevents removal.

- **Recent replay.** Adding the moving continuation screen to v0.5 removed 36 of 2,045 false hours with all 48 catches and only three fewer false watches. Using a fixed period removed 35 hours. Weather screening alone lost 14 recent detections, including seven long leads.
- **New months.** The moving continuation screen removed a further 49 of 1,006 false hours. It inherited the November miss. The standalone version removed 49 of 1,047 regional false hours and retained all 13 catches.
- **Earlier years.** On 20 June 2009, the 17:00 UTC Ludington flag came 138 minutes before the 19:18 start. It counted as false on the one-hour clock. The continuation screen removed it and lost the watch. In the rolling replay, it shortened watch lead by 60 minutes on 15 April and 3 May 2018, and 120 minutes on 8 September 2021, relative to v0.5.
- **Preserving openings.** A later exploratory comparison kept the first regional issue at each harbor and the first eligible regional flag at least three hours after each opening. This uses only previous issue times, including openings later classified as incomplete. Combined with the continuation and v0.5 filters, this restored the November catch and preserved 177/177 hourly detections on the four disjoint 2000–26 panels while removing 54 more false hours than v0.5. On 3 July 1999 the 12:00 UTC watch still gave 144 minutes of notice, but the two-hour filter discarded the 13:00 flag with 84 minutes of notice. Preserving openings alone cannot protect every hourly detection.

## Reproduction details

1. [Training](../study/dynamic.py) uses the same rankable regional flags, v0.5 features and logistic penalty as the [fixed model](RESONANCE.md). The fixed 2010–21 fit includes 2,964 flags and 56 detections. The annual fits hold out both ports together. Every prior fixed score and decision is checked against the previous release.
2. [Frequency estimation](../study/dynamic_period.py) uses 17 trial frequencies around each training-only peak, weighting by the square of the fraction of detrended variation explained. A site-specific ridge fit predicts this frequency from mean water level, prior log variability and projected radar direction. The last gauge reading is six minutes before issue. The short-record frequency target is used for training and diagnostics only. Level comes from the same 31-sample window as the target, so waveform fit measures agreement within observed history.
3. [Continuation](../study/continuation.py) fits trend and harmonic terms to 21 samples ending 66 minutes before issue and extrapolates ten more. Moving inputs use that earlier cutoff and a neutral heading. The fit must explain at least half the detrended variance, and the projection must halve squared error relative to the last ten observations’ own mean. No future readings enter the decision. The report lets readers inspect every screened waveform and regional catch.
4. [Scoring](../study/dynamic_replay.py) publishes paired decisions for each hour and [replays watches](../study/dynamic_watches.py) independently. The middle 95% resampling ranges use year blocks. Multiple hours can come from one storm. No independent storm-level validation or live delivery test was performed.

[Period coefficients](../results/dynamic_drivers.csv) · [Score parameters](../results/dynamic_models.csv) · [All flag decisions](../results/dynamic_flags.csv) · [Coverage](../results/dynamic_coverage.csv)
