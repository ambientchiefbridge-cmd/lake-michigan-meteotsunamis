# Does the moving lake improve a forecast?

`status: unvalidated-hypothesis`

Follow-up study — [Kewaunee, harbor amplification and the warning audit](amplification.md)

**Use the other gauges to study the next hour. Keep the warning rule unchanged.** Adding the other shores reduced mean squared error for signed half-hour changes by about 1% for starts 30–90 minutes ahead. This benefit survived omitting any one recent year. Beyond three hours the same correction made predictions worse. A version that learned how much weight to give other harbors assigned them zero weight in that last window.

The statistical model using the reconstructed water and a prior opposite-shore check removed **19 / 10** false messages from **5,500 / 5,458** in 2022–26, with all standard leads intact. The [previous experimental check](returns.md) removed 14 / 8. The additional net reduction was **five / two**. One earlier association at Ludington fell from 176 to 106 minutes. Simpler or deliberately reversed inputs sometimes did as well or better. These results give little reason to credit the extra cancellations to correctly modeled wave timing.

Pairs throughout mean **10 / 20 minutes of atmospheric reporting delay**, separate replays of overlapping observations. The standard target is a 30 cm gauge swing within half an hour, reversing at least 15 cm within an hour and meeting the [separation rule](../study/swings.py). Its start must occur from 30 to under 90 minutes after issue. We also check associations with starts from 90 to under 360 minutes. The gauge record does not identify the cause or establish what happened along the entire shoreline.

[Initial plan](wavefield-plan.md) · [Follow-up plan](wavefield-decay-plan.md) · [Source](wavefield.py) · [Warning tests](wavefield_test.py) · [Physical verification](wavefield_verify.py) · [Fitted responses](wavefield_decay.py)

## What the gauges add

![Fixed and fitted gains from adding remote gauges by forecast horizon](wavefield-skill.svg)

The primary test compares the same forecast with and without the other gauges. For each start we predict the **signed change** from the first reading to the one 30 minutes later. Squared errors are averaged within each message and then across messages. Positive gains mean smaller errors with the network. The time band refers to the beginning of the half hour. The early band contains 10 possible starts, the middle 15 and the late band 30.

| Period | Complete retained messages | Early local RMSE, cm | Early network RMSE, cm | MSE gain at 10 min, cm² (95% interval) | MSE gain at 20 min, cm² (95% interval) |
|---|---:|---:|---:|---:|---:|
| 2022–26 | 852 / 802 | 8.389 / 8.372 | 8.348 / 8.330 | 0.697 (0.385 to 1.003) | 0.710 (0.351 to 1.084) |
| 2010–21 | 2,036 / 1,959 | 8.094 / 8.138 | 8.078 / 8.111 | 0.256 (0.020 to 0.510) | 0.444 (0.196 to 0.704) |
| 2000–09 | 324 / 310 | 8.623 / 9.132 | 8.619 / 9.122 | 0.074 (−0.306 to 0.452) | 0.185 (−0.227 to 0.636) |

* With each recent year omitted in turn the early gain was 0.526–0.833 / 0.509–0.881 cm². The older four-harbor replay was inconclusive. The annual omission ranges there were −0.189 to 0.275 / 0.056 to 0.340.
* Two negative controls reversed the sign of the full free-wave correction or just the increment from other gauges. The recent early RMSE rose to 8.627 / 8.645 and 8.470 / 8.453 cm respectively. None of 10,000 random sign assignments by month-year matched the observed early alignment in the recent period. This checks whether the increment points the right way on average. It does not prove that a specific wave crossed the lake.
* Recent mean squared error **increased** by 0.113 / 0.168 cm² for starts 90–180 minutes out and by 1.057 / 1.181 cm² for starts 180–360 minutes out. Only the latter intervals excluded zero. The longer-horizon penalty also appeared in 2010–21.
* Size remains a major problem. The mean recent early half-hour **range** was 10.66 / 10.67 cm. The model predicted 2.02 / 2.18 cm from pressure, 2.94 / 3.03 cm including local motion and 3.06 / 3.15 cm with all gauges. These are averages over half hours, not maxima over alerts.

