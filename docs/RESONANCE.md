# How much notice survives seasonal calibration and local oscillation screening?

[Interactive comparison](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.5.0/Resonance.html) · [Original plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/f9e1b81/docs/RESONANCE_PLAN.md) · [Additional archive test](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/ebf3692/docs/RESONANCE_EXTENSION.md) · [Source audits](DATA.md)

**In 2022–26 the conservative joint score removed another 24 of the 2,069 false hours left by the two-hour gauge check (1.16%).** All 48 detections stayed at their original issue times, including all 20 with at least 60 minutes of lead. The regional benchmark had already missed 19 of 67 qualifying swings. The primary cutoff lost three more.

We would retain the conservative combination as a research candidate. The increase in hourly precision is small. Even after filtering, 2,045 of 2,093 flagged hours had no qualifying start in the target window. The data cannot establish that harbor resonance caused the improvement.

## What did the two tests measure?

Each hourly flag requires a gauge swing starting 30 to under 90 minutes later for credit. The [existing definition](METHODS.md) includes a 30 cm change within 30 minutes and a subsequent reversal. One storm can contribute many false hours. The new filters can remove a flag and cannot issue it later or recover a missed start. Strict preservation requires keeping every regional detection at the same hour.

The [two-hour rule](PRIORITY.md) keeps a regional flag when the last two hours contain a 10 cm movement within 30 minutes or the radar motion and depth test passes. We applied the joint score on top of that check. The conservative cutoff removes a flag only if its fitted odds are below half the odds at the lowest-scoring training detection. We specified this margin and both other cutoffs before computing the new scores.

| Two harbors | Hours | All swings | Regional false hours | Two-hour check | With conservative joint score | Extra saved | Catches kept | ≥60 min kept |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Fixed 2022–26 | 48,989 | 67 | 2,115 | 2,069 | 2,045 | 24 | 48/48 | 20/20 |
| Annual refits 2016–26 | 105,042 | 109 | 3,836 | 3,760 | 3,720 | 40 | 78/78 | 35/35 |
| Summers 2000–09 | 62,084 | 79 | 2,718 | 2,679 | 2,676 | 3 | 60/60 | 27/27 |
| New April and October 2000–09 | 25,357 | 38 | 1,038 | 1,032 | 1,017 | 15 | 26/26 | 9/9 |

The first two rows overlap. The last three rows together cover 192,483 distinct harbor-hours. They show 58 additional false hours removed out of 7,471 (0.78%) and 164/164 regional catches kept, including 71/71 at least an hour early. These are descriptive totals across different fitting schedules and time directions. Older records test backward transfer. Neither harbor had its own separate fit. Holland had no qualifying swings in either older panel.

- **Recent Ludington** fell from 1,768 false hours after the two-hour check to 1,757, with 43/43 catches and 19/19 hour-ahead catches. **Recent Holland** fell from 301 to 288 with 5/5 and 1/1 respectively. Median lead across the two sites stayed at 54 minutes.
- **New archive** results followed [publication of all fitted parameters](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/ebf3692/results/resonance_models.csv) and selection of the conservative combination. All 15 additional savings occurred in October, bringing 311 false hours down to 296 while keeping six catches. April kept all 20 catches and saved no additional hours. Excluding October 2003, the only month with missing radar in this extension, leaves the same 15 additional savings and 26 catches.
- **Earlier exception** outside these panels is still relevant. The two-hour check itself lost an 84-minute detection in [July 1999](PROPAGATION.md). The new intersection would inherit that loss.

[All comparisons by harbor, year and season](../results/resonance_counts.csv) · [Every eligible start](../results/resonance_events.csv) · [Monthly coverage](../results/resonance_coverage.csv)

## Where is the trade-off?

The primary cutoff is the lowest score among training catches. The 95% cutoff allows up to 5% losses separately among all training detections and those at least an hour early. Ties are kept. All joint rows below also use the two-hour check.

| April–October 2022–26 | False hours | Reduction vs regional | Catches kept | ≥60 min kept |
|---|---:|---:|---:|---:|
| Regional benchmark | 2,115 | — | 48/48 | 20/20 |
| Two-hour check | 2,069 | 2.17% | 48/48 | 20/20 |
| Conservative joint | 2,045 | 3.31% | 48/48 | 20/20 |
| Primary joint | 1,829 | 13.52% | 45/48 | 20/20 |
| 95% joint | 1,602 | 24.26% | 42/48 | 18/20 |

The primary combination lost the 42-minute detection at Ludington on 6 August 2024 at 03:42 UTC, the 36-minute one there on 18 October 2025 at 13:36 UTC and the 36-minute one at Holland on 12 June 2026 at 10:36 UTC. It retained the 84-minute case on 26 June 2024 that the earlier full model missed. It also kept all 26 catches in the new archive while removing 124 of 1,038 false hours. Its recent losses rule it out under strict preservation.

The conservative joint **score alone** removed 30 false hours in 2022–26. Six overlapped with the two-hour check, leaving 24 distinct additional savings across 14 harbor-days. Simply adding both reductions would overstate the gain.

## Does the local period matter?

This comparison holds the gauge check and training cutoff rule constant. Every entry shows **extra false hours removed beyond the two-hour check / additional missed catches**. Each fit has its own training cutoff.

