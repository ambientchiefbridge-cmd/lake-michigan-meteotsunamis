"""Test the information added by the short mode and observed local oscillations."""

from collections import defaultdict
from math import comb

import numpy as np

from study.cohort import read, save
from study.harbor import harmonic

from . import amplification as amp
from . import amplification_test as test
from . import lake, response_data, returns_veto, upstream, wavefield_decay
from . import trajectory_test as base
from . import wavefield_test as study
from .response import key, main_schedule
from .trajectory_labels import block
from .upstream_watches import minute

POLICIES = (
    "agree_common",
    "agree_slopes",
    "measured",
    "timed_measured",
    "agree_measured",
)
PAIRS = (
    ("agree_common", "agree_expanded"),
    ("agree_slopes", "agree_interactions"),
    ("agree_common", "agree_measured"),
)


def measure(x, short, original):
    """Short period, original period and short-amplitude change at issue."""
    a = harmonic(x, short)[1]
    b = harmonic(x, original)[1]
    start = harmonic(x[:, :16], short)[1]
    end = harmonic(x[:, 15:], short)[1]
    return np.column_stack((np.log1p(a), np.log1p(b), np.log1p(end) - np.log1p(start)))


def histories(rows):
    series = []
    for r in rows:
        p, y, m = block(key(r))
        i = (minute(r["issue"]) - upstream.origin(y, m)) // 6
        assert i >= 31
        w = response_data.levels(p, y, m)[i - 31 : i]
        assert len(w) == 31 and np.isfinite(w).all()
        series.append(100 * (w - w[0]))
    return np.array(series)


def forecast(rows):
    available = histories(rows)
    chosen = {
        (r["omit"], r["port"]): int(r["bin"])
        for r in read("amplification_short_periods.csv")
        if r["selected"] == "1"
    }
    periods = {r["port"]: int(r["bin"]) for r in read("energy_sites.csv")}
    history, sites = amp.design(rows)
    years = np.array([r["year"] for r in rows])
    ports = np.array([r["port"] for r in rows])
    eligible = np.array(
        [
            main_schedule(r)
            and bool(r["complete"])
            and r["delay"] == 10
            and bool(int(r["fade"]))
            for r in rows
        ]
    )
    protected = np.array([main_schedule(r) and bool(r["protected"]) for r in rows])
    limits = []
    for omit, training, cal, use in amp.split(years):
        train = eligible & np.isin(years, training)
        guard = protected & np.isin(years, cal)
        assert not np.any(use & (train | guard))
        label = str(omit or "recent_archive")
        extra = np.zeros((len(rows), 3))
        for p in lake.PORTS:
            sel = ports == p
            # Short bins are cycles in 360 min. harmonic() uses 720 min.
            extra[sel] = measure(available[sel], 2 * chosen[label, p], periods[p])
        for horizon, obs in zip(
            amp.HORIZONS, ("early_cm", "max_observed_cm"), strict=True
        ):
            y = np.array([float(r[obs]) for r in rows])
            primary = np.array(
                [[r["osc_" + horizon], r["cell_" + horizon]] for r in rows]
            )
            fitted, _ = amp.fit(
                train, y, primary, np.column_stack((history, extra)), sites
            )
            scores = fitted[:, amp.MODELS.index("common")]
            if horizon == "full":
                floor = scores[guard].min()
                limits.append(
                    {
                        "omit": label,
                        "fit_n": int(train.sum()),
                        "protected": int(guard.sum()),
                        "floor": float(floor),
                    }
                )
            for i in np.flatnonzero(use):
                r = rows[i]
                r["measured_" + horizon] = float(scores[i])
                if horizon == "full":
                    r["measured"] = int(int(r["fade"]) and scores[i] >= floor)
                    r["short_cm"], r["original_cm"] = np.expm1(extra[i, :2]).round(5)
                    r["shift"] = round(float(extra[i, 2]), 6)
    save("amplification_controls_limits.csv", limits)


