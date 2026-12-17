# Can five-minute airport reports preserve the extra notice?

`status: unvalidated-hypothesis`

**The alternative failed the advance-notice test.** On 62,942 eligible hours at Ludington and Holland it removed ten false messages, introduced three new ones and lost three of the four pressure-only detections. At Port Inland both pressure products added false messages without reaching a new start. Keep v0.7 as the reference.

[Protocol before transfer outcomes](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/38e66ad/experiments/altimeter-plan.md) · [Scores](../results/altimeter_scores.csv) · [All individual leads](../results/altimeter_leads.csv) · [Every pressure flag](../results/altimeter_issues.csv)

## Established harbors, 2022–26

| Schedule | Reached / 83 | At least 60 min | False hours | False messages | Message precision | False messages / 30 days |
|---|---:|---:|---:|---:|---:|---:|
| Plain 17 cm gauge | 60 | 47 | 3,499 | 1,248 | 4.59% | 14.28 |
| v0.7 reference | 61 | 46 | 2,584 | 979 | 5.87% | 11.20 |
| v0.9 without airport supplement | 61 | 46 | 2,570 | 970 | 5.92% | 11.10 |
| v0.9 historical sensors | 65 | 47 | 2,587 | 986 | 6.18% | 11.28 |
| v0.9 five-minute alternative | 62 | 46 | 2,580 | 979 | 5.96% | 11.20 |

The net saving of seven messages is relative to the historical sensor experiment. The alternative tied v0.7 on false messages. Five of the ten dropped false messages had **zero of seven original stations** with adequate five-minute histories. Removing those five from the apparent savings leaves only two net messages. This is an accounting check on the changed messages, not a new estimate on a complete-case clock.

| Original pressure-only notice, UTC | Harbor | Sensor lead | Five-minute lead | What changed |
|---|---|---:|---:|---|
| 20 Sep 2022 15:54 | Holland | 54 min | 54 min | Retained |
| 17 Nov 2024 06:12 | Ludington | 72 min | Miss | Seven ready stations instead of four. The confirmation requirement rose from 1 to 2 hPa, above Kewaunee's 1.1 hPa. |
| 15 Mar 2025 07:48 | Ludington | 48 min | Miss | The Milwaukee rise in the available reports fell below 2 hPa. |
| 27 Apr 2026 19:30 | Holland | 30 min | Miss | Four ready stations instead of seven. The local range of 11.4 cm could not clear the 15 cm requirement for that branch. |

The remaining notices kept their leads. Leaving out each year from 2022 through 2026 in turn, the alternative lost three, three, two, two and two detections respectively. False messages fell by five, five, three, seven and eight respectively. These are fixed-rule omissions, with no retraining or winner selection. The only extra notice relative to v0.7 disappears when 2022 is omitted.

## Why the earlier NOAA check gave a different answer

The [direct NOAA audit](../docs/AVAILABILITY.md) used archived altimeter settings gated by NOAA's own receipt field. The continuous test uses IEM's processed version with observation times. Across the 17 original flags in these seasons with complete NOAA file sets, the two tests disagreed four times, including the 48- and 30-minute notices. The other four original flags lacked complete NOAA file sets.

In those 17 histories, all **10,735 paired airport readings** agreed within 0.01 hPa. NOAA had 1,360 additional readings and IEM had 40 others over the same windows. Overlapping windows can count the same report more than once. [Paired values and confirmation peaks](../results/altimeter_overlap.csv) show why checking only shared readings can be misleading.

For March 2025 the Milwaukee rise was 2.7092 hPa in the direct NOAA archive. Restrict the NOAA series to timestamps present in both sources and it drops to 1.6932 hPa, the same as IEM. In April 2026 the Milwaukee fall similarly drops from 7.4501 to 0.3387 hPa. Matching coverage explains the change in these peaks. It leaves open when an actual recipient would have seen each report.

## Geographic transfer on the identical gauge rule

| Harbor | Schedule | Reached | False hours | False messages | Message precision | False messages / 30 days |
|---|---|---:|---:|---:|---:|---:|
| Ludington | Gauge | 53/72 | 3,029 | 1,079 | 4.68% | 24.35 |
| Ludington | Gauge + sensors | 55/72 | 3,037 | 1,087 | 4.82% | 24.53 |
| Ludington | Gauge + five-minute | 54/72 | 3,031 | 1,081 | 4.76% | 24.40 |
| Holland | Gauge | 7/11 | 470 | 169 | 3.98% | 3.92 |
| Holland | Gauge + sensors | 9/11 | 478 | 177 | 4.84% | 4.11 |
| Holland | Gauge + five-minute | 8/11 | 476 | 175 | 4.37% | 4.06 |
| Port Inland | Gauge | 7/12 | 808 | 297 | 2.30% | 6.73 |
| Port Inland | Gauge + sensors | 7/12 | 819 | 308 | 2.22% | 6.97 |
| Port Inland | Gauge + five-minute | 7/12 | 812 | 301 | 2.27% | 6.82 |

