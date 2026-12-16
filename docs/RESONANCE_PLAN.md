# Seasonal calibration and local oscillation test

This is a retrospective extension of [v0.4.0](PRIORITY.md). Those outcomes have already been studied. We commit this protocol before calculating the new spectra and model comparisons. This is an offline benchmark, never an alerting system.

## Question and clock

Can we remove additional **false hourly flags** while keeping **every** regional catch at its exact original issue hour, including every lead of at least 60 minutes? A repeated flag still counts. The 30 to under 90 minute window, swing labels, radar rule, eligible hours and missing data rules stay fixed. Show all qualifying starts including parent misses. Separate demotion from removal.

- Primary comparison uses April through October at both ports. Fit once on 2010–21 and score 2022–26 without updating. Report ports and seasons separately as well as jointly.
- Check stability by refitting on 2010 through the prior year for each year 2016–26. Hold both harbors out together. The two evaluations overlap, so do not add them.
- Stress test the fixed fit backward on May–September 2000–09. This is an archive transfer check, with different weather coverage. It is not a forward forecast.
- A method that drops any parent catch fails strict preservation on that set. Also show the previous 90% retention criterion for both catches and hour-ahead catches. Empty groups cannot establish retention.

## Fixed comparisons

1. Regional, the existing two-hour check and the frozen v0.4 full score.
2. Refit the ten full-score features with a common harbor adjustment as the pooled baseline. Cross seasonal adjustment on/off with local oscillation features on/off. Use the same logistic ridge penalty and training-only imputation for all four fits. Keep flags with prior movement of at least 30 cm outside all new fits and always pass them through new scores. The original two-hour rule stays intact.
3. Seasonal calibration adds partially pooled log-odds offsets by season and harbor within season. Use April, May–June, July–September and October. The split reflects the [reported spring peak](https://doi.org/10.1002/2015JC011317) and the separate April and October data windows. Penalize binary offsets on their original scale to limit unstable adjustments in sparse cells.
4. Estimate a dominant period per port from training water levels alone. Use complete, nonoverlapping 12-hour blocks, linear detrending, Hann taper and power normalized per block, then average equally over years. In 18–90 minutes choose the strongest local peak relative to its background 3–5 Fourier bins to either side. Publish the spectra and year-to-year support. This is a resonance proxy, with no claim of a physical harbor mode.
5. Measure harmonic variance explained and change in amplitude from the first to the last half of the prior 31 six-minute samples, ending six minutes before issue. For a specificity control repeat the joint model using the other port’s period. If the periods coincide, the control cannot distinguish them.

## Cuts and interpretation

Use a shared training cut per fit. The primary cut keeps **all** training catches. Test a conservative margin requiring fitted odds below half those at this cut before removal, and the [earlier 95% rule](PRIORITY.md) for comparison. Keep ties. Also intersect each new decision with the original two-hour check and count incremental savings and lost leads directly. Do not choose a cutoff from test outcomes.

Publish score coefficients, cuts, per-flag decisions, all missed times, and counts by year, season and port. Compare the joint score to each component and the swapped control at matching rules. Use paired whole-year resampling with ports together to describe variability. The number of independent storms is smaller than the number of flags. No selection from these results qualifies as prospective validation.
