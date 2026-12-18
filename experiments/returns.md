# Can we tell a reflected wave from ongoing motion or a later storm?

`status: unvalidated-hypothesis`

Follow-up study — [Does the moving lake improve a forecast?](wavefield.md)

**Keep the current warnings.** A low response forecast alone cut lead time at Holland. A safeguard using the opposite gauge preserved every standard warning minute in both replays. It saved **14 / 8** of **5,500 / 5,458** false messages in 2022–26, about **0.25% / 0.15%**. This is a candidate for independent testing. Chance preservation was common. A separate held-year check lost a five-hour association at Milwaukee. The evidence is too weak to assign individual waves to particular storms.

Pairs are the same study at **10 / 20 minutes of atmospheric reporting delay**. Do not add them. Changes are relative to the existing [fading pressure screen](evolution.md) after the two-shore check. Only airport additions are eligible for cancellation. The standard target is a new gauge swing starting 30 to under 90 minutes after issue. A later start, 90 to under 360 minutes after issue, is tracked separately. A strict warning failure includes losing even one minute of the original lead on any start.

[Initial plan](returns-plan.md) · [Quiet-water follow-up](returns-quiet-plan.md) · [Opposite-shore test](returns-veto-plan.md) · [Held-year checks](returns-folds-plan.md) · [Previous six-hour study](trajectory.md)

## Two cases that explain the decision

![Opposite gauge readings available at issue and the later local water levels at Holland and Milwaukee](returns-cases.svg)

* **Holland, September 20, 2022.** The model using all three mechanisms gave a 0.00376 score for the 14:45 UTC alert against a 0.01053 cutoff. Milwaukee had already moved 17 cm in a relevant half hour. Keeping the alert preserved 69 / 59 minutes of notice before the 31.5 cm drop. Canceling left 54 minutes on the primary schedule, and no warning on the plain-gauge schedule with airport additions. A generic three-hour check also saved this case. It cannot show that travel timing was necessary.
* **Milwaukee, October 5–6, 2019.** In the held-year check Holland's relevant range was 4.1 cm. The combined rule canceled the October 5 alert at 21:30 UTC with 10-minute reporting. It was the only retained addition linked to a new start at 02:30 UTC. The water dropped 31.9 cm in 12 minutes, with a maximum half-hour range of 32.1 cm over follow-up. The alert missed the scoring window, and there was no standard hit. This loss disappears in the usual false-message count. An association five hours apart does not establish common forcing.

## What was detectable after the event?

