"""Evaluate locked models, with all thresholds fixed before the seasonal test."""

import numpy as np

from .cohort import save
from .priority import fit, load_models, tier
from .priority_features import inputs
from .priority_metrics import evaluate
from .priority_stability import audit


def verify_training(rows, models):
    # Scoring always uses the published coefficients. Refitting checks reproducibility.
    current = fit(rows)
    for name, m in models.items():
        ref = current[name]
        for field in ("means", "scales", "beta", "cut", "medium", "high"):
            np.testing.assert_allclose(
                getattr(m, field), getattr(ref, field), rtol=0, atol=2.0e-6
            )
    return current


def run():
    rows, events, coverage = inputs()
    fits = load_models()
    verify_training(rows, fits)
    audit(rows,fits["full"])
    scores = {k: m.apply(rows) for k, m in fits.items()}
    fits["delay20"] = fits["full"]
    scores["delay20"] = fits["full"].apply(rows, delayed=True)
    ranks, tiers, cuts, pairs = evaluate(rows, coverage, scores, fits)
    large = np.array([q["range_cm"] >= 30 for q in rows])
    levels = tier(fits["full"], scores["full"], large)
    index = {}
    for i, q in enumerate(rows):
        for k, values in scores.items():
            q["score_" + k] = "" if large[i] else float(values[i])
            q["keep_" + k] = int(large[i] or values[i] >= fits[k].cut)
        q["two_hour"] = int(bool(q["depth"]) or q["two_hour_cm"] >= 10)
        q["priority"] = str(levels[i])
        index[q["port"], q["utc"]] = q
    for q in events:
        flag = index.get((q["port"], q["utc"]))
        assert bool(flag) == bool(q["regional"])
        if flag:
            assert flag["event"] == 1 and flag["lead"] == q["lead"]
        q.update(
            priority=flag["priority"] if flag else "missed",
            full_keep=flag["keep_full"] if flag else 0,
            two_hour=flag["two_hour"] if flag else 0,
        )
    for name, table in [
        ("flags", rows),
        ("events", events),
        ("coverage", coverage),
        ("rank", ranks),
        ("tiers", tiers),
        ("cuts", cuts),
        ("paired", pairs),
    ]:
        save("priority_" + name + ".csv", table)
    print(
        "Scored",
        len(rows),
        "regional flags across",
        sum(q["hours"] for q in coverage),
        "eligible hours.",
    )


if __name__ == "__main__":
    run()
