# Separating wind stress from passage timing

`status: unvalidated-hypothesis`

Before scoring, add two decomposition checks to the [arrival plan](nowcast-plan.md). The wind variant both changes the predicted passage time and supplies a force on the water. Evaluate stress forcing with the original timing, and wind-based timing with pressure forcing alone. Use the same historical threshold, two delays and evaluation clocks. This brings the total to eleven cancellation comparisons including the unchanged screen and the agreement rule. No changing cutoffs.

For the six forecast revisions also compare each model with its own issue-time estimate on the same cases. Include the number changed, difference in absolute error and paired block intervals. The target stays fixed across the seven forecast times.
