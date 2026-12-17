"""Self-contained feed comparison and disclosure of failed confirmation checks."""

import json
from collections import defaultdict

from .cohort import read, root
from .timing import LABELS
from .timing_replay import name


def build_timing():
    views = defaultdict(dict)
    fields = [
        "reached",
        "false_messages",
        "hits",
        "false_hours",
        "lost",
        "gained",
        "restored",
        "long_reached",
    ]
    for r in read("timing_counts.csv"):
        if r["panel"] == "tests":
            views[r["port"]][name(r["delay"], r["rule"])] = [int(r[k]) for k in fields]
    keys = [name(*k) for k in LABELS]
    for scores in views.values():
        assert list(scores) == keys
    events = []
    for q in read("timing_flags.csv"):
        if q["start"] and q["panel"] not in ("development", "check"):
            events.append(
                [
                    q["start"],
                    q["port"],
                    int(q["lead"]),
                    int(q["watch"]),
                    "".join(q[k] for k in keys),
                ]
            )
    records = read("timing_audit.csv")
    payload = {"views": views, "events": sorted(events), "audit": records}
    body = (root.parent / "study" / "timing.template").read_text(encoding="utf8")
    html = body.replace(
        "__DATA__", json.dumps(payload, separators=(",", ":"), allow_nan=False)
    )
    (root.parent / "reports" / "Timing.html").write_text(
        html, encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    build_timing()
