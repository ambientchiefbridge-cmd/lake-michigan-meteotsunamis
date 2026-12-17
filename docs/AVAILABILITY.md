# How much of the extra notice depends on airport pressure?

**Six of 174 notices depended on the airport supplement.** Removing airport pressure across the evaluation archive cost 30–84 minutes of notice on those six swings and avoided 25 false messages. A separate NOAA product reproduced three of the four later detections we could check. Its data coverage sometimes changed which rule the model applied.

[All scenarios](../results/availability_counts.csv) · [Every lead](../results/availability_leads.csv) · [NOAA comparison](../results/madis_audit.csv) · [Local pressure](../results/local_pressure_events.csv)

## Full replay with missing feeds

The [IEM one-minute download](https://mesonet.agron.iastate.edu/request/asos/1min.phtml) provides historical observations. Its valid times cannot establish when a user could first retrieve the three pressure readings. IEM has [described separate NCEI and MADIS sources](https://mesonet.agron.iastate.edu/onsite/news.phtml?id=1414). We tested the case where no airport pressure from the historical product arrives in time, plus individual outages. The [earlier timing experiments](TIMING.md) instead simulated short delays.

Across 190,542 evaluation harbor-hours, remove each source throughout the full pressure history **before** testing coverage and fitting the disturbance. Removing Milwaukee airport also removes its independent confirmation. The original seven airports determine whether the model can branch to the expanded network. A station outage can change that choice, so deleting already issued messages would give a different test. Hold the v0.9 gauge, radar, water-screen and watch decisions fixed. Use the original retrospective gauge completeness mask.

| Missing pressure histories | Reached / 223 | At least 60 min | False hours | False messages |
|---|---:|---:|---:|---:|
| None, historical v0.9 | 174 | 133 | 7,153 | 2,706 |
| Green Bay | 171 | 132 | 7,145 | 2,698 |
| Fond du Lac | 170 | 131 | 7,143 | 2,696 |
| Green Bay and Fond du Lac | 168 | 130 | 7,139 | 2,692 |
| Kewaunee MET | 172 | 132 | 7,141 | 2,695 |
| Milwaukee airport | 170 | 131 | 7,140 | 2,694 |
| Thirteen added airports | 172 | 131 | 7,149 | 2,703 |
| Seven original airports | 168 | 130 | 7,130 | 2,684 |
| All twenty airports | 168 | 130 | 7,126 | 2,681 |

No tested outage gained an evaluation start or shortened a retained lead. With all airports absent, hourly hits fell from 166 to 160, including a drop from 74 to 71 with at least an hour of notice. All scenarios had the same 21 incomplete watches. The separate calibration panel lost one notice and saved 27 false messages with all airports absent. The early March and November check lost none and saved one false message. These are retrospective comparisons against a selected model. The [v0.7 reference](CROSSING.md) remains unchanged.

## What a separate reporting channel can reproduce

[NOAA MADIS](https://madis.ncep.noaa.gov/madis_OMO.shtml) archives five-minute reports from the same airport network. For every original pressure flag from 28 October 2015 onward, we sought the four hourly files covering its history, including the earlier endpoint of the first ten-minute difference. We used the archived **altimeter setting** in place of the original sensor median. Altimeter settings are adjusted for elevation and quantized. The comparison uses changes, with the original threshold, and refits the track including the Milwaukee exclusion. Kewaunee MET keeps its original timing assumption.

A report must be at least ten minutes old and have a valid recorded MADIS receipt time by the check. The recorded time describes the upstream system. Public download time, subsequent revisions and end-to-end delivery remain unknown. Separate checks add five or ten minutes to each receipt or restrict reports to those carrying the archive's V quality code. Quality codes may reflect later processing.

| Swing start, UTC | Harbor | Original lead | MADIS result | Largest local six-minute step near onset |
|---|---|---:|---|---:|
| 2003-04-03 19:24 | Ludington | 84 min | Before comparison period | Missing |
| 2009-08-09 23:18 | Ludington | 78 min | Before comparison period | 0.9 hPa |
| 2022-09-20 15:54 | Holland | 54 min | Retained | 1.1 hPa |
| 2024-11-17 06:12 | Ludington | 72 min | Lost | 0.7 hPa |
| 2025-03-15 07:48 | Ludington | 48 min | Retained | 1.2 hPa |
| 2026-04-27 19:30 | Holland | 30 min | Retained | 3.6 hPa |

- **Green Bay, March 2025.** The [06 UTC file](https://madis-data.ncep.noaa.gov/madisPublic/data/archive/2025/03/15/LDAD/hfmetar/netCDF/20250315_0600.gz) records receipt of the 06:50 observation at 06:52:13. The ten-minute rise was 1.016 hPa in MADIS and 1.0498 hPa in the original data. Both pass 0.75 hPa. The complete substitution retained the 07:00 decision. The refit can use different stations.
- **Ludington, November 2024.** Four original airports met the coverage requirement in the historical replay, so the expanded network could use a 1 hPa confirmation. The Kewaunee rise was 1.1 hPa. With MADIS all seven airports were ready, routing the hour to the 2 hPa rule. Neither confirming station reached 2 hPa. Improved coverage can switch off the more sensitive branch.

[The conditional audit](../results/madis_counts.csv) covers 18 of 22 evaluation flags in the comparison period. Four false messages lack complete file sets and stay unscored. Of the 18 comparable flags, MADIS retained three of four notices and eight of thirteen false messages. One other false hour occurred during an active watch. The five- and ten-minute buffers gave the same counts. Restricting data to V codes retained zero of four notices and six false messages. The separate calibration audit retained zero of one notice and five of fifteen false messages.

**These counts cannot establish a reduction in false alarms from a replacement feed.** We sampled hours flagged by the original model. Other hours could produce entirely new false alarms or detections with the substitute. A full comparison needs continuous, timestamped reports on both positive and negative hours, including observed download times.

## How often does a local pressure jump accompany a swing?

The gauge defines each swing without any pressure requirement. We extended the [local weather check](WIND.md) to the two-harbor evaluation set. A step must **exceed** 0.9 hPa in six minutes. All 17 local pressure readings must be present for changes ending from 30 minutes before through 60 minutes after onset. These observations are used only for retrospective interpretation.

| Local pressure coverage | Swings | Reached | Reached without airport pressure |
|---|---:|---:|---:|
| Step above threshold | 40 | 28 | 25 |
| Complete, no such step | 72 | 59 | 57 |
| Incomplete | 111 | 87 | 86 |

Of 112 complete records, 20 first crossed the threshold strictly before onset within the window, six at onset and 14 later. **None of the five additional airport detections with complete local data showed a step strictly before onset in this window.** A large earlier local pressure step would be a poor requirement for keeping those detections. All 111 incomplete cases were at Ludington. The complete subset overrepresents some years and sites.

We compared the same harbor and UTC minute seven days earlier and later within the same calendar month and evaluation panel. Controls must have complete local pressure, five consecutive eligible issue hours centered on the shifted issue, and no qualifying starts in those five target hours. Among 108 swings with a usable comparison, **39 had a step, versus one of 164 control windows**. Giving each swing equal weight yields 36.1% vs 0.46%. Restricting to 56 swings with both controls gives 22 of 56 vs one of 112. [Counts by harbor](../results/local_pressure_counts.csv).

This association includes reactions after onset. Controls match time of day and season but can differ in storm conditions. Events may share a storm. A missing local step leaves remote forcing, wind and free oscillations open. Establishing the mechanism requires independent event evidence.

## Reproduce

Run `python -m study.availability` from the repository root with the tracked inputs and timing tables. `python -m study.replay` rebuilds the upstream results too. Run `python -m unittest discover -s tests` for the regression checks. See [data and hashes](DATA.md#madis-receipt-audit) for the optional source rebuild. All experiments here were designed after reviewing earlier results.
