# Can pressure tracks recover missed starts within the false-alarm budget?

We know the Michigan outcomes and many individual signals from v0.3–0.7. This plan precedes their joint replay and requests for additional airport and radar data. This is a retrospective comparison, not an independent forecast test. Preserve all failed variants.

## Reference and windows

Reproduce the [v0.7 fixed expiration rule](CROSSING.md) at both Michigan harbors, including every skipped renewal. Primary evaluation uses its same 190,542 eligible hours, 223 starts, 160 hourly catches and 168 successful watches. Report 2022–26 separately, then the earlier archive, March and November 2010–26, and 1998–99 with no airport support. Do not pool April–October 2010–21 calibration months. Also score the separate 26,189 March and November 2000–09 hours after adding airport records for those months.

Use the frozen [seven-airport detector](PROPAGATION.md) with pressure changes ending at least ten minutes before issue. Reuse the training percentiles, thresholds and timing of the two [Wisconsin gauges](CROSSING_PLAN.md). The source level must have been observed by issue minus six minutes. No forward interpolation. A missing source cannot confirm. Show the funnel for **all** missed starts including gaps and cases already covered by a watch.

## New flags only

Require no original regional flag at that hour. The primary addition requires at least 10 cm local movement, the original pressure track and the original direct signal at either opposite-shore gauge. Keep the existing track's winning template. Use no selection based on the actual arrival.

- Compare either input alone, no local floor with both inputs, a common 10 cm remote cutoff, agreement at both gauges, four or more supporting airports, depth agreement, and confirmation by the existing radar motion and depth algorithm. A positive radar match at 15 cm or more is already regional. Retrieve missing radar for each primary candidate below 15 cm.
- For an arrival agreement test, require pressure ETA from 30 to under 90 minutes and at least one qualifying remote interval projecting within 15 minutes of that ETA. Also test four airports plus arrival agreement. Check reversed station order, unordered pressure changes, a one-hour-older remote signal, and the combined effect of 20 extra minutes of airport delay and 12 extra minutes of gauge delay. Use common complete histories when comparing signals.
- Separately project the winning pressure front to the specific western gauge. Require a qualifying change there within 15 minutes of that predicted local crossing **and** agreement at the Michigan target. Use the same straight-line travel hypotheses. This is a timing test, with no assumed sign of the water-level response.

## Two costs

Score every proposed hourly flag for the existing 30 to under 90 minute onset window. For actual additional messages, leave the v0.7 watch schedule intact. Issue a supplemental one-hour message only outside any watch already open at the check, including an opening later judged incomplete. Give this message only its own one-hour window. Do not extend or interrupt any watch. Record its incremental hits, misses, false messages and paired lead. Show the difference between recovering a missed hourly start and reaching a start with no watch already covering it.

Strict success requires additional detections without raising either false count above v0.7 or delaying any prior catch. Also report whether the additions fit inside the original regional counts (7,503 false hours and 2,730 false watches) and how much of the v0.7 savings they consume. A mixed-duration message count is distinct from a count of full watches. Show uncertainty by resampling paired calendar years with both harbors together. No tuning on these outcomes.
