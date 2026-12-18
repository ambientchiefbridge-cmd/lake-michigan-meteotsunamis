# Can the energy transferred to Lake Michigan guide alerts?

`status: unvalidated-hypothesis`

**The direct simulation made a small difference in replay.** After the two-shore check, the lake and harbor calculation canceled three more false alerts at a ten-minute airport delay and one at twenty minutes. All were at Calumet Harbor. Every lead stayed intact. A model combining the simulated response with current conditions cut many more alerts but shortened one warning even after 21 stability checks. Keep the reference unchanged.

[Initial plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/f32bb19/experiments/energy-plan.md) · [Frozen predictions](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/e0ba175/results/energy_predictions.csv) · [Conditional forecast plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/977c8ca/experiments/energy-update-plan.md) · [Stability plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/670370c/experiments/energy-stability-plan.md)

The [follow-up with evolving pressure fields](evolution.md) tests how the result changes when the front varies in shape and strength, with independent checks at two new barometers and a tenth water gauge.

## What would a harbor notice?

![Lake energy and modeled half-hour ranges at Calumet Harbor and Holland for 91 pressure fronts](energy-field.svg)

Consider the 30 m/s front moving 30° south of east. In this example it puts 64.5 GJ into the simulated lake. The resulting half-hour range is 30.2 cm at Holland and 0.4 cm at Calumet. Turning the same front 60° north of east gives the largest basin energy in the grid, 113.2 GJ, but only 18.5 cm at Holland. Each response uses a one-hour predicted arrival at that site. [Numerical examples for all nine harbors](../results/energy_field.csv) are idealized calculations. Coarse nearshore geometry and assumed damping limit their absolute amplitudes.

## What happens to actual warning times?

The 2022–26 replay spans 286,831 eligible harbor-hours at nine sites in March–November. A start requires a 30 cm half-hour swing, a 15 cm reversal and six hours of separation. A separate test counts any 30 cm half-hour range in the target window, including continuing motion. A false alert here means no qualifying new start. Gauge measurements alone cannot establish what caused the motion or what happened at a beach.

Each cell below gives **10 / 20 minutes** of assumed airport reporting delay. These are alternate replays of the same 312 starts. The parent uses v0.9 at Ludington and Holland and the plain 17 cm gauge elsewhere. The [airport additions](upstream.md) and subsequent [two-shore check](coherence.md) use unchanged issue times. Only airport additions can be canceled. Precision counts distinct starts reached per message, including duplicate warnings in the denominator. Rates are per 720 eligible hours.

| Schedule | Reached | ≥60 min | False | Precision | False / 720 h |
|---|---:|---:|---:|---:|---:|
| Plain gauge at all sites | 240 / 240 | 188 / 188 | 4,919 / 4,919 | 4.65 / 4.65% | 12.35 / 12.35 |
| Parent | 245 / 245 | 188 / 188 | 4,657 / 4,657 | 5.00 / 5.00% | 11.69 / 11.69 |
| Parent + airport additions | 261 / 257 | 200 / 195 | 5,536 / 5,488 | 4.50 / 4.47% | 13.90 / 13.78 |
| After two-shore check | 261 / 257 | 200 / 195 | 5,526 / 5,480 | 4.51 / 4.47% | 13.87 / 13.76 |
| Then direct lake + harbor cutoff | 261 / 257 | 200 / 195 | 5,523 / 5,479 | 4.51 / 4.48% | 13.86 / 13.75 |
| Instead use local forecast with physics | 261 / 256 | 199 / 194 | 5,388 / 5,345 | 4.62 / 4.57% | 13.52 / 13.42 |
| Require all fits to agree, with physics | 261 / 257 | 199 / 195 | 5,497 / 5,455 | 4.53 / 4.49% | 13.80 / 13.69 |
| Require all fits to agree, without physics | 261 / 257 | 200 / 195 | 5,510 / 5,466 | 4.52 / 4.49% | 13.83 / 13.72 |

The local rows each start from the two-shore check. All the corresponding plain-gauge combinations are in the [direct scores](../results/energy_scores.csv) and [local scores](../results/energy_local_scores.csv) under rule `plain`. A plain gauge with the same airport, crossing and direct lake plus harbor checks reached 261 / 258 starts with 5,798 / 5,752 false alerts, 4.31 / 4.29% precision and 14.55 / 14.44 false per 720 hours.

## Did the physics help?

