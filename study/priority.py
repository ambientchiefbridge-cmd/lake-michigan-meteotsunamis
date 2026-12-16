"""Fit fixed regional flag scores. Higher scores mean earlier review, not warning status."""

from dataclasses import dataclass
from math import ceil

import numpy as np
from scipy.special import expit

from .cohort import read, save
from .priority_features import extract
from .transfer import sample

GAUGE = ("range_cm", "last_cm", "rms_cm")
RADAR = GAUGE + ("strong", "aim", "depth")
PRESSURE = RADAR + ("local", "track")
OSC = ("peak", "growth")
RECIPES = {
    "gauge": GAUGE,
    "radar": RADAR,
    "pressure": PRESSURE,
    "full": PRESSURE + OSC,
    "no_track": RADAR + ("local",) + OSC,
    "reverse": RADAR + ("local", "reverse") + OSC,
    "unordered": RADAR + ("local", "unordered") + OSC,
}


def matrix(rows, names):
    return np.array(
        [[float(r[k]) if r[k] != "" else np.nan for k in names] for r in rows]
    )


def ridge(z, y):
    """Penalized log likelihood with centered slopes. The intercept is unpenalized."""
    design = np.column_stack([np.ones(len(z)), z])
    penalty = np.diag([0.0] + [4.0] * z.shape[1])
    b = np.zeros(design.shape[1])
    b[0] = np.log(y.mean() / (1 - y.mean()))

    def loss(v):
        t = design @ v
        return np.sum(np.logaddexp(0, t) - y * t) + 0.5 * v @ penalty @ v

    for _ in range(80):
        p = expit(design @ b)
        grad = design.T @ (p - y) + penalty @ b
        hess = (design.T * (p * (1 - p))) @ design + penalty
        delta = np.linalg.solve(hess, grad)
        if np.max(np.abs(delta)) < 1.0e-10:
            return b - delta
        step = 1.0
        while loss(b - step * delta) > loss(b) + 1.0e-10:
            step *= 0.5
            if step < 1.0e-8:
                raise ArithmeticError("No descent")
        b = b - step * delta
    raise ArithmeticError("No convergence")


def retention_cut(score, lead):
    """Largest cutoff that keeps 95% of detections and of long leads separately."""
    cuts = []
    for mask in (lead > 0, lead >= 60):
        n = int(mask.sum())
        if not n:
            raise ValueError("No training detections in one retention group")
        cuts.append(np.sort(score[mask])[n - ceil(0.95 * n)])
    return float(min(cuts))


@dataclass
class Fit:
    names: tuple
    means: np.ndarray
    scales: np.ndarray
    beta: np.ndarray
    high: float
    medium: float
    cut: float

    def apply(self, rows, delayed=False):
        names = tuple("delayed" if k == "track" and delayed else k for k in self.names)
        x = matrix(rows, names)
        z = (np.where(np.isnan(x), self.means, x) - self.means) / self.scales
        return np.round(self.beta[0] + z @ self.beta[1:], 7)


def training(r):
    return (
        r["port"] == "Ludington"
        and 2010 <= r["year"] <= 2021
        and 5 <= r["month"] <= 9
        and r["range_cm"] < 30
    )


def fit(rows):
    train = [r for r in rows if training(r)]
    lead = np.array([int(r["lead"] or 0) for r in train])
    y = (lead > 0).astype(float)
    assert np.array_equal(y, [r["event"] for r in train])
    models = {}
    for name, keys in RECIPES.items():
        x = matrix(train, keys)
        mu = np.nanmean(x, axis=0)
        x = np.where(np.isnan(x), mu, x)
        sd = x.std(axis=0)
        assert np.isfinite(mu).all() and (sd > 0).all()
        beta = ridge((x - mu) / sd, y)
        # Freeze numeric precision so the published coefficients reproduce the score.
        m = Fit(keys, mu.round(10), sd.round(10), beta.round(10), 0.0, 0.0, 0.0)
        score = m.apply(train)
        m.high, m.medium = np.percentile(score, [90, 70]).round(7)
        m.cut = retention_cut(score, lead)
        models[name] = m
    return models


def parameters(models):
    out = []
    for name, m in models.items():
        for j, key in enumerate(("intercept", *m.names)):
            out.append(
                {
                    "model": name,
                    "feature": key,
                    "mean": m.means[j - 1] if j else "",
                    "sd": m.scales[j - 1] if j else "",
                    "coefficient": m.beta[j],
                    "high": m.high,
                    "medium": m.medium,
                    "cut": m.cut,
                }
            )
    return out


def load_models():
    """Load the committed scores without labels, fitting code or network access."""
    rows = read("priority_models.csv")
    out = {}
    for name, names in RECIPES.items():
        a = [q for q in rows if q["model"] == name]
        assert tuple(q["feature"] for q in a) == ("intercept", *names)

        def column(field, values):
            return np.array([float(q[field]) for q in values])

        out[name] = Fit(
            names,
            column("mean", a[1:]),
            column("sd", a[1:]),
            column("coefficient", a),
            *[float(a[0][k]) for k in ("high", "medium", "cut")],
        )
    return out


def tier(m, score, large):
    return np.select(
        [large, score >= m.high, score >= m.medium],
        ["separate", "high", "medium"],
        default="low",
    )


if __name__ == "__main__":
    old = {(q["port"], q["utc"]): q for q in read("propagation_flags.csv")}
    rows = extract(sample("Ludington"), True, old)[0]
    models = fit(rows)
    save("priority_models.csv", parameters(models))
    print(
        "Fitted",
        len(models),
        "scores to",
        sum(training(q) for q in rows),
        "summer flags.",
    )
