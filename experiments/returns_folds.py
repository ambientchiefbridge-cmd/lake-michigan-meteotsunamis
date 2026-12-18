"""Held-year stress test of the new scores conditional on archived pressure screens."""

from collections import defaultdict
from math import comb

import numpy as np

from study.cohort import read, save

from . import nowcast_test, upstream_rank
from . import returns_test as model
from . import returns_veto as veto
from .response import main_schedule

YEARS = range(2010, 2022)
NAMES = ("path", "RCS")
POLICIES = (*NAMES, *(f"{w}_{s}" for s in NAMES for w in veto.WINDOWS))


def folds(rows, *, names=NAMES, transform=model.features, models=model.MODELS):
    features = [transform(r) for r in rows]
    years = np.array([r["year"] for r in rows])
    fit_ok = np.array([r["delay"] == 10 and bool(r["complete"]) for r in rows])
    protect = np.array([bool(r["protected"]) for r in rows])
    y = np.array([bool(r["any_large"]) for r in rows])
    assert all(main_schedule(r) and r["rule"] == "gauge17" for r in rows)
    for name in names:
        x = np.array([[f[k] for k in models[name]] for f in features])
        for omit in YEARS:
            other = [yr for yr in YEARS if yr != omit]
            training = np.isin(years, other[:-3]) & fit_ok
            calibration = np.isin(years, other[-3:]) & protect
            held = years == omit
            assert not np.any(held & (training | calibration))
            scores = upstream_rank.fit(x, training, y)[3].round(9)
            floor = float(scores[calibration].min())
            for i in np.flatnonzero(held):
                r = rows[i]
                r[name + "_score"] = float(scores[i])
                r[name] = int(int(r["fade"]) and scores[i] >= floor)
            yield {
                "mode": name,
                "omit": omit,
                "fit_years": " ".join(map(str, other[:-3])),
                "cal_years": " ".join(map(str, other[-3:])),
                "fit_n": int(training.sum()),
                "protected_cal": int(calibration.sum()),
                "cutoff": floor,
                "held_n": int(held.sum()),
            }


def conditional(rows, names, period):
    """Exact random thinning given each model's own proposals and active strata."""
    for d in (10, 20):
        for schedule, mask in (
            ("primary", main_schedule),
            ("plain", lambda r: r["rule"] == "gauge17"),
        ):
            group = [r for r in rows if r["delay"] == d and r["original"] and mask(r)]
            for name in names:
                eligible = [r for r in group if not r[name]]
                strata = defaultdict(list)
                for r in eligible:
                    band = sum(r["prior_cm"] >= x for x in (17, 30, 50))
                    strata[r["year"], r["port"], band].append(r)
                for w in veto.WINDOWS:
                    mode = f"{w}_{name}"
                    keep, safe, quiet, expected, mobile = 1.0, 1.0, np.ones(1), 0.0, 0
                    for part in strata.values():
                        n = len(part)
                        removed = sum(not r[mode] for r in part)
                        h = sum(bool(r["start"]) for r in part)
                        risk = sum(
                            bool(r["protected"] or not r["complete"]) for r in part
                        )
                        q = sum(r["class"] == "quiet" for r in part)
                        denom = comb(n, removed)
                        keep *= comb(n - h, removed) / denom
                        safe *= comb(n - risk, removed) / denom
                        if 0 < removed < n:
                            mobile += n
                        expected += q * removed / n
                        mass = [
                            comb(q, i) * comb(n - q, removed - i) / denom
                            for i in range(removed + 1)
                        ]
                        quiet = np.convolve(quiet, mass)
                    assert abs(sum(quiet) - 1) < 1e-8
                    selected = [r for r in eligible if not r[mode]]
                    k = sum(r["class"] == "quiet" for r in selected)
                    yield {
                        "period": period,
                        "delay": d,
                        "rule": schedule,
                        "mode": mode,
                        "proposals": len(eligible),
                        "variable_pool": mobile,
                        "removed": len(selected),
                        "lead_harm": sum(bool(r["start"]) for r in selected),
                        "protected_or_gap": sum(
                            bool(r["protected"] or not r["complete"]) for r in selected
                        ),
                        "chance_preserve": round(keep, 8),
                        "chance_clear": round(safe, 8),
                        "quiet": k,
                        "expected_quiet": round(expected, 6),
                        "quiet_as_many": round(float(quiet[k:].sum()), 8),
                    }


def previous(prefix):
    def index(r):
        return r["port"], r["delay"], r["issue"], r["rule"]

    scores = defaultdict(dict)
    for suffix in ("", "_quiet"):
        for r in read(prefix + suffix + "_messages.csv"):
            scores[index(r)].update({n: int(r[n]) for n in veto.SCORES if n in r})
    for r in read(prefix + "_veto_messages.csv"):
        r.update(scores.pop(index(r)))
        for k in ("delay", "year", "complete", "protected", "original", *veto.POLICIES):
            r[k] = int(r[k])
        r["prior_cm"] = float(r["prior_cm"])
        yield r
    assert not scores


def run():
    rows = [r for r in model.inputs() if r["year"] in YEARS]
    save("returns_folds_limits.csv", list(folds(rows)))
    routes = {r["port"]: r for r in read("returns_paths.csv")}
    for r in rows:
        veto.apply(r, routes[r["port"]], {s: r[s] for s in NAMES})
    nowcast_test.warnings(rows, ("original", *POLICIES), "returns_folds", YEARS)
    audit, events = [], []
    reference = model.starts()
    for d in (10, 20):
        use = [r for r in rows if r["delay"] == d and r["original"]]
        audit.extend(model.audit(use, d, "primary", POLICIES))
        events.extend(model.base.associations(use, d, reference, POLICIES))
    save("returns_folds_audit.csv", audit)
    save("returns_folds_events.csv", events)
    comparison = list(conditional(rows, NAMES, "2010-21"))
    for prefix, period in (("returns", "2022-26"), ("returns_archive", "2000-09")):
        comparison.extend(conditional(list(previous(prefix)), veto.SCORES, period))
    save("returns_conditional.csv", comparison)


if __name__ == "__main__":
    run()
