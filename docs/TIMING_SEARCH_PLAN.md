# Follow-up on competing tracks and reporting margins

We inspected the first [timing results](../results/timing_counts.csv) and the three affected starts. With ten additional minutes on every feed, the best three-station fit in April 2003 had the wrong sign for confirmation and the best fit in March 2025 predicted no fourth airport in the withheld interval. The November 2024 fit had two large changes but lost its confirming observation. GRB and KWN were the only successful pair at ten minutes. At twenty minutes, FLD, GRB and KWN were the only successful triple. The estimates below are informed by these outcomes.

## Apply constraints before selecting a track

Keep every v0.9 pressure supplement still available at the tested delay. Use only delayed observations for these additions. Search the same template library, with the same minimum span of ten minutes between supporting reports. Compare these six alternatives.

- **Search** for any qualifying three-or-more station fit that predicts an additional ready airport in the withheld interval and has at least 3 hPa of combined same-sign changes. Retain the independent confirmation, the 10 cm local floor on the original network and the 15 cm floor and target arrival window at gaps. Do not inspect the withheld measurements.
- **Search plus strength** adds the original control allowing a gap track with four supporters and at least two 1.5 hPa changes to stand in for confirmation. Keep the winning full-network template for this control.
- **Three strong** also allows an unconfirmed gap track with three supporters, two 1.5 hPa changes and a predicted fourth ready station. Apply the arrival constraint before choosing this track.
- **Separate by coverage** uses an added-airport witness on the winning three-station original fit instead of searching outside gaps. In gaps it uses search plus strength. Test this with and without the three-strong option.
- **Time control** applies the search rule but reverses the order of reports within each template's observed span. Keep the expected station test on the original projected offsets and the same independent confirmation. This is a diagnostic control for chance matches.

Report false costs versus the uniformly delayed rule and the on-time reference. Report every rule regardless of success. Test how the pair and triple already identified behave in the separate panels. No annual reassignment or refitting of thresholds.

## How much timing margin is left?

Keep the other feeds 20 minutes late and test GRB, KWN and FLD at every integer minute of additional delay from 0 to 20, first moving all three together and then each independently with the other two kept on time. Recompute coverage and confirmation. Hold original issue times fixed. Report the first loss and check for later recovery. These are simulated observation cutoffs at fixed sampling intervals, not estimates of transmission reliability.
