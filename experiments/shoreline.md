# Did the harbor gauges miss activity at the beach?

`status: unvalidated-hypothesis`

**One clear beach advance coincided with a false message. The gauge saw the rise.** It fell 1.8 cm short of the required reversal. No case established a beach disturbance invisible to the instrument. Coverage is too sparse to estimate how many such cases there were.

[Plan published before matching](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/b0789ff/experiments/shoreline-plan.md) · [Scores](../results/shoreline_scores.csv) · [Every message and control](../results/shoreline_windows.csv) · [Crossings omitted from event labels](../results/shoreline_crossings.csv) · [Wave comparison](../results/shoreline_buoys.csv)

## Holland State Park, April 28, 2026

The 11:00 UTC message covered starts from 11:30 up to 14:30 UTC. All four schedules issued it. Compare the patch of sand between Lake Michigan and the shallow pool next to the blue-railed pier. Times below are UTC, converted from the local camera overlay. The source filenames round to the hour.

| Observation | Evidence |
|---|---|
| [13:04:08 frame](https://coastalimaging.erdc.dren.mil/holland/Raw/Obliques/c1/2026_04_28/20260428T130000Z.holland.c1.snap.jpg) | Sand separates the lake from most of the pool. |
| [13:24–13:48 gauge](https://api.tidesandcurrents.noaa.gov/api/prod/datagetter?station=9087031&product=water_level&begin_date=20260428%2013:00&end_date=20260428%2015:06&time_zone=gmt&units=metric&format=json&application=LakeMichiganResearch&datum=IGLD) | NOAA station 9087031 rises from 176.392 to 176.746 m. The largest fall over the following hour is 13.2 cm. |
| [14:04:09 frame](https://coastalimaging.erdc.dren.mil/holland/Raw/Obliques/c1/2026_04_28/20260428T140000Z.holland.c1.snap.jpg) | A broad sheet of water covers the intervening sand and connects to the pool. The [time exposure](https://coastalimaging.erdc.dren.mil/holland/Raw/Obliques/c1/2026_04_28/20260428T140000Z.holland.c1.timex.jpg) shows the expanded waterline as well. |
| [15:04:08 frame](https://coastalimaging.erdc.dren.mil/holland/Raw/Obliques/c1/2026_04_28/20260428T150000Z.holland.c1.snap.jpg) | After expiry, most of the sand strip is exposed again. |

The simulated issue preceded the measured rise by **144 minutes** and the inundated frame by 184 minutes. The photographs cannot time the first incursion or identify its cause. The site also had a qualifying swing the previous evening. There is no evidence here that the model anticipated the start of that storm or that a meteotsunami caused this advance. The largest one-hour significant wave height increase during this message was only 18 cm. A buoy-rise requirement would have excluded the best visual case.

All 22 values from 13:00 through 15:06 matched a fresh NOAA retrieval. The two rise endpoints are unflagged. Nine readings including the 14:30 reversal minimum carry the [rate of change flag](https://api.tidesandcurrents.noaa.gov/api/prod/responseHelp.html) in the verified series. We used the published six-minute values without interpolation. The camera observation stands independently of that quality check.

## What the cameras could test

Our primary denominator is 986 false messages in the historical sensor experiment, with 828 at Ludington and 158 at Holland. We found no comparable time-indexed public camera archive for the Ludington windows. The [Holland camera](https://cityofholland.com/1005/Holland-State-Park-Camera) provided a snapshot in 48 windows. **44 had a usable view**, covering 103 usable snapshots. Four had only limited or ice-affected views. For 942 messages there was no usable camera view. Even a fully sampled three-hour window has just three hourly snapshots.

* One of the 44 showed clear inundation. The other 43 remain unresolved. No estimate for all 986 follows from this selected daylight sample.
* 25 had usable snapshots at every target hour. In 18 of those, matched non-alert hours had the same coverage. One alert and zero controls showed an advance. This comparison is too small to establish forecast skill.
* Of 16 pressure-only false messages, two had a usable snapshot and neither established a new advance. For the previously reported [June 25, 2024 storm](https://www.foxweather.com/extreme-weather/meteotsunami-lake-michigan-holland.amp), water already surrounded a pole at [11:06 UTC](https://coastalimaging.erdc.dren.mil/holland/Raw/Obliques/c1/2024_06_25/20240625T110000Z.holland.c1.snap.jpg), before the 11:30–12:30 target. The [12:06 frame](https://coastalimaging.erdc.dren.mil/holland/Raw/Obliques/c1/2024_06_25/20240625T120000Z.holland.c1.snap.jpg) shows smaller pools. That supports an earlier episode without establishing a new runup during the forecast hour.

The review covered all 297 available [snapshots](../data/shoreline_camera.csv) and corresponding [bright composites](../data/shoreline_bright.csv) from 567 potential daylight hours, including issue-time context, alternate schedules and primary controls. We queried 09–23 and 00–02 UTC in 2024–26. The [frame labels](../data/shoreline_labels.csv) are a single qualitative assessment using the fixed pier, beach markers and exposed sand. This was not a blinded field survey. Ice and limited visibility were excluded. Pools, wet sand, spray obscuring a rail and ordinary breaking waves alone did not establish flooding. Composite images can combine separate instants. We used [additional exposures](../data/shoreline_detail.csv) to inspect April 28 and June 25. The April case has a camera-clock check. Coverage elsewhere uses nominal file hours. Images remain with the public archive.

## Why the original scores can count real water motion as false

The gauge benchmark requires 30 cm of motion in 30 minutes, a reversal of at least 15 cm within an hour of crossing and more than six hours since the last crossing. A message predicts a **new start**. It can coincide with strong continuing oscillations and still score false.

After finding the April image we audited the original gauge logic, retaining the first crossing of each contiguous run of above-threshold readings. **61 messages** included the start of a repeat swing in an existing cluster, 59 at Ludington and two at Holland. All 61 had at least one repeat meeting the reversal rule. In 59 the crossing itself also fell inside the window. Another message was the April 28 short reversal. These 62 windows represent 6.3% of false messages. Gauge motion alone gives no independent verification of flooding. The April image and short reversal refer to the **same case**.

Two pressure-only messages at Ludington caught repeats. The June 16, 2022 02:00 and October 25, 2024 05:00 issues came just 12 and 18 minutes before their respective already-labeled starts. Both starts were too early for the 30-minute lead requirement. The repeats cannot supply the missing lead.

## Matched buoy and report checks

The [NDBC wave-height records](https://www.ndbc.noaa.gov/faq/measdes.shtml) at 45024 and 45029 give context for rough water offshore. Of 986 messages, 306 had at least one valid one-hour difference and 270 had all six ten-minute differences per target hour. Thirteen of the 270 saw a rise of at least 0.50 m. Of the 197 with complete controls too, **9 alerts (4.6%) and 5 controls (2.5%)** saw that rise. The contrast reversed in two of five years. At Ludington it was 6 vs 5 in 164 pairs and at Holland 3 vs 0 in 33. The 13 complete-window rises did not overlap the 62 gauge cases. Offshore changes cannot identify shoreline inundation.

Controls had the same port, UTC hour, year and duration. For each schedule we processed messages newest first and searched one to four weeks away, preferring earlier dates within each distance. Controls required eligible slots with no qualifying start or active message under any tested schedule and no reuse within a schedule. Missing data did not trigger rematching. Storms cause serial dependence and these controls are selected for quiet gauge decisions. Counts are descriptive.

We screened [Grand Rapids local storm reports](https://mesonet.agron.iastate.edu/request/gis/lsrs.phtml) and [NOAA Storm Events](https://www.ncei.noaa.gov/stormevents/) for the 4,214 distinct harbor and time windows across the evaluation schedules. We screened 83,636 records for water-related language and relevant counties, place names or nearby coordinates. Of 329 [report and harbor candidates](../data/shoreline_reports.csv), nine distinct reports overlapped at least one window. [Individual decisions](../data/shoreline_review.csv) excluded wind reports, an inland flood and a marine incident without observed shoreline change. No report independently established an in-window disturbance. The GRR files for 1998–2003 were empty. The latest Michigan or Lake Michigan Storm Events start in the archived files was August 31, 2026. Silence in either archive is weak evidence. The local report key is the one-based row after the header, and the NOAA key is its event ID.

## Same-clock comparison

All rows below use 62,942 eligible hours at both harbors in March–November 2022–26. The schedules overlap. The single observed advance is shared.

| Schedule | Starts reached / 83 | False messages | Precision | False / 720 h | Usable camera windows | Repeat crossings, messages | Short reversal, messages |
|---|---:|---:|---:|---:|---:|---:|---:|
| Plain 17 cm | 60 | 1,248 | 4.59% | 14.28 | 50 | 62 | 1 |
| v0.7 reference | 61 | 979 | 5.87% | 11.20 | 42 | 59 | 1 |
| v0.9 historical sensors | 65 | 986 | 6.18% | 11.28 | 44 | 61 | 1 |
| Five-minute alternative | 62 | 979 | 5.96% | 11.20 | 44 | 60 | 1 |

The extended report search includes the non-development panels from 1998–2026, with 190,542 hours and 223 starts. Plain 17 cm recorded 3,424 false messages, 4.68% precision and 12.94 false messages per 720 hours. v0.7 and v0.9 each recorded 2,706 false messages and 10.23 per 720 hours, with 5.85% and 6.04% precision respectively. We left the official benchmark and v0.7 reference unchanged.

## Reproduction

Run `python -m experiments.shoreline` from the repository root with the existing requirements. This offline replay combines frozen decisions and gauge data with the published observation extracts and review labels. Start intervals are half open, beginning 30 minutes after issue and ending after the remaining one to three hours. Supplements get one hour. Censored messages are excluded. In the ledger `peak_utc` is the end of the largest one-hour rise, `paired` flags complete buoy pairs and `full` denotes usable hourly camera coverage. Blank fields mean unassessed or unavailable.

Optional `python -m experiments.shoreline_data` uses the [source manifest](../data/shoreline_sources.csv), retrieves public observations into the ignored cache and rebuilds the extracts. Archive updates can invalidate hashes or change availability. Inspect changes before replacing a review. The code reproduces the joins and scoring, while the visual judgments require independent review.

The most useful follow-up would pair continuous timestamped video or a beach water-level recorder with the next season of frozen messages, especially at Ludington. Record the first crossing of a surveyed dry-land marker and the time it drains. Score fresh flooding and continuing exposure separately.
