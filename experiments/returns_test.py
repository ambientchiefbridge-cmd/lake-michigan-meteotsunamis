"""Compare issue-time mechanism features on fixed early and recent clocks."""

from collections import defaultdict
from itertools import combinations
from math import prod

import numpy as np

from study.cohort import read, save

from . import energy_local, nowcast_test
from . import response_report as report
from . import trajectory_test as base
from .response import key, main_schedule
from .returns_features import GROUPS

MODELS = {
    "".join(combo) or "path": (
        *base.MODELS["path_fit"],
        *(c for group in combo for c in GROUPS[group]),
    )
    for i in range(4)
    for combo in combinations(GROUPS, i)
}
POLICIES = (*MODELS, "unanimous")


def features(r):
    return {
        **base.features(r),
        **{c: np.log1p(float(r[c])) for block in GROUPS.values() for c in block},
    }


def decisions(rows):
    for r in rows:
        if 2010 <= r["year"] <= 2021:
            continue
        r["original"] = int(r["fade"])
        for name in MODELS:
            r[name] *= r["original"]
        r["unanimous"] = max(r[name] for name in MODELS)
        yield r


def audit(rows, delay, rule, policies=POLICIES):
    """Condition random removals on having survived the pressure screen."""
    events = list(base.associations(rows, delay, {}, policies))
    for sample, year, part in report.subsets(rows, annual=True):
        years = {r["year"] for r in part}
        late = [r for r in events if r["year"] in years]
        strata = defaultdict(list)
        for r in part:
            strata[r["year"], r["port"]].append(r)
        for name in policies:
            removed = [r for r in part if not r[name]]
            nulls = [report.null(g, name) for g in strata.values()]
            yield {
                "delay": delay,
                "rule": rule,
                "sample": sample,
                "year": year,
                "mode": name,
                "pool": len(part),
                "removed": len(removed),
                "saved": sum(r["outcome"] == "false" for r in removed),
                "on_time_harm": sum(bool(r["start"]) for r in removed),
                "late_messages": sum(r["class"] == "late" for r in removed),
                "late_events": len(late),
                "late_lost": sum(r[name] == 0 for r in late),
                "late_shorter": sum(0 < r[name] < r["earliest"] for r in late),
                "large_any": sum(r["any_large"] for r in removed),
                "other_crossings": sum(
                    r["class"] in ("repeat", "short") for r in removed
                ),
                "quiet": sum(r["class"] == "quiet" for r in removed),
                "intermediate": sum(r["class"] == "intermediate" for r in removed),
                "gap": sum(not r["complete"] for r in removed),
                "expected_harm": round(sum(x for x, _ in nulls), 6),
                "keep_chance": round(prod(x for _, x in nulls), 8),
            }


def skill(rows, d, *, models=MODELS, baseline="path", interval=base.interval):
    complete = [r for r in rows if r["complete"]]
    false = [r for r in complete if not r["start"]]
    for case, group in (("large", complete), ("late", false)):
        for sample, year, part in report.subsets(group, annual=True):
            y = np.array(
                [
                    bool(r["any_large"] if case == "large" else r["late_min"])
                    for r in part
                ]
            )
            ports = np.array([r["port"] for r in part])
            reference = np.array([r[baseline + "_score"] for r in part])
            for name in models:
                s = np.array([r[name + "_score"] for r in part])
                pairs, auc = energy_local.local_auc(y, s, ports)
                out = report.performance(y, s)
                if case == "late":
                    out["brier"] = ""
                elif sample == "all":
                    delta = (reference - y) ** 2 - (s - y) ** 2
                    out.update(
                        brier_gain=round(float(delta.mean()), 8),
                        **interval(part, delta),
                    )
                yield {
                    "delay": d,
                    "sample": sample,
                    "year": year,
                    "target": case,
                    "model": name,
                    **out,
                    "pairs": pairs,
                    "local_auc": auc,
                }


def inputs():
    extra = {key(r): r for r in read("returns_features.csv")}
    return [
        {
            **r,
            **{
                k: v
                for k, v in extra[key(r)].items()
                if k not in ("delay", "port", "issue")
            },
        }
        for archive in (False, True)
        for r in base.inputs(archive)
    ]


def starts():
    return {
        (r["port"], int(r["delay"]), r["start"]): int(r["fade"])
        for r in read("evolution_leads.csv")
        if main_schedule(r)
    }


def run():
    rows = inputs()
    reference = starts()
    save("returns_models.csv", list(base.fit(rows, transform=features, models=MODELS)))
    messages = list(decisions(rows))
    for prefix, period, prior in (
        ("returns", range(2022, 2027), "trajectory"),
        ("returns_archive", range(2000, 2010), "trajectory_archive"),
    ):
        group = [r for r in messages if r["year"] in period]
        existing = {
            key(r): float(r["path_fit_score"]) for r in read(prior + "_messages.csv")
        }
        assert all(r["path_score"] == existing[key(r)] for r in group)
        nowcast_test.warnings(group, ("original", *POLICIES), prefix, period)
        output = defaultdict(list)
        for delay in (10, 20):
            for rule, selector in (
                ("primary", main_schedule),
                ("plain", lambda r: r["rule"] == "gauge17"),
            ):
                use = [
                    r
                    for r in group
                    if r["delay"] == delay and r["original"] and selector(r)
                ]
                output["audit"].extend(audit(use, delay, rule))
                if rule == "primary":
                    output["skill"].extend(skill(use, delay))
                    output["events"].extend(
                        base.associations(use, delay, reference, POLICIES)
                    )
        for label, records in output.items():
            save(f"{prefix}_{label}.csv", records)


if __name__ == "__main__":
    run()
