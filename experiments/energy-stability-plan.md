# Stability of the local forecast

`status: unvalidated-hypothesis`

The [conditional forecast](energy-update-plan.md) traded lead time for fewer false messages. The coupled version shortened a Holland warning at both delays and lost a Sturgeon Bay Canal warning at the slower setting. This is a follow-up on inspected data. Do not tune the cutoffs to those warnings.

Apply the same stability check to all five regressions. Refit each after omitting one of the 12 training years or one of the nine harbors from the logistic fit, for 21 refits apiece. Keep the original simulations, historical spectral peaks, protection set, feature specifications, delays, and clocks fixed. An omitted group's protected messages remain in calibration. Each fit has its own inclusive minimum over that same protection set. Require the full fit and all 21 refits to agree before suppressing a two-shore survivor. There is one consensus policy per regression, with no search over vote counts or subsets. Display every refit's calibration and the number of cancellation votes per message.

Keep the original success criterion, random comparison, calendar omissions and backward test. Compare against the identically stabilized model without simulated responses and the negative controls. Treat any gain as exploratory. Stop after this check.
