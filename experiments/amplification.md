# Can a harbor amplify the right warning?

`status: unvalidated-hypothesis`

**Kewaunee needs a substantial correction for swing size. The correction gave us no reliable reason to cancel a warning there.** A multiplier fitted to Kewaunee reduced average early peak error by **38% / 32%** compared with one multiplier for the lake. A forecast using just the harbor, season and recent gauge activity was considerably more accurate. The rules that kept every minute of notice in all three tests removed zero recent Kewaunee alerts.

Pairs mean **10 / 20 minutes of simulated atmospheric reporting delay**. The samples overlap. Times are UTC. All comparisons use the [existing pressure screen](evolution.md) after the two-shore check, including earlier gauge warnings. Only surviving airport additions can be canceled. No release or reference rule changes.

[First plan](amplification-plan.md) · [Faster response](amplification-short-plan.md) · [Controls](amplification-controls-plan.md) · [All 31 decision rules](../results/amplification_comparison.csv) · [Previous wavefield study](wavefield.md)

## The warning that matters most at Kewaunee

At 13:15 on May 18, 2026 the previous three hours included a 14.8 cm range. The faster simulation predicted a maximum half-hour range of **2.37 cm**, below its 2.55 cm cutoff. The gauge subsequently recorded **33.1 cm**. Canceling would have erased the only warning for the 14:24 start, **69 minutes** at the faster reporting delay. The slower replay already missed this start. Three different safeguards kept the faster warning.

* The locally corrected forecast was 14.60 cm, above its own 7.17 cm cutoff.
* The recent-water model predicted 25.07 cm. Combining recent water with both simulated periods predicted 23.55 cm.
* The opposite shore at Ludington showed 13.3 cm in the relevant past window. The existing safeguard retains the alert at 10 cm or more, or when data are missing.

These cutoffs protect previously seen cases. They are much lower than the 30 cm event threshold. [Issue values](../results/amplification_short_messages.csv) · [Training cutoffs](../results/amplification_short_limits.csv) · [Individual leads](../results/amplification_short_leads.csv)

Using the faster simulation alone removed **35 / 33** false messages at Kewaunee at the cost above. With the opposite-shore safeguard it removed **15 / 18** there and kept every standard minute in 2022–26. Even that version shortened an earlier association from 270 to 190 minutes on June 13, 2022 and erased a 329 / 319 minute association on March 23, 2023. Separate standard leads of 120 and 54 minutes remained. [Later starts at Kewaunee](../results/amplification_short_events.csv)

## What improved

![Paired mean absolute errors in cm for Kewaunee](amplification-errors.svg)

The early peak is the largest high-to-low span in any half hour **starting 30 to under 90 minutes after issue**, in either direction. It is a continuous forecast target. For warning verification we separately require a [30 cm swing with at least 15 cm reversal within an hour and six-hour separation](../study/swings.py). A start 90 to under 360 minutes away is tracked separately as an earlier association. A message scored false on the standard clock can precede real motion. Gauge records alone cannot attribute the cause or describe the entire shoreline.

In March–November 2022–26 there were 865 / 820 surviving additions at nine sites. We scored peaks on 852 / 802 with complete follow-up. Kewaunee supplied 145 / 130 additions, 143 / 128 complete. Just **2 / 1** of those complete cases had early peaks of at least 30 cm, compared with 28 / 25 across all sites. Over the longer window Kewaunee had 24 / 19 such peaks. None of the 76 / 68 first complete alerts after a six-hour break had a large early peak. Mean error is dominated by smaller swings.

| Early forecast | Kewaunee mean absolute error (cm) | All sites (cm) | All sites on ≥30 cm cases (cm) |
|---|---:|---:|---:|
| One lake multiplier | 12.33 / 11.96 | 9.50 / 9.16 | 21.61 / 17.75 |
| Local multipliers | 7.61 / 8.12 | 7.41 / 7.04 | 22.61 / 16.50 |
| Recent water, site and season | 3.95 / 4.06 | 4.53 / 4.55 | 24.43 / 23.94 |
| Same + modeled peaks, shared slopes | 3.90 / 4.06 | 4.42 / 4.46 | 23.13 / 22.21 |
| Same + local slopes | 3.91 / 4.08 | 4.44 / 4.47 | 23.21 / 22.27 |

