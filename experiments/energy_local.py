"""Conditional test of whether modeled ranges improve air and water forecasts."""

from collections import defaultdict

import numpy as np
from scipy.stats import rankdata

from study.cohort import read, save

from . import energy_test, response, response_data
from . import response_report as report
from .lake import PORTS
from .response import key, main_schedule
from .upstream_rank import fit

ADDITIONS = ("coupled", "lake", "reverse", "swapped")
MODELS = ("common", *("plus_" + m for m in ADDITIONS))
BASE = (*response.AIR, *response.WATER, *PORTS, "sin_month", "cos_month")


def omission_masks(rows):
    for field, groups in (("year", range(2010, 2022)), ("port", PORTS)):
        values = np.array([r[field] for r in rows])
        for group in groups:
            yield group, values != group


def forecasts(
    rows, scores, messages, refits, masks, *, additions=ADDITIONS, models=MODELS
):
    if set(additions).intersection(BASE):
        raise ValueError("simulated inputs must have distinct names")
    train = np.array([2010 <= r["year"] <= 2021 and r["delay"] == 10 for r in rows])
    target = np.array([bool(r["large"]) for r in rows])
    _, protected = energy_test.calibration_set(messages)
    index = {key(r): i for i, r in enumerate(rows)}
    protect = np.array([index[key(m)] for m in protected])
    for r in rows:
        phase = 2 * np.pi * int(r["issue"][5:7]) / 12
        r.update({site: int(r["port"] == site) for site in PORTS})
        r.update(sin_month=np.sin(phase), cos_month=np.cos(phase))
        for mode in additions:
            r[mode] = np.log1p(float(scores[key(r)][mode]))
    for model in models:
        columns = BASE if model == "common" else (*BASE, model.removeprefix("plus_"))
        x = np.array([[r[column] for column in columns] for r in rows])
        means, sd, coef, p, _ = fit(x, train, target)
        for name, mu, scale, weight in zip(
            ("intercept", *columns), [0, *means], [1, *sd], coef, strict=True
        ):
            yield {
                "model": model,
                "variable": name,
                "mean": round(float(mu), 8),
                "scale": round(float(scale), 8),
                "weight": round(float(weight), 8),
                "train": int(train.sum()),
                "large": int(target[train].sum()),
            }
        for r, v in zip(rows, p, strict=True):
            r[model] = round(float(v), 9)
        full = np.array([r[model] for r in rows])
        votes = (full < full[protect].min()).astype(int)
        for group, include in masks:
            use = train & include
            _, _, _, prob, _ = fit(x, use, target)
            prob = np.array([round(float(v), 9) for v in prob])
            limit = prob[protect].min()
            votes += prob < limit
            refits.append(
                {
                    "model": model,
                    "omit": group,
                    "train": int(use.sum()),
                    "large": int(target[use].sum()),
                    "protected": len(protect),
                    "cutoff": float(limit),
                }
            )
        assert not votes[protect].any()
        for r, v in zip(rows, votes, strict=True):
            r["votes_" + model] = int(v)


def local_auc(y, s, sites):
    pairs, wins = 0, 0.0
    for site in np.unique(sites):
        part = sites == site
        hits = y[part]
        n = int(hits.sum())
        pairs += n * (len(hits) - n)
        wins += rankdata(s[part])[hits].sum() - n * (n + 1) / 2
    return pairs, round(float(wins / pairs), 6) if pairs else ""


def error_interval(rows, y, s, samples):
    """Paired Brier improvement. Draw month-year blocks across sites together."""
    cells = [5 * (int(r["issue"][5:7]) - 3) + r["year"] - 2022 for r in rows]
    n = np.bincount(cells, minlength=45)
    common = np.array([r["common"] for r in rows])
    gain = np.bincount(cells, weights=(y - common) ** 2 - (y - s) ** 2, minlength=45)
    counts = n[samples].sum(axis=1)
    ok = counts > 0
    lo, hi = np.quantile(gain[samples].sum(axis=1)[ok] / counts[ok], [0.025, 0.975])
    return {
        "blocks": int((n > 0).sum()),
        "draws": int(ok.sum()),
        "gain": round(float(gain.sum() / n.sum()), 8),
        "low": round(float(lo), 8),
        "high": round(float(hi), 8),
    }


def evaluate(rows, *, additions=ADDITIONS, models=MODELS):
    samples = (
        5 * np.arange(9)[None, :, None]
        + np.random.default_rng(9087077).integers(5, size=(10000, 9, 5))
    ).reshape(10000, 45)
    groups = defaultdict(list)
    for r in rows:
        if 2022 <= r["year"] <= 2026:
            groups[r["delay"], "all"].append(r)
            if r["survivor"]:
                groups[r["delay"], "survivor"].append(r)
    for (delay, name), part in sorted(groups.items()):
        for sample, year, use in report.subsets(part, annual=True):
            y = np.array([bool(r["large"]) for r in use])
            sites = np.array([r["port"] for r in use])
            for model in (*models, *additions):
                s = np.array([r[model] for r in use])
                pairs, within = local_auc(y, s, sites)
                stats = report.performance(y, s)
                if model in additions:
                    stats["mean_score"] = stats["brier"] = ""
                extra = (
                    error_interval(use, y, s, samples)
                    if model in models[1:] and sample == "all"
                    else {}
                )
                yield {
                    "delay": delay,
                    "set": name,
                    "model": model,
                    "sample": sample,
                    "year": year,
                    **stats,
                    "pairs": pairs,
                    "within_auc": within,
                    **extra,
                }


def run(*, source="energy", additions=ADDITIONS, scores=None):
    prefix = source + "_local"
    models = ("common", *("plus_" + m for m in additions))
    rows = list(response.inputs(response_data.records("tracks")).values())
    if scores is None:
        scores = {key(r): r for r in read(f"{source}_predictions.csv")}
    messages = read("coherence_messages.csv")
    survivors = {key(r) for r in messages if main_schedule(r) and r["crossing"] == "1"}
    for r in rows:
        r["survivor"] = int(key(r) in survivors)
    refits, masks = [], list(omission_masks(rows))
    save(
        f"{prefix}_models.csv",
        list(
            forecasts(
                rows,
                scores,
                messages,
                refits,
                masks,
                additions=additions,
                models=models,
            )
        ),
    )
    save(f"{prefix}_refits.csv", refits)
    fields = ("port", "delay", "issue", "survivor", "large", *models)
    save(f"{prefix}_predictions.csv", [{k: r[k] for k in fields} for r in rows])
    save(
        f"{prefix}_skill.csv", list(evaluate(rows, additions=additions, models=models))
    )
    energy_test.warnings(
        messages,
        {key(r): r for r in rows},
        conditional=models,
        fits=1 + len(masks),
        prefix=prefix,
    )


if __name__ == "__main__":
    run()
