"""Two nonquiet scores and four conservative floors, fixed in returns-quiet-plan."""

import numpy as np

from study.cohort import read, save

from . import nowcast_test, upstream_rank
from . import returns_test as model
from .response import key, main_schedule

SETS = ("path", "RCS")
POLICIES = tuple(
    f"{target}_{name}"
    for target in ("motion", "guard_motion", "guard_large")
    for name in SETS
)


def fit(rows):
    x = [model.features(r) for r in rows]
    years = np.array([r["year"] for r in rows])
    primary = np.array([main_schedule(r) for r in rows])
    train = (
        (2010 <= years)
        & (years <= 2018)
        & primary
        & np.array([r["delay"] == 10 and bool(r["complete"]) for r in rows])
    )
    protected = primary & np.array([bool(r["protected"]) for r in rows])
    calibrate = (2019 <= years) & (years <= 2021) & primary
    for r in rows:
        r["original"] = int(r["fade"])
    limits = {r["model"]: float(r["cutoff"]) for r in read("returns_models.csv")}
    for name in SETS:
        columns = model.MODELS[name]
        matrix = np.array([[v[k] for k in columns] for v in x])
        for target in ("large", "motion"):
            label = f"{target}_{name}"
            y = np.array(
                [
                    bool(r["any_large"]) if target == "large" else r["class"] != "quiet"
                    for r in rows
                ]
            )
            scores = upstream_rank.fit(matrix, train, y)[3].round(9)
            floor = scores[calibrate & protected].min()
            if target == "large":
                assert floor == limits[name]
            folds = []
            for year in range(2010, 2019):
                mask = train & (years != year)
                check = protected & (years == year)
                held = upstream_rank.fit(matrix, mask, y)[3].round(9)
                folds.append(
                    {
                        "omit": year,
                        "train": int(mask.sum()),
                        "protected": int(check.sum()),
                        "minimum": float(held[check].min()),
                    }
                )
            guard = min(floor, min(f["minimum"] for f in folds))
            for f in folds:
                yield {
                    "model": label,
                    "fit_n": int(train.sum()),
                    "fit_yes": int(y[train].sum()),
                    "calibration": int(calibrate.sum()),
                    "protected_cal": int((calibrate & protected).sum()),
                    "standard": float(floor),
                    "guard": float(guard),
                    **f,
                }
            for r, s in zip(rows, scores, strict=True):
                r[label + "_score"] = float(s)
                if target == "motion":
                    r[label] = int(r["original"] and s >= floor)
                r["guard_" + label] = int(r["original"] and s >= guard)


def compare(rows, suffix, policies):
    reference = model.starts()
    for prefix, period in (
        ("returns", range(2022, 2027)),
        ("returns_archive", range(2000, 2010)),
    ):
        group = [r for r in rows if r["year"] in period]
        prefix += "_" + suffix
        nowcast_test.warnings(group, ("original", *policies), prefix, period)
        audit, events = [], []
        for d in (10, 20):
            for rule, selector in (
                ("primary", main_schedule),
                ("plain", lambda r: r["rule"] == "gauge17"),
            ):
                use = [
                    r
                    for r in group
                    if r["delay"] == d and r["original"] and selector(r)
                ]
                audit.extend(model.audit(use, d, rule, policies))
                if rule == "primary":
                    events.extend(model.base.associations(use, d, reference, policies))
        save(prefix + "_audit.csv", audit)
        save(prefix + "_events.csv", events)


def run():
    rows = model.inputs()
    save("returns_quiet_limits.csv", list(fit(rows)))
    previous = {
        key(r): r
        for p in ("returns", "returns_archive")
        for r in read(p + "_messages.csv")
    }
    for r in rows:
        if r["year"] < 2010 or r["year"] > 2021:
            for name in SETS:
                assert r[f"large_{name}_score"] == float(
                    previous[key(r)][name + "_score"]
                )
    compare(rows, "quiet", POLICIES)


if __name__ == "__main__":
    run()
