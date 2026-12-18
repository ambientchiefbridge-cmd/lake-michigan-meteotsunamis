"""Fit horizon-specific responses without evaluating across a coefficient change."""

import numpy as np
from scipy.optimize import nnls

from study.cohort import read, save

from . import response_data, returns_folds, returns_veto, upstream, wavefield
from . import wavefield_test as study
from . import wavefield_verify as verify
from .response import key, main_schedule
from .trajectory_labels import block
from .upstream_watches import minute

NAMES = ("pressure", "local", "network", "unit_network", "remote_reversed")
MODELS = ("local", "network")
POLICIES = (*MODELS, "timed_local", "timed_network")


def split(years):
    pool = list(returns_folds.YEARS)
    for omit in (None, *pool):
        other = [y for y in pool if y != omit]
        use = ~np.isin(years, pool) if omit is None else years == omit
        yield omit, other[:-3], other[-3:], use


def fit(x, y):
    # Signed increments. Pressure, local free wave, then remote increment.
    a = x.reshape(-1, 3)
    b = y.ravel()
    w = np.zeros((len(NAMES), 3))
    for j in range(3):
        w[j, : j + 1] = nnls(a[:, : j + 1], b)[0]
    w[3] = 1
    w[-1] = w[2] * [1, 1, -1]
    return w.round(9)


def prepare(rows):
    ix = {key(r): i for i, r in enumerate(read("wavefield_features.csv"))}
    with np.load(wavefield.PATH) as z:
        paths = z["paths"][[ix[key(r)] for r in rows]]
    paths[:, 2] -= paths[:, 1]
    x = paths.transpose(0, 2, 1)
    w = np.full((len(rows), 60), np.nan)
    last = {}
    for i, r in sorted(enumerate(rows), key=lambda item: item[1]["issue"]):
        p, d, issue = key(r)
        first = False
        if main_schedule(r) and int(r["fade"]):
            at = minute(issue)
            first = (p, d) not in last or at - last[p, d] >= 360
            last[p, d] = at
            if r["complete"]:
                _, year, m = block(key(r))
                j = (at - upstream.origin(year, m) + 35) // 6
                observed = response_data.levels(p, year, m)[j : j + 60]
                assert np.isfinite(observed).all()
                w[i] = 100 * (observed - observed[0])
        r["first_retained"] = int(first)
    return x, w


def apply(x, w, coef, s):
    # Only x and the fitted coefficients enter the forecast. The observed
    # water w is held separately for errors and never determines a peak.
    forecast = x @ coef.T
    windows = np.lib.stride_tricks.sliding_window_view(forecast, 6, axis=1)[:, s]
    ranges = np.ptp(windows, axis=-1)
    actual = np.lib.stride_tricks.sliding_window_view(w, 6, axis=1)[:, s]
    span = np.ptp(actual, axis=-1)[:, :, None]
    errors = (windows[:, :, :, -1] - windows[:, :, :, 0]) - (
        actual[:, :, -1] - actual[:, :, 0]
    )[:, :, None]
    metrics = np.stack(
        [
            (errors**2).mean(axis=1),
            np.abs(ranges - span).mean(axis=1),
            ranges.mean(axis=1),
            np.broadcast_to(span.mean(axis=1), (len(w), len(NAMES))),
        ],
        axis=2,
    )
    return ranges.max(axis=1), metrics


