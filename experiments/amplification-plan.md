# Does harbor-specific amplification help predict the next swing?

`status: unvalidated-hypothesis`

Freeze these comparisons before scoring. The [moving-lake study](wavefield.md) underestimated ranges. Its fitted range safeguard removed alerts only at Kewaunee, including a 39-minute warning in a held year. Kewaunee is therefore a selected diagnostic. Keep all nine sites and the previous reference unchanged.

## Is the harbor filter losing useful motion?

* Keep the same 546 pressure loads and the same reconstruction of initial motion from the last 31 six-minute readings at reporting gauges, all available by issue minus six minutes. Record the forecast at the nearest wet model cell before applying the target harbor oscillator. Also project the free wave to that unfiltered cell using the same conditioned state. Keep each observation operator and the past pressure subtraction fixed. Compare with the previous filtered target. These are two outputs of one simulation. The cell is not a measured offshore gauge.
* Compare paired forecasts on the original pressure survivors with complete verification. Measure the largest half-hour range for starts in [30,90) minutes and [30,360) minutes. Separately check signed half-hour displacement error and detrended band power in the 60 forecast readings (18–45 and over 45–90 minutes). Use the same spectral calculation on observed and forecast histories. Inspect Kewaunee and show all other sites.
* Fit using 2010–18 complete primary pressure survivors at the 10-minute delay. Score 2022–26 and 2000–09 separately at both 10 and 20 minutes. Repeat the 12 previous year omissions across 2010–21, training on the first eight of the other years and calibrating on the last three. No post-2021 selection of periods or thresholds. Earlier screens and period estimates remain fixed. All periods have been examined before.

## Amplitude controls

Eight peak forecasts for each horizon. Fit the two horizons separately.

1. Existing oscillator and moving lake.
2. Pre-oscillator lake cell and moving lake.
3. One pooled multiplicative correction to the oscillator. Divide total observed training peaks by total predicted peaks.
4. The same correction by harbor, with 30 pooled-equivalent observations of shrinkage and global fallback for unseen sites.
5. Harbor median of observed peaks with the same shrinkage, a constant forecast within site.
6. Water history, harbor and season only. Fit log(1 + peak) with an unpenalized intercept, standardized history and season terms, harbor indicators and unit ridge.
7. The same history model with shared slopes on log(1 + peak) for the cell and oscillator.
8. The same regression with additional per-harbor slopes on the two standardized modeled peaks, ridge-penalized with 30 units. This tests whether the model response changes by harbor after accounting for site averages and existing activity.

Primary metric is absolute error of the early peak. Compare site versus pooled scaling, then harbor versus common slopes, with 10,000 paired month-year block draws and a block sign null. Report bias, RMSE, ranking of ≥30 cm peaks, errors on actual large ranges, first alerts after six hours, annual omissions and transfer. Separate better amplitude calibration from within-harbor discrimination.

## Can we cancel alerts?

Use the full-horizon peak from each of the eight models, alone and with the existing timed opposite-shore safeguard. Sixteen rules per clock. Keep any score at or above the minimum among protected 2019–21 primary additions across both delays (including observed crossings in partial follow-up). Recompute floors in each historical fold. Only original pressure survivors can be removed. No cutoff sweep or exceptions. Score every standard lead, late association, quiet case, large range and gap, including Kewaunee. Provide plain 17 cm comparisons on the same exposure, previous signed-network results, annual exclusions and random-cancellation expectations matched by harbor, year, schedule, delay and prior water band. Keep the standard 30–90 minute target distinct from earlier signals and do not infer water safety from the gauge proxy.
