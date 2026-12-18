"""Require quiet opposite-shore history before suppressing any eligible message."""

from functools import lru_cache

import numpy as np

from study.cohort import read

from . import response_data, returns_quiet, returns_test, upstream
from .response import key
from .trajectory_labels import block
from .upstream_watches import minute

SCORES = ("guard_motion_path", "guard_motion_RCS", "RCS")
WINDOWS = ("recent", "timed")
POLICIES = tuple(f"{w}_{s}" for s in SCORES for w in WINDOWS)
levels = lru_cache(maxsize=24)(response_data.levels)


def prior(w, t, travel):
    """A last valid time at or before issue - 6 minutes on the opposite shore."""
    i = t // 6
    if i < 31:
        return dict.fromkeys(WINDOWS)
    previous = np.lib.stride_tricks.sliding_window_view(w[i - 31 : i], 6)
    assert len(previous) == 26
    # Convert each window center to the projected arrival offset at the target.
    arrival = 6 * np.arange(i - 31, i - 5) + 15 + travel - t
    matched = previous[(arrival >= 0) & (arrival < 120)]

    def peak(a):
        if not a.size or not np.isfinite(a).all():
            return None
        return round(float(100 * np.ptp(a, axis=1).max()), 1)

    return {"recent": peak(previous), "timed": peak(matched)}


def apply(r, route, base):
    _, y, m = block(key(r))
    t = minute(r["issue"]) - upstream.origin(y, m)
    q = route["opposite"]
    peaks = prior(levels(q, y, m), t, float(route["minutes"]))
    r["original"] = int(r["fade"])
    r["opposite"] = q
    for w, cm in peaks.items():
        r[w + "_opposite_cm"] = cm
        for s, keep in base.items():
            r[f"{w}_{s}"] = int(r["original"] and (keep or cm is None or cm >= 10))


def run():
    routes = {r["port"]: r for r in read("returns_paths.csv")}
    existing = {}
    for prefix in ("returns", "returns_archive"):
        for suffix in ("", "_quiet"):
            for r in read(prefix + suffix + "_messages.csv"):
                existing.setdefault((key(r), r["rule"]), {}).update(
                    {k: int(r[k]) for k in SCORES if k in r}
                )
    rows = []
    for r in returns_test.inputs():
        if 2010 <= r["year"] <= 2021:
            continue
        k = key(r)
        base = existing.pop((k, r["rule"]))
        apply(r, routes[r["port"]], {s: base[s] for s in SCORES})
        rows.append(r)
    assert not existing
    returns_quiet.compare(rows, "veto", POLICIES)


if __name__ == "__main__":
    run()
