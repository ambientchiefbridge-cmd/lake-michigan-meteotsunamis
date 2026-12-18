"""One lake forecast, two receiver responses and training-only peak calibrations."""

from functools import lru_cache

import numpy as np

from study.cohort import read, root, save
from study.harbor import residual

from . import evolution as ev
from . import lake, response, response_data, trajectory, upstream
from . import trajectory_test as base
from . import wavefield as wf
from .response import key, main_schedule
from .trajectory_labels import block
from .upstream_watches import minute
from .wavefield_decay import split

PATH = root / "cache" / "amplification.npz"
MODELS = ("osc", "cell", "pooled", "site", "median", "history", "common", "slopes")
HORIZONS = ("early", "full")
SHRINK = 30


def receivers():
    """Keep all historical readings filtered. Change only the future receiver."""
    g = lake.lake("base")
    _, nodes, _ = lake.points(g)
    periods = {r["port"]: 720 / int(r["bin"]) for r in read("energy_sites.csv")}
    cov, cells = wf.covariance(
        g, nodes, [periods[p] for p in lake.PORTS], include_cells=True
    )
    weights = wf.operator(cov, receiver=cells)
    with np.load(trajectory.HISTORY) as z:
        shore = {k: z[k] for k in z.files}
    with np.load(trajectory.CELLS) as z:
        bare = {k: z[k] for k in z.files}

    @lru_cache(maxsize=96)
    def curves(speed, heading):
        return np.stack([shore[f"{p}_{speed}_{heading}"] for p in lake.PORTS])

    with np.load(wf.PATH) as z:
        paths = z["paths"]
    previous = {key(r): (i, r) for i, r in enumerate(read("wavefield_features.csv"))}
    tracks = [r for r in response_data.records("tracks") if key(r) in previous]
    for tr, profiles, _ in ev.tracks(tracks, ev.Mesh(g)):
        p, _, issue = k = key(tr)
        i, r = previous.pop(k)
        _, y, m = block(k)
        t = minute(issue) - upstream.origin(y, m)
        tag = f"{p}_{tr['speed_ms']}_{tr['north_deg']}"
        active, _, forecast = wf.reconstruct(
            weights,
            wf.gauges(y, m),
            t,
            curves(tr["speed_ms"], tr["north_deg"]),
            int(tr["sign"]) * profiles[3],
            tr,
            receiver_curve=bare[tag],
        )
        assert "|".join(lake.PORTS[a] for a in active) == r["stations"]
        osc = paths[i, 0] + paths[i, 2]
        raw = forecast[0] + forecast[2]
        assert abs(wf.spans(osc)[:10].max() - float(r["network_mix_early"])) < 1e-6
        assert abs(wf.spans(osc)[10:].max() - float(r["network_mix_late"])) < 1e-6
        yield k, np.stack([osc, raw]).round(7)
    assert not previous


def ranges(w):
    return np.ptp(np.lib.stride_tricks.sliding_window_view(w, 6, axis=-1), axis=-1)


def peaks(w):
    half = ranges(w)
    return np.stack([half[..., :10].max(axis=-1), half.max(axis=-1)], axis=-1)


def power(w):
    """Hann-windowed band powers in cm² over 60 six-minute readings."""
    assert w.shape[-1] == 60
    window = np.hanning(60)
    v = residual(w) * window
    ps = 2 * np.abs(np.fft.rfft(v)) ** 2 / (60 * (window @ window))
    return np.stack([ps[..., 8:21].sum(axis=-1), ps[..., 4:8].sum(axis=-1)], axis=-1)


def run():
    rows, paths = [], []
    for (p, d, issue), pair in receivers():
        values = peaks(pair)
        rows.append(
            {
                "port": p,
                "delay": d,
                "issue": issue,
                **{
                    f"{model}_{band}": round(float(values[i, j]), 6)
                    for i, model in enumerate(MODELS[:2])
                    for j, band in enumerate(HORIZONS)
                },
            }
        )
        paths.append(pair)
    save("amplification_receivers.csv", rows)
    np.savez(PATH, paths=np.array(paths))
    print("Checked receiver pairs", len(paths))


def design(rows):
    columns = (*response.WATER, "sin_month", "cos_month")
    x = np.array([[a[c] for c in columns] for a in map(base.features, rows)])
    sites = np.array([[r["port"] == p for p in lake.PORTS] for r in rows], float)
    assert np.all(sites.sum(axis=1) == 1)
    return x, sites


def standardize(x, train):
    sd = x[train].std(axis=0)
    return (x - x[train].mean(axis=0)) / np.where(sd > 1e-10, sd, 1)


