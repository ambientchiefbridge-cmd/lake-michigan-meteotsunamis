"""Fit moving and fixed frequency models on April–October records only."""

from dataclasses import dataclass

import numpy as np

from .cohort import read, save
from .dynamic_period import (
    COVARIATES,
    VARIANTS,
    arrays,
    estimate,
    target,
    variable_features,
)
from .harbor import annual, peak
from .priority import Fit
from .resonance import CUTS, MODELS, SITES, fit, inputs

KEYS = MODELS["joint"]


@dataclass
class Sample:
    rows: list
    x: np.ndarray
    drivers: np.ndarray
    port: np.ndarray
    year: np.ndarray
    eligible: np.ndarray
    earlier: np.ndarray | None = None

    @classmethod
    def build(cls, rows, outer=False):
        x, d = arrays(rows, outer)
        return cls(
            rows,
            x,
            d,
            np.array([q["port"] for q in rows]),
            np.array([q["year"] for q in rows]),
            np.array([q["range_cm"] < 30 for q in rows]),
        )


def training(s, end, omit=None):
    years = [y for y in range(2010, end + 1) if y != omit]
    use = s.eligible & np.isin(s.year, years)
    assert all(4 <= s.rows[i]["month"] <= 10 for i in np.flatnonzero(use))
    bins = {
        port: peak(np.mean([annual(port, y)[1] for y in years], axis=0))[0]
        for port in SITES
    }
    return use, bins


def augmented(rows, x, freq):
    values = variable_features(x, freq)
    return [
        dict(r, local_fraction=float(a), local_growth=float(b))
        for r, (a, b) in zip(rows, values, strict=True)
    ]


def train(s, end, omit=None, variants=VARIANTS):
    use, bins = training(s, end, omit)
    freq = {name: np.zeros(len(s.rows)) for name in variants}
    periods, models = [], []
    for site, k in bins.items():
        sel = use & (s.port == site)
        response = target(s.x[sel], k)
        f, params = estimate(
            s.drivers[sel], np.ones(len(response), bool), response, k, variants
        )
        for name, v in f.items():
            freq[name][sel] = v
        periods.extend(dict(train_end=end, port=site, **q) for q in params)
    rows = [s.rows[i] for i in np.flatnonzero(use)]
    for name in variants:
        m, cuts = fit(augmented(rows, s.x[use], freq[name][use]), KEYS)
        for i, key in enumerate(("intercept", *KEYS)):
            models.append(
                dict(
                    train_end=end,
                    model=name,
                    n=len(rows),
                    hits=sum(q["event"] for q in rows),
                    feature=key,
                    mean=m.means[i - 1] if i else "",
                    scale=m.scales[i - 1] if i else "",
                    beta=m.beta[i],
                    **cuts,
                )
            )
    return periods, models


def verify(expected, current):
    """Recreate archived parameters before using them for evaluation."""
    assert len(expected) == len(current)
    for ref, q in zip(expected, current, strict=True):
        assert ref.keys() == q.keys()
        for k, v in q.items():
            if isinstance(v, (float, np.floating)):
                if abs(float(ref[k]) - float(v)) > 2e-6:
                    raise AssertionError((k, ref[k], v))
            else:
                assert str(ref[k]) == str(v), (k, ref[k], v)


def parameters(s, create=False):
    periods, models = [], []
    for end in range(2015, 2026):
        a, b = train(s, end)
        periods.extend(a)
        models.extend(b)
    # Match every original v0.5 coefficient and cutoff, including the annual fits.
    fixed = [dict(q, model="joint") for q in models if q["model"] == "fixed"]
    verify([q for q in read("resonance_models.csv") if q["model"] == "joint"], fixed)
    if create:
        save("dynamic_drivers.csv", periods)
        save("dynamic_models.csv", models)
    a, b = read("dynamic_drivers.csv"), read("dynamic_models.csv")
    verify(a, periods)
    verify(b, models)
    return a, b


def frequencies(d, params, variants=VARIANTS):
    """Forecast the local frequency without a target, timestamp or swing label."""
    k = int(params[0]["bin"])
    center = float(params[0]["center"])
    width = round(0.15 * k)
    out = {}
    for name in variants:
        if name == "fixed":
            out[name] = np.full(len(d), float(k))
            continue
        f = np.full(len(d), center)
        if name != "center":
            source = "moving" if name == "reverse" else name
            cols = [q for q in params if q["model"] == source]
            assert cols
            for q in cols:
                x = d[:, COVARIATES.index(q["feature"])]
                z = np.nan_to_num((x - float(q["mean"])) / float(q["sd"]))
                f += (-1 if name == "reverse" else 1) * z * float(q["coefficient"])
        out[name] = np.clip(f, k - width, k + width).round(7)
    return out


def load(params, name):
    data = [q for q in params if q["model"] == name]
    assert [q["feature"] for q in data] == ["intercept", *KEYS]

    def col(key, rows):
        return np.array([float(r[key]) for r in rows])

    return Fit(
        KEYS, col("mean", data[1:]), col("scale", data[1:]), col("beta", data), 0, 0, 0
    ), {cut: float(data[0][cut]) for cut in CUTS}


def predict(s, ix, end, params, variants=VARIANTS):
    periods, models = (
        [q for q in group if int(q["train_end"]) == end] for group in params
    )
    rows = [s.rows[i] for i in ix]
    eligible = s.eligible[ix]
    ledger = []
    for i, q in zip(ix, rows, strict=True):
        record = {
            key: q[key]
            for key in (
                "port",
                "year",
                "month",
                "utc",
                "lead",
                "start",
                "range_cm",
                "two_hour",
            )
        }
        for key, v in zip(COVARIATES, s.drivers[i], strict=True):
            record[key] = float(v) if np.isfinite(v) else ""
        ledger.append(dict(train_end=end, **record))
    freq = {name: np.zeros(len(ix)) for name in variants}
    for port in SITES:
        use = s.port[ix] == port
        if not use.any():
            continue
        p = [q for q in periods if q["port"] == port]
        f = frequencies(s.drivers[ix[use]], p, variants)
        for key, v in f.items():
            freq[key][use] = v
        observed = target(s.x[ix[use]], int(p[0]["bin"]))
        for j, value in zip(np.flatnonzero(use), observed, strict=True):
            ledger[j]["centroid"] = float(value)
    for name in variants:
        model, cuts = load(models, name)
        ready = augmented(rows, s.x[ix], freq[name])
        scores = model.apply(ready)
        for i, q in enumerate(ledger):
            q[name + "_bin"] = float(freq[name][i])
            q[name + "_r2"] = ready[i]["local_fraction"]
            q[name + "_score"] = float(scores[i]) if eligible[i] else ""
            for cut, threshold in cuts.items():
                q[name + "_" + cut] = int(
                    bool(q["two_hour"]) and (not eligible[i] or scores[i] >= threshold)
                )
    for q in ledger:
        q["both"] = int(q["moving_margin"] and q["fixed_margin"])
    return ledger


if __name__ == "__main__":
    import sys

    parameters(Sample.build(inputs()[0]), create="--fit" in sys.argv)
    print("Verified every v0.5 coefficient and all seven period choices.")
