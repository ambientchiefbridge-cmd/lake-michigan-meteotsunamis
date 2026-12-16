"""Past-only period estimates for the seasonal flag model. Units are cycles per 12 h."""

import numpy as np

from .cohort import read
from .harbor import harmonic, residual
from .priority_features import observations

COVARIATES = ("level_m", "prior_log_sd", "north", "east")
SHIFTS = {"level": (0,), "motion": (1,), "heading": (2, 3), "moving": (0, 1, 2, 3)}
VARIANTS = ("fixed", "center", *SHIFTS, "reverse")


def headings(outer=False):
    """Use only coherent motion projected toward the site, with an archived heading."""
    sources = (
        [("outer", None)]
        if outer
        else [
            ("", "Ludington"),
            ("earlier", "Ludington"),
            ("holland", "Holland"),
            ("early", None),
            ("season", None),
        ]
    )
    out = {}
    for source, port in sources:
        for row in read((source + "_" if source else "") + "weather.csv"):
            if row["aim"] == "1" and row["status"] == "ok" and row["heading"] != "":
                out[port or row["port"], row["utc"]] = float(row["heading"])
    return out


def histories(w, tick):
    """Two adjacent windows. The last observation is at issue minus six minutes."""
    if tick < 31 or tick > len(w):
        raise ValueError("Incomplete current window")
    current = w[tick - 31 : tick] * 100
    assert np.isfinite(current).all()
    prior = np.nan
    if tick >= 62:
        first = w[tick - 62 : tick - 31] * 100
        if np.isfinite(first).all():
            prior = np.log1p(residual(first).std())
    return current, prior


def arrays(rows, outer=False):
    lookup = headings(outer)
    x = np.empty((len(rows), 31))
    drivers = np.empty((len(rows), 4))
    for i, q in enumerate(rows):
        y, m = q["year"], q["month"]
        origin = 5 if 5 <= m <= 9 else m
        w = observations(q["port"], y, origin)[0]
        t0 = np.datetime64(f"{y}-{origin:02}-01T00", "h")
        tick = 10 * int((np.datetime64(q["utc"], "h") - t0).astype(int))
        x[i], prior = histories(w, tick)
        deg = lookup.get((q["port"], q["utc"]), np.nan)
        assert bool(int(q["aim"] or 0)) == np.isfinite(deg)
        angle = np.radians(deg)
        drivers[i] = [x[i].mean() / 100, prior, np.sin(angle), np.cos(angle)]
    return x, drivers.round(8)


def target(x, k):
    """A smoothed frequency centroid. Never used as a forecast input at test time."""
    width = round(0.15 * k)
    bins = np.linspace(k - width, k + width, 17)
    weights = np.stack([harmonic(x, b)[0] ** 2 for b in bins], axis=1)
    total = weights.sum(axis=1)
    return np.divide(
        weights @ bins, total, out=np.full(len(x), float(k)), where=total > 1e-12
    ).round(8)


def estimate(drivers, train, observed, k, variants=VARIANTS):
    """Fit site-specific period shifts. Missing variables give a zero centered effect."""
    assert len(train) == len(drivers) and train.dtype == bool and train.any()
    values = drivers[train]
    count = np.isfinite(values).sum(axis=0)
    mu = np.nansum(values, axis=0) / np.maximum(1, count)
    sd = np.sqrt(np.nansum((values - mu) ** 2, axis=0) / np.maximum(1, count))
    sd[sd < 1e-8] = 1
    mu = mu.round(10)
    sd = sd.round(10)
    z = np.nan_to_num((drivers - mu) / sd)
    center = round(float(observed[train].mean()), 9)
    width = round(0.15 * k)
    out = {"fixed": np.full(len(z), k, dtype=float), "center": np.full(len(z), center)}
    params = []
    for name, keys in SHIFTS.items():
        if name not in variants and not (name == "moving" and "reverse" in variants):
            continue
        a = z[train][:, keys]
        beta = np.linalg.solve(
            a.T @ a + 20 * np.eye(len(keys)), a.T @ (observed[train] - center)
        ).round(10)
        change = z[:, keys] @ beta
        out[name] = center + change
        if name == "moving":
            out["reverse"] = center - change
        for i, b in zip(keys, beta, strict=True):
            params.append(
                {
                    "model": name,
                    "bin": k,
                    "center": center,
                    "feature": COVARIATES[i],
                    "n": int(train.sum()),
                    "observed": int(count[i]),
                    "mean": mu[i],
                    "sd": sd[i],
                    "coefficient": b,
                }
            )
    return {
        name: np.clip(out[name], k - width, k + width).round(7) for name in variants
    }, params


def variable_harmonic(x, freq):
    """Partial R² and amplitude from the 2×2 normal equations at each row's frequency."""
    t = np.arange(x.shape[1])
    phase = freq[:, None] * (2 * np.pi * t / 120)
    c, s = residual(np.cos(phase)), residual(np.sin(phase))
    y = residual(x)

    def dot(a, b):
        return (a * b).sum(axis=1)

    cc, cs, ss = dot(c, c), dot(c, s), dot(s, s)
    cy, sy = dot(c, y), dot(s, y)
    det = cc * ss - cs * cs
    assert np.all(det > 1e-9)
    u = (ss * cy - cs * sy) / det
    v = (cc * sy - cs * cy) / det
    return (cy * u + sy * v) / np.maximum(dot(y, y), 1e-12), np.hypot(u, v)


def variable_features(x, freq):
    r = variable_harmonic(x, freq)[0]
    a = variable_harmonic(x[:, :16], freq)[1]
    b = variable_harmonic(x[:, -16:], freq)[1]
    return np.column_stack((r, np.log1p(b) - np.log1p(a))).round(6)
