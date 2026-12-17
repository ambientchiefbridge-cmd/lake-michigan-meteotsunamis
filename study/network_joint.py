"""Exploratory pressure screens crossed with fixed-expiration watch schedules."""

from collections import Counter, defaultdict

import numpy as np

from .cohort import save
from .crossing_clocks import PANELS, stamp
from .fading import history
from .network import OLD
from .network_sensitivity import additions
from .recovery_features import activity, levels_for
from .renewals import slots


def supplements(x, sites, rules, gap):
    c = x.c
    local = (c.mag >= 100) & ~c.regional
    original = rules["original"]
    half = np.zeros_like(original)
    tight = half.copy()
    six_half = half.copy()
    timed = half.copy()
    six = half.copy()
    for b in sites:
        expanded = b.fits["expanded"]
        candidate = local & b.accepts("expanded", limit=1)
        quorum = expanded.support * 2 >= expanded.observable
        half |= candidate & quorum
        six |= candidate & (expanded.support >= 6)
        six_half |= candidate & (expanded.support >= 6) & quorum
        timed |= candidate & (expanded.eta >= 30) & (expanded.eta < 90)
        # Keep the original template fixed when measuring extra support.
        old = b.fits["original"]
        for i in np.flatnonzero(local & b.accepts("original")):
            count, names = b.witnesses[i]
            tight[i] |= 2 * (old.support[i] + len(names)) >= old.observable[i] + count
    weak = rules["one_hpa"]
    assert not np.any(tight & ~original)
    return {
        "none": np.zeros_like(original),
        "original": original,
        "gap": original | (gap & weak),
        "water": original | (weak & x.hit["direct"]),
        "target": original | timed,
        "six": original | six,
        "half": original | half,
        "gap_half": original | (half & gap),
        "six_half": original | six_half,
        "strict": tight,
        "strict_gap": tight | (half & gap),
    }


def removals(x, ready, excursions, sensitivity=False):
    c = x.c
    last, two = history(levels_for(c.port, x.extra), c)
    observed = ready[:, :OLD].sum(1) >= 5
    both = observed & (ready.sum(1) >= 10)
    quiet = both & (excursions.sum(1) <= 1)
    still = both & ~excursions.any(1)
    old = observed & (excursions[:, :OLD].sum(1) <= 1)
    eligible = (
        c.regional
        & (c.mag < 300)
        & ~c.match
        & (last < 100)
        & x.complete["direct"]
        & ~x.hit["direct"]
        & x.complete["hour_old"]
        & ~x.hit["hour_old"]
    )
    fading = eligible & (2 * last < c.mag)
    weak = eligible & (c.mag < 190)
    drops = {"fixed": np.zeros_like(weak)}
    for name, mask in (("two", fading & (two < 150)), ("fade", fading), ("weak", weak)):
        drops[name] = mask & quiet
        drops[name + "_still"] = mask & still
    drops["seven"] = weak & old
    drops["control"] = weak
    if sensitivity:
        drops = {
            "fixed": drops["fixed"],
            "fade": drops["fade"],
            "fade7": fading & old,
            "coverage": fading & both,
            "water": fading,
        }
    return drops, last, two


def leads(c, base, active, flag):
    assert not (flag & c.regional).any()
    msg = flag & ~active
    assert not (msg & (base.watch > 0)).any()
    return (base.hourly + c.lead * flag, base.watch + c.lead * msg, msg)


