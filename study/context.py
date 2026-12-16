"""Independent evidence about targets, never a feature or alarm-time requirement."""

import numpy as np

from .cohort import root, save
from .score import periods


def context(s):
    events = []
    for y in range(1998, 2027):
        with np.load(root / "inputs" / f"{y}.npz") as f:
            p = f["p"]
        if y < 2006:
            with np.load(root / "inputs" / "earlier_pressure.npz") as f:
                p = f[str(y)]
        for i in np.flatnonzero((s.y == y) & s.event):
            q = s.r[i]
            k = (
                int(
                    (
                        np.datetime64(q["start"], "m")
                        - np.datetime64(f"{y}-05-01T00:00", "m")
                    ).astype(int)
                )
                // 6
            )
            # Six-minute changes ending 30 min before through 60 min after the start.
            window = p[k - 6 : k + 11]
            step = (
                round(float(np.max(abs(np.diff(window)))), 2)
                if len(window) == 17 and np.isfinite(window).all()
                else None
            )
            events.append(
                dict(
                    year=y,
                    start=q["start"],
                    pressure_step=step,
                    group="unknown"
                    if step is None
                    else "step"
                    if step > 0.9
                    else "other",
                    gauge15=int(s.active[i]),
                    gauge17=int(s.mag[i] >= 170),
                    hybrid17=int(s.active[i] and (s.match[i] or s.mag[i] >= 170)),
                    hybrid19=int(s.active[i] and (s.match[i] or s.mag[i] >= 190)),
                    strict=int(s.active[i] & s.match[i]),
                    radar=int(s.match[i]),
                    independent17=int(s.match[i] or s.mag[i] >= 170),
                    observed=int(s.observed[i]),
                )
            )
    save("weather_context.csv", events)
    out = []
    for period in ("development", "recent", "main", "archive"):
        a, b = periods[period]
        for group in ("step", "other", "unknown"):
            part = [e for e in events if a <= e["year"] <= b and e["group"] == group]
            out.append(
                dict(
                    period=period,
                    group=group,
                    events=len(part),
                    **{
                        f: sum(v[f] for v in part)
                        for f in [
                            "gauge15",
                            "gauge17",
                            "hybrid17",
                            "hybrid19",
                            "strict",
                            "radar",
                            "independent17",
                            "observed",
                        ]
                    },
                )
            )
    save("weather_subsets.csv", out)
