# Does an evolving pressure front help?

`status: unvalidated-hypothesis`

The [arrival study](nowcast.md) tests radar motion, wind stress and five-minute pressure updates against this forecast. It also checks where the modeled wave goes when a timing correction cancels a warning.

**A changing pressure field removed 26 / 22 false alerts with every minute of notice intact in the nine-site replay.** The [previous constant step](energy.md) removed 3 / 1. Most of the difference was already present when we simply averaged aligned pressure histories across all passed airports. At two new barometers the model struggled to predict the timing of the actual pressure wave. The new water gauge recorded no qualifying starts. Keep the reference unchanged.

Pairs throughout give **10 / 20 minutes of simulated airport reporting delay**. Both replays cover the same water events. Counts cannot be added across delays.

[Plan before scoring](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/82d0710/experiments/evolution-plan.md) · [Frozen forecasts](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/tree/bba8f51/results) · [Mackinaw City plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/f3cb0fd/experiments/mackinaw-plan.md) · [Calibration check](evolution-sensitivity-plan.md)

## The decision at nine harbors

March–November 2022–26 includes 286,831 eligible harbor-hours and 312 distinct starts. A start requires 30 cm of motion within a half hour, a reversal of at least 15 cm within an hour and six hours of separation. The second outcome counts a 30 cm half-hour range even during continuing motion. A false message refers to the start benchmark. Neither outcome establishes meteotsunami attribution or conditions at a beach.

The parent combines archived v0.9 at Ludington and Holland with the plain gauge elsewhere. The [airport model](upstream.md) adds notices, and the [two-shore screen](coherence.md) filters them at three harbors. All new methods act only on the remaining airport messages. Preserve the time of every retained message. Each row below uses the same exposure. Precision is distinct starts reached divided by all messages, including duplicates.

| Schedule | Reached | ≥60 min | False | Precision | False per 720 h |
|---|---:|---:|---:|---:|---:|
| Plain 17 cm gauge at all nine | 240 / 240 | 188 / 188 | 4,919 / 4,919 | 4.65 / 4.65% | 12.35 / 12.35 |
| Plain + airports and two-shore | 261 / 258 | 203 / 196 | 5,801 / 5,753 | 4.30 / 4.29% | 14.56 / 14.44 |
| Plain + airports, two-shore and fading field | 261 / 258 | 203 / 196 | 5,775 / 5,731 | 4.32 / 4.31% | 14.50 / 14.39 |
| Parent | 245 / 245 | 188 / 188 | 4,657 / 4,657 | 5.00 / 5.00% | 11.69 / 11.69 |
| Parent + airports and two-shore | 261 / 257 | 200 / 195 | 5,526 / 5,480 | 4.51 / 4.47% | 13.87 / 13.76 |
| Then constant step | 261 / 257 | 200 / 195 | 5,523 / 5,479 | 4.51 / 4.48% | 13.86 / 13.75 |
| Instead use fading field | 261 / 257 | 200 / 195 | 5,500 / 5,458 | 4.53 / 4.49% | 13.81 / 13.70 |

The fading field removed 3.0% / 2.7% of the 869 / 823 extra false messages, or 0.47% / 0.40% of all false messages. It retained all 29 / 26 airport alerts preceding large motion. The largest subsequent ranges among canceled alerts were 25.4 / 24.9 cm. Calumet Harbor accounted for 19 / 11 cancellations and Kewaunee for 5 / 7. No cancellations came from Holland, Ludington or Sturgeon Bay Canal.

## What changed in the simulation?

