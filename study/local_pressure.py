"""Post-event local pressure contrasts, kept separate from the decision clock."""

import numpy as np

from .cohort import save
from .crossing_clocks import stamp
from .priority_features import observations

WEEK = 7 * 24


def steps(p, k):
    """Peak and first threshold crossing, in minutes relative to gauge onset."""
    if k < 6 or k + 10 >= len(p):
        return None, None
    z = p[k - 6 : k + 11]
    if not np.isfinite(z).all():
        return None, None
    jumps = np.round(np.abs(np.diff(z)), 2)
    indices = np.flatnonzero(jumps > 0.9)
    return float(jumps.max()), int(indices[0] * 6 - 30) if len(indices) else None


def contrasts(c, nominal, fallback):
    """At the same minute a week either side, require an eligible non-event hour."""
    lookup = {h: i for i, h in enumerate(c.h)}
    for i in np.flatnonzero(c.truth & (c.panel != "development")):
        y, m = c.year[i], c.month[i]
        first = 5 if 5 <= m <= 9 else m
        p = observations(c.port, y, first)[1]
        origin = np.datetime64(f"{y}-{first:02}-01T00", "h").astype(int)
        k = int(10 * (c.h[i] - origin) + c.lead[i] // 6)
        case, first_step = steps(p, k)
        controls = {}
        for sign, name in [(-1, "before"), (1, "after")]:
            h = c.h[i] + sign * WEEK
            j = lookup.get(h)
            clean = (
                j is not None
                and c.month[j] == m
                and c.panel[j] == c.panel[i]
                and all(
                    t in lookup and not c.truth[lookup[t]] for t in range(h - 2, h + 3)
                )
            )
            controls[name] = steps(p, k + sign * WEEK * 10)[0] if clean else None
        paired = [v > 0.9 for v in controls.values() if v is not None]
        yield {
            "port": c.port,
            "panel": c.panel[i],
            "start": stamp(c.h[i], c.lead[i]),
            "nominal_minutes": nominal[i],
            "no_airports_minutes": fallback[i],
            "case_hpa": case,
            "first_step_minutes": first_step,
            "group": "unknown"
            if case is None
            else "step"
            if case > 0.9
            else "below_or_equal",
            "week_before_hpa": controls["before"],
            "week_after_hpa": controls["after"],
            "n_controls": len(paired),
            "control_fraction": np.mean(paired) if paired else None,
        }


def report(events):
    save("local_pressure_events.csv", events)
    totals = []
    for port in ["Ludington", "Holland", "Both"]:
        part = [e for e in events if port in (e["port"], "Both")]
        for key in ["step", "below_or_equal", "unknown", "complete"]:
            subset = [
                e
                for e in part
                if e["group"] == key or (key == "complete" and e["group"] != "unknown")
            ]
            pairs = [e for e in subset if e["n_controls"] and e["group"] != "unknown"]
            totals.append(
                {
                    "port": port,
                    "group": key,
                    "starts": len(subset),
                    "reached": sum(int(e["nominal_minutes"] > 0) for e in subset),
                    "no_airports": sum(
                        int(e["no_airports_minutes"] > 0) for e in subset
                    ),
                    "matched": len(pairs),
                    "pre_onset": sum(
                        e["first_step_minutes"] is not None
                        and e["first_step_minutes"] < 0
                        for e in subset
                    ),
                    "controls": sum(e["n_controls"] for e in pairs),
                    "control_steps": sum(
                        int(e["n_controls"] * e["control_fraction"]) for e in pairs
                    ),
                    "matched_steps": sum(e["group"] == "step" for e in pairs),
                    "control_equivalents": sum(e["control_fraction"] for e in pairs),
                    "two_controls": sum(e["n_controls"] == 2 for e in pairs),
                    "two_control_steps": sum(
                        e["group"] == "step" and e["n_controls"] == 2 for e in pairs
                    ),
                    "two_control_equivalents": sum(
                        e["control_fraction"] for e in pairs if e["n_controls"] == 2
                    ),
                }
            )
    save("local_pressure_counts.csv", totals)