**Direct screen.** We estimated one cutoff per score from 4,293 primary airport additions in 2010–21 across both delays. Retain at least the lowest score among the 128 additions that improved notice or preceded large motion. For the coupled model this was just 0.14729 cm. The following counts are relative to the airport additions *before* the two-shore check. We tested nine scores, the previous crossing rule and two combinations. No suppressed message is reissued.

| Filter | False removed | Lost or shortened | Large ranges removed | Random chance of keeping every lead |
|---|---:|---:|---:|---:|
| Coupled lake and local harbor | 3 / 1 | 0 / 0 | 0 / 0 | 85 / 95% |
| Pressure amplitude alone | 5 / 5 | 0 / 0 | 0 / 0 | 88 / 91% |
| Total pressure work | 14 / 13 | 1 / 0 | 1 / 0 | 71 / 84% |
| Flat lake, no harbor | 17 / 5 | 0 / 0 | 0 / 1 | 66 / 96% |
| Real depths, no harbor | 6 / 10 | 0 / 0 | 0 / 0 | 81 / 79% |
| Fixed 30 m/s | 4 / 1 | 0 / 0 | 0 / 0 | 83 / 97% |
| Reverse direction | 37 / 39 | 0 / 1 | 0 / 1 | 30 / 17% |
| Swap local periods | 12 / 12 | 1 / 0 | 1 / 0 | 54 / 68% |
| Finer coupled grid | 3 / 2 | 0 / 0 | 0 / 0 | 90 / 92% |
| Two-shore check | 10 / 8 | 0 / 0 | 0 / 0 | 70 / 90% |
| Require crossing and coupled | 13 / 9 | 0 / 0 | 0 / 0 | 59 / 86% |
| Accept either grid | 2 / 0 | 0 / 0 | 0 / 0 | 92 / 100% |

Random removal matches the number removed within each harbor, year, schedule, reporting delay and band of prior water motion. The probabilities are exact under exchangeability within those groups. The direct coupled screen's tiny yield is easy to match by chance. Both grids agreed on only two cancellations at ten minutes and none at twenty. Omitting each test year in turn left 2–3 and 0–1 fewer false alerts. Total pressure work alone would have erased 40 minutes of notice at Port Inland on May 22, 2024.

**Local forecast.** Five ridge logistic regressions use the same [air and water features](response.md), site indicators and annual sine and cosine terms. The common model has no simulated input. Four others each add one log-transformed modeled range. Training used 10,226 complete forecasts in 2010–21 at ten minutes, with 685 large responses. All five use the same protection set as above. Then we repeated each fit with one training year or harbor removed, keeping the spectra and calibration set fixed. The stability rule requires the original and all 21 refits to vote for cancellation. No vote count was tuned.

| Local model after two-shore check | False removed | Leads harmed | False removed with unanimity | Leads harmed with unanimity | Large ranges removed with unanimity |
|---|---:|---:|---:|---:|---:|
| Common | 122 / 127 | 2 / 2 | 16 / 14 | 0 / 0 | 0 / 0 |
| Add lake and local harbor | 138 / 135 | 1 / 2 | 29 / 25 | 1 / 0 | 2 / 0 |
| Add lake alone | 138 / 136 | 2 / 2 | 35 / 36 | 1 / 0 | 2 / 0 |
| Add reverse direction | 148 / 147 | 2 / 2 | 18 / 17 | 0 / 0 | 1 / 0 |
| Add swapped periods | 142 / 140 | 2 / 2 | 31 / 31 | 1 / 0 | 2 / 0 |

The 138 / 135 reductions include the effects of site, season, weather and water motion. Adding the simulated response accounted for 16 / 8 more than the common fit. All 22 coupled fits canceled the advance for **Holland, September 20, 2022 at 15:54 UTC**, cutting 69 minutes to 54. With a plain gauge parent that lost the warning entirely. In the slower replay the full fit cut 59 to 54 minutes there and erased **65 minutes at Sturgeon Bay Canal, May 18, 2026 at 13:30 UTC**. Unanimity prevented both slower losses. The ten-minute Sturgeon message counted as false despite a 32.5 cm range. It too was removed unanimously.

The stabilized common model preserved the leads and large-range messages, saving 11–15 / 7–13 false alerts with each year omitted. Its matched random retention was 88 / 83%. The equivalent coupled result was 20–28 / 14–23 fewer and 61 / 77% random retention. Four of five ten-minute omissions still shortened Holland's lead. On the older four-site April–October 2000–09 stress test, the direct model saved zero at either delay. The stabilized coupled fit saved 5 / 3 from 4,194 / 4,176 after crossing, preserving all leads, versus 5 / 2 without physics. The plain gauge there reached 216 of 259 starts with 3,861 false, 5.30% precision and 15.66 false per 720 eligible hours. This backward test uses parameters fitted on later years.

