"""Pair each issue with nominal and uniformly late pressure, preserving the water clock."""

import numpy as np

from .cohort import read, save
from .crossing_clocks import PANELS, stamp
from .network_inputs import PATH
from .network_joint import removals
from .recovery_features import activity, contexts
from .renewals import slots
from .timing import DELAYS, LABELS, SOURCES, records

LATE = np.array([LABELS.index((lag, "late")) if lag else 0 for lag, _ in LABELS])
N = len(LABELS)
EXCLUDE = ("development", "check")


def name(lag, rule):
    return str(lag) + "_" + rule


def clock(x):
    # Reuse exactly the water-only screen. This part cannot inspect airport coverage.
    empty = np.zeros((len(x.c.h), 20), bool)
    drop = removals(x, empty, empty, sensitivity=True)[0]["water"]
    keep = ((x.base.hourly > 0) | x.base.false) & ~drop
    base, duration = slots(x.c, x.regional, keep)
    return base, activity(x.c.h, duration)


def measure(c, base, active, use, idx, flags):
    mask = use[idx]
    ix = idx[mask]
    bits = flags[mask]
    hits = bits & c.truth[ix, None]
    msg = bits & ~active[ix, None]
    got = msg & c.truth[ix, None]
    false = bits & ~c.truth[ix, None]
    assert not (msg & (base.watch[ix, None] > 0)).any()
    assert not (bits & c.regional[ix, None]).any()

    def constant(v):
        return np.full(N, int(np.sum(v & use)))

    def count(v):
        return v.sum(0)

    def add(old, v):
        return constant(old) + count(v)

    # Fixed schedule and one issue per target imply a recovered start can only
    # have its original hourly lead. It cannot shorten a previous notice.
    notice = base.watch[ix, None] + got * c.lead[ix, None]
    values = {
        "hours": constant(use),
        "starts": constant(c.truth),
        "hits": add(base.hourly > 0, hits),
        "long_hits": add(base.hourly >= 60, hits & (c.lead[ix, None] >= 60)),
        "reached": add(base.watch > 0, got),
        "long_reached": add(base.watch >= 60, got & (c.lead[ix, None] >= 60)),
        "false_hours": add(base.false, false),
        "false_messages": add(base.false_watch, msg & ~c.truth[ix, None]),
        "censored": constant(base.censored),
        "gained": count(got & ~got[:, [0]]),
        "lost": count(~got & got[:, [0]]),
        "gained_hourly": count(hits & ~hits[:, [0]]),
        "lost_hourly": count(~hits & hits[:, [0]]),
        "later": count((notice > 0) & (notice < notice[:, [0]])),
        "gained_vs_late": count(got & ~got[:, LATE]),
        "lost_vs_late": count(~got & got[:, LATE]),
        "restored": count(got & ~got[:, LATE] & got[:, [0]]),
    }
    for k in ("hours", "messages"):
        a = values["false_" + k]
        values[k + "_added"] = a - a[0]
        values[k + "_vs_late"] = a - a[LATE]
    assert np.array_equal(
        values["reached"] - values["reached"][0], values["gained"] - values["lost"]
    )
    return values


def collect(x, z, flags_log, tracks, changes):
    c = x.c
    base, active = clock(x)
    decisions = {i: (f, d) for i, f, d in records(x, z) if f.any()}
    idx = np.array(sorted(decisions), int)
    flags = np.array([decisions[i][0] for i in idx], bool).reshape(-1, N)
    for j, (lag, rule) in enumerate(LABELS):
        if rule in ("late", "nominal"):
            expected = {
                r["utc"]
                for r in read("network_latency_actions.csv")
                if r["port"] == c.port
                and (r["panel"] == "check") == x.extra
                and f"min{lag}" in r["add"].split()
            }
            assert {stamp(c.h[i]) for i in idx[flags[:, j]]} == expected
    for i in idx:
        f, log = decisions[i]
        info = {
            "port": c.port,
            "panel": "check" if x.extra else c.panel[i],
            "utc": stamp(c.h[i]),
            "start": stamp(c.h[i], c.lead[i]) if c.truth[i] else "",
            "active": int(active[i]),
            "lead": int(c.lead[i]),
            "watch": int(base.watch[i]),
        }
        flags_log.append(
            {
                **info,
                **{name(*label): int(v) for label, v in zip(LABELS, f, strict=True)},
            }
        )
        if not c.truth[i]:
            continue
        tracks.extend({**info, **r} for r in log)
        h = c.lead[i] * f
        notice = base.watch[i] + h * (not active[i])
        for j in np.flatnonzero((h != h[0]) | (notice != notice[0])):
            lag, rule = LABELS[j]
            changes.append(
                {
                    **info,
                    "delay": lag,
                    "rule": rule,
                    "nominal_hour": h[0],
                    "hour": h[j],
                    "nominal_notice": notice[0],
                    "notice": notice[j],
                }
            )
    print(
        c.port, "check" if x.extra else "main", len(idx), "candidate issues", flush=True
    )
    for panel in ("check",) if x.extra else PANELS:
        take = np.ones(len(c.h), bool) if x.extra else c.panel == panel
        for y in np.unique(c.year[take]):
            yield (
                (panel, c.port, int(y)),
                measure(c, base, active, take & (c.year == y), idx, flags),
            )