* **Calibration.** At Kewaunee the average error fell by 4.72 / 3.84 cm. Paired 95% intervals were 2.96–6.10 / 2.37–5.21 cm. Omitting each recent year in turn yielded gains of 3.53–5.33 / 2.98–4.20 cm. Restricting to first alerts after six hours gave 4.79 / 4.69 cm. Held years in 2010–21 gave 4.78 / 3.91 cm. The earlier 2000–09 test gave 3.69 / 2.25 cm, with the second interval spanning zero.
* **Differences among sites.** All-site gains were 2.09 / 2.12 cm (1.68–2.43 / 1.61–2.55). At 10 minutes, Holland improved by 5.74 cm and Ludington by 3.81 cm. Calumet Harbor worsened by 1.11 cm. Green Bay East had no eligible fitting cases and used the pooled multiplier.
* **Which storm?** A positive multiplier cannot reorder storms at a given harbor. Within-site AUC for ≥30 cm peaks stayed at 0.690 / 0.791. Adding modeled peaks to recent water improved that ranking from 0.578 / 0.592 to 0.680 / 0.754 across sites. At Kewaunee, adding those peaks improved average error by only 0.045 / −0.003 cm, with intervals of −0.10 to 0.19 / −0.21 to 0.20 cm. Full-window errors were 5.37 / 5.62 cm against 5.40 / 5.54 cm from recent water.
* **Rare large cases.** Even the shared model missed large peaks by 23.13 / 22.21 cm on average across sites. The errors on the few large Kewaunee cases were 14.15 / 11.91 cm. The overall improvement cannot establish reliable detection of large swings.

[All forecast scores, annual exclusions and sign tests](../results/amplification_errors.csv) · [Fitted gains](../results/amplification_gain.csv) · [Faster model scores](../results/amplification_short_errors.csv) · [Measured oscillations](../results/amplification_controls_errors.csv)

## Why test a faster response?

