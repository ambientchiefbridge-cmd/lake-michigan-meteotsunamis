"""Ranking and suppression use different denominators. Never count demotion as removal."""

import numpy as np

from .priority import tier

PERIODS = (
    "development",
    "recent",
    "summers",
    "new",
    "april",
    "october",
    "without_2018",
    "recent_new",
)


def block(row, period):
    y, m = row["year"], row["month"]
    summer = 5 <= m <= 9
    if period == "development":
        return summer and y <= 2021
    if period == "recent":
        return summer and y >= 2022
    if period == "summers":
        return summer
    if period == "new":
        return m in (4, 10)
    if period == "april":
        return m == 4
    if period == "october":
        return m == 10
    if period == "without_2018":
        return not summer and (y, m) != (2018, 4)
    if period == "recent_new":
        return not summer and y >= 2022
    raise KeyError(period)


def pct(a, b):
    return round(100 * float(a) / b, 4) if b else ""


def average_precision(score, hit, weights=None):
    """Non-interpolated AP at distinct descending scores. Weighted for cluster draws."""
    order = np.argsort(-score, kind="stable")
    score = score[order]
    hit = hit[order]
    end = np.flatnonzero(np.r_[score[1:] != score[:-1], True])
    if weights is None:
        weights = np.ones(len(score))
    w = np.asarray(weights, dtype=float)[..., order]
    n = np.cumsum(w, axis=-1)[..., end]
    tp = np.cumsum(w * hit, axis=-1)[..., end]
    gains = np.diff(tp, axis=-1, prepend=0.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        return (
            np.sum(
                np.divide(tp, n, out=np.zeros_like(tp), where=n > 0) * gains, axis=-1
            )
            / tp[..., -1]
        )


def paired(scores, hit, year, period, port, rng, draws=2000):
    """Resample calendar years jointly across methods and months at a site."""
    if not hit.any():
        return []
    lo, hi = {
        "development": (2010, 2021),
        "recent": (2022, 2026),
        "recent_new": (2022, 2026),
    }.get(period, (2010, 2026))
    n = hi - lo + 1
    weights = rng.multinomial(n, np.full(n, 1 / n), size=draws)
    estimators = {k: float(average_precision(v, hit)) for k, v in scores.items()}
    draws_by_model = {k: [] for k in scores}
    for start in range(0, draws, 125):
        w = weights[start : start + 125, year - lo]
        for name, values in scores.items():
            draws_by_model[name].append(average_precision(values, hit, w))
    aps = {k: np.concatenate(v) for k, v in draws_by_model.items()}
    out = []
    for a, b in [
        ("full", "gauge"),
        ("full", "radar"),
        ("full", "pressure"),
        ("full", "no_track"),
        ("full", "reverse"),
        ("full", "unordered"),
        ("full", "delay20"),
        ("pressure", "radar"),
    ]:
        diff = 100 * (aps[a] - aps[b])
        finite = diff[np.isfinite(diff)]
        bounds = (
            np.percentile(finite, [2.5, 97.5]) if len(finite) == draws else (None, None)
        )
        out.append(
            {
                "port": port,
                "period": period,
                "score": a,
                "reference": b,
                "diff_pp": round(100 * (estimators[a] - estimators[b]), 4),
                "valid": len(finite),
                "draws": draws,
                "low_pp": round(float(bounds[0]), 4) if bounds[0] is not None else "",
                "high_pp": round(float(bounds[1]), 4) if bounds[1] is not None else "",
            }
        )
    return out


def counts(mask, lead):
    n = int(mask.sum())
    leads = lead[mask & (lead > 0)]
    hits = len(leads)
    long = int((leads >= 60).sum())
    return {
        "flags": n,
        "hits": hits,
        "long": long,
        "false": n - hits,
        "precision_pct": pct(hits, n),
        "median_min": float(np.median(leads)) if hits else "",
    }


def evaluate(rows, exposure, scores, fits):
    ranks = []
    cuts = []
    tiers = []
    pairs = []
    rng = np.random.default_rng(84731)
    years = np.array([q["year"] for q in rows])
    large = np.array([q["range_cm"] >= 30 for q in rows])
    lead = np.array([int(q["lead"] or 0) for q in rows])
    assert not np.any((lead > 0) & large)
    two = np.array([bool(q["depth"]) or q["two_hour_cm"] >= 10 for q in rows])
    for port in ("Ludington", "Holland"):
        for period in PERIODS:
            use = np.array([q["port"] == port and block(q, period) for q in rows])
            subset = [q for q in exposure if q["port"] == port and block(q, period)]
            hours = sum(q["hours"] for q in subset)
            swings = sum(q["swings"] for q in subset)
            base = counts(use, lead)
            assert sum(q["regional"] for q in subset) == base["flags"]
            fixed = {
                "port": port,
                "period": period,
                "hours": hours,
                "swings": swings,
                "ref_hits": base["hits"],
                "ref_long": base["long"],
                "ref_false": base["false"],
            }
            rank = use & ~large
            proposals = {"regional": use, "two_hour": use & two}
            for name, values in scores.items():
                m = fits[name]
                level = tier(m, values, large)
                proposals[name] = use & (large | (values >= m.cut))
                hi = counts(use & (level == "high"), lead)
                ap = (
                    average_precision(values[rank], lead[rank] > 0)
                    if (lead[rank] > 0).any()
                    else np.nan
                )
                ranks.append(
                    dict(
                        **fixed,
                        model=name,
                        rankable=int(rank.sum()),
                        separate=int((use & large).sum()),
                        base_pct=pct(base["hits"], int(rank.sum())),
                        ap_pct=round(100 * float(ap), 4) if np.isfinite(ap) else "",
                        high_flags=hi["flags"],
                        high_pct=pct(hi["flags"], int(rank.sum())),
                        high_hits=hi["hits"],
                        high_long=hi["long"],
                        high_precision=hi["precision_pct"],
                        high_recall=pct(hi["hits"], base["hits"]),
                    )
                )
                for label in ("high", "medium", "low", "separate"):
                    tiers.append(
                        dict(
                            port=port,
                            period=period,
                            model=name,
                            tier=label,
                            **counts(use & (level == label), lead),
                        )
                    )
            for name, mask in proposals.items():
                c = counts(mask, lead)
                saved = base["false"] - c["false"]
                goals = (
                    10 * c["hits"] >= 9 * base["hits"]
                    and 10 * c["long"] >= 9 * base["long"]
                )
                cuts.append(
                    dict(
                        **fixed,
                        model=name,
                        **c,
                        saved=saved,
                        cut_pct=pct(saved, base["false"]),
                        lost=base["hits"] - c["hits"],
                        lost_long=base["long"] - c["long"],
                        passed=int(saved > 0 and goals)
                        if base["long"] and name != "regional"
                        else "",
                    )
                )
            if period in ("recent", "new", "without_2018", "summers"):
                pairs.extend(
                    paired(
                        {k: v[rank] for k, v in scores.items()},
                        lead[rank] > 0,
                        years[rank],
                        period,
                        port,
                        rng,
                    )
                )
    return ranks, tiers, cuts, pairs
