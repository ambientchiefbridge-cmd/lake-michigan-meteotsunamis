"""Whole-summer sensitivity of fixed rules and development cutoffs."""

import numpy as np

from .cohort import read, save
from .offshore import BLOCKS, CUTOFFS


def resample():
    yearly = read("offshore_annual.csv")
    rng = np.random.default_rng(17413)
    out = []
    for source in ["union", "buoys", "lake"]:
        for period, (y1, y2) in BLOCKS.items():
            if period == "historical" and source != "lake":
                continue
            subset = [
                r
                for r in yearly
                if r["source"] == source
                and r["rule"] == "adaptive"
                and y1 <= int(r["year"]) <= y2
            ]
            a = np.array(
                [
                    [
                        int(r[key])
                        for key in (
                            "baseline_false",
                            "false",
                            "baseline_hits",
                            "hits",
                            "baseline_long",
                            "long",
                        )
                    ]
                    for r in subset
                ]
            )
            draws = a[rng.integers(len(a), size=(20000, len(a)))].sum(axis=1)
            for i, metric in enumerate(
                ["false_reduction", "retention", "long_retention"]
            ):
                good = draws[:, 2 * i] > 0
                stats = draws[good, 2 * i + 1] / draws[good, 2 * i]
                if i == 0:
                    stats = 1 - stats
                lo, hi = np.quantile(stats * 100, [0.025, 0.975])
                out.append(
                    dict(
                        source=source,
                        period=period,
                        metric=metric,
                        low=round(lo, 2),
                        high=round(hi, 2),
                        draws=int(sum(good)),
                    )
                )
    save("offshore_seasons.csv", out)


def omission(s, base, channels):
    from .offshore import policy, retain

    out = []
    for name in ["union", "buoys", "lake"]:
        for omit in range(2012, 2022):
            target = base & s.event & s.select(BLOCKS["development"]) & (s.y != omit)
            long = target & (s.lead >= 60)
            choices = [
                (t, policy(base, s.match, s.mag, channels[name], t)) for t in CUTOFFS
            ]
            t, pred = next(
                (t, p)
                for t, p in choices[::-1]
                if retain(base, p, target) and retain(base, p, long)
            )
            recent = s.select(BLOCKS["recent"])
            out.append(
                dict(
                    source=name,
                    omit_summer=omit,
                    threshold=t,
                    recent_hits=np.sum(pred & recent & s.event),
                    recent_false=np.sum(pred & recent & ~s.event),
                    recent_long=np.sum(pred & recent & (s.lead >= 60)),
                )
            )
    save("offshore_omission.csv", out)