We followed the [Great Lakes reconstruction by Anderson and colleagues](https://repository.library.noaa.gov/view/noaa/13013) in considering reflections and distinct atmospheric disturbances as competing explanations. Here the tests describe compatibility only. The water target is a 30 cm change in a half hour with at least 15 cm reversal in an hour and the [six-hour separation rule](../study/swings.py). It includes other water motion. A false message under the clock need not mean a quiet shoreline.

The 865 / 820 pressure survivors in the recent replay included 119 / 109 complete late messages. We grouped by distinct harbor start and kept the earliest such issue. That gave 74 / 66 starts, of which 64 / 55 also had standard notice. For each delay, 10,000 permutations reassigned observed lags within the same harbor and period, keeping the storm, observed displacement and duration fixed. We used the nearest eligible six-minute slot, breaking ties early. This checks whether a specific lag adds evidence given an active episode. It cannot measure how often such storms occur on arbitrary dates.

| Check at the actual start | 10 min, observed vs shuffled mean (central 95%) | 20 min, observed vs shuffled mean (central 95%) |
|---|---:|---:|
| Sensitive to distant boundary | 42 vs 45.5 (40–51) | 39 vs 39.6 (34–45) |
| Earlier opposite-shore motion | 55 vs 52.4 (48–57) | 49 vs 48.1 (44–52) |
| Both return checks | **36 vs 34.0 (28–40)** | **31 vs 31.9 (27–37)** |
| Predicted direction of prior cycle | 38 vs 36.9 (29–45) | 35 vs 35.1 (28–43) |
| Cycle also fits and predicts half the change | 0 vs 0 | 0 vs 0 |
| Later atmospheric track | 29 vs 28.0 (22–33) | 26 vs 26.6 (21–32) |
| Later track plus pressure confirmation | **8 vs 5.7 (2–9)** | **6 vs 6.6 (3–10)** |

The overlap matters. The counts were 31 / 29 return only, 3 / 4 later weather only, 5 / 2 both, and 35 / 31 unresolved. Missing water prevented the opposite check in 2 / 2 cases. In 1 / 1 cases a possible later track lacked adequate pressure coverage. Missing evidence contributes no positive flag. Even with the correct sign the largest projected cycle displacement was 8.44 / 7.29 cm. Zero strong projections says little about more complex ongoing oscillations.

In the 2000–09 archive, 29 / 23 distinct starts yielded 11 / 5 return matches against 10.8 / 6.5 expected, 0 / 0 strong cycle continuations, 1 / 1 later weather matches and 17 / 17 unresolved. Opposite water was unavailable in 0 / 1 cases and later pressure in 3 / 2. None of the three combined signatures exceeded the central shuffled range in either period.

[Recent case ledger](../results/returns_evidence.csv) · [Shuffled counts](../results/returns_permutations.csv) · [Archive cases](../results/returns_archive_evidence.csv) · [Archive permutations](../results/returns_archive_permutations.csv)

## How the three mechanisms were tested

* **R, possible return.** We repeated 546 moving pressure loads for each of two distant, radiating boundaries on the variable-depth lake grid. Normal outflow was proportional to water displacement and local long-wave speed. The two open runs passed [1,092 balance checks](../results/returns_balance.csv). A channel test checks that the first pulse is unchanged at the source and the returning range falls by over 80%. Opening a shore also changes basin modes. The difference cannot isolate a single reflected ray. At the observed onset we required a larger closed than open half-hour range and a closed-minus-open trace spanning at least half the closed range. A gauge across the lake also had to move at least 10 cm in a half hour centered within 30 minutes of the expected earlier passage. [Travel times](../results/returns_paths.csv) use the fastest eight-neighbor water path with local speed √(gh), no diagonal shortcuts over land, and the opposite site closest in latitude. Examples are 59.7 minutes between Kewaunee and Ludington and 87.6 between Milwaukee and Holland.
* **C, continuing motion.** Fit a trend and one harmonic from nine periods spanning 18–90 minutes to 31 water samples ending at least six minutes before issue. Extrapolate only the cycle. Require at least half of detrended variance explained, the correct sign and at least half the actual displacement from start to crossing.
* **S, subsequent forcing.** Require another airport track issued later, arriving at least an hour after the first forecast arrival and 0–90 minutes before onset. Check a same-sign independent barometer change over 0.9 hPa within 20 minutes of that arrival and by onset. The pressure step is six minutes locally and ten at [Port Washington](https://www.ndbc.noaa.gov/station_page.php?station=PWAW3), used for Milwaukee. [Kewaunee MET](https://tidesandcurrents.noaa.gov/stationhome.html?id=9087069) serves Kewaunee and Sturgeon Bay Canal. The proxy stations are roughly 43 and 39 km from Milwaukee and the canal respectively. A second front may belong to the same storm. No observation from after issue is used in a cancellation.

The [forecast inputs](../results/returns_features.csv) reproduce both original closed-water maxima at all 6,707 distinct port, delay and issue combinations. R uses early and late open ranges and closed-minus-open ranges. C uses amplitude, fit, prior crossing and projected range. S uses available ten-minute pressure changes at 20 airports aligned 40–180 minutes behind the original track. It counts same-sign support at 0.75 hPa, strength and coverage using the delayed data cutoff. A future disturbance that has yet to reach the network cannot be observed.

## Decisions available at issue

We tested **21 rules** in three stages, with no threshold sweep. Stages two and three were planned after seeing earlier failures. For the first nine we used unit-ridge logistic regression on 1,560 complete primary additions from 2010–18 at 10 minutes, 249 with a large response. The base path uses prior water, site, season and six simulated range bands. We tested all eight subsets of R, C, S including the base alone, plus agreement of all eight to cancel. Each floor was the minimum score among 203 protected cases in 1,129 calibration additions from 2019–21 at both delays, including observed large motion and crossing types in incomplete windows.

The second stage compared predicting any nonquiet water, with only 57 strictly quiet training cases. It also tried more conservative floors from the minimum of the calibration score and protected scores in nine held training years for each of the two objectives. All first 15 rules shortened the same Holland warning. Only omitting 2022 removed that failure. Requiring unanimity still shortened the earliest association for one later start at each delay. Combined RCS lost one entire later association and shortened another per delay.

| Stage one or two | Recent false messages removed | Recent removals after omitting each year | Archive false messages removed |
|---|---:|---:|---:|
| Path alone | 76 / 70 | 47–74 / 39–66 | 5 / 10 |
| R | 76 / 73 | 47–74 / 40–69 | 8 / 10 |
| C | 68 / 67 | 42–66 / 37–64 | 5 / 7 |
| S | 57 / 52 | 39–55 / 30–49 | 2 / 4 |
| RC | 82 / 80 | 52–80 / 46–75 | 12 / 12 |
| RS | 63 / 54 | 43–60 / 31–50 | 2 / 3 |
| CS | 59 / 59 | 40–56 / 37–56 | 4 / 5 |
| RCS | 66 / 59 | 44–63 / 34–55 | 5 / 4 |
| Unanimous | 42 / 40 | 27–40 / 20–38 | 1 / 2 |
| Nonquiet path | 93 / 86 | 68–86 / 57–79 | 9 / 11 |
| Nonquiet RCS | 80 / 74 | 57–74 / 49–68 | 7 / 10 |
| Conservative nonquiet path | 33 / 35 | 22–30 / 23–32 | 2 / 3 |
| Conservative nonquiet RCS | 26 / 28 | 19–23 / 18–25 | 1 / 1 |
| Conservative large path | 43 / 37 | 26–41 / 21–35 | 3 / 4 |
| Conservative large RCS | 56 / 51 | 38–53 / 30–47 | 3 / 3 |

The third stage kept the warning if the opposite gauge moved by 10 cm in a relevant half hour or the necessary history was unavailable. **Recent** tests all half hours in the last 31 available readings. **Timed** tests only those whose midpoint plus travel time falls from 0 to under 120 minutes ahead, the standard onset window with ±30 minutes tolerance. Neither waits for new data. All six kept every on-time lead and every earliest observed late association in both replays.

| Opposite-gauge safeguard | Recent false removed | After year omissions | Strictly quiet | Archive false removed |
|---|---:|---:|---:|---:|
| Recent, conservative nonquiet path | 8 / 11 | 6–7 / 8–10 | 2 / 3 | 0 / 0 |
| Timed, conservative nonquiet path | 11 / 13 | 8–10 / 10–11 | 4 / 3 | 0 / 2 |
| Recent, conservative nonquiet RCS | 8 / 4 | 6–8 / 2–4 | 3 / 2 | 0 / 0 |
| Timed, conservative nonquiet RCS | 11 / 5 | 8–10 / 2–5 | 5 / 3 | 0 / 1 |
| Recent, large RCS | 5 / 4 | 3–5 / 3–4 | 3 / 1 | 1 / 1 |
| Timed, large RCS | **14 / 8** | 8–13 / 5–8 | **7 / 3** | **2 / 2** |

Timed large RCS removed 7 / 5 additional intermediate cases (10 to under 30 cm) in the recent replay. Neither delay removed a recorded large swing or a gap. The two archive removals per delay were one intermediate and one gap, both at Ludington. Leaving out one archive year gave 1–2 / 1–2. No rule led at both delays. The combined predictors gave little extra ranking skill against all other complete apparent false messages. Late-start AUC moved from .742 / .745 to .747 / .746, or .647 / .628 to .664 / .643 within harbors. Archive AUC rose from .646 / .638 to .665 / .686. For large responses the recent Brier improvement was −.00153 / −.00076. All four month-block 95% intervals for this improvement, including the archive, covered zero.

[Models](../results/returns_models.csv) · [Additional floors](../results/returns_quiet_limits.csv) · [Ranking](../results/returns_skill.csv) · [Archive ranking](../results/returns_archive_skill.csv) · [Initial audit](../results/returns_audit.csv) · [Quiet audit](../results/returns_quiet_audit.csv) · [Safeguard audit](../results/returns_veto_audit.csv) · [Archive safeguards](../results/returns_archive_veto_audit.csv)

## Same exposure and all warning minutes

The primary recent schedule uses v0.9 at Ludington and Holland and the 17 cm gauge rule elsewhere. The archive uses the plain rule throughout. “Original” includes the airport additions and existing pressure screen. Precision divides distinct reached starts by all messages, including earlier supplements. Rates are false messages per 720 eligible harbor hours.

| Clock and rule | Reached | ≥60 min | False | Precision | Rate |
|---|---:|---:|---:|---:|---:|
| 2022–26 plain 17 cm only | 240 | 188 | 4,919 | 4.65% | 12.35 |
| Plain + original | 261 / 258 | 203 / 196 | 5,775 / 5,731 | 4.32 / 4.31% | 14.50 / 14.39 |
| Plain + timed large RCS | 261 / 258 | 203 / 196 | 5,761 / 5,723 | 4.33 / 4.31% | 14.46 / 14.37 |
| Primary + original | 261 / 257 | 200 / 195 | 5,500 / 5,458 | 4.53 / 4.49% | 13.81 / 13.70 |
| Primary + large RCS without safeguard | 261 / 257 | 199 / 195 | 5,434 / 5,399 | 4.58 / 4.54% | 13.64 / 13.55 |
| Primary + timed large RCS | 261 / 257 | 200 / 195 | 5,486 / 5,450 | 4.54 / 4.50% | 13.77 / 13.68 |
| 2000–09 plain 17 cm only | 216 | 172 | 3,861 | 5.30% | 15.66 |
| Archive + original | 221 / 219 | 175 / 174 | 4,186 / 4,172 | 5.01 / 4.99% | 16.97 / 16.92 |
| Archive + timed large RCS | 221 / 219 | 175 / 174 | 4,184 / 4,170 | 5.02 / 4.99% | 16.97 / 16.91 |
| 2010–21 plain 17 cm only | 527 | 430 | 10,601 | 4.74% | 12.45 |
| Held years + original | 560 / 558 | 453 / 451 | 12,649 / 12,568 | 4.24 / 4.25% | 14.85 / 14.76 |
| Held years + timed large RCS | 560 / 558 | 453 / 451 | 12,613 / 12,530 | 4.25 / 4.26% | 14.81 / 14.71 |

The recent clock has 312 starts and 286,831 hours at nine harbors during March–November. The archive has 259 starts and 177,555 hours at four harbors during April–October. The separate 2010–21 stress test covers 667 starts in 613,198 hours. The plain gauge produces fewer false messages at the cost of fewer starts reached.

[Recent totals](../results/returns_veto_scores.csv) · [All lead times](../results/returns_veto_leads.csv) · [Earlier associations](../results/returns_veto_events.csv) · [Archive totals](../results/returns_archive_veto_scores.csv) · [Held-year totals by era](../results/returns_folds_scores.csv)

## How much could happen by chance?

The audit files give the exact probability of keeping every on-time lead when removing equally many original survivors at random within harbor, year, schedule, delay and prior water band (cut points 17, 30 and 50 cm). For timed large RCS, matched random removals would cost an expected 0.57 / 0.23 on-time leads. They would keep every lead **54% / 79%** of the time. The archive figures were 92% / 92%. Results for individual years and all omissions are included. The score files also give a separate null from before the original pressure filter.

Restricting random removal to the 67 / 60 low RCS proposals themselves gave a **57% / 86%** chance of retaining all leads. With counts fixed, only 40 / 31 proposals were in strata with any choice. We also checked strict quiet as an exploratory outcome. Summing the hypergeometric distributions by stratum gave 4.30 / 3.07 quiet removals expected versus 7 / 3 observed, with upper tails .0057 / .7363. The small tail at one delay did not recur at the other delay or in the held years. It comes from multiple correlated comparisons. These chance calculations assume exchangeability within each stratum and cannot resolve storm clustering.

## Does it work in different years?

For each year of 2010–21 we reserved the latest three of the other 11 years for calibration and fit on the remaining eight. The held year did not enter the new fits, scaling or cutoffs. The existing upstream decisions had already used these years. The test is conditional on those decisions, and some fits use future years. Six comparisons used the large-response target.

| Score and safeguard | False removed | After annual omissions | Chance of full on-time preservation | Earliest late associations lost or shortened |
|---|---:|---:|---:|---:|
| Path | 161 / 163 | 124–156 / 132–159 | 58 / 66% | 1 / 0 |
| Path, recent | 29 / 28 | 20–29 / 24–28 | 70 / 82% | 1 / 0 |
| Path, timed | 37 / 36 | 27–37 / 31–35 | 65 / 73% | 1 / 0 |
| RCS | 163 / 165 | 129–158 / 137–161 | 64 / 65% | 1 / 0 |
| RCS, recent | 25 / 30 | 19–25 / 25–29 | 75 / 75% | 1 / 0 |
| RCS, timed | 36 / 38 | 30–36 / 31–37 | 72 / 70% | 1 / 0 |

All six retained every on-time lead even without the safeguard. Path shortened a Ludington association from 286 to 226 minutes, with a separate 66-minute standard warning. RCS lost the Milwaukee association shown above. The safeguard prevented neither. Only 4 / 8 timed RCS removals were strictly quiet, against 3.88 / 6.56 expected within proposals. The apparent success at Holland has no clear independent replication here.

[Held-year fits](../results/returns_folds_limits.csv) · [Annual omissions](../results/returns_folds_audit.csv) · [Held-year events](../results/returns_folds_events.csv) · [Conditional nulls](../results/returns_conditional.csv)

## Reproduction

Use the repository requirements and committed inputs and upstream tables. The first command regenerates the closed reference bank. The other simulations are local. No live feeds or credentials are required.

```bash
python -m experiments.trajectory
python -m experiments.returns
python -m experiments.returns_features
python -m experiments.returns_test
python -m experiments.returns_evidence
python -m experiments.returns_quiet
python -m experiments.returns_veto
python -m experiments.returns_folds
python -m experiments.returns_chart
python -m unittest discover -s tests -p test_returns.py -v
git diff --exit-code -- 'results/returns_*.csv' experiments/returns-cases.svg
```

The next useful test is to log the fixed timed rule alongside unchanged warnings on an unseen season with actual receipt timestamps, then independently review every proposed cancellation against both shores and later weather. Until then the gauge proxies and simulated reporting delays cannot establish the cause of a wave or the safety of a cancellation.
