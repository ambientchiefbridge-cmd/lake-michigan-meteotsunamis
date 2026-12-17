# Can we separate a continuing episode from a new watch?

`status: unvalidated-hypothesis`

**Keep all the warnings.** On the five-season historical sensor schedule, a past-only label picked out 36 of 61 repeat-swing windows. It retained all 65 existing warnings at their original times. A separate attempt to cancel apparently quiet watches removed seven proxy false alarms and lost a 96-minute warning. None of the eight canceled windows was gauge-quiet.

[Plan frozen before scoring](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/272220a/experiments/episodes-plan.md) · [Scores, individual years and year omissions](../results/episode_scores.csv) · [Every decision](../results/episode_messages.csv) · [All notice times including misses](../results/episode_leads.csv) · [Camera checks](../results/episode_views.csv)

The [Calumet Harbor transfer test](calumet.md) found 477 of 632 repeat windows. A separate audit there and at Port Inland identified 17 later swings hidden by the six-hour grouping.

The [oscillation forecast](phase.md) checked whether recent motion actually predicted the next swing. A single continuing wave got the direction right in only 22 of 61 repeat windows at Ludington and Holland.

## Two separate decisions

A message covers possible starts from 30 minutes after issue through the remainder of its original one-, two- or three-hour slot, excluding its end. The latest crossing of a 30 cm range can come 30 minutes after the last eligible start.

1. **Describe a recent crossing.** Use 31 six-minute levels ending six minutes before issue. If a 30-minute range already reached 30 cm and even the latest possible crossing would be within six hours of that reading, label this message an update. In a three-hour slot this allows an age up to 126 minutes. A shorter slot can qualify on an older reading within the same input history. A zero in `age_min` means none seen in that history. No message is removed.
2. **Test withholding likely quiet watches.** For every remaining message, evaluate one logistic model trained only on April–October 2010–17 at Holland and Ludington. Predict whether *all* half-hour ranges beginning in the forecast interval will stay below 10 cm. The inputs are prior half-hour peak ranges in each of the last three hours and across them, the full range, the latest half-hour range, recent and earlier root mean square changes, absolute last-hour change, slot duration and supplement flag. Gauge features are in mm. Use standardized columns, unit ridge penalty and an unpenalized intercept. The 661 training messages contained 29 quiet windows. On April–October 2018–21, take the highest score among the 43 eligible calibration messages with any 30 cm start. Simulate cancellation only above that boundary (0.191429 rounded). This is a ranking score. It is a low cutoff for a decision with a high cost of error. There was no threshold sweep. The simulation keeps the original message slots fixed, so a cancellation cannot trigger a replacement warning.

The update rule exploits the benchmark's six-hour separation by construction. Its zero loss on new gauge starts is a consistency check. It does not prove a fresh physical disturbance cannot occur. The actionable distinction is whether a recent crossing was already recorded. **Updates must retain the warning and expiry.** Even a message classified as an update can be the first communication someone receives.

## What happened after issue?

The 1,051 scored v0.9 messages at Ludington and Holland in 2022–26 separate as follows. The last two columns split the original watches in the hypothetical cancellation test.

| Observed window | All messages | Update | Retained watch | Would cancel |
|---|---:|---:|---:|---:|
| Fresh 30 cm start including short reversal | 66 | 0 | 65 | 1 |
| Repeat inside cluster, without fresh start | 61 | 36 | 25 | 0 |
| Gauge quiet below 10 cm | 37 | 0 | 37 | 0 |
| Other motion, status unresolved | 887 | 93 | 787 | 7 |
| Total | 1,051 | 129 | 914 | 8 |

We count the first crossing of each contiguous run above the threshold, using the same start, validity and season boundaries as the underlying study. A window with both kinds is counted as fresh. Of 66 fresh windows, 65 met the official reversal requirement. The other was the [April 28 Holland beach advance](shoreline.md). It remained a fresh watch. The 986 official false messages consist of that one, 61 repeats, 37 quiet and 887 other windows.

A repeat followed 36/129 updates (27.9%) and 25/922 other messages (2.7%). The grouping enriches for repeat motion but 93 updates lacked another qualifying start. We separately looked for crossings after an intervening calm hour, with all ten trailing half-hour ranges under 10 cm before onset. None of the recent repeat starts met that check. The earlier sample contained a counterexample at Ludington on April 19, 2002. An 08:00 update preceded renewed motion at 09:42 UTC. Downgrading it would have obscured 102 minutes of notice for a return after calm.

Five of the unresolved windows also had a 30 cm half-hour range but no distinct qualifying onset inside the target. Range alone cannot identify a new episode. In this split all 61 repeat windows contained at least one crossing that met the reversal rule.

### What the cancellation cost

