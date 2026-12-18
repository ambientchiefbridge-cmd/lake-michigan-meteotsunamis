# Does a moving initial lake improve the six-hour forecast?

`status: unvalidated-hypothesis`

Freeze before scoring. The [opposite-shore experiment](returns.md) found that even a simple prior-activity check could save a known lead. All evaluation periods have been examined before. Keep the reference unchanged.

## Estimate the water already moving

Use the same 9,660 wet cells, pressure fields, target harbors, harbor oscillators, six-minute gauge clock and 10 / 20 minute atmospheric delays. Include each gauge with 31 consecutive available readings ending at or before issue minus six minutes. Use the same nine-site network from 2010 onward and four archive sites in 2000–09, omitting unavailable series. Do not discard issues because a remote station is missing.

1. Propagate an initial elevation impulse at each gauge cell with the existing linear variable-depth shallow-water operator. Remove the uniform mode. Use the reciprocal impulse responses as a stationary free-wave covariance, filtering both ends through their respective harbor oscillators. Set observation noise variance equal to mean modeled gauge variance. Remove each gauge's intercept and linear trend by projection.
2. Reconstruct the same pressure front at the reporting sites using its modeled travel offsets. Subtract the predicted pressure-driven water trajectory from the available history to avoid counting the front twice. Condition the free-wave field on residual histories. Forecast the target from its own history alone and from all available sites. Add the signed corrections to the pressure trajectory. This is linear interference, with no nonlinear storm feedback.
3. Compare signed 30-minute changes and half-hour ranges on the original retained alerts with complete records. Average over starts in [30,90), [90,180) and [180,360) minutes, equally weighting messages. Use pressure alone, target correction, all-site correction, reversed all-site correction and a control reversing only the remote increment. Primary physical test is the change in mean squared displacement error from target to all sites in the first window. Report paired 10,000 month-block draws, year omissions and a random sign test of remote increments by month-year. Describe outcomes after scoring the forecasts.

## Test decisions separately

Use the same six-hour large-response label, unit-ridge fit for 2010–18 and protected calibration minimum for 2019–21 as in the previous study. Run the same 12 held-year refits in 2010–21 as a conditional check, keeping upstream selections fixed. Compare the 2022–26 and 2000–09 clocks separately. No tuning on either clock.

Six scores, each alone and with the previous timed opposite-shore safeguard, give twelve comparisons per clock.

* Existing RCS model for return, continuation and subsequent forcing.
* RCS plus remote activity (coverage, median and maximum prior half-hour peak, fraction at or above 10 cm).
* Activity plus the target-only correction.
* Activity plus the network correction with phase removed, using quadrature of pressure and residual ranges.
* Activity plus signed network correction.
* Activity plus reversed network correction, a negative control.

Use early and late maxima of residual and combined half-hour ranges for the four additional scores. Compare precision, false counts per 720 hours, every lead against the original pressure survivors, later associations, quiet windows, incomplete follow-up, annual omissions and random cancellations matched on harbor, year, delay, schedule and prior water band. Keep the plain 17 cm rule on the same clocks. Check Brier error, ranking and within-harbor ranking. No gains qualify for promotion on these historical data.