At the previously untested Port Inland gauge, **all 12 individual outcomes were identical** over 31,796 hours. The supplements added 11 and four false messages respectively. Neither gained a start in any year. A historical pressure flag at 10:00 UTC on 25 June 2024 preceded the 12:06 swing by 126 minutes. This was outside its single-hour target. The three-hour gauge watch rule cannot be applied retroactively to this flag.

All five Port Inland misses were rises. A [separate test on 12 earlier seasons](direction.md) found a much smaller difference between directions.

We tested one alternative feed against the historical sensor product, with zero tuned cutoffs or station subsets. The [chance calculation](../results/altimeter_chance.csv) places the same number of supplemental messages without replacement in otherwise eligible, unwatched hours in the same year, month, harbor and local motion band. The table includes all ten product and parent combinations. The exact hypergeometric expectation for new Port Inland detections was 0.02076 for the sensors and zero for the alternative. There were only five missed events. None fell in the strata receiving the four alternative messages. This transfer offers little power to distinguish poor targeting from sparse opportunities. The calculation treats hours as exchangeable within strata and ignores storm dependence and earlier model selection.

## How the comparison works

We replayed every eligible hour from March through November in 2022–26. The historical input is the median of the available, screened airport pressure sensors. The alternative uses five-minute altimeter settings from the [Iowa Environmental Mesonet HFMETAR archive](https://mesonet.agron.iastate.edu/request/download.phtml?network=WI_ASOS). Both use the same 20 airports. The values differ in resolution, elevation adjustment and missing observations. The experiment asks what the archived product would have done if its observations had been available at the assumed cutoffs. An actual subscriber's delivery times are unknown.

Each product independently determines whether at least five of seven original airport histories are sufficiently complete. Otherwise the existing rule looks across 20 airports with the stricter local motion and estimated arrival requirements. Milwaukee cannot contribute to a track it confirms. Kewaunee MET and the decision clock are unchanged. The model can introduce a new flag even when the previous product produced none. [Coverage by year](../results/altimeter_coverage.csv) uses the union of hours eligible for either parent schedule based on gauge and regional activity.

The plain gauge triggers on a 17 cm range within 30 minutes in the preceding three hours. It opens a three-hour watch. The alternative adds only single-hour notices outside active watches. The two established sites also have the [v0.7 reference](../docs/CROSSING.md) and the v0.9 schedule with and without airport pressure. Port Inland is a separate geographic transfer of the pressure supplement on the plain gauge. The two-site radar model was not run there. The approximate Wisconsin travel times were 191 minutes from Milwaukee and 153 from Kewaunee, with four interior dry samples on the second path. Shared storm systems can affect all three harbors.

An hourly flag targets starts 30 to under 90 minutes ahead. A watch can reach a later start. Message precision is reached starts divided by reached starts plus false messages. Incomplete watches are listed separately. Monthly rates use 720 eligible hours. The [retrospective gauge eligibility rule](../docs/METHODS.md) requires future observations. A qualifying swing is at least 30 cm with a reversal of at least 15 cm. Its cause is unknown.

## Why a false alarm may still coincide with a real disturbance

Meadows, Wu and Anderson documented repeated beach runup at Holland State Park on 25 June 2024 in their [2025 IAGLR conference abstract, page 209](https://iaglr.org/conference/docs/2025_abstracts.pdf#page=210). We checked this example after reviewing the data. The [Holland gauge trace](../results/altimeter_holland.csv) from 08:00 through 14:54 UTC had a maximum trailing 30-minute range of 20.6 cm. The water fell from 176.805 m at 10:36 to 176.599 m at 11:06. By the original 11:00 pressure flag, 18.6 cm of that fall had already occurred.

The 11:00 flag counts as false for the gauge target beginning at 11:30. The conference abstract establishes a separate beach observation on that date. It does not establish the warning lead at the beach. We give no extra credit and leave the labels unchanged.

## Reproduction

Run `python -m study.replay`, `python -m experiments.altimeter` and `python -m unittest discover -s tests -v`. See [data provenance](../docs/DATA.md#continuous-airport-comparison-and-port-inland) for the optional raw rebuild. In the tables, `sensors` denotes the original pressure histories, `hf` denotes the alternative, and `water` denotes the v0.9 parent watch schedule. A zero in the lead table is a miss. Blank fields indicate an unavailable comparison.
