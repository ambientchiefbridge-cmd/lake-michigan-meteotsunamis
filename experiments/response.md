# Which pressure fronts precede a large swing?

`status: unvalidated-hypothesis`

**The recent water record carries most of the predictive signal.** Adding the airport track improved the ranking of 30 cm responses. Turning that score into a cancellation rule cost a 75-minute warning. A more conservative follow-up kept every lead at a ten-minute data delay, saving 11 of 879 extra false messages. It lost a warning at a twenty-minute delay. Keep the reference unchanged.

[Original design](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/9dd7857/experiments/response-plan.md) · [Original results](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/tree/3204fb1/results) · [Follow-up design](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/blob/024732d/experiments/response-stability-plan.md) · [Every lead](../results/response_leads.csv) · [Alert scores and omissions](../results/response_scores.csv)

The [two-shore pressure study](coherence.md) tests whether an upstream disturbance stays strong as it crosses the lake, with an additional barometer test at Muskegon.

## When the forecast is useful

A large response means that at least one 30-minute range reaches 30 cm among the ten six-minute windows starting 30 to under 90 minutes after issue. The original warning benchmark additionally requires a distinct new onset, six-hour separation and a reversal of at least 15 cm. Large ranges may occur in an ongoing oscillation. We retained both outcomes. A large range alone establishes neither meteotsunami attribution nor beach impact.

Across nine sites in March–November 2022–26, 194 of 3,901 forecasts preceded large motion at the ten-minute airport cutoff. Many forecasts occurred when a parent warning was already active. The practical test is what happens after the [existing airport rule](upstream.md) has selected its 901 alerts. Of those, 29 preceded large motion. Sixteen recovered a missed start, six brought an existing warning forward and seven counted as false under the new-start benchmark.

| Forecast population | Large / forecasts | Weather AUC | Water AUC | Combined AUC | Combined average precision |
|---|---:|---:|---:|---:|---:|
| All forecasts | 194 / 3,901 | 0.645 | 0.880 | 0.888 | 37.8% |
| Eligible additions before filtering | 32 / 2,845 | 0.657 | 0.802 | 0.818 | 8.6% |
| Already selected additions | 29 / 901 | 0.598 | 0.601 | 0.642 | 9.6% |
| Local pressure match, assessed later | 25 / 132 | 0.685 | 0.743 | 0.768 | 51.1% |

ROC AUC estimates how often a large response outranks a smaller one, giving half credit for ties. Average precision measures how concentrated positive cases are near the top. The last row overlaps the others. At the five sites with local pressure data, 25 of 132 forecasts with a correctly timed same-sign step preceded large motion (18.9%), versus 117 of 2,134 without a match (5.5%). The other 1,635 lack a usable local comparison. This verification is available **after issue**. A shared weather system can affect multiple instruments.

The water-only model's Brier score on the 901 additions was 0.03226. Weather brought it to 0.03117, a 3.4% reduction in mean squared probability error. For scale, assigning every alert the observed test rate of 29/901 gives 0.03115 in hindsight. The combined mean prediction was 4.53% against 3.22% observed. Useful ranking can coexist with weak absolute probabilities.

In a follow-up [paired resampling check](../results/response_paired.csv), the improvement was 0.00109 with a 95% percentile interval of 0.00011 to 0.00198. With twenty-minute data it was 0.00073 (−0.00021 to 0.00169). Draw five year blocks with replacement separately for each of the nine calendar months, keeping sites and models together within each month-year. Repeat 10,000 times using seed 9087077. These intervals describe the five observed seasons, conditional on the fitted models. They exclude fitting uncertainty. Storms may cross month boundaries.

## Preserving each warning

We kept every parent alert at its original time. The primary comparison uses archived v0.9 at Ludington and Holland and the 17 cm gauge at the other seven sites. A filter can withhold only an additional airport alert. One lost or shortened lead fails the preservation test. All rows below cover the same 286,831 eligible harbor-hours and 312 benchmark starts at the nominal delay.

| Schedule | Starts reached | ≥60 min | Extra false | Total false | Precision | False / 720 h | Lost / shortened vs previous |
|---|---:|---:|---:|---:|---:|---:|---:|
| Parent only | 245 | 188 | 0 | 4,657 | 5.00% | 11.69 | 16 / 6 |
| Previous airport rule | 261 | 200 | 879 | 5,536 | 4.50% | 13.90 | 0 / 0 |
| Weather cutoff | 261 | 200 | 878 | 5,535 | 4.50% | 13.89 | 0 / 0 |
| Water cutoff | 261 | 200 | 845 | 5,502 | 4.53% | 13.81 | 0 / 1 |
| Combined cutoff | 260 | 199 | 817 | 5,474 | 4.53% | 13.74 | 1 / 1 |
| All three must reject | 261 | 200 | 879 | 5,536 | 4.50% | 13.90 | 0 / 0 |
| Follow-up requiring agreement across fits | 261 | 200 | 868 | 5,525 | 4.51% | 13.87 | 0 / 0 |

Precision counts distinct starts reached per scored message, including duplicates in the denominator. The plain 17 cm parent everywhere reached 240 with 4,919 false messages (4.65%, 12.35 per 720 hours). With the previous supplement it reached 261 with 5,813 (4.29%, 14.59). The combined cutoff reached 259 with 5,750 (4.31%, 14.43). The follow-up reached 261 with 5,802 (4.30%, 14.56). The [scores](../results/response_scores.csv) also include the v0.7 pair.

