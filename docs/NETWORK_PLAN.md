# Does expanding the pressure network add useful notice?

We have seen the [v0.8 outcomes](RECOVERY.md), including the four previously unwarned starts reached by its held-out barometer test. Most of the 37 hourly misses without adequate airport coverage occurred during 2000–04. We checked station coordinates and availability in sample months before choosing additional airports. Acquisition has begun. We have not matched the expanded data to outcomes. This is a retrospective experiment.

## Frozen inputs and comparisons

Add RFD, ORD, MLI, LSE, ENW, UGN, LNR, DPA, DBQ, RST, IMT, RHI and EAU to the existing seven-station network. Request [Iowa Environmental Mesonet records](https://mesonet.agron.iastate.edu/request/asos/1min.phtml) for March through November 2000–26. Investigate earlier availability separately. Reuse the prior sensor agreement checks and cutoff of ten minutes before issue, with no interpolation. Preserve the same v0.7 expiration schedule, hourly windows and nominal leads. The new data may change supplemental flags only.

**Primary test.** Replace the seven stations in the v0.8 four-airport test with all 20. Retain its 10 cm local minimum, five-station availability minimum, fitted template search, 0.75 hPa change threshold, 10-minute support span and 2 hPa same-sign confirmation in the nominal lake travel window. Keep Milwaukee airport out of the fit whenever it confirms. Keep Kewaunee MET separate. Require no original regional flag. Report raw coverage both before and after excluding Milwaukee. Adequate coverage alone does not establish an approaching disturbance.

**Predefined alternatives**

- Require five or six supporters. Require four supporters with an estimated arrival 30 to under 90 minutes ahead. Test an additional 20 minutes of latency on pressure observations, an hour-old confirming trace, and a trace with opposite sign. Withhold all affected observations, including confirmation, on the latency test.
- Compare an expansion restricted to the six added stations with pressure in the June 2001 sample (RFD, ORD, MLI, LSE, DBQ, RST). Try the full network with no local floor, with a 1 hPa confirmation, and without a confirming barometer. Run a six-support version of that last test. This separates station gaps from missing confirmation.
- As a direct test of gaps, retain the original four-airport rule and use the expanded rule only where the original fit lacked sufficient coverage for that confirming branch. Also test the union and intersection of the two rules. Compare the agreement rule plus the gap fallback, and a version requiring at least five expanded supporters for the fallback. Retain an original flag if the larger fit lacks adequate data.
- For a check against accidental matches from more stations, retain a seven-station track if an extra station backs it at the predicted time, using the same pressure threshold and direction. Require at least three observable additional stations at predicted times before rejecting a track. Test adding the expanded fallback to this screen.

## Scoring

Use every v0.8 target hour in the two harbors. Keep the original 190,542 evaluation hours distinct from the 114,840 calibration hours and the separate 26,189 March and November 2000–09 checks. Show each harbor and period, all 63 hourly misses, the 55 without an earlier watch and the four already recovered in v0.8. Count coverage gained among the original 37 and actual new notice in this group.

Keep existing watches and lead intact. An additional hour can create a one-hour message only when a watch is not already active. Pair results on each start. A strict improvement over the v0.8 experimental rule requires a new previously unreached start, no lost or later detection on either clock, fewer than 23 false extra hours and fewer than 22 false supplemental messages. Separately report whether the combined totals remain below the original regional counts of 7,503 false hours and 2,730 false messages. Report increases relative to v0.7 even when these targets are met. Use paired calendar years with both sites together for resampling. Report every rule, including failures. Further screens motivated by these outcomes are exploratory.
