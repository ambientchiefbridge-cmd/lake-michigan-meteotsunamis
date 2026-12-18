# What happens in the six hours after a harbor alert?

`status: unvalidated-hypothesis`

Follow-up study — [Can we tell a reflected wave from ongoing motion or a later storm?](returns.md)

**Keep the existing alert times and cancellation rule.** A new swing was roughly ten times as common after a first airport alert that missed its one-hour target as on closely matched dates. This held up in an earlier decade. The six-hour simulation gave a useful ranking against quiet water, but little improvement over simpler predictors across all alerts. Suppressing low scores shortened one warning. Projecting the peak to a specific half hour performed poorly.

Pairs throughout represent **10 / 20 minute reporting delays** on overlapping cases. The unit is one message unless explicitly labeled as a distinct harbor start. Do not add the two schedules.

[Initial study plan](trajectory-plan.md) · [Supplementary time windows](trajectory-extension-plan.md) · [Earlier archive and repeat check](trajectory-archive-plan.md) · [Previous arrival study](nowcast.md)

## A later start is common enough to matter

![Comparison of first alerts and matched dates at both simulated delays and in both periods](trajectory-first.svg)

We matched each apparent false alert with dates at the same harbor and UTC time, within 28 days in the same observation block. Each control had complete follow-up, no on-time start, and the same prior three-hour peak band (10–17, 17–30, 30–50 or 50+ cm, lower endpoint included). Dates get equal weight within a message, messages get equal weight in the final rate. Other dates may themselves contain storms. The first-alert check requires at least six hours since the last airport addition at that site and delay, then also matches the prior peak to within 2 cm. Selection of the first alert uses no future information.

| Sample | Matched / eligible | Late starts per matched message | Matched-day rate | Excess, percentage points (95% interval) |
|---|---:|---:|---:|---:|
| 2022–26, all, 10 min | 828 / 855 | 122 / 828 (14.73%) | 1.56% | 13.18 (10.25–16.41) |
| 2022–26, all, 20 min | 773 / 806 | 112 / 773 (14.49%) | 1.67% | 12.82 (9.55–16.02) |
| 2022–26, first and closely matched, 10 min | 418 / 471 | 56 / 418 (13.40%) | 1.27% | 12.13 (8.78–15.74) |
| 2022–26, first and closely matched, 20 min | 384 / 448 | 52 / 384 (13.54%) | 1.30% | 12.24 (8.76–15.62) |
| 2000–09, first and closely matched, 10 min | 162 / 181 | 20 / 162 (12.35%) | 0.84% | 11.51 (6.65–18.32) |
| 2000–09, first and closely matched, 20 min | 153 / 172 | 19 / 153 (12.42%) | 0.53% | 11.89 (6.83–19.15) |

After dropping each evaluation year in turn, the tight-match excess stayed at 11.2–13.2 / 11.5–13.0 points in the recent replay and 10.1–15.6 / 10.2–13.3 in the archive. The intervals resample 10,000 month-year blocks jointly across sites within calendar month, holding fits and matched sets fixed. Control dates can be reused. The older sample covers four of the same harbors, predates fitting and was inspected in other studies.

[Recent matches](../results/trajectory_matches.csv) · [First and tighter matches](../results/trajectory_first.csv) · [Older matches](../results/trajectory_archive_matches.csv) · [Older first alerts](../results/trajectory_archive_first.csv) · [Individual comparison dates](../results/trajectory_tight_controls.csv)

