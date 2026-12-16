"""Offline study report and supporting bundles."""

import json

from .cohort import read, root
from .score import periods


def build():
    perf = {}
    for q in read("performance.csv"):
        perf[q["period"] + "_" + q["window"] + "_" + q["rule"]] = {
            k: float(q[k]) if q[k] else None
            for k in (
                "hours",
                "events",
                "caught",
                "false",
                "false_per30",
                "lead_med",
                "lead60",
                "censored",
            )
        }

    def subset(name, **keys):
        return [
            r for r in read(name + ".csv") if all(r[k] == v for k, v in keys.items())
        ]

    p = dict(
        perf=perf,
        periods=periods,
        events=read("events.csv"),
        quiet=read("radar_only.csv"),
        band=subset("resampling", period="archive", rule="depth_17")[0],
        delay=subset("delay", period="recent", rule="depth_17"),
        refractory=subset(
            "checks", period="recent", rule="depth_17", variant="recent30_removed"
        )[0],
        gaps=subset("coverage", period="all")[0],
    )
    assert (
        perf["recent_1_depth_17"]["false"] == 1496
        and perf["archive_1_depth_17"]["caught"] == 69
    )
    assert len(p["events"]) == 169 and p["gaps"]["pending"] == "0"
    page = (
        (root.parent / "study" / "report.template")
        .read_text(encoding="utf-8-sig")
        .replace("@@DATA@@", json.dumps(p, ensure_ascii=False, separators=(",", ":")))
    )
    (root.parent / "reports" / "Combined-model.html").write_text(
        page, encoding="utf-8", newline="\n"
    )