def aggregate(annual):
    groups = {}
    for (panel, port, _), scores in annual.items():
        for p in [panel] if panel in EXCLUDE else [panel, "tests"]:
            for s in (port, "Both"):
                if (p, s) not in groups:
                    groups[p, s] = {k: v.copy() for k, v in scores.items()}
                else:
                    for k, v in scores.items():
                        groups[p, s][k] += v
    return groups


def row(scores, j):
    return {k: int(v[j]) for k, v in scores.items()}


def summary(groups):
    original = {
        (r["panel"], r["port"], r["supplement"]): r
        for r in read("network_latency_joint.csv")
    }
    for (panel, port), scores in groups.items():
        for j, (lag, rule) in enumerate(LABELS):
            values = row(scores, j)
            if rule in ("nominal", "late"):
                ref = original[panel, port, "min" + str(lag)]
                for k in (
                    "hours",
                    "starts",
                    "hits",
                    "long_hits",
                    "reached",
                    "long_reached",
                    "false_hours",
                    "false_messages",
                    "censored",
                ):
                    assert values[k] == int(ref[k]), (panel, port, rule, lag, k)
            yield {
                "panel": panel,
                "port": port,
                "delay": lag,
                "rule": rule,
                "feeds": len(SOURCES.get(rule, ()))
                if not rule.startswith("margin_")
                else "",
                **values,
            }


def by_year(annual):
    years = sorted({y for (p, s, y) in annual if p not in EXCLUDE})
    keys = next(iter(annual.values())).keys()
    values = {k: np.zeros((len(years), N), int) for k in keys}
    for (p, _, y), scores in annual.items():
        if p not in EXCLUDE:
            for k in keys:
                values[k][years.index(y)] += scores[k]
    return years, values


def choose(values, held, candidates):
    """Rank on training years alone, keeping both harbors in the same fold."""
    train = {
        k: np.delete(values[k], held, axis=0).sum(axis=0)
        for k in ("lost", "gained", "false_messages", "false_hours")
    }
    return min(
        candidates,
        key=lambda j: (
            train["lost"][j],
            -train["gained"][j],
            train["false_messages"][j],
            train["false_hours"][j],
            LABELS[j][1],
        ),
    )


def folds(years, values):
    for lag in DELAYS:
        candidates = [
            j
            for j, (delay, rule) in enumerate(LABELS)
            if delay == lag and len(SOURCES.get(rule, ())) == 2
        ]
        assert len(candidates) == 28
        for i, year in enumerate(years):
            winner = choose(values, i, candidates)
            yield {
                "year": year,
                "delay": lag,
                "pair": LABELS[winner][1],
                **{k: int(a[i, winner]) for k, a in values.items()},
            }


def intervals(years, values):
    rng = np.random.default_rng(1001)
    draws = rng.multinomial(len(years), np.full(len(years), 1 / len(years)), size=5000)
    for key in (
        "lost",
        "gained",
        "restored",
        "hours_added",
        "messages_added",
        "hours_vs_late",
        "messages_vs_late",
    ):
        a = values[key]
        lo, hi = np.quantile(draws @ a, [0.025, 0.975], axis=0, method="nearest")
        for j, (lag, rule) in enumerate(LABELS):
            yield {
                "delay": lag,
                "rule": rule,
                "measure": key,
                "estimate": a[:, j].sum(),
                "low": lo[j],
                "high": hi[j],
            }


def run():
    logs, tracks, changes = [], [], []
    annual = {}
    with np.load(PATH) as z:
        for x in contexts():
            annual.update(collect(x, z, logs, tracks, changes))
    years, values = by_year(annual)
    save("timing_counts.csv", list(summary(aggregate(annual))))
    save("timing_flags.csv", logs)
    save("timing_tracks.csv", tracks)
    save("timing_changes.csv", changes)
    save("timing_selection.csv", list(folds(years, values)))
    save("timing_intervals.csv", list(intervals(years, values)))
    save(
        "timing_annual.csv",
        [
            {
                "year": year,
                "delay": lag,
                "rule": rule,
                **{k: int(v[i, j]) for k, v in values.items()},
            }
            for i, year in enumerate(years)
            for j, (lag, rule) in enumerate(LABELS)
        ],
    )


if __name__ == "__main__":
    run()