def ridge(a, y, train, interactions=0):
    penalty = np.ones(a.shape[1])
    penalty[0] = 0
    if interactions:
        penalty[-interactions:] = SHRINK
    x = a[train]
    coef = np.linalg.solve(x.T @ x + np.diag(penalty), x.T @ np.log1p(y[train]))
    return np.expm1(a @ coef).clip(min=0), coef


def fit(train, y, preds, history, sites, *, extra=None):
    """Return forecasts for all rows using only explicitly selected training labels."""
    assert train.any() and np.isfinite(y[train]).all() and np.all(preds >= 0)
    osc, cell = preds.T
    count = sites[train].sum(axis=0)
    total = sites[train].T @ y[train]
    xsum = sites[train].T @ osc[train]
    ym = y[train].mean()
    xm = osc[train].mean()
    shared = ym / xm
    gain = (total + SHRINK * ym) / (xsum + SHRINK * xm)
    overall = np.median(y[train])
    med = np.array(
        [
            np.median(y[train & (s == 1)]) if n else overall
            for n, s in zip(count, sites.T, strict=True)
        ]
    )
    med = (count * med + SHRINK * overall) / (count + SHRINK)
    h = np.column_stack((np.ones(len(y)), standardize(history, train), sites))
    inputs = preds if extra is None else np.column_stack((preds, extra))
    z = standardize(np.log1p(inputs), train)
    common = np.column_stack((h, z))
    local = (sites[:, :, None] * z[:, None, :]).reshape(len(y), -1)
    a, _ = ridge(h, y, train)
    b, bc = ridge(common, y, train)
    c, cc = ridge(np.column_stack((common, local)), y, train, local.shape[1])
    width = z.shape[1]
    slopes = cc[common.shape[1] - width : common.shape[1]] + cc[
        common.shape[1] :
    ].reshape(-1, width)
    result = np.stack(
        [osc, cell, osc * shared, osc * (sites @ gain), sites @ med, a, b, c], axis=1
    )
    details = []
    for i, p in enumerate(lake.PORTS):
        details.append(
            {
                "port": p,
                "n": int(count[i]),
                "mean_obs": round(float(total[i] / count[i]), 6) if count[i] else "",
                "mean_osc": round(float(xsum[i] / count[i]), 6) if count[i] else "",
                "global_gain": round(float(shared), 7),
                "site_gain": round(float(gain[i]), 7),
                "median": round(float(med[i]), 6),
                "common_osc": round(float(bc[-width]), 7),
                "common_cell": round(float(bc[-width + 1]), 7),
                "local_osc": round(float(slopes[i, 0]), 7),
                "local_cell": round(float(slopes[i, 1]), 7),
            }
        )
    return result.round(6), details


def predict(rows):
    by_key = {key(r): r for r in read("amplification_receivers.csv")}
    x, sites = design(rows)
    years = np.array([r["year"] for r in rows])
    eligible = np.array(
        [
            main_schedule(r) and r["complete"] and int(r["fade"]) and r["delay"] == 10
            for r in rows
        ],
        bool,
    )
    protect = np.array([main_schedule(r) and bool(r["protected"]) for r in rows])
    assigned = np.zeros(len(rows), int)
    details, limits = [], []
    for omit, training, cal, use in split(years):
        train = eligible & np.isin(years, training)
        guard = protect & np.isin(years, cal)
        assert not np.any(use & (train | guard))
        assigned += use
        for band, obs in zip(HORIZONS, ("early_cm", "max_observed_cm"), strict=True):
            y = np.array([float(r[obs]) for r in rows])
            p = np.array(
                [
                    [float(by_key[key(r)][s + "_" + band]) for s in MODELS[:2]]
                    for r in rows
                ]
            )
            result, params = fit(train, y, p, x, sites)
            details.extend(
                {"omit": omit or "recent_archive", "horizon": band, **record}
                for record in params
            )
            floor = result[guard].min(axis=0)
            if band == "full":
                for j, name in enumerate(MODELS):
                    limits.append(
                        {
                            "omit": omit or "recent_archive",
                            "fit": " ".join(map(str, training)),
                            "calibrate": " ".join(map(str, cal)),
                            "train_n": int(train.sum()),
                            "protected_n": int(guard.sum()),
                            "model": name,
                            "floor": float(floor[j]),
                        }
                    )
            for i in np.flatnonzero(use):
                r = rows[i]
                for j, name in enumerate(MODELS):
                    r[f"{name}_{band}"] = float(result[i, j])
                    if band == "full":
                        r[name] = int(int(r["fade"]) and result[i, j] >= floor[j])
    assert np.all(assigned == 1)
    save("amplification_gain.csv", details)
    save("amplification_limits.csv", limits)


if __name__ == "__main__":
    run()