| Conservative fit | Recent | Annual refits | Older summers | New April and October |
|---|---:|---:|---:|---:|
| Pooled | 40 / 1 | 39 / 0 | 18 / 0 | 6 / 0 |
| Seasonal offsets | 51 / 2 | 31 / 0 | 15 / 0 | 30 / 0 |
| Local period | 8 / 0 | 28 / 0 | 2 / 0 | 0 / 0 |
| Seasonal and local | 24 / 0 | 40 / 0 | 3 / 0 | 15 / 0 |
| Seasonal and swapped periods | 84 / 2 | 102 / 1 | 20 / 0 | 33 / 0 |

The joint fit preserved two recent detections lost with seasonal offsets alone. Swapping the harbor periods also lost two recent detections. In the new archive, seasonal adjustment alone saved twice as many extra false hours as the joint fit, at the same retention. The annual refits improved on the pooled fit by just one false hour. There is no consistent advantage from matching the local period.

**Calibration and ranking** give a similar caution. On rankable recent hours the joint model estimated a mean 2.10% chance of a qualifying start versus 2.61% observed. Average precision rose from 6.25% pooled to 7.19% joint, and the Brier score improved from 0.02559 to 0.02539. In the new archive, average precision fell from 5.31% to 4.93% and Brier worsened from 0.02993 to 0.03003. These scores are conditional on a regional flag and prior movement under 30 cm.

[Calibration by season](../results/resonance_calibration.csv) · [All fitted parameters](../results/resonance_models.csv) · [Scores and individual decisions](../results/resonance_flags.csv)

## How sensitive are the findings?

Five thousand paired resamples of whole calendar years keep the harbors together. With models fixed, the middle 95% of additional false hours removed by the conservative combination ranged from 14 to 36 over five recent years and 3 to 32 over the ten years of new April and October data. In the annual refits the difference relative to season alone ranged from 6 fewer to 24 more false hours saved. These are descriptive resampling ranges. Resampling years with zero observed losses cannot predict the risk of a first loss.

As an exploratory check we dropped each of the 12 training years in turn, re-estimated the spectra, refitted and reapplied the training cutoff rules. Ten of 12 conservative refits retained all recent detections. Omitting 2011 or 2021 lost the same 42-minute August 2024 catch. No hour-ahead catch was lost. All 12 retained all catches in both earlier panels. No refit was chosen to replace the frozen model.

[Paired year resampling](../results/resonance_paired.csv) · [Training-year omissions](../results/resonance_stability.csv)

### Would a three-hour watch be delayed?

We separately reran the [original watch clock](METHODS.md), which blocks repeats for three hours and credits starts 30 to under 210 minutes later. We excluded incomplete watches from hit and false counts. Relative to the two-hour check, the conservative combination lowered recent false watches from 748 to 740 with all 50 detections at identical times and 11 incomplete watches under each method. The primary combination reached 679, lost one watch detection and delayed three others.

The conservative addition preserved the two-hour rule’s exact watch times in every panel. The two-hour rule itself changed five watch times relative to regional in the 2000s, including two delays. On 9 April 2001 it shortened lead from 156 to 36 minutes. Hourly and watch totals use different clocks and cannot be combined.

[Watch results](../results/resonance_watches.csv) · [Individual watch leads in minutes](../results/resonance_watch_leads.csv)

## How the score was built

- **Timing.** We fitted on both harbors in April–October 2010–21, using 2,964 rankable regional flags containing 56 starts. The rolling comparison instead fitted on 2010 through the year before each test. Both harbors always move together. The historical v0.4 full score is a fixed reference, with some training overlap in the annual refit panel. The previous outcomes were known when designing the experiment. Only the additional April and October archive was scored for the first time after choosing the conservative combination.
- **Season.** [Bechle, Kristovich and Wu](https://doi.org/10.1002/2015JC011317) reported an April–June peak at both sites. We separated April and October because of the distinct archive windows and used May–June and July–September as the other two groups. The [v0.4 features](PRIORITY.md) plus a Holland indicator form the pooled fit. Seasonal fits add four calendar indicators and their interactions with Holland. Centering and the same ridge penalty shrink sparse offsets toward the common model. We keep these indicators unscaled. Other covariates use training means for missing values and training standard deviations for scaling. The prior 30 cm crossing exclusion and pass-through are unchanged.
- **Period.** We averaged normalized spectra of 4,724 complete, varying half-days at Ludington and 4,468 at Holland, giving each training year equal weight within site. Each block had 120 samples, linear detrending and a Hann taper. Among local power maxima at 8–40 cycles per 12 hours, we selected the peak with largest power divided by the mean power 3–5 bins on either side. The selected bins corresponded to 55.4 and 25.7 minutes. Ludington’s yearly winner was within one frequency bin in 12/12 years, Holland’s in 4/12. Swapping these periods tests specificity. Single-station peaks alone cannot identify physical harbor resonance or attribute a swing to a meteotsunami.
- **Predictors.** At each check, a sinusoid and linear trend fit the previous 31 six-minute observations, ending six minutes before issue. The features are the fraction of detrended variance explained and the change in log amplitude between the first and last 16 points, sharing the middle point. We add 1 cm before taking logs. The six-minute grid and three-hour record limit frequency resolution.
- **Limits.** Archive time is used throughout. Data delivery delays could reduce usable lead. The seasonal offsets and local signal may also reflect differences in recording, storm mix or station coverage. Tests are retrospective. No public warnings are issued.

[Training spectra](../results/resonance_spectrum.csv) · [Annual support](../results/resonance_support.csv) · [Signal calculations](../study/harbor.py) · [Models](../study/resonance.py) · [Scoring](../study/resonance_metrics.py)
