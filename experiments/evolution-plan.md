# Will a changing pressure field improve warning decisions?

`status: unvalidated-hypothesis`

Freeze this comparison before testing the new waveforms. The [energy experiment](energy.md) assumed a permanent ten-minute step of constant amplitude everywhere. Test the effect of replacing that assumption with five-minute pressure changes estimated only from upstream observations. The water outcomes are previously examined. The new station check is independent of fitting.

## Inputs and predictions

Retain all 33,494 archived airport tracks, headings, speeds, arrival times and 10 / 20 minute delays. Align the 20 airport records to the plane's local arrival. Use stations whose predicted jump was between 180 minutes before issue and the data cutoff. For the 12 five-minute differences spanning −30 through +30 minutes around local passage, require both readings at or before the issue cutoff. Missing phases contribute no change if entirely unsupported. Estimate in the sign of the track. Do not recenter on an observed downstream peak.

Use the following six calculations on the same coarse depth grid with the same nine harbor periods and damping.

1. Archived step using the mean change of supporting airports.
2. Full pressure history averaged among supporting airports.
3. Full pressure history averaged among all passed airports, including weak or opposing observations.
4. Spatially varying history. Estimate phase increments at six fixed nodes, west and east edges by south, middle and north. Weight passed airports by a Gaussian in distance with 125 km scale, then interpolate bilinearly.
5. **Primary** uses the spatial method with one additional zero-change observation of unit weight at each node. This shrinks the signal as evidence thins. The length scale and shrinkage are assumptions chosen before evaluation.
6. Negative control with north and south exchanged in the primary field.

Use linear superposition of the step responses, then take the maximum modeled half-hour range on the existing gauge clock. Check superposition against direct forcing and retain the original pressure-work checks. The model includes reflections at closed shorelines. No wind forcing or observed downstream data enter predictions.

## Independent pressure check

Reserve [Big Sable Point](https://www.ndbc.noaa.gov/station_history.php?station=BSBM4) and [St. Joseph](https://www.ndbc.noaa.gov/station_history.php?station=SJOM4) as new atmospheric targets for March–November 2022–25, the four recent years with annual archives. Use the same airport detector and six fields. Compare the predicted versus observed signed ten-minute changes at exact station ticks wholly within the hour around predicted arrival. Require a complete window. Use error relative to zero change, correlation and ranking of a maximum sign-aligned change over 0.9 hPa within ±15 minutes of expected arrival. Include one-hour early and late controls on common complete records. Keep results by station, delay and omitted year. Station measurements are for verification only.

## Warning check

Evaluate on 2022–26 at all nine sites plus the older four-site 2000–09 backward check. Compare each of the six direct thresholds on the two-shore survivors. Repeat the existing ridge fit with site, season, air and water alone, and separately with each of the six ranges added. For all seven regressions evaluate the full fit and unanimous cancellation over the full fit and all 21 single training year or harbor omissions. Same 2010–21 nominal fit period, penalty, 128 protected additions across both delays and inclusive minimum cutoff per fit as before. No tuning on the test outcomes. Compare large-range ranking and probability error over all complete forecasts and two-shore survivors with paired resampling of calendar month and year blocks.

Report all 20 rules against the existing clocks with the plain gauge, false counts, precision and false per 720 eligible hours, year omissions, exact matched random expectation, individual lead reductions and large ranges removed. A useful cancellation policy must preserve **every minute of every lead at both delays**. Distinguish a 30 cm swing with reversal and separation from a large half-hour range and from an attributed meteotsunami. No release or baseline change.
