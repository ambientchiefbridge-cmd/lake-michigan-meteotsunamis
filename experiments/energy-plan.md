# Does pressure work predict the water response?

`status: unvalidated-hypothesis`

Plan before scoring new simulations against the archived outcomes. These seasons have been studied before. Freeze the forecast and alert times from [response](response.md) and [crossing](coherence.md). No reference change.

## Forecast

Use the archived plane's speed (15 to 45 m/s in 5 m/s steps), direction (−60° to 60° north of east in 10° steps), time to arrival, and mean supporting ten-minute pressure change. Compute all 91 responses independently of swing labels. A smooth pressure step finishes at the predicted arrival. It has constant amplitude across the lake, with the sign immaterial for ranges. Simulate from rest on [NOAA relief](../docs/DATA.md), with closed edges and no wind. Check mass conservation and pressure work against discrete kinetic plus potential energy. Use a grid of 9 by 12 source pixels, then 6 by 8 as a resolution check.

Use the nearest connected wet cell to drive a damped oscillator at each site. Fix damping ratio 0.2. Estimate one 18–90 minute spectral peak per harbor with the existing half-day method on 2010–18 March–November water levels (2020–21 at Green Bay East, where the record begins later). Compare the largest modeled half-hour range using the same six-minute timestamps and ten possible starts in [30,90) minutes as the gauge target. No observed water or downstream weather after issue may affect the score.

**Primary** is the variable-depth lake with the local oscillator. Eight comparisons use pressure amplitude alone, basin work alone, mean depth without oscillator, real depths without oscillator, a common 30 m/s speed with oscillator, reversed direction with oscillator, the next harbor's period in alphabetical order, and the finer grid with local oscillator. Keep the same arrival time at the target for counterfactual planes. Report ranking for a measured range of at least 30 cm across complete forecasts and separately among current additions. Also inspect the subset with independently observed pressure jumps on both shores.

## Decision

One lower cutoff per score, the minimum across all nine sites and both airport ages among primary-schedule additions in 2010–21 that improved a lead or preceded a large range. Keep ties. Compare these nine rules and the existing crossing filter with the full airport schedule. Two further checks require both the crossing and primary scores to pass, or allow either resolution of the primary simulation to pass. Freeze the original warning times and parent schedule. No reissuing suppressed messages.

Evaluate March–November 2022–26 at all nine sites at 10 and 20 minutes of assumed reporting delay, with the plain gauge on identical clocks. Include the older four-site 2000–09 record as a backward stress test. Report false counts, precision, false per 720 eligible hours, coverage, hour-or-more leads, any lost minute per start and removed large-range messages. Require **no lost or shortened lead at either delay** for a useful warning result. Check the large-range losses separately. Report each year omitted with fixed fits and the matched random chance of retaining all lead improvements conditional on the same number removed in each site, year, schedule, delay and prior-motion band. No alternate cutoffs or harbor searches.

The physical motivation comes from [Anderson and Mann](https://repository.library.noaa.gov/view/noaa/76496) and [Monserrat et al.](https://nhess.copernicus.org/articles/6/1035/2006/). These idealized simulations test a forecast feature. Neither the fits nor a gauge swing can establish meteotsunami attribution.