def conditional(group, mode):
    """Preserve each earliest issue among later associations, even with a backup."""
    origins = {}
    for r in group:
        if r["class"] == "late":
            k = r["port"], minute(r["issue"]) + r["late_min"]
            origins[k] = min(origins.get(k, r["issue"]), r["issue"])
    earliest = {(p, t) for (p, _), t in origins.items()}
    strata = defaultdict(list)
    for r in group:
        if not r["timed_history"]:
            band = sum(r["prior_cm"] >= t for t in (17, 30, 50))
            strata[r["port"], r["year"], band].append(r)
        else:
            assert r[mode]
    chance = joint = 1.0
    count = choices = total = actual = late = 0
    for a in strata.values():
        n = len(a)
        k = sum(not r[mode] for r in a)
        count += n
        total += k
        if 0 < k < n:
            choices += n
        hit = sum(bool(r["start"]) for r in a)

        def early(r):
            return (r["port"], r["issue"]) in earliest

        risk = sum(bool(r["start"]) or early(r) for r in a)
        actual += sum(bool(r["start"]) and not r[mode] for r in a)
        late += sum(early(r) and not r[mode] for r in a)
        chance *= comb(n - hit, k) / comb(n, k)
        joint *= comb(n - risk, k) / comb(n, k)
    return {
        "mode": mode,
        "pool": count,
        "variable": choices,
        "removed": total,
        "on_time_harm": actual,
        "late_harm": late,
        "chance_standard": round(chance, 8),
        "chance_both": round(joint, 8),
    }


def run():
    rows = [r for old in (False, True) for r in base.inputs(old)]
    amp.predict(rows)
    wavefield_decay.prepare(rows)
    forecast(rows)
    routes = {r["port"]: r for r in read("returns_paths.csv")}
    test.decisions(
        rows, retain=("measured", "short_cm", "original_cm", "shift", "fade")
    )
    dropped, errors, stats, harbors = [], [], [], []
    for old, years, _ in study.ERAS:
        prefix = old.replace("wavefield", "amplification")
        group = [r for r in rows if r["year"] in years]
        short = read(prefix + "_short_messages.csv")
        for r, s in zip(group, short, strict=True):
            assert (key(r), r["rule"]) == (key(s), s["rule"])
            returns_veto.apply(r, routes[r["port"]], {"measured": r["measured"]})
            for a in ("common", "slopes", "measured"):
                r["agree_" + a] = max(r["history"], r["timed_" + a])
            for a in ("expanded", "interactions"):
                r["agree_" + a] = int(s["agree_" + a])
        study.score_warnings(prefix + "_controls", years, group, POLICIES)
        for d in (10, 20):
            head = {"period": f"{years.start}-{years.stop - 1}", "delay": d}
            for rule, selector in (
                ("primary", main_schedule),
                ("plain", lambda r: r["rule"] == "gauge17"),
            ):
                selected = [
                    r
                    for r in group
                    if r["delay"] == d and r["original"] and selector(r)
                ]
                for name in (
                    "agree_common",
                    "agree_slopes",
                    "agree_expanded",
                    "agree_interactions",
                    "agree_measured",
                ):
                    stats.append({**head, "rule": rule, **conditional(selected, name)})
                for first, second in PAIRS:
                    for r in selected:
                        if r[first] != r[second]:
                            dropped.append(
                                {
                                    **head,
                                    "rule": rule,
                                    "before": first,
                                    "after": second,
                                    "port": r["port"],
                                    "issue": r["issue"],
                                    "restored": r[second],
                                    "class": r["class"],
                                }
                            )
                if rule == "plain":
                    continue
                for scope in ("all", *sorted({r["port"] for r in selected})):
                    part = [r for r in selected if scope == "all" or r["port"] == scope]
                    clean = [r for r in part if r["complete"]]
                    if clean:
                        errors.extend(
                            {**head, **r}
                            for r in test.metrics(
                                clean,
                                scope,
                                models=("common", "measured"),
                                comparisons={"measured": "common"},
                            )
                        )
                    if scope != "all":
                        harbors.extend(
                            {**head, "port": scope, **r}
                            for r in study.prior.audit(part, d, rule, POLICIES)
                            if r["sample"] == "all"
                        )
    save("amplification_controls_harbors.csv", harbors)
    save("amplification_controls_errors.csv", errors)
    save("amplification_controls_conditional.csv", stats)
    save("amplification_controls_differences.csv", dropped)


if __name__ == "__main__":
    run()