def joint(
    x,
    sites,
    rules,
    ready,
    excursions,
    rows,
    changes,
    audit,
    sensitivity=False,
    delays=None,
):
    c = x.c
    gap = ready[:, :OLD].sum(1) < 5
    add = (additions if sensitivity else supplements)(x, sites, rules, gap)
    drops, last, two = removals(x, ready, excursions, sensitivity)
    if delays is not None:
        assert sensitivity
        add = {
            "min0": add["target15"],
            **{"min" + str(k): v for k, v in delays.items()},
        }
        drops = {"water": drops["water"]}
    original = (x.base.hourly > 0) | x.base.false
    ref_h, ref_w, ref_m = leads(c, x.base, x.active, rules["original"])
    codes, idx = np.unique(
        c.year * 10 + np.searchsorted(sorted(PANELS), c.panel), return_inverse=True
    )

    def count(v):
        return np.bincount(idx[v], minlength=len(codes))

    common = {
        "hours": np.bincount(idx),
        "starts": count(c.truth),
        "hours07": count(x.base.false),
        "messages07": count(x.base.false_watch),
        "hours08": count(x.base.false | (rules["original"] & ~c.truth)),
        "messages08": count(x.base.false_watch) + count(ref_m & ~c.truth),
        "censored07": count(x.base.censored),
    }
    for i in np.flatnonzero(
        (original & np.logical_or.reduce(list(drops.values())))
        | np.logical_or.reduce(list(add.values()))
    ):
        audit.append(
            {
                "port": c.port,
                "panel": "check" if x.extra else c.panel[i],
                "utc": stamp(c.h[i]),
                "start": stamp(c.h[i], c.lead[i]) if c.truth[i] else "",
                "last_cm": last[i] / 10,
                "two_cm": two[i] / 10,
                "local_cm": c.mag[i] / 10,
                "original_ready": ready[i, :OLD].sum(),
                "all_ready": ready[i].sum(),
                "original_active": excursions[i, :OLD].sum(),
                "all_active": excursions[i].sum(),
                "opening": int(x.base.opened[i]),
                "remove": " ".join(k for k, v in drops.items() if v[i]),
                "add": " ".join(k for k, v in add.items() if v[i]),
            }
        )
    for screen, drop in drops.items():
        base, duration = slots(c, x.regional, original & ~drop)
        active = activity(c.h, duration)
        if screen == "fixed":
            for key in vars(x.base):
                np.testing.assert_array_equal(getattr(x.base, key), getattr(base, key))
            np.testing.assert_array_equal(active, x.active)
        kept = {
            "removed": count(original & drop),
            "base_false_hours": count(base.false),
            "base_false_messages": count(base.false_watch),
            "censored": count(base.censored),
        }
        for name, flag in add.items():
            h, w, msg = leads(c, base, active, flag)
            values = {
                "hits": h > 0,
                "long_hits": h >= 60,
                "reached": w > 0,
                "long_reached": w >= 60,
                "extra_false_hours": flag & ~c.truth,
                "extra_false_messages": msg & ~c.truth,
                "gained": (w > 0) & (ref_w == 0),
                "gained_long": (w >= 60) & (ref_w == 0),
                "lost": (w == 0) & (ref_w > 0),
                "later": (w > 0) & (w < ref_w),
                "gained_hourly": (h > 0) & (ref_h == 0),
                "lost_hourly": h < ref_h,
                "lost07": (w == 0) & (x.base.watch > 0),
                "later07": (w > 0) & (w < x.base.watch),
                "lost_hourly07": h < x.base.hourly,
            }
            totals = {**common, **kept, **{k: count(v) for k, v in values.items()}}
            totals["false_hours"] = (
                kept["base_false_hours"] + totals["extra_false_hours"]
            )
            totals["false_messages"] = (
                kept["base_false_messages"] + totals["extra_false_messages"]
            )
            for version in ("07", "08"):
                for field in ("hours", "messages"):
                    totals[field + "_saved" + version] = (
                        common[field + version] - totals["false_" + field]
                    )
            for i in np.flatnonzero((h != ref_h) | (w != ref_w)):
                changes.append(
                    {
                        "port": c.port,
                        "panel": "check" if x.extra else c.panel[i],
                        "utc": stamp(c.h[i]),
                        "start": stamp(c.h[i], c.lead[i]),
                        "screen": screen,
                        "supplement": name,
                        "gap": int(gap[i]),
                        "hour07": x.base.hourly[i],
                        "hour08": ref_h[i],
                        "hour": h[i],
                        "notice07": x.base.watch[i],
                        "notice08": ref_w[i],
                        "notice": w[i],
                    }
                )
            for j, code in enumerate(codes):
                rows.append(
                    {
                        "panel": "check" if x.extra else sorted(PANELS)[code % 10],
                        "year": int(code // 10),
                        "port": c.port,
                        "screen": screen,
                        "supplement": name,
                        **{k: int(v[j]) for k, v in totals.items()},
                    }
                )


def publish(rows, changes, audit, prefix="network_"):
    groups = defaultdict(Counter)
    metrics = [
        k for k in rows[0] if k not in ("panel", "year", "port", "screen", "supplement")
    ]
    for r in rows:
        p = r["panel"]
        for panel in [p] if p in ("check", "development") else [p, "tests"]:
            for port in (r["port"], "Both"):
                groups[panel, port, r["screen"], r["supplement"]].update(
                    {k: r[k] for k in metrics}
                )
    summary = []
    for (panel, port, screen, supplement), counts in groups.items():
        summary.append(
            {
                "panel": panel,
                "port": port,
                "screen": screen,
                "supplement": supplement,
                **counts,
            }
        )
    save(prefix + "joint.csv", summary)
    save(prefix + "joint_annual.csv", rows)
    save(prefix + "changes.csv", changes)
    save(prefix + "actions.csv", audit)
