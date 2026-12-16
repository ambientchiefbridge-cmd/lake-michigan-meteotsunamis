# Offshore forcing experiment · 16 December 2026

This is a retrospective extension of v0.1.0. The gauge cases and earlier radar results were known before the new work. The analysis plan was written after checking buoy locations and example file formats, before matching these data to outcomes. No prospective validation is implied.

## Question and comparison

Can new evidence over Lake Michigan remove false hourly flags from the existing 17 cm hybrid while retaining at least 90% of its detections and at least 90% of the detections with 60 or more minutes of lead? Each retained flag must keep its original issue time. Record all misses, the absolute burden per 720 scoreable hours and the median lead. Use the original May–September hourly clock, original 30 to under 90 minute onset window and water-level labels.

Use 2012–21 for selecting cutoffs, 2022–26 for a later check. The periods were already seen in the earlier project. Use pre-2012 radar for a further check of the lake echo proxy where possible. Never allow unavailable buoy reports to count as calm conditions. Do not extrapolate measured wind or pressure to parts of the lake without stations.

## Evidence available by the hour

- Use NDBC standard meteorology from Ludington 45024, Muskegon 45161, Holland 45029, North Michigan 45002 and South Michigan 45007. Separate 45024 from the wider network. Use ten-minute reports ending 60 through 10 minutes before each check. Require at least four complete observations with one within the latest 20 minutes and at least two adjacent ten-minute pairs for an available station-hour. Do not interpolate. Treat coarser observations and missing fields conservatively.
- The fixed direct screen is any absolute 10-minute pressure change at least 1 hPa, wind speed at least 10 m/s, or vector wind change at least 5 m/s over 10 minutes. Use reported wind vectors, not gusts. Compare components. Test excluding the nearby station, requiring at least two stations, and adding 20 minutes to simulated observation latency. The atmosphere can evolve between reports.
- The lake screen requires at least 100 km² of 35 dBZ returns over water at least 10 m deep, 10–120 km west and within 75 km north or south of Ludington. Use the last available study frame at ten minutes before the hour. This is an indirect precipitation proxy. It is correlated with the original radar test. Keep missing and late frames unavailable.

## Policies and controls

1. For each source consider a strict requirement for support, retaining the baseline during outages. This quantifies the cost of a veto.
2. For the primary adaptive rule retain a baseline flag if the original radar and depth test passes, if the new signal is present, if unavailable, or if the gauge range meets a fallback threshold. Compare direct buoy evidence, the lake screen and their union (both must be observed to allow suppression). Use the highest threshold from 17 through 25 cm in 1 cm steps that meets both development targets. Score the later period without changing these choices. The primary contrast is the union. Show every threshold and matched-coverage counts.
3. For attribution compare against the same raised gauge cutoff with identical missing-data handling and no new weather evidence. Also calibrate that control to its own retention target. Report how many detections were recovered and at what extra cost. Compare paired outcomes on common hours, including losses among starts with subsequent atmospheric pressure support. No weather observed after issue is a predictor.
4. Post hoc diagnostics or alternate designs will be labeled exploratory. Include sensitivity to individual seasons. A qualifying swing at one gauge cannot establish the physical source or confirm a meteotsunami. This experiment must not be used as a public warning system.