The [Lake Michigan disturbance literature](https://doi.org/10.1002/2016JC011979) motivates testing spatial structure and propagation. [A Great Lakes case study](https://www.nature.com/articles/s41598-019-38716-2) also included wind. Here we isolate pressure. The model starts from rest and includes closed-boundary wave reflections and a local damped oscillator. No wind stress, open-channel exchange, downstream measurements or future pressure observations enter the forecast.

1. For each of 33,494 frozen tracks, align the 20 airport records by the predicted front passage. Include airports whose predicted jump ends between three hours before issue and the data cutoff. At each, take up to twelve signed five-minute pressure changes covering −30 to +30 minutes around passage. The trailing changes are available from earlier stations. Slice the input at the cutoff first. All tracks had at least one valid observation at every phase.
2. At each of six nodes along the west and east edges of the wet grid at north, middle and south, weight each available change by `exp(−0.5 × (distance_km / 125)²)`. The primary fading field divides the weighted sum by one plus the sum of weights. This extra unit of weight at zero change weakens the signal with sparse or distant evidence. The 125 km scale and unit shrinkage are assumptions. The field estimates how conditions vary in space from available observations. It cannot observe the front's later evolution.
3. Interpolate bilinearly across the lake. A linear solver makes it possible to add shifted and scaled responses for each increment. We ran 546 unit simulations, six spatial weights for each of 91 speed and heading pairs. Each step rises smoothly over five minutes. The [numerical checks](../results/evolution_balance.csv) cover work, energy and mean elevation. The test suite compares superposition with direct forcing.
4. Measure the largest modeled half-hour range in the ten gauge windows starting 30 to under 90 minutes after issue. Apply the minimum among 128 protected 2010–21 airport additions across both data ages. This protects every calibration message that improved notice or preceded large motion. The scores rank alerts and have substantial amplitude uncertainty. A threshold below a centimeter is a property of the model and its calibration.

## Six direct screens

The table shows all six comparisons. None lost or shortened a primary warning or removed a large-range message in 2022–26. AUC measures how often the score ranks a large response above a smaller one among the 891 / 842 airport messages considered. Random retention is the chance of preserving every improved lead when dropping the same number at random in each harbor, year, delay, schedule and band of prior water motion.

| Pressure input | Cutoff in modeled cm | False removed | AUC | Random retention |
|---|---:|---:|---:|---:|
| Original ten-minute step | 0.14729 | 3 / 1 | .642 / .691 | 85 / 95% |
| Histories of supporting airports | 0.42506 | 10 / 10 | .654 / .699 | 67 / 77% |
| All passed airports, uniform weights | 0.25644 | 24 / 19 | .646 / .707 | 50 / 63% |
| Spatial weights alone | 0.19032 | 7 / 6 | .701 / .704 | 75 / 82% |
| Spatial weights with fading | 0.16234 | 26 / 22 | .701 / .720 | 31 / 64% |
| Fading with north and south exchanged | 0.11916 | 20 / 15 | .657 / .703 | 40 / 64% |

The near tie with uniform weighting and the performance of the exchanged field limit how much credit we can give the geography. A high AUC also need not protect the weakest positive case. The [matched random probabilities](../results/evolution_scores.csv) show why preserving all warnings in this sample is weak evidence of reliability.

**Stability.** Omitting one evaluation year at a time left 17–24 / 14–21 fewer false alerts. In a separate follow-up, remove one of twelve calibration years or one of nine harbors before computing each minimum. Across [126 recalculations](../results/evolution_sensitivity.csv), the primary threshold moved only when omitting 2015 or Calumet Harbor. All 21 versions of that screen preserved all leads and large ranges, saving 26–35 / 22–30. Two recalculations of the constant step and one of the exchanged field lost a warning at the faster setting. We retained the original thresholds.

On the April–October 2000–09 backward check, the direct fading screen removed 8 / 4 false messages and preserved leads at all four sites. The random comparator also preserved all leads with certainty given those removal groups. Across 177,555 hours the plain gauge reached 216 of 259 starts with 3,861 false, 5.30% precision and 15.66 false per 720 hours. After the airport, crossing and fading screens it reached 221 / 219 with 4,186 / 4,172 false, 5.01 / 4.98% precision and 16.97 / 16.92 false per 720 hours. These older years predate the fitted parameters.

## How much further could a learned rule go?

Seven models each use the existing ridge regression with air, recent water, site and season. The first uses those features alone. Each remaining fit adds one log-transformed simulated range. Repeat with one of the 12 training years or nine sites omitted, while holding the protected set fixed. Unanimity requires the full fit and all 21 refits to agree before canceling. Together with the six direct screens, this makes 20 prespecified decision rules.

| Extra modeled input | False removed | Leads harmed | False removed with unanimity | Leads harmed with unanimity |
|---|---:|---:|---:|---:|
| None | 122 / 127 | 2 / 2 | 16 / 14 | 0 / 0 |
| Constant step | 138 / 135 | 1 / 2 | 29 / 25 | 1 / 0 |
| Supporting histories | 143 / 138 | 1 / 2 | 32 / 36 | 1 / 0 |
| Uniform histories | 168 / 165 | 2 / 2 | 36 / 39 | 1 / 0 |
| Spatial weights | 178 / 165 | 1 / 2 | 49 / 51 | 1 / 0 |
| Fading field | 179 / 163 | 1 / 2 | 48 / 52 | 1 / 1 |
| Exchanged field | 167 / 156 | 2 / 2 | 38 / 32 | 1 / 0 |

The fading fit would cut Holland's lead on September 20, 2022 from 69 / 59 to 54 minutes. All 22 fits made that decision. At the slower delay, the full fit also lost 65 minutes at Sturgeon Bay Canal on May 18, 2026. Unanimity protected the latter. At the faster setting a canceled Sturgeon Bay message counted as false despite a 32.5 cm range. The larger reductions fail the lead requirement.

Among airport additions, the fading fit raised AUC from .694 / .727 to .715 / .754. Reductions in mean squared probability error were 0.000053 / 0.000180. Both 95% intervals include zero, [−0.000439, 0.000549] and [−0.000330, 0.000673], using 10,000 paired draws of whole month-year blocks across harbors within calendar month. On all 3,901 / 3,657 complete forecasts, improvements were 0.000458 / 0.000400. The first interval excluded zero. Full results include [local scores and matched expectations](../results/evolution_local_scores.csv), [probability errors](../results/evolution_local_skill.csv), [votes](../results/evolution_local_messages.csv) and [every lead](../results/evolution_local_leads.csv).

## Two independent pressure stations

We reserved [Big Sable Point](https://www.ndbc.noaa.gov/station_history.php?station=BSBM4) and [St. Joseph](https://www.ndbc.noaa.gov/station_history.php?station=SJOM4) for atmospheric verification. We fetched eight 2022–25 annual files. Require valid pressure at every exact ten-minute tick in the hour centered on predicted arrival. St. Joseph supplied only 44 usable ticks in March–November 2025. The table separates complete windows from all forecasts. A strong arrival has a signed change above 0.9 hPa ending within 15 minutes of the forecast. Errors below are mean absolute errors in hPa over all ten-minute differences wholly inside complete windows.

| Station | Complete / forecasts at 10 min | Complete / forecasts at 20 min | Strong arrivals | Constant step error | Fading error | Zero-change error |
|---|---:|---:|---:|---:|---:|---:|
| Big Sable Point | 234 / 374 | 217 / 350 | 26 / 29 | .439 / .448 | .314 / .326 | .281 / .290 |
| St. Joseph | 139 / 363 | 141 / 359 | 32 / 29 | .615 / .613 | .514 / .511 | .494 / .489 |
| Both | 373 / 737 | 358 / 709 | 58 / 58 | .505 / .513 | .388 / .400 | .360 / .369 |

The fading field improved absolute error over the constant step by 23% / 22%. Zero change did better, and correlations with observed increments were just .042 / .046. Strong-arrival AUC was .567 / .592. On the 327 / 311 windows complete at three timings, AUC was .650 / .597 an hour early, .557 / .593 at the expected time, and .621 / .532 an hour late. These results cannot establish that we tracked a coherent wave. They may reflect a more generally disturbed period.

[Station sources and hashes](../data/evolution_sources.csv) · [Frozen pressure estimates](../results/evolution_air.csv) · [Corresponding sign-aligned measurements](../results/evolution_measured.csv) · [Forecast errors and timing controls](../results/evolution_weather.csv)

## A tenth gauge with no qualifying starts

We locked the transfer comparison before downloading 153 months at [Mackinaw City, Straits of Mackinac](https://tidesandcurrents.noaa.gov/stationhome.html?id=9075080). The archive supplied 1,120,183 valid readings. We used 2010–18 only for the local oscillation period of 20 minutes, then carried the published six direct thresholds and previous airport rank to 2019–26. The nearest grid cell is 1.21 km from the gauge. Closing the channel toward Lake Huron is a substantial simplification here. This station shares regional weather with other sites.

**There were no qualifying starts in 50,940 eligible hours.** The two overlapping large windows came from one rise on November 6, 2022. It reached 34.1 cm at 00:30 UTC and reversed by just 8.2 cm during the next hour. No complete airport forecast preceded a large range. There is no positive case for testing warning preservation or computing AUC.

| Period | Eligible hours | Plain gauge false | With airport additions | With fading screen | False per 720 h, plain | False per 720 h, fading |
|---|---:|---:|---:|---:|---:|---:|
| 2019–21 | 19,161 | 14 | 17 / 16 | 17 / 16 | 0.53 | 0.64 / 0.60 |
| 2022–26 | 31,779 | 29 | 35 / 40 | 35 / 39 | 0.66 | 0.79 / 0.88 |
| Combined | 50,940 | 43 | 52 / 56 | 52 / 55 | 0.61 | 0.73 / 0.78 |

Precision was zero throughout. The fading screen removed 0 / 1 false messages. The exchanged field removed 0 / 2. The other four removed none. Any random removal would also preserve every lead in this sample. [Source records](../data/mackinaw_sources.csv) · [Raw window audit](../results/mackinaw_windows.csv) · [Messages](../results/mackinaw_messages.csv) · [Annual and pooled scores](../results/mackinaw_scores.csv)

## Reproduction

Use the tracked inputs after the [energy replay](energy.md). The four commands below run offline. The optional download commands check source hashes against the committed archives.

```sh
python -m experiments.evolution
python -m experiments.evolution_pressure
python -m experiments.evolution_test
python -m experiments.mackinaw

# Optional source verification
python -m experiments.evolution_data --download
python -m experiments.canal --mackinaw --download
```

[Simulation code](evolution.py) · [Forecasts in cm](../results/evolution_predictions.csv) · [Direct cutoffs](../results/evolution_limits.csv) · [Decisions](../results/evolution_messages.csv) · [Lead ledger](../results/evolution_leads.csv) · [Scores](../results/evolution_scores.csv) · [Refit cutoffs](../results/evolution_local_refits.csv)

In the nine-site score tables, `previous` means the two-shore survivors. At Mackinaw City it means the ranked airport additions. A one in a decision column keeps a message. The separate vote columns count requests to cancel. All dates are UTC.