## Ranking versus cancellations

Across 3,901 / 3,657 complete recent forecasts, 194 / 186 preceded a large range. Direct coupled AUC was 0.584 / 0.600 pooled and 0.641 / 0.657 comparing responses within the same harbor. AUC gives half credit for ties. The within-harbor statistic weights by positive-negative pair count. With independently observed strong pressure steps on both shores it reached 0.909 / 0.857, based on only 2 of 13 and 5 of 19 large responses. That information arrives after issue.

Adding simulated motion raised the local model's AUC from 0.911 / 0.903 to 0.912 / 0.905 overall and from 0.694 / 0.727 to 0.703 / 0.743 among the 891 / 842 remaining airport additions. Mean squared probability error improved by 0.000362 / 0.000235 overall, with 95% block intervals [0.000128, 0.000602] and [−0.000012, 0.000462]. On the additions themselves, the changes were −0.000132 / +0.000035 with both intervals spanning zero. We resampled whole month-year blocks across all harbors within calendar month 10,000 times with fixed fits. Swapping harbor periods produced similar or better pooled rankings. The data offer little support for attributing the gain to a correctly estimated local oscillation.

## Physical assumptions and replay

[Anderson and Mann](https://repository.library.noaa.gov/view/noaa/76496) motivate a translating pressure forcing on Lake Michigan. [Monserrat et al.](https://nhess.copernicus.org/articles/6/1035/2006/) distinguish amplification during propagation from local resonance. We used a linear shallow-water model from rest with no wind, bottom drag, rotation or evolving front. Every front spans the basin, even where pressure observations are sparse. A cubic step rises over ten minutes and finishes at the forecast arrival. Multiply unit ranges by the absolute mean pressure change at supporting airports and work by its square.

The [NOAA depth grid](../docs/DATA.md) is averaged over wet pixels in tiles at least half wet. Keep the largest connected component. Grid sizes are about 2.4 × 2.5 km and 1.6 × 1.7 km, with 30 and 20 second steps. Shorelines and cropped boundaries are closed. Even the finer grid cannot resolve harbor mouths. Base sampling points are 0.29–2.71 km from gauges. The pressure gradient drives depth-weighted flow between wet neighbors. Centered pressure work agrees with the staggered kinetic and potential energy to within 1 part in a billion and mean elevation drift stays below 10⁻¹² m at the end of all 364 runs. These checks test the numerics.

Drive a one-way damped oscillator with the local simulated water level. Its damping ratio is fixed at 0.2. The natural period comes from the strongest local spectral contrast at 18–90 minutes in detrended complete half-days, equal weight per year in 2010–18 or 2020–21 at Green Bay East. A spectral peak may also reflect incoming waves. We sample the simulation on the gauge clock, taking the largest of ten half-hour ranges beginning 30 to under 90 minutes after issue. All post-issue water and downstream pressure observations are reserved for scoring. Harbor periods are historical estimates for the recent replay. Airport ages are simulated, and these seasons have already been inspected.

Run from the repository root with the tracked inputs and dependencies. The workflow regenerates the upstream tables first.

```sh
python -m experiments.energy
python -m experiments.energy_test
python -m experiments.energy_local
python -m unittest discover -s tests -v
```

- [Solver](lake.py) · [Sites and periods](../results/energy_sites.csv) · [Work balances](../results/energy_balance.csv) · [Direct ranking](../results/energy_skill.csv) · [Cutoffs](../results/energy_limits.csv)
- [Direct messages](../results/energy_messages.csv) · [Direct leads](../results/energy_leads.csv) · [Direct scores including year omissions](../results/energy_scores.csv)
- [Conditional model coefficients](../results/energy_local_models.csv) · [Probabilities](../results/energy_local_predictions.csv) · [Ranking and block intervals](../results/energy_local_skill.csv) · [Limits](../results/energy_local_limits.csv) · [105 refits](../results/energy_local_refits.csv)
- [Every surviving message and vote count](../results/energy_local_messages.csv) · [Lead ledger](../results/energy_local_leads.csv) · [Local scores including year omissions](../results/energy_local_scores.csv)

In the direct files `previous` means airport additions before crossing. In the local files it means the two-shore survivors. A 1 in a decision column retains a message. The separate vote columns count votes to cancel.
