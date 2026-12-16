# Tracking pressure fronts across Lake Michigan

[Download the interactive report](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.3.0/Propagation.html) · [Original test plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/86efc5e/docs/PROPAGATION_PLAN.md) · [Decision history](PROPAGATION_PLAN.md) · [Source checks](DATA.md)

**Keep the regional model as the research baseline.** It retained all eight previously detected swings at Holland. Requiring stronger gauge evidence unless a pressure front was approaching removed many false flags, but also lost detections at both harbors. Pressure tracks may be useful for prioritizing a subset of flags for review.

## 1. Did the regional rule transfer?

We froze the [v0.2.0 regional rule](OFFSHORE.md) at commit a46df26. We moved the radar windows and bathymetric profiles to [Holland, Michigan](https://tidesandcurrents.noaa.gov/stationhome.html?id=9087031) without changing thresholds. The [hourly benchmark](METHODS.md) counts qualifying starts 30 to under 90 minutes ahead. Gauge readings end six minutes before issue. Each flag remains at its original hour. Multiple false hours can come from one storm.

| Holland rule | False hours | Detected out of 11 | ≥60 minutes | Median notice |
|---|---:|---:|---:|---:|
| Gauge at 15 cm | 898 | 8 | 2 | 51 min |
| Earlier 17 cm hybrid | 625 | 8 | 2 | 51 min |
| 19 cm hybrid | 442 | 7 | 2 | 54 min |
| Frozen regional model | 477 | 8 | 2 | 51 min |

The regional model removed 148 of 625 false hours (23.7%) while keeping both hour-ahead detections. Against the stricter 19 cm hybrid it restored one detection at a cost of 35 false hours. That swing began on 1 July 2011 at 00:42 UTC, with 42 minutes of notice. The preceding gauge range was 17.5 cm.

Holland had 85,288 eligible hours. Usable observations began in September 2000 within the requested May–September 1998–2026 span. The 47,853 eligible hours through 2015 were outside the earlier Holland pilot but contained only one qualifying swing. Ten swings occurred during previously examined summers, and storms can affect both shores and multiple ports. The 2000–09 Holland pressure check has no qualifying starts. Its detection retention is undefined.

[Transfer comparisons](../results/transfer.csv) · [Every swing and original issue time](../results/transfer_events.csv) · [Yearly counts](../results/transfer_years.csv)

## 2. Did tracking a pressure front improve on the regional model?

A fast pressure disturbance can interact with long waves in the lake, as investigated in the [April 2018 Lake Michigan study](https://repository.library.noaa.gov/view/noaa/76496). That April event is outside our summer sample. The existing model already estimates radar motion. This experiment adds observed pressure changes and their order of arrival across Wisconsin.

We used 2010–21 at Ludington to select a cutoff, then used it unchanged for 2022–26 and at Holland. No later atmospheric measurements enter a prediction. The goal required fewer false hours and at least 90% retention in **each** of two groups, all prior detections and those with at least 60 minutes of notice.

| 2022–26 | False hours | Reduction vs regional | Swings caught | ≥60 min | Median |
|---|---:|---:|---:|---:|---:|
| Ludington regional | 1,116 | — | 25 / 33 | 5 | 42 min |
| Same cutoff without tracks | 782 | 29.9% | 19 / 33 | 3 | 42 min |
| With pressure tracks | 806 | 27.8% | 19 / 33 | 3 | 42 min |
| Holland regional | 130 | — | 3 / 5 | 1 | 54 min |
| Same cutoff without tracks | 87 | 33.1% | 1 / 5 | 1 | 66 min |
| With pressure tracks | 97 | 25.4% | 2 / 5 | 1 | 60 min |

**The cutoff did the filtering.** Adding the track back at Ludington recovered no recent hits and added 24 false flags. Holland recovered one at a cost of ten false hours. Reversing the station order also recovered that case. The local pressure check found no qualifying same-sign jump after that issue. The aggregate counts do not establish directional propagation.

The selected 22 cm cutoff kept 30 of 32 detections and all 16 hour-ahead catches during development. Removing one development summer at a time selected 22 cm in 11 of 12 runs and 23 cm once. All 12 choices failed in the recent Ludington period. Even the 20 cm option lost an hour-ahead case. Requiring a depth match or withholding 20 more minutes of airport reports kept the same 19 recent Ludington catches and three long leads.

We then obtained 2000–09 observations. At Ludington the pressure rule retained all 60 earlier catches and removed 173 of 2,697 false hours. Adequate airport coverage existed for only 487 of 2,757 regional flags. Retaining flags during gaps makes that apparent success a limited test. Pooling 2000–26 would obscure the recent failure.

[All rules](../results/propagation.csv) · [Cutoff sweep](../results/propagation_sweep.csv) · [6,312 regional flags with station times and decisions](../results/propagation_flags.csv) · [Season omissions](../results/propagation_selection.csv) · [Annual results](../results/propagation_years.csv)

## 3. Is there information in the pressure tracks?

Among regional flags with usable airport data in 2000–26, a qualifying swing followed more often when a track was present.

| Harbor | With track | Without track | With track also fitting reversed order |
|---|---:|---:|---:|
| Ludington | 23 / 461 (4.99%) | 32 / 2,795 (1.14%) | 18 / 323 |
| Holland | 5 / 104 (4.81%) | 3 / 335 (0.90%) | 5 / 67 |

The difference was 3.84 percentage points at Ludington and 3.91 at Holland. Across 20,000 whole-summer resamples the corresponding 2.5th–97.5th percentile ranges were 1.95–5.86 and 0.33–7.09 points. This exploratory association can reflect storm intensity or widespread pressure activity. The same pressure history often fits both orders. At Ludington, **none of the five recent hour-ahead detections had a qualifying track**, including two without adequate coverage.

For a separate timing check we required complete local pressure from issue through 108 minutes later. Of 437 Ludington tracks with those observations, only 168 had a same-sign local pressure change of at least 1 hPa over 12 minutes. For those 168 the projected arrival fell within 15 minutes of the strongest change 64 times, versus 47 for a fixed one-hour forecast. Median absolute errors were 21.5 and 24 minutes. Holland had 48 such changes in 90 complete windows, 17 versus nine within 15 minutes, and median errors of 22 versus 30 minutes. These conditional timing results exclude absent jumps. They do not measure water arrival.

[Breakdown by station order](../results/propagation_strata.csv) · [Arrival verification](../results/propagation_timing.csv) · [Season resampling](../results/propagation_resampling.csv)

## 4. A smaller improvement from recent gauge movement

The planned secondary rule kept flags if a 10 cm movement was still visible within the last hour, if the original radar-depth test passed, if a track was present or if airport coverage was insufficient. This removed 117 recent Ludington false hours but lost an 84-minute detection on 26 June 2024. The maximum movement was 6.8 cm in the last hour and 11.9 cm over two hours.

After seeing this loss we checked 90 and 120 minutes. **The exploratory two-hour check without airport inputs** preserved all regional detections and their exact lead times at both ports in 2000–26. It retained the existing model whenever its original motion and depth trigger passed or any 30-minute movement reached 10 cm in the last two hours.

| Comparison | Regional false hours | With two-hour check | Detections kept | ≥60 min kept |
|---|---:|---:|---:|---:|
| Ludington 2022–26 | 1,116 | 1,087 (−2.6%) | 25 / 25 | 5 / 5 |
| Holland 2022–26 | 130 | 125 (−3.8%) | 3 / 3 | 1 / 1 |
| Ludington 2000–26 | 5,710 | 5,611 (−1.7%) | 117 / 117 | 48 / 48 |
| Holland 2000–26 | 477 | 463 (−2.9%) | 8 / 8 | 2 / 2 |
| Ludington 1998–2026 | 6,295 | 6,187 (−1.7%) | 129 / 130 | 54 / 55 |

The full Ludington record exposes one loss before 2000, the 3 July 1999 swing with 84 minutes of notice. Even in the latest period around 98% of flagged hours at each harbor were false under this option. [All windows and coverage controls](../results/propagation_windows.csv) include versions with the pressure track, which did not improve the two-hour result.

## How to read the experiments

- The [regional rule](../study/transfer.py) keeps the 15 cm motion-and-depth pathway, a 19 cm fallback, and 17–19 cm flags with strong radar echoes over either geographic region. Missing latest images preserve the 17 cm fallback. The new 22 cm pressure rule leaves regional flags below 19 cm intact, protects original radar-depth matches and affects only 19 to under 22 cm flags with adequate airport coverage.
- The [tracker](../study/fronts.py) uses ten-minute differences ending 180 through 10 minutes before issue, sampled every five minutes. At least five of seven airports must supply 80% of these differences. We project a planar front backward from the port at 15–45 m/s in 5 m/s steps, headings −60° to +60° from east in 10° steps and arrival 15–105 minutes ahead in five-minute steps. Three or more stations must show same-sign changes of at least 0.75 hPa at their nearest projected times, spanning at least ten minutes. Prefer more stations, then greater total absolute support. Exact ties keep the first template in scan order. The opposite-order control reflects eligible crossing times about the midpoint of the earliest and latest station times for that template.
- The depth variant requires at least 10 km on the winning heading where front speed divided by shallow-water speed is 0.8–1.2. The delay test discards the most recent 20 minutes and recalculates coverage through minus 30 minutes. Local pressure after issue is verification only. Resampling uses paired summer totals with cutoffs fixed. Undefined draws leave intervals blank. Selection uncertainty and instrument changes remain.
- Archived reports describe observation time. [IEM's one-minute archive](https://mesonet.agron.iastate.edu/ASOS/) is delayed. An operational system would require timely data and a separate evaluation. Gauge swings do not establish a meteotsunami or hazard arrival time. **This project does not issue warnings.**
