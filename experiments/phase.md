# Can the previous oscillation explain the next swing?

`status: unvalidated-hypothesis`

**The time grouping works better as a record of recent activity than as a forecast of a continuing wave.** A single oscillation projected from the three hours before issue got the direction right for 22 of 61 repeat windows at Ludington and Holland. Only five had both the correct direction and at least half the observed change. A uniform random phase gave an expectation of 5.63 such matches.

## Test

We [specified the comparison](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/52f0f12/experiments/phase-plan.md) after inspecting repeat counts. We used all 10,086 message records in the specified splits, including messages the cancellation test would have removed. The three schedules overlap. No warning was moved, added or suppressed. See the original [Ludington, Holland and Port Inland comparisons](episodes.md), [Calumet comparison](calumet.md) and [notice for every start](../results/episode_leads.csv).

For each message we used only the 31 six-minute water levels ending six minutes before issue to estimate a wave. We fitted a linear trend plus sine and cosine by least squares for each of nine frequencies, two through ten whole cycles in three hours. We projected the best fitting oscillation forward at constant amplitude, discarding the trend. This deliberately tests a single stable mode. It cannot represent multiple interacting waves, changing periods or new forcing.

1. **Whole window.** Before seeing the future, does the projection reach a 30 cm range in any half hour beginning inside the target?
2. **Direction and size.** Once the actual onset and crossing are known, read the projected change between those two times. Use the first distinct repeat in a repeat-only window or the first fresh start in a fresh window. This gives the model the observed timing for evaluation. Direction alone gets half credit on ties. A size match requires the right sign and at least half the observed magnitude. Overshoots are allowed.

## Repeat-only windows

| Schedule and years | Windows | Projected ≥30 cm anywhere | Direction right | Size matches | Random size matches expected | Error skill |
|---|---:|---:|---:|---:|---:|---:|
| Ludington + Holland, plain 17 cm, 2022–26 | 62 | 1 | 22 | 4 | 5.21 | −22.7% |
| Same, v0.7 | 59 | 1 | 21 | 5 | 5.63 | −22.8% |
| Same, v0.9 | 61 | 1 | 22 | 5 | 5.63 | −22.5% |
| Port Inland, plain 17 cm, 2010–21 | 21 | 0 | 10 | 0 | 0.00 | −14.8% |
| Port Inland, plain 17 cm, 2022–26 | 12 | 0 | 5 | 0 | 0.69 | −5.1% |
| Calumet Harbor, plain 17 cm, 2010–21 | 439 | 19 | 208 | 28 | 27.06 | −15.2% |
| Calumet Harbor, plain 17 cm, 2022–26 | 193 | 10 | 73 | 4 | 11.09 | −26.8% |

Error skill is one minus the ratio of total squared error to that of a zero-change forecast, evaluated over the same realized swing intervals. Every full sample had more error than zero change. When we removed one year at a time, repeat skill ranged from −25.4% to −21.0% for v0.9 and −29.8% to −23.1% for recent Calumet. Recent Port Inland was less stable (−21.1% to +6.4%). Year omissions are descriptive. Multiple messages can belong to the same storm.

For random phase, keep the fitted amplitude and frequency and the realized interval length. If the maximum possible absolute change over this interval is B and half the observed magnitude is H, the probability of a size match is arccos(H/B) divided by π for B greater than H, zero otherwise. Sum over windows. Direction has expectation one half.

## Implications for advance notice

* **Recent activity.** Even among the 36 v0.9 repeats identified in advance as updates, just 11 directions and four sizes matched. At Calumet in 2022–26, the corresponding counts were 51 and four out of 140. Across both Calumet periods, 87 of the 888 updates had an observed half-hour range of at least 50 cm, including two at or above one metre. These counts use `future_range_cm` in the [message ledger](../results/episode_messages.csv).
* **Fresh starts.** No projected path reached 30 cm in any fresh window across these samples. On September 13, 2025 the Ludington projection rose 7.1 cm over the interval in which the water fell 31.7 cm. That watch gave 96 minutes of notice.
* **Quiet water.** No projected path reached 30 cm in any quiet window either. Among the intermediate windows just two projections reached 30 cm, both in earlier Calumet data. A small projected wave leaves the difference between a quiet outcome and a new disturbance unresolved.

Use a message label that says what the gauge has already recorded. Keep the full warning. Forecast failure gives no basis for attributing a new storm or ruling out shoreline impact.

The [weather follow-up](forcing.md) tests fresh pressure jumps and wind increases during and outside these warnings, including a new site on Green Bay.

## Reproduce

Run `python -m experiments.episodes`, then `python -m experiments.phase` and `python -m unittest discover -s tests -v`. The [message forecasts](../results/episode_phase.csv) include fitted cycle counts, projected ranges and signed changes. The [score table](../results/episode_phase_scores.csv) separates outcome, update status and year omissions. All inputs are local.
