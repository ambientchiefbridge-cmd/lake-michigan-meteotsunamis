"""Build an offline record of coverage, sensitivity, raw readings and notice."""

import json
from collections import defaultdict

from .cohort import read, root


def build_network():
    panels = {}
    for q in read("network_counts.csv"):

        def n(k, row=q):
            return int(row[k])

        key = q["panel"] + "." + q["port"]
        d = panels.setdefault(
            key,
            {
                "info": [
                    n(k)
                    for k in (
                        "hours",
                        "starts",
                        "old_ready",
                        "expanded_ready",
                        "gap_misses",
                        "restored_misses",
                        "restored_unwarned",
                        "restored_floor",
                        "restored_confirm",
                    )
                ],
                "stations": {},
                "rules": {},
            },
        )
        d["rules"]["Primary." + q["rule"]] = [
            n("prior_hits") + n("new_hits"),
            n("prior_watches") + n("new_reached"),
            n("prior_false") + n("false_hours"),
            n("prior_false_watch") + n("false_messages"),
            n("gained"),
            n("lost"),
            0,
            n("lost_hourly"),
            n("prior_censored"),
        ]
    for q in read("network_stations.csv"):
        d = panels[q["panel"] + "." + q["port"]]
        d["stations"][q["station"]] = [int(q[k]) for k in ("ready", "ready_at_gap")]
    for k, q in panels.items():
        if k.endswith(".Both"):
            p = k.split(".")[0]
            for port in ("Ludington", "Holland"):
                for s, v in panels.get(p + "." + port, {}).get("stations", {}).items():
                    t = q["stations"].setdefault(s, [0, 0])
                    t[0] += v[0]
                    t[1] += v[1]
        assert len(q["stations"]) == 20
    for name, tag in [
        ("Joint", ""),
        ("Sensitivity", "sensitivity_"),
        ("Latency", "latency_"),
    ]:
        for q in read("network_" + tag + "joint.csv"):
            d = panels[q["panel"] + "." + q["port"]]
            d["rules"][".".join([name, q["screen"], q["supplement"]])] = [
                int(q[k])
                for k in (
                    "hits",
                    "reached",
                    "false_hours",
                    "false_messages",
                    "gained",
                    "lost",
                    "later",
                    "lost_hourly",
                    "censored",
                )
            ]
    for d in panels.values():
        r = d["rules"]
        assert len(r) == 179
        assert r["Primary.original"] == r["Joint.fixed.original"]
        assert r["Sensitivity.water.target15"] == r["Latency.water.min0"]
    cases = defaultdict(list)
    for q in read("network_evidence.csv"):
        cases[q["utc"]].append(q)
    payload = {"panels": panels, "cases": cases}
    template = (root.parent / "study" / "network.template").read_text(encoding="utf8")
    html = template.replace(
        "__DATA__", json.dumps(payload, separators=(",", ":"), allow_nan=False)
    )
    (root.parent / "reports" / "Network.html").write_text(
        html, encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    build_network()
