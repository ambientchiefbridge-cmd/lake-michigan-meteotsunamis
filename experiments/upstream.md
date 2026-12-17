# How much earlier can an airport pressure front warn a harbor?

`status: unvalidated-hypothesis`

**At Sturgeon Bay Canal, the airport supplement caught five of ten missed gauge swings.** Two filters cut its extra false messages from 1,397 to 502 (64.1%) while keeping all five gains and the earlier notice for one other start. That still adds 502 false messages to the gauge schedule's 818. Across the five previously studied sites the same filters lost four of the supplement's 32 recoveries. We left the reference unchanged.

[Forecast plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/040e016/experiments/upstream-plan.md) · [Transfer and ranking plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/34f95fb/experiments/upstream-transfer-plan.md) · [Every lead and miss](../results/upstream_leads.csv) · [Score table with year omissions](../results/upstream_scores.csv)

The [nine-site response study](response.md) tests which forecast fronts precede 30 cm water motion and whether filtering those forecasts preserves advance notice.

## A new test at Sturgeon Bay Canal, Wisconsin

We fixed the rules before retrieving 153 months of [NOAA station 9087072](https://tidesandcurrents.noaa.gov/stationhome.html?id=9087072) water levels. The site is geographically new to scoring. Storms can affect multiple harbors. The [previous harbor gauge definition](../docs/METHODS.md) still requires 30 cm of motion within 30 minutes, a reversal of at least 15 cm and six-hour separation. All times below are UTC. A gauge swing alone cannot establish its cause or confirm a beach impact.

| March–November 2010–26, 110,211 eligible hours | Starts reached / 36 | Extra false | Total false | Distinct starts / messages | False / 720 h |
|---|---:|---:|---:|---:|---:|
| Plain 17 cm gauge | 26 | 0 | 818 | 3.08% | 5.34 |
| Add all qualifying airport fronts | 31 | 1,397 | 2,215 | 1.38% | 14.47 |
| Require 10 cm prior water motion | 31 | 636 | 1,454 | 2.09% | 9.50 |
| Require the ranking cutoff alone | 31 | 813 | 1,631 | 1.86% | 10.66 |
| Require both checks | 31 | 502 | 1,320 | 2.29% | 8.62 |

The gauge had 18 of 24 starts in 2010–21 and eight of 12 in 2022–26. Both checks retained three and two extra starts, respectively. Omitting a year gave one to three early and one to two recent recoveries. Keeping the same number randomly from water-qualified proposals within year and prior range would retain 4.05 of the five in expectation. This is a small test of the ranking. The five detections came from only four years.

| Canal start | Parent lead | Both checks, 10 min data age | Both checks, 20 min data age | Nearby pressure match at 10 min age |
|---|---:|---:|---:|---|
| 2011-04-10 10:00 | 60 | 75 | 65 | No |
| 2018-04-13 17:24 | Miss | 44 | 34 | Yes |
| 2018-04-15 02:00 | Miss | 40 | 30 | No |
| 2019-04-11 18:00 | Miss | 40 | 30 | Missing |
| 2023-04-20 12:42 | Miss | 57 | 47 | Yes |
| 2026-05-18 13:30 | Miss | 75 | 65 | Yes |

At 20 minutes of data age all five additional detections survived, with 492 extra false messages. No earlier parent notice was removed. In each scenario one duplicate message brought forward an existing detection.

**Independent weather check.** After seeing the canal results we projected each fitted front to [Kewaunee MET](https://tidesandcurrents.noaa.gov/stationhome.html?id=9087069), about 39 km away. This barometer was excluded from the forecast. Three of the four recoveries with usable pressure had a same-sign step over 0.9 hPa in six minutes within 15 minutes of the predicted crossing there. Across all 1,725 complete three-window comparisons at nominal delay, 128 matched on time versus 71 an hour earlier and 63 an hour later. A nearby station cannot establish a crossing at the canal. [Nearby comparisons](../results/upstream_nearby.csv) include misses and missing data.

[Anderson and Mann](https://repository.library.noaa.gov/view/noaa/76496) documented an April 13, 2018 meteotsunami at Ludington. The same date at the canal deserves attention, but Kewaunee also had matching jumps in both flanking windows. We do not count this as an independently attributed canal meteotsunami.

## What happened at the original five sites?

Count one schedule per harbor, archived v0.9 for Ludington and Holland in 2022–26 and the plain 17 cm gauge for Calumet Harbor, Port Inland and Menominee in 2010–26. These comparisons cover the [same 513 starts](forcing.md) and 111 original misses. The data span different time periods and include the ranking's training years. Each schedule below is an independent addition to its own parent.

| Airport availability, 10 minutes | Recovered | Newly reached ≥60 min | Earlier lead on an existing warning | Extra false messages | Recovered in the late group / 23 |
|---|---:|---:|---:|---:|---:|
| All upstream proposals | 32 | 20 | 7 | 4,394 | 10 |
| Prior water range ≥10 cm | 29 | 17 | 7 | 1,486 | 8 |
| Ranking alone | 31 | 20 | 7 | 1,893 | 10 |
| Both checks | 28 | 17 | 7 | 1,025 | 8 |
| Immediate local pressure alone | 14 | 2 | 0 | 434 | 0 |
| Local pressure with upstream confirmation | 2 | 0 | 0 | 46 | 0 |

The 10 cm check gave up a 62-minute recovery at Port Inland and 72 and 79 minutes at Calumet. Ranking then lost the May 18, 2026 Port Inland recovery with 44 minutes of notice. The separate local test had already found that swing 84 minutes ahead. These leads cannot simply be added. A combined schedule would need its own replay.

The 23 cases had a fresh local wind or pressure signal only 6–30 minutes before a previously missed start. Ten had a timely upstream message. **Only two** of those ten also matched the actual local pressure pulse in both sign and timing within 15 minutes. One had only a late wind pulse. At 20 minutes of airport data age, nine had timely upstream messages and five matched pressure. Which front qualifies first can change with delivery delay. These outcomes show why advance notice of water motion and verification of atmospheric propagation need separate scores.

At the 20-minute cutoff, unrestricted proposals recovered 30 starts for 4,197 extra false messages. Both checks recovered 22 for 992. Requiring confirmation of the lagged local supplements dropped nine of their 11 recoveries. We tested two delays and two upstream water requirements, then one fixed ranking on those same decisions. We did not select a different threshold after transfer.

## Direct comparison on the same 62,942 Michigan harbor-hours

| Ludington + Holland, 2022–26 | Reached / 83 | ≥60 min | False | Precision | False / 720 h |
|---|---:|---:|---:|---:|---:|
| Plain 17 cm | 60 | 47 | 1,248 | 4.59% | 14.28 |
| Plain + both checks | 68 | 54 | 1,487 | 4.37% | 17.01 |
| v0.7 | 61 | 46 | 979 | 5.87% | 11.20 |
| v0.7 + both checks | 68 | 51 | 1,213 | 5.30% | 13.88 |
| Archived v0.9 | 65 | 47 | 986 | 6.18% | 11.28 |
| v0.9 + all proposals | 68 | 51 | 1,660 | 3.92% | 18.99 |
| v0.9 + both checks | 68 | 51 | 1,210 | 5.30% | 13.84 |

Both checks kept three new Ludington leads of **37, 68 and 85 minutes**, plus five warnings brought forward by 10–25 minutes. Omitting any one year retained two or three new starts. The resulting three schedules each reached 68 starts. The event ledger allows individual comparison. Lowering false messages relative to unrestricted pressure forecasts still left each schedule above its original false count.

## Were the extra false alerts repeats or near misses?

We revisited the [frozen messages](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/0430369/results/upstream_messages.csv) after scoring. We changed no alerts or targets. The [audit](../results/upstream_audit.csv) covers all 14,175 uncensored proposals across both delays and all parent schedules. The counts below use the 10-minute delay and one schedule per site. They exclude the parent messages.

| Extra false messages | Total | Quiet | Other motion | Repeat only | Fresh but reversal too small |
|---|---:|---:|---:|---:|---:|
| Canal, all proposals | 1,397 | 707 | 689 | 1 | 0 |
| Canal, prior motion | 636 | 177 | 458 | 1 | 0 |
| Canal, both checks | 502 | 127 | 374 | 1 | 0 |
| Original five, all proposals | 4,394 | 2,879 | 1,503 | 5 | 7 |
| Original five, prior motion | 1,486 | 436 | 1,038 | 5 | 7 |
| Original five, both checks | 1,025 | 250 | 764 | 4 | 7 |

Using the [episode definitions](episodes.md), a quiet window has every half-hour range below 10 cm for the ten possible six-minute start times in the forecast hour. Other motion includes a range of at least 10 cm but no distinct eligible crossing onset. A repeat is a separate run of crossings within an existing six-hour group. We kept the original definition of a false alert throughout. These labels describe one instrument. None can rule out an effect on another part of the shore.

**Timing explains few of the remaining failures.** With both checks, two of the canal's 502 false alerts came 15 and 22 minutes before a qualifying start. Another five came 100, 106, 109, 117 and 119 minutes before one. All five of those starts also received a valid warning. The 15-minute case on May 18, 2026 was the sole repeat. The 12:15 UTC alert had already given 75 minutes of notice ahead of the 13:30 start. The 13:15 alert covered a second swing beginning at 13:48. Among the original five sites, 11 of 1,025 false alerts preceded a start by under 30 minutes and 13 by 90 to under 120 minutes. These time checks overlap the water categories. The audit lists the first scored start from issue to just under two hours ahead, if present.

**Weather and water can diverge.** At the canal, 487 of 502 false alerts had complete Kewaunee pressure in all three comparison windows. There were 48 sign matches at the projected time, 21 an hour earlier and 22 an hour later. Among the 125 quiet windows with complete pressure the counts were five, three and six respectively. There is more evidence of correctly timed pressure changes in the larger group. A correct pressure forecast alone does not establish a new water disturbance.

**How surprising was it to retain all five gains?** The prior motion check alone removed 761 extra false messages at the canal and ranking removed another 134. Among the 642 scored messages passing the motion check, draw the same number as the ranking kept in each year and prior range band, uniformly without replacement. If a group has N messages including H recovered starts and K retained messages, the chance of keeping all H is C(K,H) / C(N,H). Multiplying over groups gives **34.4%** at ten minutes of delay and **44.2%** at twenty. The [exact calculations](../results/upstream_retention.csv) cover all harbors, both delays and both ranking variants. This comparison conditions on the original proposals and the number retained in each group. It tests the ranking step only. With five starts there is little evidence of an advantage over this matched random thinning.

## Reproduce and interpret

* Run `python -m study.replay`, `python -m experiments.episodes`, `python -m experiments.forcing`, `python -m experiments.upstream`, `python -m experiments.upstream_audit` and `python -m unittest discover -s tests -v`. No network is required. The [canal manifest](../data/canal_sources.csv) covers 1,121,417 valid levels and hashes of the original uncompressed monthly NOAA responses. Optionally verify them with `python -m experiments.canal --download`. The project license covers original work. Source observations retain their original status.
* Reuse the [20-airport archive](../docs/NETWORK.md) and [IEM source](https://mesonet.agron.iastate.edu/request/asos/1min.phtml). Fit a plane every five minutes on the frozen 7 speeds × 13 headings × 12 arrival times. At least four distinct airports must agree in sign at the projected times, each moving by ≥0.75 hPa in ten minutes. The report span must be ≥10 minutes, with a supporter at the current cutoff. Keep the first qualifying forecast per hour of elapsed time. The [track ledger](../results/upstream_tracks.csv) gives signed pressure changes, supporting stations, relative minutes, speeds and headings. [Target pressure checks](../results/upstream_pressure.csv) require complete six-minute data in each comparison band.
* A new one-hour message covers possible starts 30 to under 90 minutes from actual simulated issue. A later parent still goes out. An incomplete parent blocks issuance, and straddling an unscored hourly target censors a supplement. The 10 cm check uses the last 31 six-minute levels at least six minutes old. Pressure availability is assumed, and the retrospective gauge eligibility mask uses future completeness. No live delivery claim is made.
* The [ranking](../results/upstream_model.csv) uses one ridge logistic fit on 2,743 unrestricted scored proposals from Calumet, Port Inland and Menominee in 2010–21. Only 21 were useful. Keep scores at least as high as the smallest useful training score. This ensures training preservation by construction. The inputs are the prior range, station count, mean absolute pressure change, time span, speed, arrival estimate and nearest perpendicular distance to the path. Use the same cutoff under both delays. Scores are for ranking only.
* In the [score ledger](../results/upstream_scores.csv), `advance` and `floor` are unrestricted and water-qualified upstream messages. Their random expectations redistribute additions over eligible checks with airport coverage, holding harbor, year, prior range band and minute within hour fixed. The `rank`, `rank_floor` and `confirmed` expectations redistribute retained proposals among their original scored candidates in the same harbor, year and prior range band. They answer different questions. Omissions remove one year with forecasts and fit frozen. Precision counts each distinct covered start once and includes duplicate notices in the denominator. The [message decisions](../results/upstream_messages.csv) and [local confirmations](../results/upstream_confirmations.csv) are public.
