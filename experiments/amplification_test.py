"""Forecast scoring and exact lead audits on the earlier study clocks."""

import numpy as np

from study.cohort import read, save

from . import amplification as amp
from . import energy_local, response_report, returns_veto, wavefield_decay
from . import trajectory_test as base
from . import wavefield_test as wf
from .response import key, main_schedule

POLICIES = (*amp.MODELS, *("timed_" + s for s in amp.MODELS))
COMPARISONS = {"site": "pooled", "slopes": "common", "common": "history", "cell": "osc"}


def compare(rows, delta):
    _, i = np.unique([r["issue"][:7] for r in rows], return_inverse=True)
    blocks = np.bincount(i, weights=delta)
    signs = 2 * np.random.default_rng(9087068).integers(0, 2, (10000, len(blocks))) - 1
    tail = (1 + int(np.sum(signs @ blocks >= blocks.sum() - 1e-9))) / 10001
    return {**wf.interval(rows, delta), "sign_tail": round(tail, 7)}


def scores(rows, scope, sample, year, *, models=amp.MODELS, comparisons=COMPARISONS):
    ports = np.array([r["port"] for r in rows])
    for horizon, label in zip(
        amp.HORIZONS, ("early_cm", "max_observed_cm"), strict=True
    ):
        y = np.array([float(r[label]) for r in rows])
        large = y >= 30
        losses = {}
        for name in models:
            s = np.array([r[name + "_" + horizon] for r in rows])
            err = s - y
            losses[name] = abs(err)
            auc = response_report.performance(large, s)
            pairs, within = energy_local.local_auc(large, s, ports)
            more = {}
            if name in comparisons:
                ref = comparisons[name]
                delta = losses[ref] - losses[name]
                more = {"comparator": ref, "mae_gain": round(float(delta.mean()), 7)}
                if sample == "all" and scope in ("all", "Kewaunee"):
                    more.update(compare(rows, delta))
            yield {
                "scope": scope,
                "sample": sample,
                "year": year,
                "horizon": horizon,
                "model": name,
                "n": len(rows),
                "large": int(large.sum()),
                "actual": round(float(y.mean()), 6),
                "forecast": round(float(s.mean()), 6),
                "bias": round(float(err.mean()), 6),
                "mae": round(float(abs(err).mean()), 6),
                "rmse": round(float(np.sqrt((err**2).mean())), 6),
                "large_mae": round(float(abs(err[large]).mean()), 6)
                if large.any()
                else "",
                "auc": auc["auc"],
                "average_precision": auc["average_precision"],
                "pairs": pairs,
                "local_auc": within,
                **more,
            }


def metrics(rows, scope, **kwargs):
    if scope in ("all", "Kewaunee"):
        for kind, year, part in response_report.subsets(rows, annual=True):
            if part:
                yield from scores(part, scope, kind, year, **kwargs)
    else:
        yield from scores(rows, scope, "all", "", **kwargs)
    first = [r for r in rows if r["first_retained"]]
    if first:
        yield from scores(first, scope, "first", "", **kwargs)


def spectral(curves, w, labels=("osc", "cell")):
    points = np.concatenate((curves, w[:, None, :]), axis=1)
    band = amp.power(points)
    delta = points[:, :, 5:] - points[:, :, :-5]
    for j, label in enumerate((*labels, "observed")):
        err = delta[:, j] - delta[:, -1]
        yield {
            "signal": label,
            "n": len(curves),
            "short_power": round(float(band[:, j, 0].mean()), 6),
            "long_power": round(float(band[:, j, 1].mean()), 6),
            "early_signed_rmse": round(float(np.sqrt((err[:, :10] ** 2).mean())), 6),
            "full_signed_rmse": round(float(np.sqrt((err**2).mean())), 6),
        }


def decisions(rows, *, retain=()):
    routes = {r["port"]: r for r in read("returns_paths.csv")}
    for r in rows:
        returns_veto.apply(r, routes[r["port"]], {s: r[s] for s in amp.MODELS})
        for s in amp.MODELS:
            del r["recent_" + s]
        for c in list(r):
            if c not in (
                "port",
                "rule",
                "delay",
                "year",
                "issue",
                "outcome",
                "start",
                "lead",
                "prior_cm",
                "large",
                "class",
                "complete",
                "any_large",
                "protected",
                "late_min",
                "original",
                "first_retained",
                "opposite",
                "timed_opposite_cm",
                "early_cm",
                "max_observed_cm",
                *retain,
                *POLICIES,
            ) and not c.endswith(("_early", "_full")):
                del r[c]


def run():
    rows = [r for old in (False, True) for r in base.inputs(old)]
    amp.predict(rows)
    _, w = wavefield_decay.prepare(rows)
    index = {key(r): i for i, r in enumerate(read("amplification_receivers.csv"))}
    with np.load(amp.PATH) as z:
        curves = z["paths"][[index[key(r)] for r in rows]]
    decisions(rows)
    periods = np.array([r["year"] for r in rows])
    ports = np.array([r["port"] for r in rows])
    delay = np.array([r["delay"] for r in rows])
    valid = np.isfinite(w).all(axis=1)
    assert np.array_equal(
        valid,
        [bool(r["original"] and main_schedule(r) and r["complete"]) for r in rows],
    )
    labels = np.array(
        [[float(r[k]) for k in ("early_cm", "max_observed_cm")] for r in rows]
    )
    np.testing.assert_allclose(amp.peaks(w[valid]), labels[valid], atol=1e-6)
    summary, spectra, harbor = [], [], []
    for previous, years, _ in wf.ERAS:
        prefix = previous.replace("wavefield", "amplification")
        period = f"{years.start}-{years.stop - 1}"
        mask = np.isin(periods, years)
        group = [rows[i] for i in np.flatnonzero(mask)]
        wf.score_warnings(prefix, years, group, POLICIES)
        for d in (10, 20):
            selected = mask & valid & (delay == d)
            head = {"period": period, "delay": d}
            for scope in ("all", *sorted(set(ports[selected]))):
                a = selected if scope == "all" else selected & (ports == scope)
                part = [rows[i] for i in np.flatnonzero(a)]
                summary.extend({**head, **r} for r in metrics(part, scope))
                spectra.extend(
                    {**head, "scope": scope, **r} for r in spectral(curves[a], w[a])
                )
                if scope != "all":
                    used = [
                        r
                        for r in group
                        if r["port"] == scope
                        and r["delay"] == d
                        and r["original"]
                        and main_schedule(r)
                    ]
                    harbor.extend(
                        {**head, "port": scope, **r}
                        for r in wf.prior.audit(used, d, "primary", POLICIES)
                        if r["sample"] == "all"
                    )
    save("amplification_errors.csv", summary)
    save("amplification_power.csv", spectra)
    save("amplification_harbors.csv", harbor)


if __name__ == "__main__":
    run()