An exploratory check split messages by the eventual outcome. On 830 / 784 complete messages without an on-time start the early gains were 0.719 / 0.786 cm². Among just 22 / 18 complete on-time hits the changes were **−0.128 / −2.629 cm²**. The hit sample is small and signs varied in other periods. Better average displacement predictions have not demonstrated better forecasts of the largest swings.

[Window scores and omissions](../results/wavefield_verification.csv) · [Paired message losses](../results/wavefield_displacement.csv) · [Outcome split](../results/wavefield_by_outcome.csv)

## Reconstructing existing water motion

The [NOAA work on Lake Michigan surface modes](https://www.glerl.noaa.gov/pubs/abstracts/abs1976.html) and [research on sparse tsunami observations](https://doi.org/10.1029/2018GL080930) motivate testing a dynamic estimate. Our implementation uses the repository's closed, linear, variable-depth lake grid. It computes the part of the free-wave field observable at the gauge cells. Nine shoreline histories cannot uniquely recover the full offshore surface or currents.

1. At each of the nine gauge cells, propagate a zero-velocity unit elevation impulse with its uniform component removed. The cosine response of each discrete mode represents the lag covariance of a free wave with independent random quadratures. We give nonconstant modes equal elevation variance before filtering. The solver uses the same 9,660 wet cells and 30-second step as the pressure simulation.
2. Filter both sides of each covariance with the corresponding [harbor oscillators](../results/energy_sites.csv), truncating impulse responses at six hours. Normalize to unit mean variance and assume independent measurement and model error of equal variance. These are fixed modeling choices. The covariance is a prior on existing motion.
3. Use 31 contiguous six-minute observations per station ending at least six minutes before issue. For every available gauge, shift the same airport pressure history by the plane-front travel time and subtract the modeled response already present. The [extended response library](trajectory.py) covers these earlier times. The target's original early and late pressure peaks reproduce at all 6,707 distinct issue keys.
4. Project out an independent offset and linear trend at each gauge. Predict residual elevation at the target by multiplying future-to-past covariance by the inverse of regularized past covariance in the remaining subspace. The local control uses just the target history. Add the predicted free wave to the pressure response with sign retained. This models constructive and destructive addition. It omits nonlinear coupling, later unseen forcing and explicit dissipation in the open lake.
5. A missing remote series drops that gauge alone. In 2022–26 all 1,804 distinct issues had at least five stations, with all nine available for 1,599. The 4,244 development issues had six to nine. The 659 earlier issues had two to four. Coverage counts precede the original pressure screen. The [feature ledger](../results/wavefield_features.csv) lists the exact stations used at each issue.

## Allowing the signal to fade

After inspecting the fixed-weight forecasts we fit nonnegative least squares separately in the three original bands. This minimizes signed displacement error. There were 1,502 complete retained additions at 10 minutes in 2010–18. Each of the following coefficients multiplies a modeled contribution in cm. They are neither fractions of explained variance nor physical damping constants.

| Start after issue | Pressure | Local residual | Extra contribution from other gauges |
|---|---:|---:|---:|
| 30–90 min | .187 | .919 | **.656** |
| 90–180 min | .134 | .706 | **.182** |
| 180–360 min | .056 | .425 | **0** |

The fitted early network RMSE was 8.107 / 8.052 cm against a separately fitted local model at 8.140 / 8.086 cm. For the first retained message after six hours without one at the same harbor and delay, the gain remained positive at 0.421 / 0.617 cm² across 468 / 446 complete cases. The fitted average range fell to just 1.66 / 1.65 cm. Shrinking uncertain changes can reduce squared error while making the range underestimate worse.

The fitted early gain was positive at both delays at Ludington, Holland, Milwaukee, Green Bay East and Sturgeon Bay Canal. It was negative at both delays at Kewaunee, Port Inland and Menominee. Calumet Harbor changed sign. These are descriptive comparisons across all nine harbors. We did not drop any harbor or introduce a station-specific rule.

[Weights and calibration](../results/wavefield_decay_limits.csv) · [Fitted results by harbor, first alert, outcome and year](../results/wavefield_decay_verification.csv)

## What happened to the alerts?

We tested **12 initial rules and four follow-ups**. Each can only remove airport additions that survived the existing fading-pressure rule. The first six scores use the prior unit-ridge logistic model for any large response over six hours. RCS is the previous return, continuation and subsequent forcing model. Activity adds availability and prior range summaries across remote stations. The other four add early and late maxima of free and combined ranges, using the local correction, a phase-blind network control, the signed network correction or the sign-reversed network correction. The blind control uses the square root of the sum of squared ranges. The final two scores use the maximum fitted half-hour range directly, separately for local and network forecasts.

Each score was tested alone and with the previous **timed safeguard**. That safeguard retains an alert if the relevant opposite gauge moved at least 10 cm or its required record was missing. All cutoffs are minima among protected calibration cases from both delays in 2019–21. We held out 2010–21 one year at a time as a separate stress test, using the last three remaining years for calibration and the other eight for fitting. Upstream screens and oscillator periods were already fixed using these data. This check concerns the new fits only.

| Score | Recent false removed alone | Recent false removed with safeguard | Safeguarded after year omissions | Safeguarded 2000–09 | Safeguarded 2010–21 |
|---|---:|---:|---:|---:|---:|
| Previous RCS | 66 / 59 | 14 / 8 | 8–13 / 5–8 | 2 / 2 | 36 / 38 |
| Activity | 78 / 62 | 21 / 12 | 12–19 / 9–11 | 5 / 4 | 34 / 32 |
| Local | 67 / 55 | 18 / 9 | 10–17 / 6–8 | 2 / 2 | 26 / 28 |
| Network, phase blind | 67 / 52 | 19 / 8 | 11–18 / 5–7 | 5 / 3 | 33 / 32 |
| Network, signed | 68 / 55 | **19 / 10** | **11–18 / 6–9** | 4 / 3 | 30 / 28 |
| Network, reversed | 80 / 70 | 25 / 15 | 16–23 / 10–14 | 5 / 4 | 38 / 40 |
| Fitted local range | 11 / 7 | 6 / 5 | 3–6 / 2–5 | 15 / 12 | 23 / 24 |
| Fitted network range | 27 / 15 | 14 / 10 | 5–13 / 5–10 | 23 / 27 | 37 / 38 |

**Lead audit.** All six statistical scores without the safeguard shortened the September 2022 Holland warning from 69 / 59 to 54 minutes. With the safeguard, all six kept every on-time minute in all three periods. For the signed network rule in 2022–26, the 19 / 10 removals included 9 / 2 strictly quiet cases, 9 / 8 intermediate cases and 1 / 0 messages preceding a later start. Of the previous safeguarded RCS removals, 12 / 6 were shared, 2 / 2 reinstated and 7 / 4 newly canceled. At Ludington on September 2, 2026 the earliest association went from 176 to 106 minutes with a separate 36-minute standard warning. In the held-year check the signed rule again lost the [five-hour Milwaukee association](returns.md) at 10 minutes. In the archive it shortened no association. In annual omissions the signed rule removed 25–30 / 23–28 in 2010–21 and 2–4 / 2–3 in 2000–09.

**Fitted range failure.** The follow-up model used consistent weights within each half hour, avoiding discontinuities between bands. Every cancellation by the safeguarded fitted network rule came from Kewaunee. Only 1 / 1 recent removals were strictly quiet. It lost a 120-minute association there in June 2024 at the slower delay, leaving a 30-minute standard hit. In the 2014 held year it erased a 39-minute standard warning at Kewaunee on June 17. Without the safeguard it also erased a 69-minute warning there on May 18, 2026. This approach does not preserve advance notice.

**Uncertainty.** The audit tables give the exact probability of preserving all on-time leads under random cancellations of the same counts by harbor, year, delay, schedule and prior range band. For the safeguarded signed network rule, chance retention was 46% / 81% in the recent period, 83% / 92% in the archive and 68% / 79% in the held years. The recent large-response Brier improvement over RCS was .00147 / .00394, with both block intervals covering zero. Archive scores worsened by .00806 / .00351. Recent late-start AUC rose from .747 / .746 to .749 / .756. The reversed control canceled more messages but lost an entire early association at the slower delay. There is no reliable cancellation advantage from phase.

[Statistical models](../results/wavefield_models.csv) · [Ranking and Brier scores](../results/wavefield_skill.csv) · [Recent audit](../results/wavefield_audit.csv) · [Archive audit](../results/wavefield_archive_audit.csv) · [Held years](../results/wavefield_folds_audit.csv) · [Fitted range audit](../results/wavefield_decay_audit.csv) · [Fitted archive](../results/wavefield_archive_decay_audit.csv) · [Fitted held years](../results/wavefield_folds_decay_audit.csv)

## Equal exposure comparison

“Network” below is the signed statistical model with the timed safeguard. “Original” includes airport alerts after the existing pressure screen. The recent primary schedule uses v0.9 at Holland and Ludington and the 17 cm gauge rule elsewhere. The other two periods use the plain gauge parent. Precision counts reached starts divided by all messages including earlier supplements. Rates are false messages per 720 eligible harbor hours.

| Clock | Reached | ≥60 min | False | Precision | Rate |
|---|---:|---:|---:|---:|---:|
| 2022–26 plain 17 cm only | 240 | 188 | 4,919 | 4.65% | 12.35 |
| Plain + original | 261 / 258 | 203 / 196 | 5,775 / 5,731 | 4.32 / 4.31% | 14.50 / 14.39 |
| Plain + network | 261 / 258 | 203 / 196 | 5,756 / 5,721 | 4.34 / 4.31% | 14.45 / 14.36 |
| Primary + original | 261 / 257 | 200 / 195 | 5,500 / 5,458 | 4.53 / 4.49% | 13.81 / 13.70 |
| Primary + network | 261 / 257 | 200 / 195 | 5,481 / 5,448 | 4.54 / 4.50% | 13.76 / 13.68 |
| 2000–09 plain 17 cm only | 216 | 172 | 3,861 | 5.30% | 15.66 |
| Archive + original | 221 / 219 | 175 / 174 | 4,186 / 4,172 | 5.01 / 4.99% | 16.97 / 16.92 |
| Archive + network | 221 / 219 | 175 / 174 | 4,182 / 4,169 | 5.02 / 4.99% | 16.96 / 16.91 |
| 2010–21 plain 17 cm only | 527 | 430 | 10,601 | 4.74% | 12.45 |
| Held years + original | 560 / 558 | 453 / 451 | 12,649 / 12,568 | 4.24 / 4.25% | 14.85 / 14.76 |
| Held years + network | 560 / 558 | 453 / 451 | 12,619 / 12,540 | 4.25 / 4.26% | 14.82 / 14.72 |

Each comparison retains the [previous clocks](returns.md) of 286,831 harbor hours and 312 starts in 2022–26, 177,555 hours and 259 starts in 2000–09, and 613,198 hours and 667 starts in 2010–21. Gaps never count as quiet. The skill tests require complete follow-up. The warning ledger keeps incomplete cases.

[Recent totals](../results/wavefield_scores.csv) · [Standard leads](../results/wavefield_leads.csv) · [Early associations](../results/wavefield_events.csv) · [Archive totals](../results/wavefield_archive_scores.csv) · [Held-year totals by era](../results/wavefield_folds_scores.csv) · [Fitted held-year leads](../results/wavefield_folds_decay_leads.csv)

## Reproduce

With repository requirements and committed inputs, run from the project root. The first step builds the extended pressure library, the second stores forecasts before later observations are used for verification. No credentials are needed.

```bash
python -m experiments.trajectory
python -m experiments.wavefield
python -m experiments.wavefield_test
python -m experiments.wavefield_verify
python -m experiments.wavefield_decay
python -m experiments.wavefield_chart
python -m unittest discover -s tests -p test_wavefield.py -v
git diff --exit-code -- 'results/wavefield_*.csv' experiments/wavefield-skill.svg
```

The 95% intervals resample 10,000 month-year blocks within calendar month jointly across harbors, holding fits fixed. The sign test flips the remote term by month-year. Neither accounts for every source of storm dependence or repeated testing. Observation delays are simulated. The next priority is to test how the simulated water at the nearest lake cell maps to measured harbor amplitudes, especially at Kewaunee, before using predicted ranges to cancel alerts.
