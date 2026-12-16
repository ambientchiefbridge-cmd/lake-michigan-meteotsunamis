import math

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit

from .cohort import root, save
from .score import periods


def metrics(s):
    allx = np.zeros((len(s.h), 4))
    for y in sorted(set(s.y)):
        m = np.flatnonzero((s.y == y) & s.active)
        if not len(m):
            continue
        with np.load(root / "inputs" / f"{y}.npz") as inp:
            w = inp["w"]
        n = (s.h[m] - np.datetime64(f"{y}-05-01T00", "h").astype(int)) * 10
        vals = np.lib.stride_tricks.sliding_window_view(w, 31)[n - 31] * 100
        rg = np.ptp(np.lib.stride_tricks.sliding_window_view(vals, 6, axis=1), axis=2)
        l = rg.max(axis=1)
        assert np.allclose(l, s.mag[m] / 10)
        # Clipped indicator for recurrent, rather than isolated, excursions.
        allx[m] = np.column_stack(
            [
                l,
                rg[:, -6:].max(axis=1),
                np.sqrt(np.mean(np.diff(vals, axis=1) ** 2, axis=1)),
                np.mean(rg >= 15 - 1e-8, axis=1),
            ]
        )
    return allx


def fitting(x, y):
    mu = x.mean(axis=0)
    sd = np.maximum(x.std(axis=0), 1e-8)
    v = np.column_stack([np.ones(len(x)), (x - mu) / sd])

    def fun(b):
        z = v @ b
        return np.logaddexp(0, z).sum() - y @ z + 2 * np.sum(b[1:] ** 2), v.T @ (
            expit(z) - y
        ) + 4 * np.r_[0, b[1:]]

    sol = minimize(
        fun, np.zeros(v.shape[1]), jac=True, method="L-BFGS-B", options={"ftol": 1e-13}
    )
    assert sol.success

    def raw(a):
        return (a - mu) / sd @ sol.x[1:] + sol.x[0]

    return raw, mu, sd, sol.x


def estimate(s, preview=False):
    x = metrics(s)
    train = s.select("development") & s.active & (s.mag < 300)
    yy = s.event.astype(float)
    out = []
    coefs = []
    for label in ["water", "water_radar"]:
        inp = x if label == "water" else np.column_stack([x, s.strong, s.aim, s.match])
        features = [
            "max30_cm",
            "last_hour_max30_cm",
            "rms_change_cm",
            "fraction_active",
            "echo",
            "aim",
            "depth",
        ][: inp.shape[1]]
        pred, mu, sd, b = fitting(inp[train], yy[train])
        h = pred(inp)
        for f, a, d, k in zip(["intercept"] + features, np.r_[0, mu], np.r_[1, sd], b):
            coefs.append(dict(model=label, feature=f, mean=a, sd=d, coef=k))
        for pct in (90, 95, 97.5):
            scores = sorted(h[train & s.event], reverse=True)
            cutoff = scores[math.ceil(len(scores) * pct / 100) - 1]
            gate = s.active & (s.mag < 300) & (h >= cutoff)
            for name in periods:
                out.append(
                    dict(
                        model=label,
                        retention_target=pct,
                        cut_logit=round(cutoff, 6),
                        period=name,
                        **s.score(s.messages(gate, 1), name),
                    )
                )
    if not preview:
        save("exploratory.csv", out)
        save("coefficients.csv", coefs)
    return out