The nearest [lake grid point](../results/energy_sites.csv) is 2,031 m from [NOAA station 9087068](https://www.tidesandcurrents.noaa.gov/datums.html?id=9087068). The [Army Corps harbor sheet](https://lre-ops.usace.army.mil/OandM/factsheets/KewauneeHarbor.pdf) describes roughly 5,500 feet of channel and 6,992 feet of piers and breakwaters. The grid and a single oscillator simplify that geometry. The modeled cell provides no independent offshore measurement.

Across 244 Kewaunee training cases the original 72-minute model averaged 0.88 cm while the gauge averaged 16.11 cm. We added 30 times the respective pooled mean to each site's observed and predicted sums before dividing them. This gave **12.60×** at Kewaunee and **3.29×** for the lake. The correction absorbs errors in forcing, lake response, unresolved local motion and the harbor filter. It cannot measure a physical amplification factor.

We reran the same 546 pressure loads and projected the same initial motion to the cell and to each filtered output. The old observation operators remained fixed. Across 145 Kewaunee training alerts that each followed a break of at least six hours, the strongest period in the 18–45 minute band was **22.5 minutes**. Nine held-year fits selected 22.5 and three selected 24 minutes. Energy within this band cannot identify a resonant mode on its own.

| Short-period power (cm²) at Kewaunee | 10 min | 20 min |
|---|---:|---:|
| Observed before issue, previous three hours | 6.72 | 6.47 |
| Observed in following six-hour series | 16.26 | 16.45 |
| Unfiltered model cell | 0.245 | 0.347 |
| Original 72-minute filter | 0.015 | 0.018 |
| Faster 22.5-minute filter | 0.737 | 1.076 |

Even before filtering, the simulation missed most of the short-period motion. The faster filter reduced raw peak error by 1.03 / 1.15 cm. For the start time of the largest early half-hour range, mean absolute timing error changed from 24.38 to 23.12 minutes at 10 minutes and from 21.89 to 24.98 minutes at 20 minutes. After local scaling, the change in peak error was uncertain. Adding the faster output to the shared regression changed Kewaunee's error by less than 0.001 cm. Direct measurements of both oscillations and the change in short-period amplitude over the previous three hours gave 3.90 / 4.02 cm. Both intervals for improvement included zero.

[Frequency selection](../results/amplification_short_periods.csv) · [Band power and timing](../results/amplification_short_power.csv) · [Paired simulations](../results/amplification_receivers.csv)

## How many messages could we remove?

We tested 16 initial decisions, 10 faster-response decisions and five controls. Each stage had a written plan before scoring. The two follow-ups were motivated by earlier results. Across all 31 rules on the primary schedule, nine preserved every standard lead and every earliest recorded later association at both delays in all three periods. None of the nine removed a recent Kewaunee message.

| Rule in 2022–26 | False saved | At Kewaunee | Standard leads harmed | Earlier associations lost or shortened |
|---|---:|---:|---:|---:|
| Local multipliers | 6 / 6 | 0 / 1 | 0 / 0 | 0 / 0 |
| Faster response alone | 46 / 44 | 35 / 33 | 1 / 0 | 2 / 2 |
| Faster response with opposite shore | 21 / 24 | 15 / 18 | 0 / 0 | 2 / 1 |
| Faster response with local multipliers | 10 / 7 | 0 / 0 | 0 / 0 | 0 / 0 |
| Shared slopes alone | 119 / 112 | 0 / 0 | 1 / 1 | 3 / 4 |
| Shared slopes with opposite shore | 30 / 31 | 0 / 0 | 0 / 0 | 1 / 2 |
| Agreement, including faster response | 13 / 12 | 0 / 0 | 0 / 0 | 0 / 0 |
| Agreement, excluding faster response | 13 / 12 | 0 / 0 | 0 / 0 | 0 / 0 |
| Agreement with measured oscillations | 13 / 12 | 0 / 0 | 0 / 0 | 0 / 0 |

**Where the apparent savings break down.** Local scaling alone erased an earlier association in the 20-minute held-year replay. Shared slopes alone shortened the September 2022 Holland warning from 69 / 59 to 54 minutes. The opposite shore protected Holland. However, at Ludington on September 2, 2026 the earliest association went from 176 to 106 minutes at the faster delay and disappeared from 166 minutes at the slower one. The standard leads were 36 / 76 minutes. Port Inland lost a 204-minute association on May 18, 2026 with no standard warning at that delay. The [previous signed network rule](wavefield.md) saved 19 / 10 false messages and also shortened the 176-minute association. These are alternative experiments against one reference. The savings cannot be added.

**Agreement** requires the recent-water model and the combined model to both predict below their own full-window cutoffs, with a complete opposite-shore check below 10 cm. We use the first agreement rule from the faster-response plan (`agree_expanded`) for the detailed comparison. Its 13 / 12 cancellations amount to **0.24% / 0.22%** of the original false messages. They comprise 6 / 4 quiet cases (all half-hour ranges below 10 cm) and 7 / 8 intermediate cases. The sites were Port Inland, Sturgeon Bay Canal, Green Bay East, Holland and, at 10 minutes only, Menominee. All 74 / 66 earliest links to later starts remained intact.

**What caused those cancellations?** Removing the faster output or measuring local oscillations directly produced the exact same recent cancellations. Removing the faster output made one additional cancellation over the 12 held years. A constant median by site also saved 13 / 11 recent messages without lead damage across periods. The [history-only safeguard](../results/amplification_audit.csv) saved 14 / 15 recently but damaged 2 / 1 earlier associations in held years. There is no clear incremental warning benefit from the extra oscillation model.

| Agreement test | Eligible additions | Saved | Saved after omitting any year | Quiet | Gaps | Chance of preserving standard leads |
|---|---:|---:|---:|---:|---:|---:|
| 2022–26 | 865 / 820 | 13 / 12 | 9–13 / 8–11 | 6 / 4 | 0 / 0 | 60.8% / 57.9% |
| 2010–21 held years | 2,091 / 2,009 | 36 / 39 | 29–36 / 32–38 | 6 / 8 | 0 / 0 | 74.5% / 77.2% |
| 2000–09 earlier archive | 331 / 316 | 3 / 3 | 1–3 / 2–3 | 0 / 0 | 1 / 1 | 83.3% / 92.3% |

Chance uses random removal of the same number within harbor, year, schedule, delay and prior water band. Restricting that comparison to the 14 / 15 recent proposals already permitted by the history-only safeguard gives **100% / 100%** chance of preserving both kinds of lead. Only 0 / 3 proposals belonged to strata with any choice. This sample gives little power to distinguish the agreement rule from chance. Incomplete follow-up remains in warning counts and never counts as quiet.

[All policies and matched controls](../results/amplification_comparison.csv) · [Exact changes from removing the faster output](../results/amplification_controls_differences.csv) · [Conditional random removal](../results/amplification_controls_conditional.csv) · [Individual standard leads](../results/amplification_leads.csv) · [Earlier links](../results/amplification_events.csv)

## The same clocks with and without airport additions

The primary schedule uses v0.9 at Holland and Ludington in 2022–26 and the 17 cm gauge rule elsewhere. Both earlier periods use the plain gauge parent everywhere. Original includes airport additions after the existing screens. Agreement filters only those additions. Precision divides reached starts by all messages, including earlier supplements. Rate is false messages per 720 eligible harbor hours.

| Schedule | Reached | ≥60 min | False | Precision | Rate |
|---|---:|---:|---:|---:|---:|
| Kewaunee 2022–26 plain 17 cm | 39 | 28 | 737 | 5.03% | 17.04 |
| Kewaunee original or agreement | 40 / 39 | 29 / 29 | 881 / 866 | 4.34 / 4.30% | 20.37 / 20.02 |
| 2022–26 plain 17 cm | 240 | 188 | 4,919 | 4.65% | 12.35 |
| Plain + original | 261 / 258 | 203 / 196 | 5,775 / 5,731 | 4.32 / 4.31% | 14.50 / 14.39 |
| Plain + agreement | 261 / 258 | 203 / 196 | 5,762 / 5,719 | 4.33 / 4.31% | 14.46 / 14.36 |
| Primary + original | 261 / 257 | 200 / 195 | 5,500 / 5,458 | 4.53 / 4.49% | 13.81 / 13.70 |
| Primary + agreement | 261 / 257 | 200 / 195 | 5,487 / 5,446 | 4.54 / 4.50% | 13.77 / 13.67 |
| 2010–21 plain 17 cm | 527 | 430 | 10,601 | 4.74% | 12.45 |
| Original | 560 / 558 | 453 / 451 | 12,649 / 12,568 | 4.24 / 4.25% | 14.85 / 14.76 |
| Agreement | 560 / 558 | 453 / 451 | 12,613 / 12,529 | 4.25 / 4.26% | 14.81 / 14.71 |
| 2000–09 plain 17 cm | 216 | 172 | 3,861 | 5.30% | 15.66 |
| Original | 221 / 219 | 175 / 174 | 4,186 / 4,172 | 5.01 / 4.99% | 16.97 / 16.92 |
| Agreement | 221 / 219 | 175 / 174 | 4,183 / 4,169 | 5.02 / 4.99% | 16.96 / 16.91 |

The [recent clock](../results/amplification_short_scores.csv) covers 286,831 harbor hours and 312 starts, including 31,146 hours and 45 starts at Kewaunee. The [held-year clock](../results/amplification_folds_short_scores.csv) combines two nonoverlapping periods for 613,198 hours and 667 starts. The [four-site archive](../results/amplification_archive_short_scores.csv) covers 177,555 hours and 259 starts.

## Methods and reproduction

* The [moving-lake study](wavefield.md) supplies the pressure fields and the state inferred from 31 six-minute observations per reporting gauge, through issue minus six minutes. We paired 6,707 existing forecasts. The new filter runs at the native simulation time step with damping ratio 0.2. All 60 verification samples start at the first six-minute mark at least 30 minutes after issue. Spectra use detrended, Hann-windowed series. The short period search covers 13 bins from 18 to 45 minutes. Historical gauge timestamps do not measure delivery latency.
* The main fit uses 1,502 complete primary training additions in 2010–18 at 10 minutes. The calibration floor is the minimum predicted full-window peak among 203 protected 2019–21 additions across both delays, including observed crossings in incomplete records. We use separate early and full-window models. All forecasts and floors for the 12 held years use the first eight and last three other years, respectively. The earlier archive is a backward transfer check. Upstream screens and original periods stay fixed. All eras were previously inspected and Kewaunee was selected for a prior failure.
* The history model uses recent ranges, motion and drift, month and harbor. Regressions use log(1 + peak), standardized predictors, a free intercept and unit ridge penalty, increased to 30 for local slope differences. Each interval uses 10,000 paired month-year resamples stratified by month. The sign test flips paired differences together by month-year. At Kewaunee the one-sided sign probabilities for scaling versus pooled were 0.0001 / 0.0002. Uncertainty is descriptive across this family of tests.
* With the [cached inputs and prerequisites](../.github/workflows/replay.yml) available, regenerate the native cell history and receiver projections, then run the comparisons from the repository root.

```bash
python -m experiments.trajectory
python -m experiments.wavefield
python -m experiments.amplification
python -m experiments.amplification_test
python -m experiments.amplification_short
python -m experiments.amplification_controls
python -m experiments.amplification_chart
python -m unittest discover -s tests -v
git diff --exit-code -- 'results/amplification_*.csv' experiments/amplification-errors.svg
```

**Most informative next test.** Compare synchronized measurements outside the Kewaunee entrance and inside the harbor during fresh storm passages and quiet periods. Estimate the frequency-dependent ratio and phase delay from one set of passages and predict the next set without retuning. This would separate missing incoming energy from amplification inside the harbor and test whether the 22–24 minute feature recurs independently.
