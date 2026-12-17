"""Outcome-informed floor sensitivity and artificial outages on distinct hours."""

from collections import Counter, defaultdict

import numpy as np

from .crossing_clocks import PANELS
from .recovery import increments


def proposals(x, sites, key, use):
    c = x.c
    valid = use & ~c.regional
    flags = {}
    for b in sites:
        f = b.fits[key]
        support = b.accepts(key, limit=1)
        target = (f.eta >= 30) & (f.eta < 90)
        for floor in (10, 15, 17, 19):
            q = valid & (c.mag >= floor * 10) & support
            for k, v in [(f"cm{floor}", q), (f"target{floor}", q & target)]:
                flags[k] = flags.get(k, False) | v
        if key == "expanded":
            for k, v in [
                ("old15", b.accepts(key, limit=1, reading="old")),
                ("reverse15", b.accepts(key, limit=1, opposite=True)),
                ("delay15", b.accepts("late", limit=1, reading="late")),
            ]:
                flags[k] = flags.get(k, False) | (valid & (c.mag >= 150) & v)
    return flags


def additions(x, sites, rules, gap):
    flags = proposals(x, sites, "expanded", gap)
    assert np.array_equal(flags["cm10"], rules["one_hpa"] & gap)
    return {k: v | rules["original"] for k, v in flags.items()}


def simulate(x, sites, rules, observed):
    c = x.c
    for key in ("mask9", "mask16"):
        flags = proposals(x, sites, key, observed)
        for name, flag in flags.items():
            assert not (flag & ~observed).any()
            inc = increments(x, flag)
            for p in ("check",) if x.extra else PANELS:
                use = observed if x.extra else (observed & (c.panel == p))
                if not use.any():
                    continue
                got = inc["new_reached"] & use
                yield {
                    "panel": p,
                    "port": c.port,
                    "rule": key + "_" + name,
                    "hours": int(use.sum()),
                    "ready": int((use & sites[1].fits[key].ready).sum()),
                    "starts": int((use & c.truth).sum()),
                    "unwarned": int(
                        (
                            use & c.truth & (x.base.watch == 0) & (x.base.hourly == 0)
                        ).sum()
                    ),
                    "overlap08": int((got & rules["original"]).sum()),
                    **{
                        k: int((v & use).sum())
                        for k, v in inc.items()
                        if k != "extra_hours"
                    },
                }


def intervals(rows):
    rng = np.random.default_rng(902)
    stats = defaultdict(lambda: defaultdict(Counter))
    for r in rows:
        if r["panel"] not in ("development", "check"):
            stats[r["screen"], r["supplement"]][r["year"]].update(
                {k: v for k, v in r.items() if type(v) is int}
            )
    years = sorted(next(iter(stats.values())))
    draws = rng.integers(0, len(years), (5000, len(years)))
    for (screen, add), annual in stats.items():
        assert sorted(annual) == years
        for k in (
            "gained",
            "lost",
            "later",
            "lost_hourly",
            "hours_saved08",
            "messages_saved08",
            "messages_saved07",
        ):
            a = np.array([annual[y][k] for y in years])
            q = a[draws].sum(axis=1)
            lo, hi = np.quantile(q, [0.025, 0.975], method="nearest")
            yield {
                "screen": screen,
                "supplement": add,
                "measure": k,
                "years": len(years),
                "estimate": a.sum(),
                "low": lo,
                "high": hi,
            }
