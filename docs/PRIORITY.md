# Can we cut false hourly flags and keep the earliest detections?

[Download the interactive comparison](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.4.0/Priority.html) · [Frozen design](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/da6c626/docs/PRIORITY_PLAN.md) · [Locked coefficients](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/0456b0b/results/priority_models.csv) · [Source checks](DATA.md)

**The strongest evidence for retaining notice came from a simple two-hour gauge check.** It removed 96 of 5,476 false hourly flags (1.75%) and preserved all 104 regional detections at their original times, including 48 at least one hour early, across both ports in April through October 2010–26. That still leaves 5,380 false hours. The [longer summer record](PROPAGATION.md) includes one loss on 3 July 1999 with 84 minutes of notice.

The full score removed more false hours. At Ludington it performed well in April and missed one of only two regional October catches. It also missed an 84-minute detection in a recent summer. We keep v0.3.0 as the research baseline. None of these results supports issuing warnings.

## What changed in this test?

We fitted seven scores to 1,704 eligible regional flags at Ludington in May–September 2010–21. They contained 32 qualifying starts. We fixed the weights and thresholds before scoring the new months. We reused familiar summers to test the ranking question, then applied the same models to April and October 2010–26. Those months contributed 46,690 eligible hours and 53 qualifying swings. The [well-studied April 2018 event](https://repository.library.noaa.gov/view/noaa/76496) was already known. We repeated the comparison without that entire month.

Each hourly check aims to identify the start of a 30 cm water-level change with a reversal, 30 to under 90 minutes later. The [existing model](PROPAGATION.md) uses gauge movement and radar, including a check of storm motion against local water depth. The new scores can only rank or remove those flags. A separate experiment tests whether pressure can recover misses when the gauge has moved less than 15 cm. Every detected start maps to one original issue hour. A single storm can contribute many false hours.

## Removing flags

The full score combines gauge movement, radar, air pressure, pressure-front timing and two measures of oscillation. We chose each model’s highest training cutoff retaining at least 95% of prior catches and 95% of catches with at least an hour of lead. The test required fewer false hours and at least 90% retention in each group. Rank changes alone never count as false-hour reductions.

| Evaluation | All swings | Regional → full false hours | Reduction | Catches kept | ≥60 min kept | Full median lead |
|---|---:|---:|---:|---:|---:|---:|
| Ludington, April and October | 45 | 1,552 → 1,331 | 14.2% | 33/34 | 24/24 | 66 min |
| Ludington, excluding April 2018 | 41 | 1,490 → 1,272 | 14.6% | 29/30 | 22/22 | 66 min |
| Holland, April and October | 8 | 455 → 447 | 1.8% | 5/5 | 1/1 | 36 min |
| Ludington, summers 2022–26 | 33 | 1,116 → 926 | 17.0% | 23/25 | 4/5 | 42 min |
| Holland, summers 2022–26 | 5 | 130 → 122 | 6.2% | 3/3 | 1/1 | 54 min |

Rows overlap. In Holland the meter registered no qualifying October starts, so October detection retention cannot be assessed. The Ludington April result alone was 1,159 → 1,016 false hours, all 32 prior catches with all 23 long leads. The combined April and October check at both ports kept 38 of 39 parent catches, including all 25 long leads, while removing 229 of 2,007 false hours. The regional model already missed 14 of 53 starts. This matters when interpreting retention.

**All three additional misses** occurred at Ludington. Start times are UTC.

| Start | Original notice | Previous gauge range | Full priority |
|---|---:|---:|---|
| 26 June 2024, 15:24 | 84 min | 19.0 cm | Low |
| 6 August 2024, 03:42 | 42 min | 17.0 cm | Low |
| 18 October 2025, 13:36 | 36 min | 18.6 cm | Low |

The previously explored two-hour check keeps a regional flag if a 30-minute movement in the last two hours reached 10 cm or if the original motion and depth check passed. It retained 39/39 detections and removed 22 false hours in the new months. Across all 2010–26 summers it retained 65/65 and removed 74. Observations end six minutes before issue. Its summer performance was known when planning this test.

[All clocks and cutoff comparisons](../results/priority_cuts.csv) · [Every start and loss](../results/priority_events.csv) · [Monthly exposure](../results/priority_coverage.csv)

## What did the ranking add?

The top tier starts at the training 90th score percentile. The middle tier begins at the 70th. A 30 cm crossing in the three-hour predictor history prevents a new start under the benchmark’s six-hour separation rule. We keep these hours separate, exclude them from fitting and ranking, and protect them from score-based removal. The two-hour comparator uses its original definition. These scoring conventions imply nothing about safety during large movements.

| Ludington, April and October | Flags | Starts | Hour-ahead starts | Starts per flag |
|---|---:|---:|---:|---:|
| High | 202 | 14 | 9 | 6.93% |
| Medium | 319 | 10 | 7 | 3.13% |
| Low | 791 | 10 | 8 | 1.26% |
| Separate | 274 | 0 | 0 | — |

The high tier held 15.4% of the 1,312 rankable flags and 41.2% of the 34 regional catches. At Holland that same threshold put 271 of 366 rankable flags in the top tier, including five detections. The later Ludington summers put only six of 25 detections in the highest tier and none of the five hour-ahead detections. Priority did not transfer consistently between ports and seasons.

**Attribution remains unresolved.** Average precision measures how well a score ranks positive cases across thresholds. The full score reached 8.65% on the new Ludington months, compared with 8.21% using gauge and radar, 8.99% with pressure but without the oscillation features, and 9.26% when the airport track alone was removed from the full model. The paired full-minus-radar difference was +0.44 percentage points, with a 2.5th–97.5th percentile range of −5.73 to +4.44 points. Reversing the station order achieved 9.03%. An apparent reduction at one selected cutoff cannot be attributed to a particular physical feature.

[Ranking results](../results/priority_rank.csv) · [Each tier](../results/priority_tiers.csv) · [Paired year resampling](../results/priority_paired.csv) · [Flag ledger](../results/priority_flags.csv)

## Can pressure recover starts missed on quiet water?

We evaluated all 153,708 eligible hours below the 15 cm gauge threshold in April–October 2010–26. The standard seven-airport pressure test requires at least three supporting stations. In recent summers it added two Ludington catches for 128 false hours and one Holland catch for 265 false hours. Some missed starts have no airport coverage. When coverage is insufficient the extra route stays inactive.

After examining the quiet-hour results we tested 800 pressure tracks with preceding movement of 10 to under 15 cm. Requiring the original radar motion and depth match gave the following **exploratory** additions.

| Harbor and period | Added catches | Extra false hours | Net false hours if paired with the two-hour check |
|---|---:|---:|---:|
| Ludington, summers 2022–26 | 1 | 21 | 8 fewer |
| Ludington, all summers 2010–26 | 4 | 84 | 24 more |
| Holland, summers 2022–26 | 1 | 23 | 18 more |
| Holland, all summers 2010–26 | 1 | 66 | 52 more |
| Ludington, April and October | 1 | 21 | 4 more |
| Holland, April and October | 1 | 53 | 48 more |

All seven distinct added catches had 30–54 minutes of notice. The recent Ludington result looks promising in isolation. It did not hold in the full summer record or at Holland. We do not count a newly detected event as compensation for losing an earlier one.

[All quiet-hour tests](../results/quiet_checks.csv) · [Gauge floors examined](../results/quiet_floors.csv) · [Radar confirmation and net burden](../results/quiet_confirmation.csv) · [Candidate ledger](../results/quiet_candidates.csv)

## Reproduction and limits

- [Predictors](../study/priority_features.py) use 31 six-minute observations ending six minutes before issue. Gauge features are the three-hour and final-hour maximum 30-minute ranges and RMS six-minute movement. The radar inputs are strong reflectivity, stable projected motion and depth agreement. Weather adds maximum absolute local six-minute pressure change in the last hour plus the [airport track](PROPAGATION.md) ending ten minutes before issue. Missing inputs use the corresponding training mean. A delayed comparison withholds 20 more minutes of airport observations.
- Oscillation concentration is the largest discrete Fourier power in the 18–90 minute band as a fraction of nonzero-frequency power after linear detrending and a Hann window. Growth is the log ratio of detrended standard deviations in the final and initial eleven samples, adding 1 cm to both. These are short-history summaries. They do not establish a harbor’s resonant modes.
- [Scores](../study/priority.py) are uncalibrated logistic decision values with a ridge penalty of twice the sum of squared standardized slopes. The intercept is unpenalized. Higher scores get higher priority. Ties stay together. Average precision sums precision times recall increments at distinct thresholds. Two thousand paired resamples of entire years keep April and October together. Intervals are blank when even one draw has no detections. Scores remain fixed during resampling. This does not account for every source of model selection uncertainty.
- In a separate exploratory [stability check](../results/priority_stability.csv), 11/12 fits omitting one training summer passed both retention tests and reduced false hours in the new Ludington months. None did so in its recent summers. Omitting both April 2025 and April 2026 to check weather gaps kept 23/24 and 16/16 hour-ahead Ludington detections, reducing false hours 15.3%.
- The study uses archive observation times. [IEM’s ASOS archive](https://mesonet.agron.iastate.edu/ASOS/) is delayed. Missing data, verification delays, same-storm dependence and earlier exposure to the summer outcomes limit generalization. No alerts are sent. A gauge swing alone does not establish a meteotsunami or hazard arrival.
