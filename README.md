# Lake Michigan meteotsunamis

[![Reproduce historical results](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/actions/workflows/replay.yml/badge.svg)](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/actions/workflows/replay.yml)
[![Code license MIT](https://img.shields.io/badge/code-MIT-08665c)](LICENSE)
[![Research CC BY 4.0](https://img.shields.io/badge/research-CC_BY_4.0-175767)](https://creativecommons.org/licenses/by/4.0/)

**Can radar and lake depth help a harbor gauge issue fewer false alarms without giving up advance notice?** This open study replays 101,234 hourly checks at Ludington and 85,288 at Holland, Michigan, using May–September observations. Later tests extend coverage to March, April, October and November.

[Original benchmark report](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.1.0/Combined-model.html) · [Methods](docs/METHODS.md) · [Wind analysis](docs/WIND.md) · [Data and earlier experiments](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/tag/v0.1.0)

> **Research only.** We measure rapid gauge swings. Several processes can produce them, including weather-driven waves. The results do not establish the cause of any individual event or the time a hazard reaches a beach. This project does not issue warnings.

## What if airport pressure arrives too late?

[Source outages, NOAA receipt times and local pressure](docs/AVAILABILITY.md) · [Individual leads](results/availability_leads.csv) · [NOAA comparison](results/madis_audit.csv)

Without airport pressure, the historical model reached 168 of 223 swings, down from 174, and produced 25 fewer false messages. A separate NOAA reporting channel reproduced three of four later detections in a limited comparison. It remains untested on hours the original detector skipped. Of 112 swings with complete local pressure, only 20 showed a six-minute step above 0.9 hPa in the half hour before onset.

## Which pressure reports matter most? · v0.10.0

[Interactive feed and delay comparison](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.10.0/Timing.html) · [Study and limitations](docs/TIMING.md) · [Hidden observations](results/timing_audit.csv) · [Release and source files](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/tag/v0.10.0)

**Keeping Green Bay airport and Kewaunee MET on time recovered all three detections lost when every pressure feed was ten minutes late.** This was the only successful pair among 28. The simulation preserved all 174 nominal notices with 2,703 false messages, two more than delaying all feeds and three fewer than v0.9 on time. A twenty-minute delay also required Fond du Lac. With 2024 withheld, the other years selected a pair that missed the November 2024 swing.

An exploratory rule using only delayed readings matched nominal totals at ten and fifteen extra minutes in the evaluation panels but lost a calibration detection. A further rule found another start in 2001 with 36 minutes of notice. Its pressure predictions failed the withheld observation check. No actual delivery times are available, and [v0.7](docs/CROSSING.md) remains the research reference.

## Twenty airport barometers · v0.9.0

[Interactive coverage and delay report](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.9.0/Network.html) · [Methods, results and limitations](docs/NETWORK.md) · [Underlying pressure intervals](results/network_evidence.csv) · [Release and source data](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/tag/v0.9.0)

**Thirteen additional airports restored pressure coverage for 25 of 37 misses with insufficient data.** The original pressure rule reached no additional starts and added 20 false messages. A later exploratory combination reached two more Ludington swings with 84 and 72 minutes of nominal notice, keeping every previous lead. The pressure supplement found the swings. A separate water-level filter produced the savings.

Across 190,542 evaluation hours, the combination reached 174 of 223 starts with 2,706 false messages, two more starts and 22 fewer false messages than v0.8. That ties v0.7 on false messages and saves 11 false hours. Holland gained no starts and added one false message versus v0.8. We chose the local threshold after seeing both gains. Ten extra minutes of pressure delay erased both and lost one earlier detection. [v0.7](docs/CROSSING.md) remains the reference.

## Recovering missed swings · v0.8.0

[Interactive pressure traces and 45 comparisons](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.8.0/Recovery.html) · [Methods and limitations](docs/RECOVERY.md) · [Every start](results/shore_events.csv) · [Release and source archive](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/tag/v0.8.0)

**A separate pressure reading recovered four of 55 previously unwarned starts, at a cost of 22 false supplemental messages.** The exploratory comparison required a track supported by at least four other airports. Two Ludington and two Holland starts received 30–78 minutes of nominal notice. No prior watch changed. The original pressure-plus-water comparison recovered two for 236 false messages.

The proposed addition leaves 2,728 false messages across the test periods, two below the older regional count but 22 above v0.7. The small advantage over the older model reversed at Holland and in 2022–26. The [frozen v0.7 schedule](docs/CROSSING.md) remains the reference. No tested rule reached a new start while retaining all of its false-alarm savings.

## Two shores and watch timing · v0.7.0

[Interactive four-harbor replay](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.7.0/Crossing.html) · [Methods and results](docs/CROSSING.md) · [New test by harbor](results/crossing_check_counts.csv) · [Release and source data](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/tag/v0.7.0)

**On 26,189 newly scored Michigan hours, the frozen rule removed 64 of 950 false hourly flags and 9 of 346 false watches.** All 14 hourly detections and 18 watch detections kept their original lead. All 24 qualifying starts were at Ludington. The hourly rule still missed ten, and only one detected start met the fading criteria.

An earlier exploratory replay saved 339 false hours (4.52%) and 24 false watches (0.88%) without shortening notice. The rule uses Milwaukee and Kewaunee to protect flags when local movement fades. It skips some renewals and preserves the original expiration if a watch reopens. A gauge-only transfer to Wisconsin lost two hourly detections. Triggering new flags from the opposite shore recovered 20 Michigan starts but added 3,689 false hours. [Inspect individual changes](results/fading_regional_renewals.csv).

## Changing periods and continuing waves · v0.6.0

[Interactive waveforms and comparisons](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.6.0/Dynamic.html) · [Findings and methods](docs/DYNAMIC.md) · [Every watch lead](results/dynamic_watch_leads.csv) · [New data](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/tag/v0.6.0)

**A changing local period offered little advantage.** In 2022–26, adjusting for water level, previous oscillations and radar direction removed five more false hours than the fixed v0.5 score. A constant adjustment made identical decisions. Testing 46,813 new March and November hours exposed an 84-minute detection that both models missed.

A flag counted as false on the hourly clock can open a useful three-hour watch. In a separate exploratory test, preserving all original watch starts and screening only predictable repeats removed 131 of 9,224 false hours and kept all 190 regional detections. All the savings occurred at Ludington. The number of false watches stayed unchanged. [Compare the two clocks](docs/DYNAMIC.md#two-clocks-give-different-answers).

## Seasonal calibration and local oscillations · v0.5.0

[Interactive report](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.5.0/Resonance.html) · [Study and methods](docs/RESONANCE.md) · [Every detection and miss](results/resonance_events.csv) · [New input archive](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/tag/v0.5.0)

**The conservative combination removed 24 more false hours in 2022–26 while preserving all 48 regional detections.** Across both harbors, the two-hour gauge check lowered false hours from 2,115 to 2,069. Adding season and local oscillation features brought that to 2,045. All 20 hour-ahead detections kept their original lead. The primary cutoff removed 286 false hours in total but lost three detections.

After freezing the models we collected 25,357 additional hours from April and October 2000–09. The conservative combination removed 15 more false hours than the two-hour check and kept 26/26 detections. Seasonal adjustment alone saved twice as many additional hours there. Evidence for a specific harbor resonance effect remains mixed. [Compare all cutoffs](results/resonance_counts.csv) and [training-year sensitivity](results/resonance_stability.csv).

## Flag priority and seasonal transfer · v0.4.0

[Interactive comparison](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.4.0/Priority.html) · [Findings and limitations](docs/PRIORITY.md) · [Event ledger](results/priority_events.csv) · [Source archive](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/tag/v0.4.0)

We froze seven models trained on Ludington summers before scoring April and October at both ports. In these new months the full model removed 229 of 2,007 false hourly flags while keeping 38 of 39 regional detections, including all 25 with an hour of notice. The baseline missed 14 of the 53 qualifying swings. The same model missed an 84-minute detection in a recent summer.

A simpler two-hour gauge check kept all 104 regional detections across the 2010–26 April–October replay and removed 96 of 5,476 false hours. Its longer summer record includes one lost hour-ahead case in 1999. [Compare scores and cutoffs](results/priority_cuts.csv) or [inspect the extra pressure and radar checks](results/quiet_confirmation.csv).

## Pressure fronts and transfer to Holland · v0.3.0

[Interactive comparison](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.3.0/Propagation.html) · [Findings and methods](docs/PROPAGATION.md) · [Source archive](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/tag/v0.3.0)

The frozen regional model reduced Holland’s false hourly flags from 625 to 477 while preserving all eight earlier detections at the same issue times. Only eleven qualifying swings were observed. The seven-airport pressure test missed the recent retention targets at both ports. In Ludington it lost six of 25 detections, including two of five with at least one hour of notice.

When station coverage was adequate, roughly 5% of flags with a pressure track preceded a qualifying swing at each port, compared with about 1% without a track. Many tracks also fit reversed station times. The [interactive report](reports/Propagation.html) shows the matched controls, actual timing errors and individual losses.

## Offshore weather experiment · v0.2.0

[Interactive offshore report](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.2.0/Offshore.html) · [Methods and results](docs/OFFSHORE.md) · [Buoy and radar inputs](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/tag/v0.2.0)

Can offshore observations help the existing 17 cm model keep its advance notice with fewer false flags? The primary buoy-plus-radar rule reduced recent false flags by 43.3% but retained only 19 of 25 earlier catches and three of five with an hour of notice. It missed both retention targets.

A separate open-water radar rule cut false flags by 26.5% while keeping 24 of 25 catches and all five hour-ahead detections in 2022–26. Raising the gauge cutoff accounts for most of this improvement. An equally sized Wisconsin radar region produced the same recent totals, so the physical role of offshore forcing remains unresolved. Across all years, only 11 detections with complete radar coverage were close enough to the cutoff for the choice of region to matter.

## Original gauge and radar benchmark · v0.1.0

The combined rule reduced false hourly flags **28.1%** and kept **134 of 140** original detections at their original issue times. It caught **134 of all 169** qualifying swings. Median lead among retained detections was 54 minutes. Only 1.62% of the combined rule’s positive flags were followed by a qualifying start in the designated hour.

| Period | Original flags without a swing | Combined flags without a swing | Original detections retained | All qualifying swings |
|---|---:|---:|---:|---:|
| 1998–2005, earlier check | 4,644 | 3,427 | 69 / 74 | 85 |
| 2006–21, development | 4,575 | 3,199 | 40 / 41 | 51 |
| 2022–26, recent check | 2,072 | 1,496 | 25 / 25 | 33 |
| **All seasons** | **11,291** | **8,122** | **134 / 140** | **169** |

The original gauge rule flags a 15 cm movement within any 30 minutes over the preceding three hours. The combined rule uses 17 cm, dropping to 15 cm when the estimated radar motion and lake depth meet the [screening criteria](docs/METHODS.md). Each hourly flag is scored against a qualifying swing beginning 30 to under 90 minutes later. One storm can produce several false flags.

**What did radar contribute?** Merely raising the threshold to 17 cm left 7,986 false flags and 128 detections. Allowing radar to recover weaker signals added six detections at a cost of 136 additional false flags. Requiring all signals on every occasion missed 141 of 169 swings. [See all cutoffs and lead times](results/performance.csv).

The 17 cm choice was informed by the recent cases. The earlier check came after that choice was fixed. These are retrospective comparisons at a single station. The [study log](docs/PROTOCOL.md) records the sequence of decisions.

## Wind and pressure

Of 72 swings with complete local measurements in 2006–26, 21 coincided with a pressure jump, strong wind or both. The radar and depth screen passed for 14 of those 21 and six of the remaining 51. Checking for strong local wind **before** issuing a flag discarded every one of the 57 detections with complete prior wind data. The [wind analysis](docs/WIND.md) explains the different clocks and missing observations.

## Reproduce the study

Clone this repository and use Python 3.12 or newer in a virtual environment. From the repository root, run

```sh
python -m pip install -r requirements.txt
python -m study.replay
python -m unittest discover -s tests -v
```

The replay works offline once dependencies are installed. It reads [versioned inputs](data/), rewrites [result tables](results/) and rebuilds the [benchmark](reports/Combined-model.html), [offshore](reports/Offshore.html), [two-harbor](reports/Propagation.html), [priority](reports/Priority.html), [seasonal calibration](reports/Resonance.html), [dynamic period](reports/Dynamic.html), [cross-lake](reports/Crossing.html), [pressure recovery](reports/Recovery.html), [airport coverage](reports/Network.html) and [pressure timing](reports/Timing.html) reports. Open the files locally to compare thresholds, periods, hourly flags and three-hour watches. GitHub displays HTML as source.

For deeper checks, see [data provenance and input audits](docs/DATA.md). The optional archives let you compare every gauge value against its original NOAA response and recompute the radar classifications. No API keys, paid data or large-file extensions are required.

## Explore and contribute

- [Event ledger](results/events.csv) gives issue times, observed changes, lead times and individual misses.
- [Year-by-year scores](results/annual.csv), [season resampling](results/resampling.csv) and [delivery delays](results/delay.csv) expose where performance varies.
- [Hourly scoring](study/score.py), [storm motion and depth](study/features.py) and [wind analysis](study/wind.py) contain the main calculations.
- [Contribution guide](CONTRIBUTING.md) describes useful tests, especially independent event attribution, another harbor and genuine delivery timestamps.

## Sources and reuse

The [MIT license](LICENSE) covers original software, including the interactive report code. Original writing, charts and any copyrightable compilation of study results are available under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). Cite the repository and version, credit the project contributors, link to the license and indicate changes.

The project claims no rights over the observations. NOAA water levels, pressure, wind and bathymetry and Iowa Environmental Mesonet radar and airport data retain their source status. See [source links and terms](docs/DATA.md). The project is independent of the data providers.