The September 13, 2025 Ludington watch issued at 19:00 UTC preceded a 31.7 cm fall beginning at 20:36 and crossing at 21:06. The score of 0.274919 would have canceled it. This cost the entire 96-minute warning. The other seven canceled messages had subsequent peak ranges of 11.2–24.4 cm. A random cancellation of the same number among eligible messages at each harbor in each year would lose 0.55 starts and remove 0.36 gauge-quiet messages in expectation. The quiet score's recent area under the ROC curve was 0.654. Omitting 2025 alone removed the loss. No new prediction rule was chosen using the omissions.

| 62,942 eligible hours | Starts / 83 | At least 60 min | False messages | Precision | False / 720 h | After cancellation, reached / false |
|---|---:|---:|---:|---:|---:|---:|
| Plain 17 cm | 60 | 47 | 1,248 | 4.59% | 14.28 | 59 / 1,231 |
| v0.7 reference | 61 | 46 | 979 | 5.87% | 11.20 | 60 / 972 |
| v0.9 historical sensors | 65 | 47 | 986 | 6.18% | 11.28 | 64 / 979 |

The sensor schedule's precision declined to 6.14%. Its 47 warnings of at least an hour fell to 46. All four additional pressure detections were retained. The update-only version leaves every original metric unchanged.

## Transfer and older records

| Sample | Schedule | Reached / starts | False | Precision | False / 720 h | Repeats labeled / total | Canceled | Quiet among canceled | Lost starts |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Earlier two-harbor evaluation | Plain 17 cm | 108 / 140 | 2,176 | 4.73% | 12.28 | 106 / 172 | 52 | 12 | 0 |
| Earlier two-harbor evaluation | v0.7 | 107 / 140 | 1,727 | 5.83% | 9.74 | 108 / 169 | 21 | 2 | 0 |
| Earlier two-harbor evaluation | v0.9 | 109 / 140 | 1,720 | 5.96% | 9.71 | 108 / 170 | 20 | 2 | 0 |
| Port Inland 2010–21 | Plain 17 cm | 21 / 38 | 656 | 3.10% | 6.21 | 13 / 21 | 11 | 3 | 0 |
| Port Inland 2022–26 | Plain 17 cm | 7 / 12 | 297 | 2.30% | 6.73 | 5 / 12 | 6 | 0 | 0 |

The earlier two-harbor split is the 127,600 eligible hours before 2022 outside training and calibration. It includes March and November during those years. Older records are a retrospective stress test. Only the local gauge schedule transfers to Port Inland. Reported omissions remove a year of scored messages and starts with the model frozen. All original slots, misses, censored exclusions and nominal sampling assumptions are preserved.

## Independent shoreline evidence

Only the September 15, 2026 11:00 UTC Holland watch met all three checks for a plausible quiet case. The maximum future half-hour range was 8.5 cm. The [12:00](https://coastalimaging.erdc.dren.mil/holland/Raw/Obliques/c1/2026_09_15/20260915T120000Z.holland.c1.snap.jpg), [13:00](https://coastalimaging.erdc.dren.mil/holland/Raw/Obliques/c1/2026_09_15/20260915T130000Z.holland.c1.snap.jpg) and [14:00](https://coastalimaging.erdc.dren.mil/holland/Raw/Obliques/c1/2026_09_15/20260915T140000Z.holland.c1.snap.jpg) snapshots showed no clear incursion. All 18 one-hour buoy comparisons were available. The maximum increase was 16 cm, though significant waves reached 1.74 m. We cannot confirm a genuinely uneventful beach between frames. The model kept this watch.

To check the sensitivity of the camera screen we also queried the hours from three before through four after each onset hour at Holland from 2024 on. Eleven onsets include eight benchmark starts, two repeats in false windows and the short reversal. We obtained 35 snapshots with matching time exposures across 82 distinct hours. Six onsets had a frame within an hour on each side, four after excluding limited visibility. There was no usable pair around either repeat. Only the known April case shows clear connected advance. A pool visible after the June 11, 2026 start is inconclusive. The hourly record is too sparse to validate a three-way shoreline classifier. The biggest gap remains continuous observation at Ludington.

## Reproduce

Run `python -m experiments.episodes` after the existing replay, then `python -m unittest discover -s tests -v`. No network is required. The [model](../results/episode_model.csv) is regenerated from the original measurements. Labels are evaluated after prediction. The [onset annotations](../data/episode_annotations.csv) record the single-reviewer visual assessment and UTC times read from local overlays. The [manifest](../data/episode_camera.csv) includes unsuccessful requests and image hashes. Use `python -m experiments.episode_camera` for an optional archive refresh. Imagery stays in the ignored cache. No model release or operational warning change was made.
