# Calumet Harbor and the swings the six-hour rule missed

`status: unvalidated-hypothesis`

A label based on measurements available before issue picked out **477 of 632 repeat windows** at Calumet Harbor. Keep the warning at full strength. On one day the gauge fell more than a metre during an update, yet the benchmark counted every message that day as false.

## Transfer with the rules frozen

We [specified the test](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/2e0b365/experiments/calumet-plan.md) before collecting the six-minute series at [NOAA station 9087044](https://tidesandcurrents.noaa.gov/stationhome.html?id=9087044). This is a new scoring site. The June 2024 case was already known. We tested the plain 17 cm gauge watch using the [same label and cancellation rule](episodes.md) with no refitting or pressure supplements. All times are UTC. Notice is measured from simulated issue to the start of a swing using nominal measurement times.

| March–November | Eligible hours | Reached / starts | ≥60 min | False | Precision | False / 720 h | Repeat windows labeled | Canceled | Quiet among canceled |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2010–21 | 76,810 | 218 / 267 | 176 | 3,817 | 5.40% | 35.78 | 337 / 439 | 31 | 3 |
| 2022–26 | 32,335 | 91 / 112 | 75 | 1,580 | 5.45% | 35.18 | 140 / 193 | 6 | 4 |

Of 5,706 messages, 324 covered a fresh start including 15 with short reversals, 632 covered repeats only, 198 had all half-hour ranges below 10 cm and 4,552 had other motion. Among 888 labeled updates, 477 (53.7%) covered repeats, 410 had other motion and one was quiet. Among the remaining 4,818 messages, 155 (3.2%) covered repeats. The label caught 75.5% of repeats and left all 309 original warning times unchanged. Its timing advantage follows from keeping every message.

A return after calm is possible even inside the six-hour group. On August 26, 2020, an update at 01:00 preceded a renewed swing at 01:30 after an hour of small half-hour ranges. The same failure mode appeared at [Ludington](episodes.md#what-happened-after-issue).

**Simulated cancellation** removed 37 of 5,397 false messages (0.69%) and lost no benchmark starts here. Only seven cancellations met the quiet definition. False counts fell to 3,786 and 1,574, with precision of 5.44% and 5.47% and rates of 35.49 and 35.05 per 720 eligible hours, respectively. Canceling the same number randomly among eligible messages within each year would lose 1.88 and 0.38 starts and remove 1.32 and 0.32 quiet windows in expectation. Four of six recent cancellations came from 2023. No year omission produced a loss at this site. The lost 96-minute Ludington warning still rules out cancellation across sites.

[Individual decisions](../results/episode_messages.csv) · [Each lead and miss](../results/episode_leads.csv) · [Annual scores, omissions and random comparisons](../results/episode_scores.csv)

## June 25, 2024

The [National Weather Service account](https://www.weather.gov/grr/25June2024SevereWeather) motivated a check of the [entire day at six-minute resolution](../results/episode_calumet_day.csv). All six simulated messages at 06:00, 09:00, 12:00, 15:00, 18:00 and 21:00 scored as false. All six covered repeat motion.

- **06:06–06:24** — The water rose 30.5 cm. It reversed only 10.6 cm within the next hour. This failed the 15 cm reversal test but started a group that subsequent crossings kept extending.
- **08:48** — A distinct rise of 31.7 cm reversed by 23.3 cm. It passed both size tests. The earlier crossing kept it out of the new-start count. The 06:00 watch gave 168 minutes of notice to this later start.
- **15:06–15:30** — Water dropped from 177.370 to 176.340 m, a **1.03 m fall in 24 minutes**. The 12:00 update covered possible starts from 12:30 to just before 15:30. The fall occurred within ongoing motion. We give no extra detection credit for it and make no claim that the watch forecast its size.

## How often did that scoring issue occur?

We added one exploratory check after inspecting June 25. For each group where the first crossing failed the reversal requirement, take at most the first later distinct run that passed both the 30 cm range and 15 cm reversal requirements. Require observed six-hour separation before the group, complete data through the later reversal check and an eligible start slot. Search for the swings before matching messages. Keep the benchmark unchanged.

| Period | Ludington | Holland | Port Inland | Calumet Harbor |
|---|---:|---:|---:|---:|
| 2022–26 | 0 | 0 | 1 | 7 |
| 2010–21 | Outside audit | Outside audit | 1 | 8 |

All [17 later swings](../results/episode_hidden.csv) were covered by a plain 17 cm message originally scored as false. Thirteen were watches and four were updates. Median notice to the **later** start was 120 minutes (range 36–198), with 14 at least an hour ahead. None would have been canceled. The observed motion is real at the gauge. This count cannot establish 17 independent storms, 17 beach impacts or warning time before the first disturbance. A separate score for renewed or intensifying activity could capture this information without rewriting the new-start history.

## Reproduce

Run `python -m experiments.episodes` after the standard replay, then `python -m unittest discover -s tests -v`. The offline input has 1,121,279 valid water levels from 153 months. The [source manifest](../data/calumet_sources.csv) records each NOAA query, valid count and SHA-256 of the uncompressed response. For an optional source check, run `python -m experiments.calumet --download` to populate the raw cache and compare the reconstructed arrays to the pinned input.
