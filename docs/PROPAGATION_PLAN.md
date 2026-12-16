# Transferring the regional rule and tracking pressure fronts

16 December 2026. Retrospective plan written before joining new pressure tracks to the hourly outcomes or scoring the regional rule at Holland. Earlier projects examined Ludington, Wisconsin airport pressure and the 2016–26 Holland gauge. This is not a prospective trial. Decisions here are research choices.

## Transfer first

Freeze [v0.2.0](https://github.com/ambientchiefbridge-cmd/lake-michigan-meteotsunamis/tree/v0.2.0) at a46df26. Use the **either10** result as current. Starting with a prior 15 cm range, keep the original motion plus depth trigger, any range at least 19 cm, or a range at least 17 cm with 100 square kilometres of strong returns over the lake or its westward copy at minus ten minutes. A missing latest frame preserves the 17 cm fallback. Show the gauge, 17 cm hybrid and 19 cm hybrid as controls. Recheck agreement at Ludington.

Transfer unchanged to NOAA 9087031, Holland, 42.7733 N, 86.2128 W, another east-shore harbor. Translate radar windows to local coordinates and use local depths. Keep the 1.50 degree westward shift. Require the original verification, clock, six-hour completeness, 30 cm swing, reversal and lead criteria. Request May–September 1998–2026. Separate the 1998–2015 block outside the earlier Holland pilot from the overlapping years. Include all scoreable hours. Do not tune at Holland.

## Travelling pressure test

Use May–September 2010–21 at Ludington for development, 2022–26 for a later check. Use the same periods and fixed choices at Holland. A pass requires fewer false hours and retention of at least 90% of current detections and 90% of those at least an hour early, **each** on its own denominator. Empty denominators remain unassessed. Each retained detection must keep the exact original issue time.

1. Use five-minute observations from MKE, SBM, MSN, GRB, FLD, RAC and OSH. Require two instruments agreeing within 0.04 inches Hg and take their median (median across valid sensors). Use ten-minute differences ending 180 to 10 minutes before issue, with at least five stations having at least 80% of differences present. Protect current flags during poor coverage.
2. Test a planar disturbance moving at 15–45 m/s in 5 m/s increments, heading −60° to +60° from east in 10° steps, crossing the harbor 15–105 minutes after issue in five-minute steps. Back-project to each station, round to its nearest five minutes and use only allowed times. Require at least three same-sign changes of at least 0.75 hPa, spanning at least ten minutes in predicted station time. Prefer more supporting stations, then larger summed absolute support. Record the speed, heading, estimated arrival, support and distance with shallow-water speed within the original ratio band. A strict variant requires 10 km of depth match. These are candidate fronts, not direct measurements of a wave.
3. Primary rule keeps all current flags below 19 cm, all original radar-depth hits, and flags reaching a new cutoff or supported by the pressure track. Select the largest integer cutoff from 19 to 25 cm meeting both retention targets in development. Compare to the identical cutoff without tracks, a non-directional screen (three stations have same-sign changes anywhere in the history), the depth variant and the opposite order of station times about their midpoint. Also test a 20-minute extra delivery delay. No observations from after the issue are predictors.
4. Secondary rule suppresses current flags only when the maximum 30-minute range in the last hour is below 10 cm, there is no original radar-depth match, pressure coverage is adequate and the track is absent. Compare the identical rule without tracks. Do not use the event definition to screen out prior 30 cm crossings.
5. Separately evaluate the estimated arrival on current flags against the strongest same-sign local ten-minute-scale pressure step (12 minutes on the local grid, at least 1 hPa) from 12–108 minutes after issue, requiring complete pressure data. Compare absolute timing error to always forecasting 60 minutes. Later pressure never determines eligibility for the water-level experiment.

Report paired losses, long leads, median lead, false hours, season sensitivity and any exploratory changes. These labels identify gauge swings only. Repeated positive hours can belong to the same storm. No public alerts.

## Follow-up after the 2010–26 comparisons

The 22 cm rule missed both recent targets at Ludington. The last-hour alternative missed the 84-minute detection on 26 June 2024. Even 20 cm lost an hour-ahead detection. Do not adopt a new cutoff. Before obtaining earlier airport data, extend the **fixed** comparisons to 2000–09 and check two exploratory longer windows for the 10 cm rule, 90 and 120 minutes ending six minutes before issue. Compare each with and without the track allowance under identical coverage. Also show the gauge-only time windows without requiring any pressure coverage across all available summers. Evaluate the latter independently of the phase of airport coverage. No earlier Holland detections are available in 2000–09. An empty denominator is not success.

The [IEM station archive](https://mesonet.agron.iastate.edu/ASOS/) is delayed and is used here to reconstruct observation times. These data would need a different delivery path for real-time use.
