"""Keep the previous exposure and forecast floors fixed across model contrasts."""

from collections import defaultdict

import numpy as np

from study.cohort import read, save

from . import nowcast_test, returns_folds, returns_veto, wavefield
from . import returns_test as prior
from . import trajectory_test as base
from .response import key, main_schedule

MODELS = {
    "RCS": prior.MODELS["RCS"],
    "activity": (*prior.MODELS["RCS"], *wavefield.ACTIVITY),
}
for name in wavefield.CORRECTIONS:
    MODELS[name] = (
        *MODELS["activity"],
        *(
            f"{name}_{field}_{side}"
            for field in ("free", "mix")
            for side in ("early", "late")
        ),
    )
POLICIES = (*MODELS, *("timed_" + s for s in MODELS))
ERAS = (
    ("wavefield", range(2022, 2027), "returns"),
    ("wavefield_archive", range(2000, 2010), "returns_archive"),
    ("wavefield_folds", range(2010, 2022), "returns_folds"),
)


def features(r):
    return {
        **prior.features(r),
        **{
            c: np.log1p(float(r[c]))
            for cols in MODELS.values()
            for c in cols[len(MODELS["RCS"]) :]
        },
    }


def inputs():
    more = {key(r): r for r in read("wavefield_features.csv")}
    for r in prior.inputs():
        r.update(
            {
                k: v
                for k, v in more[key(r)].items()
                if k not in ("port", "delay", "issue")
            }
        )
        yield r


def interval(rows, values):
    if rows[0]["year"] not in returns_folds.YEARS:
        return base.interval(rows, values)
    years = 12
    i = [years * (int(r["issue"][5:7]) - 3) + r["year"] - 2010 for r in rows]
    n = np.bincount(i, minlength=9 * years)
    total = np.bincount(i, weights=values, minlength=9 * years)
    draw = nowcast_test.samples(years)
    count = n[draw].sum(axis=1)
    valid = count > 0
    a, b = np.quantile(total[draw].sum(axis=1)[valid] / count[valid], [0.025, 0.975])
    return {
        "blocks": int((n > 0).sum()),
        "draws": int(valid.sum()),
        "low": round(float(a), 8),
        "high": round(float(b), 8),
    }


def evaluate(prefix, years, previous, group):
    original = {(key(r), r["rule"]): r for r in read(previous + "_messages.csv")}
    timed = {
        (key(r), r["rule"]): r
        for r in read(
            previous
            + ("_messages.csv" if previous == "returns_folds" else "_veto_messages.csv")
        )
    }
    routes = {r["port"]: r for r in read("returns_paths.csv")}
    for r in group:
        k = (key(r), r["rule"])
        for s in MODELS:
            r[s] *= int(r["fade"])
        returns_veto.apply(r, routes[r["port"]], {s: r[s] for s in MODELS})
        # Keep only the fixed travel-time check.
        for s in MODELS:
            del r["recent_" + s]
        assert r["RCS_score"] == float(original[k]["RCS_score"])
        assert r["RCS"] == int(original.pop(k)["RCS"])
        assert r["timed_RCS"] == int(timed.pop(k)["timed_RCS"])
    assert not original and not timed
    score_warnings(prefix, years, group, POLICIES, skill=True)


def score_warnings(prefix, years, group, policies, *, skill=False):
    nowcast_test.warnings(group, ("original", *policies), prefix, years)
    reference = prior.starts()
    out = defaultdict(list)
    for d in (10, 20):
        for rule, selector in (
            ("primary", main_schedule),
            ("plain", lambda r: r["rule"] == "gauge17"),
        ):
            use = [
                r for r in group if r["delay"] == d and r["original"] and selector(r)
            ]
            out["audit"].extend(prior.audit(use, d, rule, policies))
            if rule == "primary":
                out["events"].extend(base.associations(use, d, reference, policies))
            if rule == "primary" and skill:
                out["skill"].extend(
                    prior.skill(
                        use, d, models=MODELS, baseline="RCS", interval=interval
                    )
                )
    for label, records in out.items():
        save(f"{prefix}_{label}.csv", records)


def run():
    rows = list(inputs())
    save(
        "wavefield_models.csv", list(base.fit(rows, transform=features, models=MODELS))
    )
    held = [r for r in rows if r["year"] in returns_folds.YEARS]
    save(
        "wavefield_folds_limits.csv",
        list(
            returns_folds.folds(
                held, names=tuple(MODELS), transform=features, models=MODELS
            )
        ),
    )
    for prefix, years, previous in ERAS:
        evaluate(prefix, years, previous, [r for r in rows if r["year"] in years])


if __name__ == "__main__":
    run()
