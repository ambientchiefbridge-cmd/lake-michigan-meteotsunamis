# Does the gauge give better notice for falls or rises?

`status: unvalidated-hypothesis`

**The large Port Inland difference did not hold up in earlier years.** The 17 cm gauge watch caught six of six falling swings but only one of six rises in 2022–26. In the separate 2010–21 archive it caught nine of 15 falls and 12 of 23 rises. The difference shrank from 83 to eight percentage points. Direction is known only after onset. We made no forecast changes.

[Plan fixed before collecting the earlier Port Inland records](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/8123bfb/experiments/direction-plan.md) · [Event ledger with signed motions and leads](../results/direction_events.csv) · [Scores and every omitted year](../results/direction_scores.csv)

## One direction comparison

The [airport transfer](altimeter.md) prompted this question. We inspected the direction breakdown in the recent period at all three sites. Only the earlier Port Inland series was new to this study. Earlier Ludington and Holland observations had been used for model development.

| Harbor | Period | Falls reached | Rises reached | Fall minus rise recall | Range omitting each year, points |
|---|---|---:|---:|---:|---:|
| Port Inland | 2022–26 | 6/6 | 1/6 | +83.3 points | +75.0 to +100.0 |
| Port Inland | 2010–21 | 9/15 | 12/23 | +7.8 points | −1.2 to +14.7 |
| Ludington | 2022–26 | 20/34 | 33/38 | −28.0 points | −31.1 to −24.6 |
| Ludington | 2010–21 | 22/29 | 31/37 | −7.9 points | −13.9 to −1.5 |
| Holland | 2022–26 | 5/9 | 2/2 | −44.4 points | −75.0 to −37.5 |
| Holland | 2010–21 | 5/8 | 3/4 | −12.5 points | −50.0 to +25.0 |

In the earlier Port Inland sample the watch reached 21 starts. If those detections were randomly assigned to starts within each year, the expected number of reached falls would be 8.22. The exact probability of reaching at least nine would be 0.417. Leaving out 2014 reversed the sign of the difference. Even in 2022–26 the annual mix matters. The same calculation expected 5.5 reached falls and gave a probability of 0.50 for all six. Years with only one direction or with all starts reached contribute no within-year comparison.

For each year we condition on the number of starts, falls and reached events, then convolve the hypergeometric distributions. The scores include the prespecified opposite tail for the comparison sites. The null assumes exchangeability within a year. It cannot rule out season, storm grouping, or gauge geometry. No thresholds, signs or lookback windows were optimized.

## What the watches cost

The plain rule checks for a prior 17 cm range in 30 minutes, using three hours of history. Each new watch spans three hourly targets. Rates use 720 eligible hours. Precision excludes incomplete watches. False messages have no direction because there was no corresponding qualifying start.

| Harbor | Period | Eligible hours | False hours | False messages | Precision | False messages / 30 days |
|---|---|---:|---:|---:|---:|---:|
| Port Inland | 2022–26 | 31,796 | 808 | 297 | 2.30% | 6.73 |
| Port Inland | 2010–21 | 76,005 | 1,784 | 656 | 3.10% | 6.21 |
| Ludington | 2022–26 | 31,903 | 3,029 | 1,079 | 4.68% | 24.35 |
| Ludington | 2010–21 | 74,708 | 4,060 | 1,490 | 3.43% | 14.36 |
| Holland | 2022–26 | 31,039 | 470 | 169 | 3.98% | 3.92 |
| Holland | 2010–21 | 72,992 | 804 | 289 | 2.69% | 2.85 |

## Reproduction

Run `python -m experiments.direction` after the [airport comparison](altimeter.md). Each start is classified by the sign of the level change from its onset to the first qualifying crossing. The code checks all 95 recent individual watch leads against that experiment. A six-minute gauge record alone cannot establish what generated the wave.

The [source manifest](../data/port_inland_sources.csv) gives 108 monthly [NOAA Port Inland](https://tidesandcurrents.noaa.gov/stationhome.html?id=9087096) requests and SHA-256 hashes of the uncompressed JSON. The [earlier grid](../data/inputs/port_inland_early.npz) uses the same metre units, IGLD datum, verification flags and UTC time grid as the [existing sources](../docs/DATA.md). Federal observations remain outside the project's licensing claim. To check the raw files use `python -m experiments.direction --download` or `--verify` for a local cache.
