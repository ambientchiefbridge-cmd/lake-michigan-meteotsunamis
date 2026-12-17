"""Describe frozen airport messages after issue. No decisions are made here."""

from bisect import bisect_left
from collections import defaultdict
from datetime import datetime
from math import comb

import numpy as np

from study.cohort import read, save

from . import episodes
from .canal import CANAL, levels
from .forcing_data import series


def water(port, year, month):
    if port == CANAL:
        return levels(port, year, month)
    return series(port, year, month)[0]


def classify(w, events, minute):
    """Assess all ten six-minute start times in [issue + 30, issue + 90)."""
    first = (minute + 30 + 5) // 6
    stop = first + 10
    observations = w[first : stop + 5]
    tags = {tag for i in range(first, stop) for tag in events.get(i, ())}
    peak = None
    if len(observations) == 15 and np.isfinite(observations).all():
        ranges = np.ptp(
            np.lib.stride_tricks.sliding_window_view(observations, 6), axis=1
        )
        peak = round(float(ranges.max()) * 100, 1)
    if "new" in tags:
        label = "new"
    elif "short" in tags:
        label = "short"
    elif tags:
        label = "repeat"
    elif peak is None:
        label = "missing"
    elif peak < 10:
        label = "quiet"
    else:
        label = "other"
    return label, peak, " ".join(sorted(tags))


def nearby_start(starts, issue):
    """Lead to the next scored start within two hours, without changing its score."""
    j = bisect_left(starts, issue)
    if j < len(starts):
        lead = int((starts[j] - issue).total_seconds() // 60)
        if lead < 120:
            return lead
    return None


def audit(rows):
    starts = defaultdict(set)
    for r in read("upstream_leads.csv"):
        starts[r["port"]].add(datetime.fromisoformat(r["start"]))
    ordered = {port: sorted(times) for port, times in starts.items()}
    tracks = {
        (r["port"], r["delay"], r["issue"]): r for r in read("upstream_tracks.csv")
    }
    nearby = {(r["delay"], r["issue"]): r for r in read("upstream_nearby.csv")}
    for r in rows:
        port, delay, issue = r["port"], r["delay"], r["issue"]
        when = datetime.fromisoformat(issue)
        m = 5 if 5 <= when.month <= 9 else when.month
        minute = int((when - datetime(when.year, m, 1)).total_seconds() // 60)
        w, events = episodes.series(port, when.year, m, water)
        label, peak, tags = classify(w, events, minute)
        assert (label == "new") == (r["outcome"] in ("recovered", "earlier")), r
        lead = nearby_start(ordered[port], when)
        assert (lead is not None and 30 <= lead < 90) == (label == "new")
        p = nearby[delay, issue] if port == CANAL else tracks[port, delay, issue]
        yield {
            **{
                k: r[k]
                for k in (
                    "port",
                    "rule",
                    "delay",
                    "issue",
                    "floor",
                    "retain",
                    "outcome",
                )
            },
            "water": label,
            "peak_cm": peak,
            "tags": tags,
            "start_within_2h_min": lead,
            "barometer": "Kewaunee" if port == CANAL else port,
            **{k: p[k] for k in ("before", "on_time", "after")},
        }


def retention(rows):
    """Exact chance of retaining every newly reached start, sampling without replacement."""
    bins = defaultdict(list)
    for r in rows:
        band = sum(float(r["prior_cm"]) >= x for x in (10, 17, 30, 50))
        bins[r["year"], band].append(r)
    probability = 1.0
    expected = 0.0
    for group in bins.values():
        n = len(group)
        k = sum(int(r["retain"]) for r in group)
        h = sum(r["outcome"] == "recovered" for r in group)
        probability *= comb(k, h) / comb(n, h)
        expected += h * k / n
    return expected, probability


def comparisons(rows):
    groups = defaultdict(list)
    for r in rows:
        for mode in ("rank", "rank_floor"):
            if mode == "rank" or r["floor"] == "1":
                groups[r["port"], r["rule"], r["delay"], mode].append(r)
    for (port, rule, delay, mode), sample in groups.items():
        expected, probability = retention(sample)
        recovered = [r for r in sample if r["outcome"] == "recovered"]
        yield {
            "port": port,
            "rule": rule,
            "delay": delay,
            "mode": mode,
            "candidates": len(sample),
            "selected": sum(int(r["retain"]) for r in sample),
            "recovered": len(recovered),
            "kept": sum(int(r["retain"]) for r in recovered),
            "expected": round(expected, 6),
            "chance_all": round(probability, 9) if recovered else "",
        }


def main():
    rows = [r for r in read("upstream_messages.csv") if r["outcome"] != "censored"]
    save("upstream_audit.csv", list(audit(rows)))
    save("upstream_retention.csv", list(comparisons(rows)))


if __name__ == "__main__":
    main()
