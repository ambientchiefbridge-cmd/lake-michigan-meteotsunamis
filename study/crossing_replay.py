"""Paired checks on identical hours and starts for the two-shore timing hypothesis."""

from collections import Counter, defaultdict

import numpy as np

from .cohort import read, save
from .crossing import setup, signals
from .crossing_clocks import (
    PANELS,
    SITES,
    SOURCES,
    audit_events,
    audit_flags,
    clock,
    outcomes,
    policies,
    projected,
)


def metrics(c, r, b):
    h, w = r.hourly, r.watch
    a, t = b.hourly, b.watch
    return {
        "swings": c.truth,
        "hits": h > 0,
        "long": h >= 60,
        "false": r.false,
        "removed": b.false & ~r.false,
        "added": r.false & ~b.false,
        "lost": (h == 0) & (a > 0),
        "gained": (a == 0) & (h > 0),
        "lost_long": (h == 0) & (a >= 60),
        "gained_long": (a == 0) & (h >= 60),
        "watch": w > 0,
        "long_watch": w >= 60,
        "false_watch": r.false_watch,
        "censored": r.censored,
        "lost_watch": (w == 0) & (t > 0),
        "gained_watch": (t == 0) & (w > 0),
        "earlier": (w > t) & (t > 0),
        "delayed": (w < t) & (w > 0),
        "lost_long_watch": (t >= 60) & (w < 60),
        "gained_long_watch": (t < 60) & (w >= 60),
        "removed_watch": b.false_watch & ~r.false_watch,
        "added_watch": r.false_watch & ~b.false_watch,
    }


def counts(c, results, parent="regional"):
    labels, ix = np.unique(
        c.year * 10 + np.searchsorted(sorted(PANELS), c.panel), return_inverse=True
    )
    for rule, r in results.items():
        m = metrics(c, r, results[parent])
        cols = {k: np.bincount(ix[v], minlength=len(labels)) for k, v in m.items()}
        cols["hours"] = np.bincount(ix)
        for i, n in enumerate(labels):
            yield {
                "panel": sorted(PANELS)[n % 10],
                "year": int(n // 10),
                "port": c.port,
                "rule": rule,
                **{k: int(v[i]) for k, v in cols.items()},
            }


def comparisons(c, hit, complete, controls=SOURCES):
    # Restrict to exactly the same usable hours for both sides of each comparison.
    eligible = ~c.regional & (c.mag >= 100)
    for control in controls:
        a, b = hit["direct"], hit[control]
        ok = complete["direct"] & complete[control]
        for p in PANELS:
            avail = c.panel == p
            if not np.any(avail):
                continue
            for name, s in (("all", avail), ("addable", avail & eligible)):
                support = s & ok
                stats = {"eligible": int(s.sum()), "targets": int((s & c.truth).sum())}
                for k, v in [
                    ("complete", support),
                    ("direct", support & a),
                    ("control", support & b),
                    ("direct_only", support & a & ~b),
                    ("control_only", support & b & ~a),
                ]:
                    stats[k] = int(v.sum())
                    stats[k + "_hits"] = int((v & c.truth).sum())
                yield {
                    "panel": p,
                    "port": c.port,
                    "scope": name,
                    "versus": control,
                    **stats,
                }


def total(rows, keys):
    groups = defaultdict(Counter)
    for r in rows:
        keys0 = tuple(r[k] for k in keys)
        for p in [r["panel"]] if r["panel"] == "development" else [r["panel"], "tests"]:
            for port in (r["port"], "Both"):
                groups[p, port, keys0].update(
                    {
                        k: v
                        for k, v in r.items()
                        if k not in (*keys, "panel", "port", "year")
                    }
                )
    for (p, port, kv), d in groups.items():
        row = {"panel": p, "port": port, **dict(zip(keys, kv, strict=True)), **d}
        if "rule" in keys:
            row.update(
                saved=d["removed"] - d["added"],
                saved_watch=d["removed_watch"] - d["added_watch"],
            )
        yield row


def paired(years, parent="regional"):
    """Bootstrap matching calendar years as units. Both shores and seasons travel together."""
    fields = [
        "removed",
        "added",
        "lost",
        "gained",
        "lost_long",
        "gained_long",
        "removed_watch",
        "added_watch",
        "lost_watch",
        "gained_watch",
        "earlier",
        "delayed",
    ]
    rng = np.random.default_rng(701)
    for panel in ("recent", "tests"):
        rows = [
            q
            for q in years
            if q["panel"] == panel or (panel == "tests" and q["panel"] != "development")
        ]
        ids = sorted({q["year"] for q in rows})
        draws = rng.integers(0, len(ids), (5000, len(ids)))
        for name in sorted({q["rule"] for q in rows} - {parent}):
            values = defaultdict(Counter)
            for q in rows:
                if q["rule"] == name:
                    values[q["year"]].update({k: q[k] for k in fields})
            mat = np.array([[values[y][k] for y in ids] for k in fields])
            for k, a in [
                ("saved", mat[0] - mat[1]),
                ("saved_watch", mat[6] - mat[7]),
                *zip(fields, mat, strict=True),
            ]:
                low, high = np.quantile(
                    a[draws].sum(axis=1), [0.025, 0.975], method="nearest"
                )
                yield {
                    "panel": panel,
                    "rule": name,
                    "measure": k,
                    "years": len(ids),
                    "estimate": a.sum(),
                    "low": low,
                    "high": high,
                }


def validate(events):
    old = {
        (q["port"], q["start"]): q["regional"]
        for q in read("dynamic_watch_leads.csv")
        if q["panel"] != "rolling"
    }
    new = {
        (r["port"], r["start"]): str(r["regional_watch"])
        for r in events
        if r["panel"] != "development"
    }
    assert len(new) == 223 and old == new


def run():
    data, limits = setup()
    events, flags, annual, evidence = [], [], [], []
    for port in SITES:
        c = clock(port)
        sig = signals(port, c.h, data)
        hit, complete = projected(sig, limits, port)
        rules = policies(c, hit, complete)
        results = {k: outcomes(c, v) for k, v in rules.items()}
        annual.extend(counts(c, results))
        evidence.extend(comparisons(c, hit, complete))
        events.extend(audit_events(c, results, sig, hit, complete))
        flags.extend(audit_flags(c, sig, hit, complete, rules, results))
    validate(events)
    save("crossing_counts.csv", list(total(annual, ["rule"])))
    save("crossing_controls.csv", list(total(evidence, ["scope", "versus"])))
    save("crossing_annual.csv", annual)
    save("crossing_bootstrap.csv", list(paired(annual)))
    save("crossing_events.csv", events)
    save("crossing_flags.csv", flags)


if __name__ == "__main__":
    run()
