# Experimental design

## Site and observation clock

The benchmark uses NOAA station 9087023, Ludington, on the eastern shore of Lake Michigan. It covers May through September in 1998–2026. The 1997 request yielded no eligible hours. The unusually low variability observed in 2005 remains in the data. The scripts process each summer separately and use UTC.

A whole-hour check can see only gauge measurements through six minutes earlier. For the main comparison, observations must be complete from 186 minutes before the check through 174 minutes after it so that both history and outcomes can be evaluated. This future completeness mask is part of retrospective scoring. It is never available to a deployed system. Actual verification and distribution delays were unavailable.

## Outcome and measurements

Search for a water-level range of at least 30 cm across six consecutive six-minute samples. Take the first such crossing after more than six hours without one. Date onset to the latest opposite extreme within that window. Require a reversal of at least 15 cm from a running extreme during the following hour. Use all verified water levels with clear flags or only the rate flag. Do not interpolate missing data. The [outcome code](../study/swings.py) also checks the interval around each candidate for gaps.

An hourly flag earns credit for a start from 30 to under 90 minutes later. Each eligible start maps to exactly one whole hour. Every other positive hour counts as false, even if the same storm causes a later swing. The separate three-hour option suppresses repeated messages for three hours and scores starts from 30 to under 210 minutes later. Three consecutive scoreable hourly windows are required. Incomplete watches are censored. Compare like clocks when evaluating lead times.

## Rules

1. At each check take the maximum 30-minute range within the three-hour history ending six minutes earlier. The gauge baseline flags ranges at least 15 cm.
2. The radar test uses N0R composites 50, 30 and 10 minutes before the hour. Return indices of 14 or more represent at least 35 dBZ. Require at least 100 km² in a box 20–210 km west of Ludington and within 100 km north or south. A failure on the latest frame ends the test immediately.
3. Estimate translation from two normalized spatial cross-correlations of smoothed radar fields. Require correlation of at least 0.45 in each, velocities within 12 m/s of each other and eastward movement with speed of at least 5 m/s. At least 100 km² of strong returns must project to within 30 km of the port in 12–120 minutes. Older mosaics can lack generation timestamps. If a known generation time exceeds the hour, reject the input.
4. Trace the heading backward from Ludington in 250 m increments, at most 70° away from eastward motion. Compare echo speed U in m/s with the shallow-water speed √(9.81 h), where h is water depth in metres. Require at least 10 km of cumulative path with 0.8 ≤ U/√(9.81 h) ≤ 1.2. The distance can span disjoint segments. Radar echoes and atmospheric pressure waves can propagate differently. This approximation omits reflection, refraction, wind stress and harbor geometry.
5. The hybrid flags when the range reaches the fallback threshold, or when it reaches 15 cm and the selected radar test passes. Late or missing radar provides no support. A 99 suffix in the table disables the fallback. For comparison, `checks.csv` also treats unavailable radar as passing.

## How thresholds were chosen

For each development target choose the largest integer cutoff in 15–30 cm retaining the specified share of baseline hits in 2006–21. The 90% target selected 19 cm for the combined rule. It kept just 22/25 of the recent catches. After inspecting recent cases we selected 17 cm for a more conservative test and froze it before retrieving the earlier summers. Earlier data test transfer to another period at the same site. No time period constitutes a prospective trial. [Decision log](PROTOCOL.md)

An exploratory penalized logistic model restricts fitting to active hours with maximum range under 30 cm. This restriction exploits the outcome definition. A preceding 30 cm crossing can prevent a new qualifying start inside the scoring window. The restriction must never be interpreted as a safe period. See [model coefficients](../results/coefficients.csv) and [alternative thresholds](../results/exploratory.csv).

## Sampling and uncertainty

All gauge-active hours and all eligible swing starts are included. The primary gauge and hybrid counts require no extrapolation. A separate rule that can trigger on completely quiet water needs more observations. For 2006–26 we scored all active hours and all cases, plus 1,500 uniformly sampled inactive non-event hours out of 65,664 using seed 89266. The estimated number of false flags adds the scaled sample rate to the exact active false count. The bounds use a two-sided binomial Clopper–Pearson interval for the sampled portion. They describe sampling uncertainty only.

[Season resampling](../results/resampling.csv) draws whole summers with replacement 20,000 times. Percentage ranges use draws with a positive denominator. Uncertainty from model selection, changing instruments and meteorological attribution remains. [Delay sensitivity](../results/delay.csv) subtracts hypothetical delivery times from already observed leads.

## Interpretation

A gauge swing can be caused by several processes. Weather evidence around onset is a separate retrospective label. The [wind analysis](WIND.md) never gives these later observations to the model. For scientific context, see [Bechle et al. on Great Lakes meteotsunamis](https://www.nature.com/articles/srep37832) and [the 2018 Lake Michigan case study](https://repository.library.noaa.gov/view/noaa/76496). The thresholds, counts and retrospective comparisons here are specific to this project.
