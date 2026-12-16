"""Assemble the offline offshore comparison from the replayed tables."""

import json

from .cohort import read, root


def build_offshore():
    selected = {
        "buoys",
        "lake",
        "union",
        "near",
        "distant",
        "delayed_union",
        "two_stations",
    }
    perf = [
        r
        for r in read("offshore_results.csv")
        if r["sample"] == "all" and r["source"] in selected
    ]
    payload = dict(
        perf=perf,
        compare=read("offshore_location.csv"),
        thresholds=read("offshore_thresholds.csv"),
    )
    template = (root.parent / "study" / "offshore.template").read_text(
        encoding="utf-8-sig"
    )
    doc = template.replace("@@DATA@@", json.dumps(payload, separators=(",", ":")))
    (root.parent / "reports" / "Offshore.html").write_text(
        doc, encoding="utf-8", newline="\n"
    )


if __name__ == "__main__":
    build_offshore()