def predict(rows, x, w):
    years = np.array([r["year"] for r in rows])
    eligible = np.isfinite(w).all(axis=1) & np.array([r["delay"] == 10 for r in rows])
    protected = np.array([main_schedule(r) and bool(r["protected"]) for r in rows])
    stats = {k: np.full((len(rows), len(NAMES), 4), np.nan) for k in verify.WINDOWS}
    limits = []
    dx = x[:, 5:] - x[:, :-5]
    dy = w[:, 5:] - w[:, :-5]
    assigned = np.zeros(len(rows), int)
    for omit, train, cal, use in split(years):
        fitting = eligible & np.isin(years, train)
        guard = protected & np.isin(years, cal)
        assert not np.any((fitting | guard) & use)
        assigned += use
        maxima = np.zeros((len(rows), len(NAMES)))
        detail = []
        for band, s in verify.WINDOWS.items():
            coef = fit(dx[fitting, s], dy[fitting, s])
            peak, metrics = apply(x, w, coef, s)
            maxima = np.maximum(maxima, peak)
            stats[band][use] = metrics[use]
            for name, v in zip(NAMES[:3], coef[:3], strict=True):
                detail.append(
                    {
                        "holdout": omit or "recent_archive",
                        "fit_years": " ".join(map(str, train)),
                        "cal_years": " ".join(map(str, cal)),
                        "fit_n": int(fitting.sum()),
                        "protected": int(guard.sum()),
                        "band": band,
                        "model": name,
                        "pressure": float(v[0]),
                        "local": float(v[1]),
                        "remote": float(v[2]),
                    }
                )
        maxima = maxima.round(6)
        floor = maxima[guard].min(axis=0)
        for row in detail:
            row["floor"] = (
                float(floor[NAMES.index(row["model"])])
                if row["model"] in MODELS
                else ""
            )
            limits.append(row)
        for i in np.flatnonzero(use):
            r = rows[i]
            for name in MODELS:
                j = NAMES.index(name)
                r[name + "_peak"] = float(maxima[i, j])
                r[name] = int(int(r["fade"]) and maxima[i, j] >= floor[j])
    assert np.all(assigned == 1)
    return limits, stats


def summarize(group, stats, span):
    for d in (10, 20):
        valid = np.array(
            [
                r["delay"] == d and main_schedule(r) and r["complete"] and r["original"]
                for r in group
            ],
            bool,
        )
        ports = np.array([r["port"] for r in group])
        first = np.array([bool(r["first_retained"]) for r in group])
        hits = np.array([bool(r["start"]) for r in group])
        masks = {
            "all": valid,
            "first": valid & first,
            "hit": valid & hits,
            "no_hit": valid & ~hits,
        }
        masks.update({p: (ports == p) & valid for p in sorted(set(ports[valid]))})
        for scope, mask in masks.items():
            rows = [group[i] for i in np.flatnonzero(mask)]
            for band, data in stats.items():
                values = data[mask]
                assert len(rows) > 0 and np.isfinite(values).all()
                for record in verify.summary(
                    rows, values, NAMES, detailed=scope in ("all", "first")
                ):
                    yield {
                        "period": span,
                        "delay": d,
                        "window": band,
                        "scope": scope,
                        **record,
                    }


def run():
    rows = list(study.inputs())
    x, w = prepare(rows)
    limits, stats = predict(rows, x, w)
    save("wavefield_decay_limits.csv", limits)
    routes = {r["port"]: r for r in read("returns_paths.csv")}
    for r in rows:
        returns_veto.apply(r, routes[r["port"]], {s: r[s] for s in MODELS})
        for s in MODELS:
            del r["recent_" + s]
        # These predictors and the issue-level paths are already published
        # separately. Keep the decision ledger compact.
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
                "gauges",
                "first_retained",
                "opposite",
                "timed_opposite_cm",
                "local_peak",
                "network_peak",
                *POLICIES,
            ):
                del r[c]
    records = []
    for prefix, years, _ in study.ERAS:
        mask = np.array([r["year"] in years for r in rows])
        group = [rows[i] for i in np.flatnonzero(mask)]
        study.score_warnings(prefix + "_decay", years, group, POLICIES)
        records.extend(
            summarize(
                group,
                {k: v[mask] for k, v in stats.items()},
                f"{years.start}-{years.stop - 1}",
            )
        )
    save("wavefield_decay_verification.csv", records)


if __name__ == "__main__":
    run()
