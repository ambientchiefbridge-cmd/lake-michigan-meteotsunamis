# Can local wind separate storm-related swings?

The timing of the observation changes the answer. We used NOAA’s reported six-minute wind speed series at Ludington, Michigan. Gusts were excluded. The [analysis plan](WIND_PLAN.md) distinguishes a retrospective weather check from a rule that can run before a swing.

## What the weather looked like near a swing

For each qualifying start from 2006–26, we checked the 30 minutes before through 60 minutes after onset. A large pressure change exceeds 0.9 hPa in six minutes. Strong wind exceeds 10 m/s. Both records must be complete throughout the interval, including the pressure observation needed for the first difference. Of 84 starts, 72 passed this coverage check.

| Evidence near onset | Swings | Radar and depth passed | 17 cm hybrid caught |
|---|---:|---:|---:|
| Pressure only | 15 | 10 | 13 |
| Wind only | 3 | 1 | 1 |
| Both | 3 | 3 | 0 |
| Neither | 51 | 6 | 42 |
| Incomplete, excluded | 12 | 3 | 9 |

Among the complete cases, radar and depth passed for 14/21 with weather evidence and 6/51 without it. One of the 51 lacked usable radar and was counted as a failed screen. The comparison is 6/50 when restricted to available radar. In development years the split was 5/8 versus 5/32. In recent years it was 9/13 versus 1/19.

The three swings with both signs are worth closer study. All passed the radar test, yet the required water movement was absent at their hourly checks. A separate rule letting radar trigger even during quiet water caught 20/21 weather-supported swings. Its extra cost was estimated across the full hourly population using sampled quiet hours. See [the estimate and interval](../results/radar_only.csv), especially the row `hybrid17_plus_quiet`.

The original pressure-only study also reported 21 weather-supported starts. Those are **different sets**. Requiring complete wind observations removed three pressure-supported cases, and the wind criterion added three wind-only cases. Keep [pressure classifications](../results/weather_context.csv) separate from [joint labels](../results/wind_events.csv).

## What an earlier wind filter would have done

For each whole hour we used only reported speeds ending 60 to 6 minutes before the check. This interval precedes the swing and contains ten readings. We compared the 17 cm hybrid against the same rule with an additional requirement that at least one speed exceeded 10 m/s.

| 2006–26, 66,437 eligible hours | Swings caught out of 73 | False flags | Median lead |
|---|---:|---:|---:|
| Hybrid | 57 | 4,167 | 48 min |
| Hybrid requiring strong prior wind | 0 | 73 | — |

The largest prior reading among the 57 catches was 9.4 m/s. None would have survived that filter. This finding applies to a particular station, threshold and clock. Earlier winds at the harbor may differ from atmospheric conditions over the lake.

## Limits

- The two denominators reflect different intervals and completeness rules. The [NOAA archive](../data/wind_sources.csv) returned no wind observations for May–September 2019. Missing speeds remain unknown.
- A coincident local wind or pressure signal does not establish the origin of a wave. A disturbance can act offshore, and oscillations can persist after weather has moved away. Regional pressure records, independent gauges and wave modeling would strengthen attribution.
- This is exploratory. The extra archive contained only seven starts with both records complete in 2004–05. Earlier seasons were outside this wind test. No public alerts were sent.

[All subgroup counts](../results/wind_subsets.csv) · [Earlier wind filter](../results/wind_gate.csv) · [Analysis code](../study/wind.py) · [Great Lakes research context](https://www.nature.com/articles/srep37832)
