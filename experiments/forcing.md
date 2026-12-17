# What does a new pressure jump tell us?

`status: unvalidated-hypothesis`

**Keep the original warnings.** At Ludington and Holland, a six-minute pressure check recovered two missed gauge swings with 36 minutes of notice apiece, at the cost of 80 more false messages. With 12 minutes of additional delay both gains disappeared. The timing evidence for a new disturbance during an existing warning was weak across sites.

[Hourly plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/b5ab415/experiments/forcing-plan.md) · [Six-minute follow-up plan](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/072dc8f/experiments/forcing-ticks-plan.md) · [Individual leads](../results/forcing_tick_leads.csv) · [Pressure messages](../results/forcing_tick_messages.csv)

The [upstream pressure experiment](upstream.md) follows the 23 late signals to see how often airport observations could give earlier notice. It also tests a sixth harbor at Sturgeon Bay Canal.

## What was knowable when a warning went out?

Use local six-minute air pressure and reported wind speed, excluding gusts. The [Great Lakes study by Bechle and colleagues](https://www.nature.com/articles/srep37832) motivates the magnitude thresholds. A **pulse** here is a pressure change exceeding 0.9 hPa in six minutes, or separately a wind observation over 10 m/s, following ten six-minute endpoints without an exceedance of that variable. Require two complete hours of endpoints and the additional sample for the first pressure change. The hourly version looks for a pulse among the ten latest endpoints strictly before issue. Repeat each test with an extra 12 minutes of source delay. These are simulated delivery assumptions.

**During recent activity.** At Ludington and Holland, 128 of 129 v0.9 updates had complete nominal pressure history. In just four cases a pulse followed an already observed 30 cm half-hour range within the available three-hour history. Two of those four covered a repeat (48 and 162 minutes ahead), two covered smaller motion and none was quiet. Another 34 repeats occurred in the other 124 updates. Assigning the same number of pulses at random within harbor, year and prior water range gives an expectation of 0.87 repeat windows. Four cases are too few to distinguish renewed forcing from continuing oscillation.

Across all 1,051 original messages, 65 had a recent pressure pulse, including five fresh windows, 11 repeat-only windows and one quiet window. We keep short reversals in the fresh group and report the original benchmark separately. The [message ledger](../results/forcing_messages.csv) records ages in minutes. Zero means below threshold, −1 means ongoing weather without a new pulse and −2 means incomplete history. For an update, a positive pulse age smaller than `first_age` identifies a pulse after a crossing. The [episode definitions](episodes.md) and original message times are unchanged.

## Why the clock matters

For each of the 18 v0.9 misses in 2022–26 we checked all ten possible issue times giving 30 to 84 minutes of notice. Fifteen had complete data but no qualifying pulse at the required times, one failed the 10 cm prior gauge requirement at Holland and two passed at Ludington.

| Date, UTC | Pressure step | Six-minute decision | Water starts moving | Lead | Lead if waiting until next hour |
|---|---:|---:|---:|---:|---:|
| May 16, 2025 | +2.8 hPa at 01:36 | 01:42 | 02:18 | 36 min | 18 min |
| June 4, 2025 | +1.4 hPa at 03:24 | 03:30 | 04:06 | 36 min | 6 min |

The last column is time remaining at the next hour, below the 30-minute requirement. A six-minute decision with 12 extra minutes of delivery delay would leave only 24 minutes in each case. Both recoveries are from 2025. With that year omitted, the immediate rule adds 68 false messages and recovers nothing. Randomly placing the nominal supplements within the same harbor, year, prior range and minute of the hour would recover 0.084 starts in expectation. Shared storms and retrospective choices limit inference.

### What the earlier decisions cost

March–November 2022–26 at Ludington and Holland, 62,942 eligible harbor-hours. Each addition is tested separately. A false message has no qualifying new gauge start in its target interval. Precision counts distinct reached starts per scored message. Rates use 720 eligible harbor-hours.

| Schedule | Reached / 83 | False messages | Precision | False / 720 h |
|---|---:|---:|---:|---:|
| Plain 17 cm | 60 | 1,248 | 4.59% | 14.28 |
| Plain + immediate pressure | 62 | 1,343 | 4.41% | 15.36 |
| v0.7 | 61 | 979 | 5.87% | 11.20 |
| v0.7 + immediate pressure | 63 | 1,063 | 5.60% | 12.16 |
| Archived v0.9 | 65 | 986 | 6.18% | 11.28 |
| v0.9 + hourly pressure | 65 | 1,061 | 5.77% | 12.14 |
| v0.9 + hourly wind | 65 | 1,132 | 5.43% | 12.95 |
| v0.9 + immediate pressure | 67 | 1,066 | 5.91% | 12.19 |
| v0.9 + immediate pressure with 12 extra minutes | 65 | 1,074 | 5.71% | 12.29 |

The 47 v0.9 starts reached an hour ahead stayed at 47. No original lead was shortened. Only the plain schedule gained a duplicate earlier notice, from 54 to 72 minutes on April 17, 2024. In a separate range audit of the 80 added v0.9 false messages, **15** had all rolling half-hour ranges under 10 cm, **63** had peaks from 10 to under 30 cm, and **two** reached at least 30 cm. These are gauge measurements. No shoreline outcome was assigned from them.

[Hourly scores and year omissions](../results/forcing_scores.csv) · [Hourly leads](../results/forcing_leads.csv) · [Six-minute scores and year omissions](../results/forcing_tick_scores.csv)

## Did pressure jumps coincide with repeats?

At Ludington and Holland, 11 of 61 repeat-only windows had a new pressure pulse between 30 minutes before and 60 minutes after the first repeat. All 11 were at Ludington. Five pulses arrived before onset and six at or after onset. Even the earliest was only 30 minutes before onset. With the strict prior-sample requirement none was available early enough for a 30-minute warning from that pulse. This timing comparison cannot change a warning.

The planned same-minute comparison a week either side found zero in 101 control windows. Ordinary weeks can differ sharply from storm days. We therefore added one exploratory comparison with windows three hours either side, retaining only cases with both windows observed in the same calendar month. Other repeats are allowed in these controls.

| Pressure comparison | At repeat | Three hours before | Three hours after |
|---|---:|---:|---:|
| Ludington + Holland, v0.9, 2022–26 | 11/61 | 8/61 | 2/61 |
| Calumet Harbor, plain, 2010–21 | 33/362 | 46/362 | 24/362 |
| Calumet Harbor, plain, 2022–26 | 12/185 | 17/185 | 12/185 |
| Port Inland, plain, 2010–21 | 4/19 | 6/19 | 5/19 |
| Port Inland, plain, 2022–26 | 1/8 | 2/8 | 0/8 |

The comparison weakens when controls are close in time. A local pressure jump could reflect a storm affecting several successive windows. The data do not establish that each repeated swing came from a separate weather disturbance.

[Timing by repeat](../results/forcing_timing.csv) · [Matched controls for pressure and wind](../results/forcing_timing_scores.csv)


## How to reproduce the tests

Run `python -m study.replay`, `python -m experiments.episodes`, `python -m experiments.forcing` and `python -m unittest discover -s tests -v` from the repository root. The experiment reconstructs every original message label and individual lead at the four previously tested sites before publishing comparisons. Use `python -m experiments.forcing_data --download` only for an optional source check. With the raw cache present, omit `--download` to compare the cached responses and every saved grid offline.

The [source manifest](../data/forcing_sources.csv) lists 1,161 monthly [NOAA CO-OPS](https://api.tidesandcurrents.noaa.gov/api/prod/) queries, valid sample counts, duplicate times and SHA-256 hashes of uncompressed responses. The new inputs include wind at all sites, pressure at the three transfer sites and verified IGLD water levels at [Menominee](https://tidesandcurrents.noaa.gov/stationhome.html?id=9087088). Existing Ludington and Holland pressure and four-site water series are reused. Keep good reporting flags on the six-minute UTC grid. Discard every observation at duplicate timestamps, including 138 conflicting wind times at Port Inland in October 2020. Missing observations remain missing. The project's open-source license covers its own work. NOAA records retain their original status.

The four hourly comparisons are pressure and wind, each at nominal and delayed availability. The exploratory six-minute pressure comparison uses the same two delays. Supplements require a 10 cm half-hour range in the preceding three hours and an inactive parent, with incomplete parent watches still blocking. Their one-hour targets begin 30 minutes after the real issue in the simulation. A six-minute supplement can cover parts of two hourly targets. If either lacks a benchmark score the message remains unscored. We keep every later parent warning and count any duplicate in the denominator. No event can earn two recovery credits on one schedule.

The matched random expectations redistribute the observed number of supplements within the same site, year and prior range band, among eligible checks with weather coverage. The six-minute version additionally matches the minute within the hour. This describes chance overlap in the sample, without modeling storm dependence. The replay assumes original gauge eligibility and nominal observation times. Real delivery and independent shoreline impacts remain unverified.


## Transfer sites and the cost of extra watches

These sites use only the plain 17 cm parent. The two pressure comparisons below are separate. Each entry in the last three columns gives newly reached starts / added false messages. One immediate message in early Calumet data was censored under each delay.

| Site and years | Eligible hours | Reached / starts | False | Precision | False / 720 h | Hourly pressure | Immediate | Immediate +12 min |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Calumet 2010–21 | 76,810 | 218 / 267 | 3,817 | 5.40% | 35.78 | 7 / 112 | 7 / 120 | 6 / 119 |
| Calumet 2022–26 | 32,335 | 91 / 112 | 1,580 | 5.45% | 35.18 | 2 / 46 | 2 / 49 | 2 / 51 |
| Port Inland 2010–21 | 76,005 | 21 / 38 | 656 | 3.10% | 6.21 | 2 / 79 | 2 / 85 | 2 / 94 |
| Port Inland 2022–26 | 31,796 | 7 / 12 | 297 | 2.30% | 6.73 | 1 / 27 | 1 / 39 | 1 / 36 |
| Menominee 2010–21 | 75,242 | 0 / 0 | 32 | 0.00% | 0.31 | 0 / 43 | 0 / 35 | 0 / 37 |
| Menominee 2022–26 | 31,919 | 0 / 1 | 6 | 0.00% | 0.14 | 0 / 25 | 0 / 26 | 0 / 24 |

At Calumet, immediately checking pressure added nine starts and 169 false messages over the 17 seasons. Hourly pressure added nine and 158. With the nominal immediate rule, dropping one year at a time retained five to seven of seven early recoveries and one or two of two recent recoveries. At Port Inland, immediate checks added three starts and 124 false messages. All three recoveries persisted under a 12-minute delay. Their leads fell from 84, 42 and 84 minutes to 72, 30 and 72. Calumet retained seven of the nine original recoveries and gained one different start under delay. The one-hour target can move onto a later start when an observation arrives later.

Across Calumet's 847 updates with complete nominal pressure, 21 of the 27 with renewed pressure activity covered a repeat, compared with 428 of 820 others. Matching the 27 by year and prior range gives 17.35 expected. At Port Inland the corresponding counts are two of five and 15 of 61. No reliable cross-site distinction emerges.

**The held-out site had little rapid water motion.** Menominee had 107,161 eligible hours, 38 scored parent messages, no updates and one qualifying swing. The gauge fell 32.1 cm from 22:54 to 23:24 UTC on July 12, 2026. Pressure rose 1.4 hPa and wind reached 13 m/s at 22:42, just 12 minutes before onset. The first usable six-minute check left six minutes. Neither source added a qualifying warning here. This record provides a useful false-message test and very little evidence on sensitivity.


### How often was the local weather signal too late?

After examining Menominee we checked the last five six-minute readings before each missed start at every site. This diagnostic keeps the same pulse definition and requires complete histories. The [lead table](../results/forcing_leads.csv) gives the earliest pulse in that band as positive minutes before onset. Even a pulse 30 minutes before onset would leave 24 minutes at the first permitted decision.

Count each harbor start once using v0.9 at Ludington and Holland in 2022–26 and the plain gauge schedule at the three transfer sites in 2010–26. These periods and models differ. The tally describes the reviewed cases, without estimating performance at a new site.

* The original schedules missed 111 of 513 gauge starts. Immediate pressure recovered 14 at the cost of 434 more false messages. This left 97 misses.
* Of those 97, 93 had complete near-onset pressure and wind readings. **23 of the 93** had at least one fresh pulse only 6–30 minutes before the swing. The other 70 had neither signal in that interval. Four had incomplete coverage for at least one source.
* The 23 include five misses at Ludington or Holland. This is a reason to test observations upstream of the shoreline. It gives no credit toward the advance-notice target.
