# Locked test on additional months

[Exploratory scheduling plan](RENEWAL_PLAN.md) · [Fading comparisons](FADING_PLAN.md) · [Primary crossing plan](CROSSING_PLAN.md)

Before requesting any additional observations, we designate March and November 2000–09 at both Michigan ports as an additional check. The primary comparison is the regional parent versus **combined_slot**. That rule removed 339 false hourly flags and 24 false watches on the previously examined Michigan evaluation panels. This commit freezes the code in study/renewals.py and study/fading.py. No further thresholds or timing choices will be selected on the extra months.

Repeat the seasonal clock, regional radar logic and missingness rules unchanged. Use the already published April–October 2010–21 source percentiles and the 5 m floor. Evaluate each March and November independently, so no pre-month data can suppress an alert. Report coverage, missing radar, swings, hits and actual paired leads including censored watches. Keep this check separate. These are new months of old years, earlier than calibration, with possible sensor changes. They are neither independent storms nor a prospective test.

Compare the guard protecting all original openings and the full restart schedule. Repeat the comparison with the 19 cm parent at all four sites as an auxiliary check. Include failures and zero-event strata.
