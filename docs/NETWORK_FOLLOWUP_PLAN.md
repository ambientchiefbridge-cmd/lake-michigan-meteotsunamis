# Follow-up after the 20-station replay

The primary replacement restored five-airport coverage at 25 of 37 gaps but reached only the same four unwarned starts for 42 false one-hour messages. No restored miss without a prior watch and with at least 10 cm of recent local motion had a usable 2 hPa confirmation. A 1 hPa threshold reached nine, two from gaps, with 204 false messages. We saw those totals and the controls before writing this exploratory plan. The [original comparison](NETWORK_PLAN.md) remains unchanged.

## Supporting weaker pressure changes

Use the v0.8 supplemental flags as a starting set. Try the expanded 1 hPa rule only at original network gaps (fewer than five of seven ready), and separately at all its candidates with a positive direct Wisconsin gauge signal, with the template ETA in the 30–89 minute target window, with six supporters, and with agreement of at least half the observable airports on that fitted track (minimum four, including those outside the original network). Try the half-agreement screen at gaps and with six supporters too. For each screen keep the original four-station threshold where a higher number is not specified. The confirming airport stays excluded. Also test the half-agreement screen on the original tracks using the original fit extended to all observable airports, including the added stations. Report this stricter version alone and with the same half-agreement fallback at gaps. Never use the observed outcome to choose a candidate.

## Can coverage also help remove existing false messages?

This changes the v0.7 schedule, unlike the primary study. Require at least ten ready stations, including five original ones, and at most one airport with any absolute change of at least 0.75 hPa during the tracker history. Include excursions at partially observed stations. Compare requiring all reporting stations to be quiet. Require complete, quiet Wisconsin water histories in the direct and hour-old windows. Protect radar depth matches and three-hour local ranges of 30 cm or more.

1. Test suppressing only fading hours (under 10 cm in the past hour and less than half the three-hour maximum) with under 15 cm in the past two hours.
2. Broaden to any fading hour, then separately to weak hours (three-hour maximum under 19 cm and last hour under 10 cm).
3. Use the fixed-expiration restart logic at every opening including the first one. Also report the weak rule using the original seven-station network alone (at least five ready, at most one active), and a control without an atmospheric test.

Cross each removal rule and the unchanged schedule with each supplement, including no supplement. Recompute active windows before adding messages. Compare paired issue leads and retain all lost or shortened watches as failures even if a new message comes later. Compare directly to v0.7 and v0.8, counting censored windows separately. Report each combination and the calibration and early spring/autumn checks. A new start, fewer false hours and messages and no lost or shortened notice on both clocks are required to claim a joint improvement on the evaluation panels. Tests are exploratory and multiple comparisons matter. No live use.