A [Great Lakes study](https://www.nature.com/articles/srep37832) allows for long delays from reflections. Here a later start is a timing association. A different storm or another process could cause the swing. Matching time of day and prior gauge motion leaves weather differences. We cannot infer what fraction of the excess was caused by the original pressure front.

## What the gauge saw

Score the same nine harbors and March–November 2022–26 exposure as before. We focus on the **airport additions** after the [two-shore check](coherence.md), the messages the atmospheric model can affect. The existing fading pressure rule retains 865 / 820 of 891 / 842 additions. The figures below exclude on-time hits and separate the candidate pool from messages retained by that rule.

| Outcome after an apparent false alert | Before pressure screening | Retained by original screen |
|---|---:|---:|
| New start 90 to under 360 min after issue | 123 / 112 | 119 / 109 |
| Isolated crossing with insufficient reversal | 5 / 4 | 5 / 4 |
| Repeat crossing within the six-hour cluster | 7 / 4 | 7 / 4 |
| Other half-hour range at least 30 cm | 8 / 2 | 7 / 2 |
| Intermediate motion, 10 to under 30 cm | 677 / 645 | 658 / 627 |
| Quiet, every half-hour range under 10 cm | 35 / 39 | 34 / 38 |
| Incomplete follow-up | 14 / 17 | 13 / 17 |
| **Total on the original false-alert clock** | **869 / 823** | **843 / 801** |

The original target is a start from 30 to under 90 minutes after issue. It requires a 30 cm half-hour swing, a reversal of at least 15 cm within an hour and the study's six-hour separation of crossings. Later starts use those same criteria. We count a new start ahead of a repeat, keep intervals with missing verification separate, and never turn an observed gap into quiet water. One additional on-time hit at 20 minutes had incomplete long follow-up. The intermediate group remains unresolved. Quiet at one gauge cannot establish uneventful conditions along the shore.

Multiple messages can precede the same start. The 119 / 109 retained associations reduce to **74 / 66 distinct starts**. Existing warnings already reached 64 / 55 of those. The prior pressure screen discarded 4 / 3 further associations, shortening the earliest potential notice for three distinct later starts at each delay. The earlier-years-only timing correction in the [last study](nowcast.md) discarded 10 / 11 such messages and removed all preceding airport messages for 3 / 5 distinct later starts.

[Message ledger](../results/trajectory_messages.csv) · [Categories and omissions](../results/trajectory_counts.csv) · [Distinct late starts and earliest messages](../results/trajectory_events.csv)

## Does the simulated response add predictive information?

We extended the existing variable-depth, closed-basin shallow-water simulation to cover all 55 six-minute window starts from 30 to under 360 minutes, plus the measurements needed to finish the final range. The model uses the pressure history available at issue, six spatial weights and 91 speed-heading pairs. Each of 546 unit runs checks volume and energy. The local oscillators retain their original periods and damping. It starts from rest and carries the same forcing forward with reflections. It does not assimilate later storms, wind or ongoing water motion. The statistical models separately use prior gauge history. The original modeled range was reproduced to the recorded precision for all 6,707 unique cases.

Three unit-penalty logistic fits predict any 30 cm half-hour range or qualifying start over the whole horizon. The first uses six past water features, harbor and season. The second adds the initial modeled peak. The third also adds each subsequent hour's peak, with a half hour in the last bin. All modeled range predictors use log(1 + range in cm). Fit 1,560 complete primary cases at 10 minutes in 2010–18, including 249 positives. For cancellation use the minimum score among 203 protected cases out of 1,129 primary additions in 2019–21 across both delays. Any observed crossing or large range is protected in calibration, even where the extended follow-up is incomplete. All recent and older outcomes stay outside the fit and calibration.

| Ranking, ROC AUC | Gauge history | Add initial peak | Add full path |
|---|---:|---:|---:|
| Any large response, recent | .730 / .731 | .752 / .746 | .754 / .745 |
| Late start vs quiet, recent | .947 / .930 | .960 / .950 | .963 / .957 |
| Late start vs every other complete false alert, recent | .725 / .739 | .739 / .745 | .742 / .742 |
| Same, comparing only within a harbor | .608 / .598 | .642 / .609 | .657 / .628 |
| Late start vs other complete false alerts, 2000–09 | .592 / .591 | .598 / .606 | .638 / .640 |

The quiet comparison selects two extremes. Just 35 / 39 controls in the recent data were quiet and only three at either delay in the older data. The full path's recent late-start AUC against every other complete false alert ranged from .721–.754 / .723–.756 across year omissions. Average precision increased from .344 / .345 to .385 / .386 over the initial-peak fit. On the intended large-response outcome, the Brier error reduction was .00209 / .00081 with 95% intervals of −.00035 to .00477 / −.00250 to .00392.

Peak timing is a separate test. The largest simulated late half-hour range missed observed late onset by **96.6 / 101.7 minutes** on average, compared with **65.4 / 66.4** for always guessing the 225-minute midpoint. The archive had the same ordering, 74.9 / 89.2 versus 64.5 / 63.0. Peak motion and onset are distinct quantities. The model is a weak guide to when to expect the first swing.

[Forecasts](../results/trajectory_forecasts.csv) · [Fits](../results/trajectory_models.csv) · [Ranking, raw peaks and stability](../results/trajectory_skill.csv) · [Archive skill](../results/trajectory_archive_skill.csv)

## Can we remove warnings?

We tested all seven planned screens. A success must keep every original minute. The table uses the same 286,831 eligible harbor-hours and 312 starts per schedule. Precision is distinct starts reached divided by all messages including duplicates. The primary parent uses archived v0.9 for Ludington and Holland, plain 17 cm elsewhere. The plain comparison uses 17 cm at every harbor.

| Schedule | Reached | At least 60 min | False | Precision | False per 720 h |
|---|---:|---:|---:|---:|---:|
| Plain gauge | 240 / 240 | 188 / 188 | 4,919 / 4,919 | 4.65 / 4.65% | 12.35 / 12.35 |
| Plain plus airports, original | 261 / 258 | 203 / 196 | 5,775 / 5,731 | 4.32 / 4.31% | 14.50 / 14.39 |
| Plain plus airports, path fit | 260 / 257 | 202 / 196 | 5,726 / 5,680 | 4.34 / 4.33% | 14.37 / 14.26 |
| Primary parent | 245 / 245 | 188 / 188 | 4,657 / 4,657 | 5.00 / 5.00% | 11.69 / 11.69 |
| Parent plus airport additions | 261 / 257 | 200 / 195 | 5,526 / 5,480 | 4.51 / 4.47% | 13.87 / 13.76 |
| Original pressure | 261 / 257 | 200 / 195 | 5,500 / 5,458 | 4.53 / 4.49% | 13.81 / 13.70 |
| Six-hour pressure maximum | 261 / 257 | 200 / 195 | 5,526 / 5,480 | 4.51 / 4.47% | 13.87 / 13.76 |
| Path fit | 261 / 257 | 199 / 195 | 5,450 / 5,407 | 4.57 / 4.53% | 13.68 / 13.57 |

The original pressure floor of 0.16234 modeled cm accepted every six-hour maximum under both timing assumptions. The full path fit saved 50 / 51 false messages over the original pressure screen but **shortened Holland's September 20, 2022 warning from 69 / 59 to 54 minutes**. The range reached 31.5 cm. On the plain comparison schedule this lost the warning entirely. It also canceled 3 / 2 messages associated with later starts, removing all preceding airport messages for one later start per delay. Of the 77 / 74 total cancellations, only 19 / 20 were strictly quiet.

Savings below are relative to **unscreened airport additions** after two-shore processing. Omission ranges drop one evaluation year at a time with fits fixed. Random retention is the exact chance of keeping every improved lead given the same removal counts by harbor, year, delay, schedule and prior water band.

| Primary screen | False removed | Omit one year | Leads shortened | Random retention |
|---|---:|---:|---:|---:|
| Original | 26 / 22 | 17–24 / 14–21 | 0 / 0 | 31 / 64% |
| Six-hour maximum | 0 / 0 | 0 / 0 | 0 / 0 | 100 / 100% |
| Earlier-years timing, short | 61 / 50 | 32–57 / 24–46 | 0 / 0 | 11 / 40% |
| Earlier-years timing, six hours | 0 / 0 | 0 / 0 | 0 / 0 | 100 / 100% |
| Gauge history fit | 70 / 71 | 45–68 / 43–66 | 2 / 2 | 17 / 12% |
| Initial peak fit | 61 / 63 | 39–60 / 34–60 | 1 / 1 | 29 / 19% |
| Path fit | 76 / 73 | 47–74 / 40–69 | 1 / 1 | 15 / 16% |

[All seven screens with annual and site results](../results/trajectory_scores.csv) · [Every lead](../results/trajectory_leads.csv)

## An alternative use of the forecast

After seeing the lost time, we tested **six additional time windows** while keeping the original fading pressure screen, messages, false counts and all leads unchanged. These are hypothetical valid times provided at issue. The apparent gains come from explicitly covering a later period. They cannot be counted as corrections to the original false-alarm score.

The three selective extensions use the 90th percentile of each score on 561 / 531 retained primary messages in 2019–21. This selects a different fraction in later years. The two half-hour comparisons select a single later slot on every message. Added hours merge overlapping extensions at each harbor and subtract existing airport-window coverage. They do not subtract coverage by parent-only alerts.

| Additional time guidance | Selected | Added harbor-hours | Newly covered starts | Earlier existing warnings | Distinct starts vs random expectation |
|---|---:|---:|---:|---:|---:|
| All through six hours | 865 / 820 | 2,351 / 2,262 | 10 / 11 | 64 / 55 | 74 / 66 vs 74 / 66 |
| History fit through six hours | 111 / 119 | 373 / 359 | 2 / 1 | 29 / 25 | 31 / 26 vs 26.8 / 26.6 |
| Initial peak fit through six hours | 110 / 111 | 371 / 345 | 1 / 0 | 28 / 22 | 29 / 22 vs 25.6 / 24.9 |
| Path fit through six hours | 106 / 97 | 341 / 311 | 1 / 2 | 29 / 23 | 30 / 25 vs 24.7 / 23.3 |
| Half hour containing simulated peak | 865 / 820 | 355 / 341 | 0 / 1 | 12 / 9 | 12 / 10 vs 12.5 / 11.4 |
| Fixed 210–240 min slot | 865 / 820 | 380 / 366 | 0 / 0 | 12 / 14 | 12 / 14 vs 12.5 / 11.4 |

The path extension gave already-covered starts a median of 105 / 85 extra minutes. All 1 / 2 new starts were at Calumet Harbor, compared with 0.87 / 2.18 expected at random. Of 106 / 97 selected extensions, 63 / 58 had no qualifying later start and 2 / 4 had incomplete follow-up. Omitting individual years left 0–1 / 1–2 new starts and 16–29 / 11–23 earlier warnings. These numbers do not establish an advantage over history alone.

Random selection holds counts fixed by harbor, year and prior water band within each delay and schedule. For each event we compute the probability that at least one preceding message is selected, allowing repeated messages. The half-hour comparator chooses uniformly among nine slots per message. New associations require complete follow-up in all cases.

[Selection cutoffs](../results/trajectory_extension_limits.csv) · [Assignments](../results/trajectory_extension_slots.csv) · [All costs, years and plain comparator](../results/trajectory_extension_scores.csv) · [Original and extended leads](../results/trajectory_extension_leads.csv)

## Backward transfer

We applied the unchanged fits and thresholds to 659 additions at Holland, Ludington, Kewaunee and Milwaukee in April–October 2000–09. Both schedules use the same plain parent in this archive. There is no earlier-years timing product here. Over 177,555 hours, plain 17 cm reached 216 of 259 starts with 3,861 false, 5.30% precision and 15.66 false per 720 hours. With the original airport screen it reached 221 / 219 with 4,186 / 4,172 false, 5.01 / 4.99% precision and 16.97 / 16.92 per 720 hours. With the path fit it reached the same starts with 4,189 / 4,166 false, 5.01 / 4.99% precision and 16.99 / 16.89 per 720 hours.

All five available screens preserved on-time leads. False removals relative to unscreened were 8 / 4 for original pressure, zero for six-hour pressure, 9 / 12 for history, 5 / 8 for the initial peak fit and 5 / 10 for the path fit. For the path fit, annual omissions left 2–5 / 6–10 savings and random lead retention was 75 / 85%. None of those removals had strictly quiet follow-up. The selective path extension covered 1 / 0 additional starts and 5 / 2 earlier warnings in 58.5 / 39.6 additional hours. The blanket extension covered 5 / 5 additional starts in 908 / 872 hours.

[Five screens](../results/trajectory_archive_scores.csv) · [All six extensions](../results/trajectory_archive_extension_scores.csv) · [Archive event ledger](../results/trajectory_archive_events.csv)

## Reproduction and limits

The [plans](trajectory-plan.md) describe timing and outcomes. Forecast generation uses the archived pressure inputs and timing tables. Gauge verification reuses the [original start algorithm](../study/swings.py) and [episode checks](episodes.md). We score six-minute half-hour windows beginning in [30,360) and require records through the last possible crossing and its audit. In the clock-aligned case the last start is +354 minutes, the last range ends at +384 and complete verification runs through +474. Gaps are never an input to a decision. All delays are simulated from observation timestamps. The replay cannot establish real-world receipt times, beach safety or the identity of the forcing that produced a later swing.

From the repository root with the dependencies in `requirements.txt` and the committed upstream results, run these commands in order. No downloads or paid services are needed.

```bash
python -m experiments.trajectory
python -m experiments.trajectory_labels
python -m experiments.trajectory_test
python -m experiments.trajectory_extension
python -m experiments.trajectory_archive
python -m experiments.trajectory_chart
python -m unittest discover -s tests -p test_trajectory.py -v
git diff --exit-code -- 'results/trajectory_*.csv' experiments/trajectory-first.svg
```

A useful next test would match the original disturbance to independent pressure observations across the lake and time-stamped shoreline measurements, especially during the long stretches classified as intermediate motion. That could separate a delayed response from a later storm before changing public warning duration.
