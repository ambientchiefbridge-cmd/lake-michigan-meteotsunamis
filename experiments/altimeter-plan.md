# Five-minute airport observations on a continuous clock

Protocol recorded before obtaining Port Inland gauge outcomes or replaying the new feed. The earlier Ludington and Holland results, including the conditional NOAA audit, are known. A small IEM query for 15 March 2025 verified the five-minute report type and units.

## Primary test

Use March through November of 2022–2026, the five most recent seasons with the full two-harbor clock. Score all eligible hours, including those that had no original pressure flag. Keep the existing month boundaries and the joined May–September block. Run the v0.9 supplement once with the [IEM five-minute MADIS HFMETAR archive](https://mesonet.agron.iastate.edu/request/download.phtml?network=WI_ASOS) (report type 1, altimeter setting in inches of mercury at the same 20 stations). Use observed timestamps, no interpolation or late archive backfill from other products. The report time cannot establish first availability. No new delay, station or cutoff search.

Hold the gauge, radar, message slots, Kewaunee MET pressure, 80% coverage rule, track search, Milwaukee exclusion and shore thresholds fixed. Compare with the historical sensor median and with no pressure supplement. Reproduce earlier v0.9 issue flags. Report all newly introduced and lost flags, including false messages. Check the alternative feed against the previous direct NOAA subset where available. A net improvement must preserve each earlier notice and reduce false messages without increasing false hours.

## Transfer

Use [Port Inland, Michigan, NOAA 9087096](https://tidesandcurrents.noaa.gov/stationhome.html?id=9087096), 45.96989 N, 85.87150 W, as the untouched northern harbor. Of the two candidate targets checked for geometry, a straight Milwaukee to Calumet Harbor route crossed 127 interior dry cells. Milwaukee to Port Inland crossed zero and Kewaunee to Port Inland crossed four. Keep the same depth floor. The paths are geometric approximations.

Use a simple, identical comparison at all three harbors. The control triggers on a 17 cm range in any 30-minute interval of the prior three hours. Add the existing pressure rule only outside those flags, with its usual 10 cm and 15 cm floors and original watch expiration. Compare both pressure products to this control. At the two established sites also report the actual v0.7 reference and v0.9 water screen. Port Inland tests the transfer of the supplement separately from the two-site radar model. It cannot establish a new v0.7 winner. Keep sites separate even if the new site has few or zero events.

## Scoring and controls

- Use the existing water-only event definition and eligibility mask. For each start report notice minutes (zero for a miss), including losses, shorter leads and gains. Report hourly hits, false hours, message hits, false messages per 30 eligible days and precision excluding incomplete watches.
- One substitute product, zero parameter combinations selected. Report the fixed comparison with each year left out. As a descriptive chance check for new messages, randomly place the same number of supplemental messages among eligible unprotected hours at the same harbor, year, month and local motion band (10 to under 15 cm or at least 15 cm). Use the exact hypergeometric expectation and upper tail. This control does not account for storm dependence.
- Separate missing records from physical evidence. These swings mix causes. No latency tuning, release or baseline changes. Place findings under experiments with the source manifest, data, code and tests.
