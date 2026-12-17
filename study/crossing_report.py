"""Produce the standalone comparison including a small NOAA lake depth raster."""

import base64
import json

import numpy as np

from .cohort import read, root
from .features import z


def depth():
    # Pixel extent 88 W to 85.6 W, 44.85 N to 42.40 N. Decimetres to whole metres.
    values = z[496:1476:4, 0:960:4]
    return base64.b64encode(
        np.clip((values + 9) // 10, 0, 255).astype(np.uint8).tobytes()
    ).decode("ascii")


def comparison(dataset):
    prefix = "fading_" + dataset
    scores = []
    events = []
    parent = "regional" if dataset == "regional" else "gauge"

    def add(rows, groups, extra=False):
        for r in rows:
            if r["rule"] not in groups or (
                extra and (r["dataset"] != dataset or r["panel"] != "check")
            ):
                continue
            fields = [
                "hours",
                "swings",
                "hits",
                "long",
                "false",
                "watch",
                "false_watch",
                "lost",
                "gained",
                "lost_watch",
                "gained_watch",
                "delayed",
                "earlier",
                "censored",
            ]
            name = "baseline" if r["rule"] == parent else r["rule"]
            scores.append([r["panel"], r["port"], name, *[int(r[k]) for k in fields]])

    main = [parent, "renew_slot", "combined_slot", "combined_full"]
    add(read(prefix + "_schedule.csv"), main)
    add(
        read(prefix + "_counts.csv"),
        ["direct_guard", "local_guard", "direct", "hour_old_guard", "add_direct"],
    )
    if dataset == "regional":
        add(
            [
                {**r, "rule": "add_direct" if r["rule"] == "direct" else r["rule"]}
                for r in read("crossing_counts.csv")
            ],
            ["confirm", "add_direct"],
        )
    add(read("crossing_check_counts.csv"), [*main, "direct_guard"], True)
    for extra in [False, True]:
        path = "crossing_check_audit.csv" if extra else prefix + "_renewals.csv"
        for q in read(path):
            if (
                q["rule"] != "combined"
                or not q["start"]
                or (extra and q["dataset"] != dataset)
            ):
                continue
            events.append(
                [
                    "check" if extra else q["panel"],
                    q["port"],
                    q["start"],
                    *[
                        int(q[k] or 0)
                        for k in (
                            "parent_hour",
                            "kept_hour",
                            "parent_lead",
                            "full_lead",
                            "slot_lead",
                        )
                    ],
                ]
            )
    return {"scores": scores, "events": events}


def build_crossing():
    tables = {name: comparison(name) for name in ("regional", "east", "west")}
    payload = {
        "data": tables,
        "routes": [q for q in read("crossing_routes.csv") if q["floor_m"] == "5"],
        "depth": depth(),
    }
    template = (root.parent / "study" / "crossing.template").read_text(encoding="utf-8")
    body = template.replace("__PAYLOAD__", json.dumps(payload, separators=(",", ":")))
    (root.parent / "reports" / "Crossing.html").write_text(
        body, encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    build_crossing()
