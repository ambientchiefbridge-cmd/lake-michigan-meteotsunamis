"""Conditional replication of previously flagged hours using NOAA altimeter settings."""

from datetime import UTC, datetime

import numpy as np

from .cohort import save
from .crossing import route
from .fronts import THRESHOLD
from .madis_inputs import hours
from .network import MKE, NAMES, OLD, available, differences, reading
from .shore import differences as centered

ENDS = np.arange(-240, 0, 5)


def observed(block, buffer=0, verified=False):
    """Both the observation cutoff and the buffered recorded receipt must pass."""
    values, lag, qc = block
    ok = (ENDS <= -10) & (lag >= 0) & (lag <= (-ENDS - buffer) * 60)
    if verified:
        ok &= qc == 1
    return np.where(ok, values, np.nan)


def audit(store, info, original, decide):
    issue = datetime.fromisoformat(info["utc"]).replace(tzinfo=UTC)
    keys = [f"{t:%Y%m%d_%H00}" for t in hours(issue)]
    row = dict(**info, files=sum(k in store for k in keys))
    if row["files"] != 4:
        return row
    block = np.concatenate([store[k] for k in keys], axis=2)
    travel = route("Milwaukee", info["port"])["minutes"]
    for key, buffer, verified in (
        ("received", 0, False),
        ("plus5", 5, False),
        ("plus10", 10, False),
        ("verified", 0, True),
    ):
        values = observed(block, buffer, verified)
        delta = differences(values, np.array([4 * 12]))[0]
        mke = reading(centered(values[MKE]), 5, np.array([4]), travel).peak[0]
        row[key] = int(decide(delta, mke))
        if key == "received":
            row["madis_ready"] = int(available(delta[:OLD]).sum())
            row["mke_rise_hpa"] = number(mke[0])
            row["mke_fall_hpa"] = number(mke[1])
            common = np.isfinite(delta) & np.isfinite(original)
            row["paired_changes"] = int(common.sum())
            row["threshold_mismatches"] = int(
                np.sum(common & (categories(original) != categories(delta)))
            )
            grb = NAMES.index("GRB")
            row["grb_end_lag_seconds"] = number(block[1, grb, -2])
            row["grb_original_hpa"] = number(original[grb, -1])
            row["grb_altimeter_hpa"] = number(delta[grb, -1])
    return row


def categories(values):
    return np.select([values >= THRESHOLD, values <= -THRESHOLD], [1, -1], default=0)


def number(x):
    return round(float(x), 4) if np.isfinite(x) else None


def report(audit):
    save("madis_audit.csv", audit)
    counts = []
    for panel in ("tests", "development"):
        rows = [
            r
            for r in audit
            if (panel == "development") == (r["panel"] == "development")
        ]
        for key in ("missing", "comparable", "received", "plus5", "plus10", "verified"):
            if key in ("missing", "comparable"):
                subset = [r for r in rows if (r["files"] == 4) == (key == "comparable")]
            else:
                subset = [r for r in rows if r.get(key)]
            counts.append(
                {
                    "panel": panel,
                    "subset": key,
                    "issues": len(subset),
                    "hits": sum(int(r["lead"] > 0) for r in subset),
                    "reached": sum(
                        int(r["lead"] > 0 and not r["active"]) for r in subset
                    ),
                    "false_hours": sum(int(r["lead"] == 0) for r in subset),
                    "false_messages": sum(
                        int(r["lead"] == 0 and not r["active"]) for r in subset
                    ),
                }
            )
    save("madis_counts.csv", counts)
