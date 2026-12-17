# How much earlier evidence is enough?

This plan follows [v0.9](NETWORK.md). We have seen the six successful pressure supplements, the lost March 2025 lead under five minutes of extra pressure delay, and the two further losses at ten minutes. Their last observations suggest Green Bay (GRB) and Kewaunee MET (KWN) as candidates to protect. These are retrospective diagnostic comparisons. No data receipt logs are available and no live alerts will be issued.

## Hold the schedule fixed

Freeze the v0.9 water-only fading screen, reopens, radar, local gauge and watches. Use its original seven-airport and gap-only 20-airport rules and the same hourly issue times. Delay only pressure, first by 10 additional minutes and then by 5, 15 and 20. A station on time can supply pressure readings ending ten minutes before issue at airports, six minutes at Kewaunee MET. When late, trim the right edge of that station's history and reassess 80% availability on the remaining intervals. Refit with no interpolation or forward use of data. Withhold Milwaukee airport entirely from its own confirming branch. Establish exact equality with the prior decisions for uniform delays before making comparisons.

## Can earlier evidence replace a late report?

Use the uniformly delayed data. Retain all flags passing v0.9 at that delay. Test the following supplements to the pressure rules, never to the water schedule.

- **Primary**. Permit a three-airport fit when the same track would cross an additional airport within the withheld slice, the three observed changes sum to at least 3 hPa in the fitted direction, and the separate confirming reading passes the usual threshold. Require that additional airport to be ready on observable history. Do not look at any withheld values. Retain the same arrival requirement in gaps.
- Controls include accepting any three with independent confirmation, requiring an expected fourth alone, requiring a sum of 3 hPa alone, or requiring an added airport on the same track as three original airports. Use the best fit per branch as in v0.9. Test replacing the original fit by the 20-airport fit as a fallback with the same confirmation.
- At original coverage gaps with the 15 cm local floor and fitted arrival in the target window, also test four supporters on the 20-airport fit with two at or above 1.5 hPa in the fitted direction, with no separate confirmation. Cross this last rule with the primary and unrestricted three-airport alternatives. This tests whether strength elsewhere can substitute for a late confirming reading.

## Which sources matter?

Use the unchanged v0.9 pressure rule with heterogeneous cutoffs. At each delay, compare keeping each of the original seven airports and KWN on time, every pair of those eight, and all three-source subsets. Include all airports together, all 13 additions together and all eight original feeds together. Compare with a uniform delay and a fully on-time reference. KWN has its own feed. MKE changes both its status in the fit and its confirming interval.

The GRB and KWN pair is a prior hypothesis from the inspected cases. Report all equally sized options, including ties and failures. Test the credibility of selecting a pair by withholding each evaluation calendar year in turn, retaining both harbors together. Rank pairs in the remaining years by fewest lost starts relative to nominal, then most new starts, then fewest false messages and false hours, then alphabetical station codes. Keep calibration and early spring/autumn checks separate. This exercise measures selection instability on known data. It is not independent validation.

## Scoring

Report missed, gained and shortened notice on each clock, leads on each changed start, false hours, false messages, the unscored watches and the separate harbor results. A successful restoration must preserve every nominal detection and lead and stay at or below 7,153 false hours and 2,706 false messages across the original 190,542 evaluation hours. Also report the incremental cost relative to leaving every feed late and variation under 5,000 paired calendar-year resamples. Do not choose a method on average lead.