**Two failures explain the tradeoff.** On March 15, 2025 at Ludington, the 06:50 UTC airport message would have given 58 minutes before the 07:48 start. Both the water and combined cutoffs fell back to the 07:00 parent, losing ten minutes. On May 18, 2026 at Sturgeon Bay Canal the combined cutoff discarded the only warning, from 12:15 for the 13:30 start. It also removed a later repeat alert there. The three discarded large windows had peak ranges of 48.1, 32.5 and 32.5 cm. Dropping any one evaluation year still left at least one failed lead and saved 42–58 false messages.

**The conservative follow-up was designed after seeing these failures.** Require rejection by the combined model and all 12 refits. This saved 11 messages (1.25% of additional false alerts, 0.20% of total false alerts). The largest half-hour range among the eleven was 18.1 cm. Omitting a year saved 6–11 with every lead preserved. Randomly retaining the same counts within site, year and earlier range band would keep every improved lead with probability 74.8%. Only one refit protected the Sturgeon Bay warning.

At twenty minutes of data age, the prior rule reached 257 starts with 831 extra false alerts. The combined cutoff saved 74 but lost the 65-minute Sturgeon Bay warning. The refit check saved 16 and lost the same warning. The weather-only check saved two, the water-only check saved 37 and unanimous rejection by the three different models saved none. Those three preserved the benchmark leads at this delay. The water-only filter still removed a large window. No adoption follows from picking a different winner for each delay.

## Transfer and coverage

* The additional targets were Milwaukee, Kewaunee and [Green Bay East](https://tidesandcurrents.noaa.gov/stationhome.html?id=9087077). At nominal delay in 2022–26 their previous supplement reached two additional starts and advanced one warning, with 285 extra false messages. The combined cutoff saved eight without lead loss. The refit rule saved one. Green Bay East had only one benchmark start, missed by all schedules, and zero large responses among 363 scored fronts. Its first usable water data here are in 2020. [Monthly NOAA manifest](../data/green_bay_sources.csv) · [Wisconsin sources](../docs/DATA.md)
* In a separate backward transfer, we generated airport decisions for April–October 2000–09 at Ludington, Holland, Milwaukee and Kewaunee, outside all fitting and calibration years. On 177,555 eligible hours the plain gauge caught 216 of 259 starts with 3,861 false messages (5.30%, 15.66 per 720 hours). With airports this became 221 and 4,199 (5.00%, 17.03). The refit rule retained five recoveries and one earlier warning with 4,189 false messages (5.01%, 16.99). It saved ten of 338 false supplements, or 7–10 with any year omitted. At twenty minutes it saved seven of 318 without lead loss. These archives have been used for earlier studies.
* Newly generated Ludington and Holland airport decisions in 2010–21 used the plain gauge. The refit rule saved 44 of 612 extra false messages at nominal delay and kept all leads. At twenty minutes it dropped a 30.5 cm window on August 11, 2021 that did not qualify as a new start. Years overlap other sites' development data.
* Across 2022–26 the [20-airport network](../results/response_readiness.csv) met the original availability check on 348,332 of 396,000 five-minute ticks at nominal delay. April and May 2025 had no ready ticks. Across all periods and both delays 33,494 forecasts produced 30,504 complete records. There were 2,710 gaps in prior gauge history and 280 incomplete future windows after a complete history. [Counts by site and year](../results/response_coverage.csv) · [Inputs and airport archive](../docs/NETWORK.md)

## Reproduction

After the [upstream replay](upstream.md), run `python -m experiments.response_data`, `python -m experiments.response` and `python -m unittest discover -s tests -v`. The checked-in inputs support offline replay. To verify the new gauge against NOAA, run `python -m experiments.canal --green-bay --download`. Data timestamps and delays are simulated. Parent eligibility and censoring are retrospective.

1. The [predictors](response.py) use ten-minute pressure changes from 20 airports, with four or more supporting an upstream front. Weather inputs are support count, mean and dispersion of absolute change, report span, speed, arrival estimate, nearest perpendicular distance, sign and heading. Water inputs are log-transformed ranges, step variability and drift from the last 31 six-minute readings ending at least six minutes before issue.
2. Fit three standardized ridge logistic models on 2,776 nominal forecasts at Calumet Harbor, Menominee and Port Inland in 2010–18, including 201 large responses. Set each cutoff at the lowest score among 30 protected 2010–21 proposals at these sites. They reached 10 cm prior motion and either preceded a large range or improved a benchmark lead. The 2019–21 period is part of cutoff calibration. The combined model's AUC there was 0.938 overall and 0.828 among 144 prior supplements at the fitting sites. Keep the same cutoffs under both delays. The 12 further combined fits omit one of nine fitting years or three fitting sites each, retaining the same calibration cases. [Coefficients and cutoffs](../results/response_models.csv)
3. Use the [forecast ledger](../results/response_predictions.csv) for classification and the [message ledger](../results/response_messages.csv) for policy comparisons. The `previous` indicator in the forecast ledger represents the previous ranking alone. The `supplement` column includes availability, prior movement, eligibility and the parent schedule. The `verified` column never enters a fit. Model decisions use full precision. [Skill by site, period and omission](../results/response_skill.csv) includes undefined rankings as empty cells when a class is absent.
4. The [scoring code](response_report.py) keeps the year-omission tests separate from refitting. Conditional random removal preserves the number selected within each schedule, site, year, delay and prior range band. Compute the expected number of lost or shortened leads and the probability of keeping all by sampling without replacement in each band. This comparison describes the observed alerts and assumes exchangeability within each group. The schedules, sites and delay tests can share storms.
