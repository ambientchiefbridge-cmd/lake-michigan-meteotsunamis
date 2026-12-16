"""Offline experiment explorer built from audited score tables."""

import json

from .cohort import read, root


def build_propagation():
    fields = [
        "port",
        "utc",
        "event",
        "lead",
        "range_cm",
        "match",
        "available",
        "track",
        "range90_cm",
        "range120_cm",
        "last_hour_cm",
    ]
    payload = {
        "transfer": read("transfer.csv"),
        "sweep": read("propagation_sweep.csv"),
        "scores": read("propagation.csv"),
        "windows": read("propagation_windows.csv"),
        "strata": read("propagation_strata.csv"),
        "timing": read("propagation_timing.csv"),
        "events": [
            {k: q[k] for k in fields}
            for q in read("propagation_flags.csv")
            if q["event"] == "1"
        ],
    }
    template = (root.parent / "study" / "propagation.template").read_text(
        encoding="utf8"
    )
    data = json.dumps(payload, separators=(",", ":")).replace("<", r"\u003c")
    (root.parent / "reports" / "Propagation.html").write_text(
        template.replace("@@DATA@@", data), encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    build_propagation()
