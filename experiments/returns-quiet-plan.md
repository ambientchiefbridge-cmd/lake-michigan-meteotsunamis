# Does predicting quiet water directly change the cancellation decision?

`status: unvalidated-hypothesis`

Follow-up after the [initial nine rules](returns-plan.md) all shortened the Holland warning. Keep these failures. No site exception, alert reinstatement after the fact, cutoff sweep or reference change.

* Compare the existing six-hour features and the same features with all three mechanism groups. Fit two logistic regressions to the complementary outcome of strictly quiet water (all half-hour ranges below 10 cm), i.e. predict any nonquiet motion. Use identical 2010–18 fitting rows and ridge penalty. Repeat the original 2019–21 protected-case minimum for these two scores.
* Test a second, more conservative calibration for the same two feature sets and both outcomes (four more comparisons). Freeze the 2010–18 coefficients. For each of the nine training years also fit without that year and score its protected alerts at both delays. Use the lower of the original calibration minimum and the minimum protected out-of-fold score. Do not use any post-2021 data to calibrate.
* Six further rules in total. Use the same original pressure survivors, all original clocks, outcomes and null models. Report overlaps with quiet water, intermediate motion, missing follow-up, and losses or shortening on both on-time and late associations. Use the two feature sets side by side to separate the effect of changing the objective from the effect of the extra physics.
