# Which pressure reports matter most?

[Download the interactive comparison](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/releases/download/v0.10.0/Timing.html) · [All scores](../results/timing_counts.csv) · [Every changed start](../results/timing_changes.csv) · [Raw data audit](DATA.md#pressure-reporting-times--v0100)

**Green Bay airport and Kewaunee MET were the only pair among 28 that restored all three lost starts under a ten-minute pressure delay.** The 84, 72 and 48 minutes of nominal advance notice were preserved. With a twenty-minute delay, only one of 56 triples did so. It also included Fond du Lac airport. These tests help prioritize where to measure data availability.

We recommend keeping the existing [v0.7 reference](CROSSING.md). This work stresses the [v0.9 experiment](NETWORK.md), which was itself selected on historical events. All reported delays are simulated. The archive has no actual receipt times. A water-level swing is not a confirmed meteotsunami, and the study issues no warnings.

## Comparing stations on equal terms

We froze the [first plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/76a9369/docs/TIMING_PLAN.md) after inspecting v0.9. We had identified Green Bay and Kewaunee as candidates from the losses. We then tested every single, pair and triple among the seven original airports and Kewaunee MET. All other sources, including the 13 added airports, were assigned the listed delay. We separately tested three larger groups. “On time” means that a station can provide the same observations used in the original experiment.

| Additional pressure delay | On-time feeds | Reached out of 223 | Lost vs nominal | False hours | False messages |
|---|---|---:|---:|---:|---:|
| None | All, v0.9 | 174 | 0 | 7,153 | 2,706 |
| 5 min | None | 173 | 1 | 7,152 | 2,705 |
| 5 min | GRB | 174 | 0 | 7,152 | 2,705 |
| 10 min | None | 171 | 3 | 7,148 | 2,701 |
| 10 min | GRB | 173 | 1 | 7,148 | 2,701 |
| 10 min | KWN | 172 | 2 | 7,150 | 2,703 |
| 10 min | GRB + KWN | 174 | 0 | 7,150 | 2,703 |
| 15 min | None | 171 | 3 | 7,146 | 2,699 |
| 15 min | GRB + KWN | 174 | 0 | 7,148 | 2,701 |
| 20 min | None | 171 | 3 | 7,140 | 2,693 |
| 20 min | GRB + KWN | 173 | 1 | 7,144 | 2,697 |
| 20 min | FLD + GRB + KWN | 174 | 0 | 7,144 | 2,697 |

Keeping the pair on time costs two false messages versus delaying every source ten minutes. Its total is three below the all-on-time comparison. Likewise, the triple costs four false messages versus delaying every source twenty minutes and is nine below nominal. **Neither result justifies delaying any feed deliberately.** Missing observations can suppress spurious matches and useful signals alike.

- In both successful scenarios there are 166 hourly hits, 74 hourly hits with at least an hour of notice and 133 starts reached at least an hour ahead by a message. Both keep each nominal lead and the same 21 incomplete watches. At ten minutes with the pair, Ludington keeps 165 successful notices and saves two false messages versus nominal. Holland keeps nine and saves one. The twenty-minute triple saves six and three respectively.
- The 114,840 calibration hours and 26,189 additional March and November checks are outside the 190,542 evaluation harbor-hours. Neither the ten-minute pair nor the twenty-minute triple gains or loses any starts on those other panels. They save four and five false messages respectively in calibration and zero in the early checks.
- In 5,000 paired resamples of 29 evaluation years, the central 95% range for restored starts is 0–7 in both examples. Against uniformly late inputs, the added false-message ranges are 0–5 for the pair and 0–9 for the triple. Against nominal, the savings ranges are 0–8 and 3–17. [Resampled differences](../results/timing_intervals.csv) describe the observed archive and do not account for model selection.

### Would other years have identified the pair?

We [held out each year](../results/timing_selection.csv) with both harbors together. We chose the pair with the fewest missed nominal starts in remaining years, then the most gains, fewest false messages, fewest false hours and alphabetical order. At ten minutes, GRB + KWN won 28 times. With **2024 held out**, the remaining years chose FLD + GRB, missing the 72-minute notice in November 2024. Combined held-year performance was 173 reached and 2,702 false messages. The same selection failure occurred at fifteen minutes. Almost all the evidence for Kewaunee as a priority depends on a single evaluation event. This is a test of selection stability on reused data.

### Timing margins

In the [follow-up](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/59e578c/docs/TIMING_SEARCH_PLAN.md), we kept all other pressure feeds twenty minutes late. We moved one of the three priority sources at a time, keeping the other two on time. We also moved all three together. We tested every integer minute through twenty.

| Feed | First extra delay that loses notice | Affected Ludington start, UTC | Lead |
|---|---:|---|---:|
| Green Bay airport (GRB) | 1 min | 15 Mar 2025 07:48 | 48 min |
| Green Bay airport (GRB), second loss | 6 min | 3 Apr 2003 19:24 | 84 min |
| Kewaunee MET (KWN) | 7 min | 17 Nov 2024 06:12 | 72 min |
| Fond du Lac airport (FLD) | 16 min | 17 Nov 2024 06:12 | 72 min |

The first Green Bay observation ended exactly ten minutes before issue. One more minute of required age excludes the entire sample. The later losses likewise reflect discrete five-minute airport or six-minute Kewaunee sampling. With all three feeds moving together the losses occur at +1, +6 and +7 minutes. None of the lost starts returned through +20.

## Could earlier observations do the same job?

First we kept the winning pressure fit and allowed three supporters if the model predicted another ready airport inside the withheld interval, with at least 3 hPa combined same-direction change and separate confirmation. This **restored zero starts** at every tested delay. At ten minutes, accepting any three supporters with the usual confirmation restored one for 17 extra false messages. Requiring an added station to corroborate an original three-airport fit restored one for three. The strong-change alternative in gaps restored one for one. [Uniformly delayed fits](../results/timing_tracks.csv) show the strongest candidates on issues associated with a swing.

The exploratory search applied the constraints before choosing a fit. In April 2003 the strongest delayed fit disagreed in sign with the Milwaukee rise, but an alternative fit passed. The “by coverage” rule (`separate`) uses the extra-airport witness on the original network. In coverage gaps it accepts the constrained search with independent confirmation or a winning four-airport fit with at least two changes of 1.5 hPa. Both gap paths require at least 15 cm of prior local motion and a fitted arrival in the target window.

| All pressure delayed | Addition to the late input rule | Reached | Gained / lost vs nominal | False hours | False messages |
|---|---|---:|---:|---:|---:|
| 10 min | First three-airport test | 171 | 0 / 3 | 7,149 | 2,702 |
| 10 min | Search before choosing | 173 | 0 / 1 | 7,155 | 2,708 |
| 10 min | Reverse the search timing | 171 | 0 / 3 | 7,152 | 2,705 |
| 10 min | By coverage | 174 | 0 / 0 | 7,153 | 2,706 |
| 15 min | By coverage | 174 | 0 / 0 | 7,153 | 2,706 |
| 20 min | By coverage | 173 | 0 / 1 | 7,150 | 2,703 |
| 20 min | By coverage with an unconfirmed fallback | 175 | 1 / 0 | 7,154 | 2,705 |

**The ten- and fifteen-minute by-coverage results matched nominal performance in evaluation.** Each exchanged one calibration detection for a different start. The ten-minute version also added five false messages in calibration. Neither result independently establishes robustness.

### Why we would not promote the 175th start

The unconfirmed fallback (`separate_three`) also accepts any gap track with at least three supporting airports, two changes of 1.5 hPa and an additional ready airport projected into the withheld interval. It restored the three lost starts and added one notice on 5 April 2001. A second hourly gain in May 2000 already had a 96-minute watch. Compared with the uniformly late rule the fallback combination cost 12 false messages. Relative to nominal it saved one false message but added one false hour, failing the joint requirement. Its resampled difference versus nominal spanned 13 fewer to 12 more false messages.

We [specified a raw audit](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/96efeab/docs/TIMING_AUDIT_PLAN.md) after seeing those gains. The original Ludington gauge confirmed a 30.8 cm rise starting at 20:36 UTC, 36 minutes after the 20:00 issue on 5 April 2001. Its reversal measured 49.4 cm. Twelve track hypotheses qualified. The highest ranked predicted falling pressure at Milwaukee and Green Bay. **Both rose**, by 0.0677 and 0.3725 hPa respectively.

Across the eight issues added by this extension, including one calibration issue, only two had any projected airport match the sign and 0.75 hPa threshold at the predicted time. Both issues were false hourly alarms. None of the three observed swings had a match. This small conditional audit weakens the proposed propagation explanation. It cannot identify the actual cause of any swing. [Every prediction and hidden measurement](../results/timing_audit.csv).

## Reproduction and interpretation

- The [timing replay](../study/timing.py) retains the original water, radar and issue clocks. It shortens each pressure history, recomputes the 80% availability requirement, then refits the track. Milwaukee never supports a track it confirms. The separate [constrained search](../study/timing_search.py) uses only the surviving reports. All earlier uniform-delay decisions must match v0.9 exactly.
- Hourly flags score starts 30 to under 90 minutes ahead. An active watch prevents duplicate messages. The fixed water schedule makes it impossible for a retained start to receive a shorter lead through a new pressure supplement. Delays can remove the detection entirely. [Scoring and controls](../study/timing_replay.py) keep those losses separate from new detections. [Methods](METHODS.md) describe the retrospective gauge completeness mask.
- The [flag ledger](../results/timing_flags.csv) contains every hour with a pressure addition in any scenario. Column prefixes identify the extra delay. `late` delays all sources, `nominal` delays none and station codes identify feeds kept on time. In `20_margin_SOURCE_MM`, other feeds are 20 minutes late and the named priority source has MM extra minutes. [Annual totals](../results/timing_annual.csv) pool both sites in each evaluation year.
- The next useful test is to record actual observation and receipt timestamps, especially for GRB, KWN and FLD, and test the frozen schedules on later storms. No data collector or alert service is running.
