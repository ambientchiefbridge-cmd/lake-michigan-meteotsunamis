"""Offline comparison of message budgets and the four held-out pressure records."""

import json
from datetime import datetime, timedelta

import numpy as np

from .cohort import read, root
from .port_inputs import AIR
from .recovery_evidence import cases, event
from .recovery_features import airport_grid
from .shore_inputs import PATH


def trace(q):
    site, stations, _times, _sign, delta, age, step = event(q)
    hour = datetime.fromisoformat(q["utc"])
    y, m = hour.year, hour.month
    first = m if step == 6 or m not in range(5, 10) else 5
    elapsed = int((hour - datetime(y, first, 1)).total_seconds() // 60)
    if step == 6:
        with np.load(PATH) as z:
            p = z[f"KWNp_{y}_{m:02}"]
    else:
        p = airport_grid(y, first, False)[AIR.index("MKE")]
    cutoff = step if step == 6 else 10
    before = list(range(120, cutoff - 1, -step))
    readings = [p[(elapsed - t) // step] for t in before]
    i = before.index(age)
    assert round(float(readings[i + 1] - readings[i - 1]), 4) == delta
    return {
        "port": q["port"],
        "start": q["start"],
        "issue": q["utc"],
        "lead": int(q["potential_min"]),
        "source": "Milwaukee airport" if site == "Milwaukee" else "Kewaunee MET",
        "stations": " · ".join(stations),
        "age": age,
        "step": step,
        "delta": delta,
        "from": (hour - timedelta(minutes=age + step)).strftime("%H:%M"),
        "to": (hour - timedelta(minutes=age - step)).strftime("%H:%M"),
        "points": [
            [t, round(float(v), 4) if np.isfinite(v) else None]
            for t, v in zip(before, readings, strict=True)
        ],
    }


def build_recovery():
    charts = sorted(
        [trace(q) for q in cases() if q["panel"] not in ("development", "check")],
        key=lambda a: a["start"],
    )
    assert len(charts) == 4
    tables = []
    events = {}
    fields = [
        "hours",
        "starts",
        "missed",
        "prior_false",
        "prior_false_watch",
        "new_hits",
        "already_watched",
        "new_reached",
        "long_reached",
        "false_hours",
        "false_messages",
        "net_hours_saved",
        "net_messages_saved",
        "prior_watches",
    ]
    for family in ("recovery", "shore"):
        for q in read(family + "_counts.csv"):
            tables.append(
                [q["panel"], q["port"], q["rule"], *[int(q[k]) for k in fields]]
            )
        for q in read(family + "_events.csv"):
            if q["hour_min"]:
                continue
            key = (q["port"], q["start"])
            item = events.setdefault(
                key,
                [
                    q["panel"],
                    *key,
                    int(q["potential_min"]),
                    int(q["watch_min"] or 0),
                    int(q["active"]),
                    [],
                ],
            )
            item[-1].extend(
                k[4:] for k, v in q.items() if k.startswith("add_") and v == "1"
            )
    payload = {"charts": charts, "rows": tables, "events": list(events.values())}
    template = (root.parent / "study" / "recovery.template").read_text(encoding="utf8")
    body = template.replace(
        "__DATA__", json.dumps(payload, separators=(",", ":"), allow_nan=False)
    )
    (root.parent / "reports" / "Recovery.html").write_text(
        body, encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    build_recovery()
