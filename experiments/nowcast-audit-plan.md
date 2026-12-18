# Is radar measuring arrival, or simply moving forecasts later?

`status: unvalidated-hypothesis`

Follow-up after scoring the eleven screens. A fixed 60 minutes beat blended radar on mean absolute arrival error, and five of the eight extra radar cancellations across the two schedules had a maximum at the 120-minute search boundary. Preserve those results. No adjusted threshold.

* Treat peaks at 0 or 120 minutes as unresolved and fall back to the original airport ETA. Test that one rule on the original clocks. Compare actual radar ETA with a placeholder of 60 or 75 minutes, blended with the airport ETA using exactly the same radar availability mask. These times are the midpoints of the water [30,90) and atmospheric [30,120] scoring windows. Also report purely fixed times for timing context. These are retrospective diagnostics.
* On each reporting delay, randomly reassign the raw radar ETAs 10,000 times within harbor and three-month season (March–May, June–August, September–November), keeping which cases have usable radar fixed. For timing use the cases with an observed target and report the fraction of permutations as accurate or better. For the primary warning comparison recompute the simulated pressure range at each possible blended ETA. Report expected false removals and the fraction with at least the observed saving and no lead or large-range loss. One pooled randomization per delay. The original matched removal calculation and fixed-fit year omissions still apply.
* No changes to the published model or release. These checks can expose dependence on the search limits or general timing bias. They cannot prove an individual pressure pulse was the same physical event as a radar echo.
