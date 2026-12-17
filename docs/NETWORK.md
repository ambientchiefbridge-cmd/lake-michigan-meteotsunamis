# What did 13 more airport barometers add?

[Download the offline report](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.9.0/Network.html) · [Data and raw audits](DATA.md#expanded-pressure-network--v090) · [All hourly misses and starts](../results/network_events.csv) · [Release](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/tag/v0.9.0)

**The original rule gained no starts with 20 airports.** In a subsequent exploratory experiment, two additional Ludington swings received 84 and 72 minutes of notice. Both disappeared with ten minutes of extra reporting delay. The net drop in false messages came from removing some watches when water motion faded. We found no evidence that requiring quiet airport pressure improved that decision.

We recommend retaining [v0.7](CROSSING.md) as the research reference. The later combination was selected after inspecting the two new detections. These historical hours cannot provide independent validation. A nominal lead measures time to a recorded gauge swing, with no allowance for actual data delivery. Several processes can cause such swings. This is not a warning service or an event attribution study.

## The comparison on the same 190,542 harbor-hours

| Schedule | Hourly hits | ≥60 min | False hours | Starts reached | False messages |
|---|---:|---:|---:|---:|---:|
| v0.7 reference | 160 | 71 | 7,164 | 168 | 2,706 |
| v0.8 seven-airport supplement | 164 | 72 | 7,187 | 172 | 2,728 |
| Replace seven with 20 | 164 | 72 | 7,209 | 172 | 2,748 |
| Add the timed gap rule to v0.8 | 166 | 74 | 7,191 | 174 | 2,731 |
| Also remove fading flags with a quiet pressure network | 166 | 74 | 7,179 | 174 | 2,725 |
| Remove fading flags using water alone | 166 | 74 | 7,153 | 174 | 2,706 |

Both final rows use the same pressure additions. In the last row **49 of 223 starts still lacked a successful message**, versus 51 in v0.8 and 55 in v0.7. No previously detected start was lost or delayed on either clock at nominal cutoffs. The last row saved 34 false hours and 22 false messages versus v0.8, and 11 false hours and zero false messages versus v0.7.

The [hourly clock](METHODS.md) credits a flag if the swing begins 30 to under 90 minutes after issue. Original watches can cover three consecutive hourly windows. A supplement lasts one hour and never displaces an active watch. A false message can be a false watch or a false supplement. The two durations differ and hourly flags can overlap messages. The 21 incomplete watches in these comparisons remain unscored. Retrospective eligibility requires complete future gauge observations. A deployed system cannot know that mask at issue time.

## 1. The prespecified expansion

The [plan before outcome matching](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/bf45498/docs/NETWORK_PLAN.md) kept the [v0.8](RECOVERY.md) trackers, gauge window, atmospheric cutoffs and scoring hours. We added 13 sites to the seven Wisconsin airports. The [station ledger](../results/network_stations.csv) includes coordinates and usable hours by harbor and period.

- Count a station if at least 28 of 35 ten-minute pressure differences are available, sampled every five minutes through issue minus ten. Five stations must qualify. Individual observed changes from other partially available stations can still support a track. The fit uses projected crossing times for planar disturbances. At least four changes must have the same sign and magnitude of 0.75 hPa or more, spanning at least ten minutes.
- Require at least 10 cm of prior local motion and a same-sign change of at least 2 hPa at Milwaukee airport or Kewaunee MET in the corresponding travel window. Remove Milwaukee before evaluating coverage and fitting the track whenever it supplies confirmation. At Kewaunee the separate six-minute pressure series never enters a fit. Their latest endpoints are respectively ten and six minutes before issue. Use supplements only outside the original regional flags.
- Five-station coverage rose from **121,601 to 167,298 hours** (63.8% to 87.8%). Excluding Milwaukee, it rose from 115,953 to 164,689. Of the 63 original hourly misses, 37 lacked coverage. The additions restored 25, all at Ludington, including 24 in the 2000–09 archive. Of those 25, 21 had no active watch and 18 also met the local floor. Four of the 18 showed a four-airport track. **None of the 18 had a usable 2 hPa confirmation of either sign.**
- Three remaining gaps were in 1999. Ten monthly requests for 1998–99 returned only headers. The May 2025 response for all additions was also empty. Neither missing data nor a station below the availability threshold establishes calm conditions.

| Selected pressure rules on v0.7 | Starts newly reached | Extra false hours | False supplements | Gained / lost vs v0.8 |
|---|---:|---:|---:|---:|
| Original seven | 4 | 23 | 22 | 0 / 0 |
| Full 20 | 4 | 45 | 42 | 0 / 0 |
| Six supporters on full network | 3 | 21 | 20 | 0 / 1 |
| Corroborate original track with an added site | 3 | 12 | 11 | 0 / 1 |
| Full network, 1 hPa | 9 | 220 | 204 | 5 / 0 |
| Full network, no separate confirmation | 13 | 751 | 687 | 9 / 0 |

The 20-airport replacement added 20 false messages. The 2.5th to 97.5th percentiles from 5,000 paired calendar-year resamples were 7 to 37 additional false messages. The relatively high cost of many more possible tracks makes simple expansion unattractive. No prespecified rule reached more starts while retaining all earlier notice and reducing both false counts.

[All 20 comparisons](../results/network_counts.csv) · [Candidate decisions](../results/network_candidates.csv) · [Annual results](../results/network_annual.csv) · [Resampling](../results/network_resamples.csv). Empty fitted fields may mean an ineligible hour was skipped to save work. Coverage and eligibility are computed before skipping.

## 2. Separate finding a swing from ending a watch

The [first follow-up](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/295ad34/docs/NETWORK_FOLLOWUP_PLAN.md) combined nine schedules with eleven supplements. None of the [99 combinations](../results/network_joint.csv) met all improvement criteria. Retaining v0.8, using 1 hPa in gaps and requiring a quiet expanded network to remove fading flags found two additional starts, saved zero false hours and added four false messages. We inspected these two cases before specifying the [sensitivity comparisons](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/4d02deb/docs/NETWORK_SENSITIVITY.md).

The illustrated combination is `water / target15` in the [55 sensitivity comparisons](../results/network_sensitivity_joint.csv). Fourteen combinations met the historical improvement criteria against v0.8. They reuse the same two gains.

1. Keep v0.8 pressure additions. Only where the original seven had fewer than five ready stations, use the 20-airport fit with four supporters, 1 hPa independent confirmation, a fitted arrival 30 to under 90 minutes ahead and at least **15 cm** of earlier local movement. This adds two starts for four false hours and three false messages beyond v0.8.
2. Start with v0.7's retained flags. Allow a removal even at an opening if the last hour's maximum 30-minute range is below 10 cm and below half the three-hour maximum. Protect every radar depth match and every three-hour maximum at or above 30 cm. Require complete quiet histories at both Wisconsin gauges in the direct and hour-old windows. If a flag reopens the watch, keep its original expiration. Recompute active watches before issuing supplements.
3. The second step removes 38 false hours and saves 25 false watches. Adding back all six successful pressure supplements costs 27 false hours and 25 false messages. Requiring a quiet 20-airport history before removal saves only six watches. Requiring the same coverage with no activity test saves 13. The false-message reduction is attributable to the water filter.

| Additional start, UTC | Issued | Lead | Supporting airports | Separate rise | Local range |
|---|---:|---:|---|---|---:|
| Ludington, 3 Apr 2003 19:24 | 18:00 | 84 min | GRB, RFD, ORD, MLI | Milwaukee 1.8625 hPa | 15.3 cm |
| Ludington, 17 Nov 2024 06:12 | 05:00 | 72 min | MSN, FLD, DBQ, LNR | Kewaunee 1.1 hPa | 16.6 cm |

The independently checked [ten pressure intervals](../results/network_evidence.csv) and NOAA water levels show drops of 32.9 and 31.3 cm, with reversals of 42.8 and 29.5 cm. The fitted arrivals were 65 and 50 minutes ahead. The two gains vanish at a 17 cm local floor, with opposite-sign pressure or with hour-old confirmation.

## 3. Where the result fails

- **Geography.** Versus v0.8, Ludington saved 35 false hours and 23 false messages and gained two starts. Holland gained none and added one false hour and one false message. April–October 2022–26 saved six false messages but gained no starts. The two gains occurred in April 2003 and November 2024. The 114,840 calibration hours and 26,189 early spring/autumn checks are excluded from the main totals. Neither separate panel gained or lost starts. They saved 11 and one false messages respectively.
- **Uncertainty.** [Resampling 29 calendar years](../results/network_sensitivity_intervals.csv) with both harbors together gave central 95% ranges of 0–5 additional starts, 17–53 fewer false hours and 10–36 fewer false messages versus v0.8. Against v0.7 the false-message range went from 14 more to 16 fewer. These describe variation in this archive. They do not correct for rule selection or guarantee future performance.
- **Simulated outages.** On the 121,601 evaluation hours with adequate original coverage, we hid four original sites and kept MKE, MSN and GRB, plus either six or all 13 additions. Neither simulated configuration at 15 cm reached any of the 24 unwarned starts. With the arrival check, the nine-station version added two false messages and the 16-station version added 15. At 10 cm without the arrival check they reached two and five respectively for 25 and 121 false messages. [Outage results](../results/network_outages.csv).
- **Reporting speed.** The [delay check](NETWORK_LATENCY.md) refits all tracks, reevaluates coverage and withholds confirmation endpoints. Water and radar timings remain fixed. Five more minutes still recovered both new starts but lost the 48-minute notice for 15 March 2025. Ten more minutes erased both new gains too. The study did not observe real delivery times.

| Extra pressure delay | Reached | New vs v0.8 | Lost vs v0.8 | False messages |
|---|---:|---:|---:|---:|
| 0 minutes | 174 | 2 | 0 | 2,706 |
| 5 minutes | 173 | 2 | 1 | 2,705 |
| 10 minutes | 171 | 0 | 1 | 2,701 |
| 15 minutes | 171 | 0 | 1 | 2,699 |
| 20 minutes | 171 | 0 | 1 | 2,693 |

[All changed starts](../results/network_sensitivity_changes.csv) · [Hourly actions](../results/network_sensitivity_actions.csv) · [Pressure delays](../results/network_latency_joint.csv) · [Individual leads under delay](../results/network_latency_changes.csv). The next independent test should freeze the water screen and the supplemental rule separately and log receipt times before evaluating later storms.
