# Can we distinguish new motion, continuing activity and quiet windows at issue time?

`status: unvalidated-hypothesis`

Freeze before joining the new predictions to outcomes. The preceding [shoreline audit](shoreline.md) exposed one inundation at Holland on April 28, 2026 and 61 repeat-swing messages. These cases are already known. No release decision will use this test.

## Sample

Use every scored message and every original start including misses. Reconstruct the plain 17 cm, v0.7 and historical-sensor v0.9 schedules at Ludington and Holland. Fit once on v0.9 April–October 2010–17, calibrate on 2018–21 in the same months and freeze. Test March–November 2022–26, other non-development years separately, and transfer unchanged to plain 17 cm at Port Inland in 2010–21 and 2022–26. The research team has previously inspected historical event counts at all sites. Preserve original gaps, slots, supplements and censoring. No alternate schedule is allowed to claim an earlier issue or restart the clock.

## Two decisions

1. **Continuing activity** if a 30 cm half-hour crossing already observed strictly before issue is recent enough to keep even the last possible crossing of this window inside the six-hour cluster. Otherwise retain a fresh watch. Use the latest eligible six-minute start plus 30 minutes for that last possible crossing. This is bookkeeping tied to the benchmark. Keep all updates and their times. Separately test actual repeat precision and check for renewed motion after calm.
2. **Likely quiet** among remaining watches using a single ridge logistic regression of future gauge quiet on the past three hours of water-level motion, message duration and pressure-supplement indicator. Use standardized features, unpenalized intercept and unit penalty in summed log loss. No date, site, future sample or outcome-derived feature. Use the largest fitted quiet score among calibration watches containing any 30 cm start as the boundary. Strictly above it is a hypothetical cancellation. No threshold search or post-test adjustment. Report the effect of removing those messages, including every lost original lead. Continuing messages remain delivered.

## Outcomes and independent checks

* Keep the official 30 cm swing, 15 cm reversal and six-hour separation for headline recall and lead. Compare changes event by event, including 60-minute notice. A single loss fails preservation.
* Audit starts of all distinct runs crossing 30 cm, including short reversals. Separate fresh and clustered starts. Flag a renewed start inside a cluster after an hour when every rolling 30-minute range was under 10 cm immediately before onset. Check this independently of the six-hour accounting. Multiple starts in one window count once for the message, with fresh taking priority.
* A gauge-quiet outcome requires all rolling 30-minute ranges starting in the target window below 10 cm, the minimum local magnitude in the sensor search. Intermediate motion is unresolved. Report missing support separately.
* Seek corroboration at Holland using usable camera views, including the known inundation. Expand the camera search to gauge starts where possible. For the strongest quiet evidence require a quiet gauge, a clear view with no unusual advance at each nominal target hour and complete buoy observations without a 0.50 m hourly rise. Keep gaps, ice, pools and ambiguous evidence out. Even this cannot prove an uneventful shoreline between photographs. A gauge label cannot establish a meteotsunami.
* Report each schedule with its comparator, actual false-message counts and precision per split, year stability, and expected losses under random cancellation of the same number of eligible watches within site and year. Publish the frozen rules, message decisions and leads, regardless of outcome.
