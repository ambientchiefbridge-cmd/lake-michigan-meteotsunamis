"""Explore whether a harmonic fitted before the last hour can explain that hour."""

import numpy as np

from .dynamic import frequencies
from .dynamic_period import histories, variable_harmonic
from .priority_features import observations
from .resonance import SITES

EXTRA = ("weather", "non_growing", "wave_fixed", "wave_center", "wave_moving")


def calm(q):
    """Missing or incomplete pressure or radar evidence cannot turn off a flag."""
    return (
        q["aim"] != ""
        and q["strong"] != ""
        and int(q["strong"]) == 0
        and q["track"] != ""
        and int(q["track"]) == 0
        and q["local"] != ""
        and float(q["local"]) < 0.75
    )


def earlier_drivers(q):
    y, m = q["year"], q["month"]
    origin = 5 if 5 <= m <= 9 else m
    w = observations(q["port"], y, origin)[0]
    base = np.datetime64(f"{y}-{origin:02}-01T00", "h")
    tick = 10 * int((np.datetime64(q["utc"], "h") - base).astype(int)) - 10
    if tick < 31 or not np.isfinite(w[tick - 31 : tick]).all():
        return [np.nan] * 4
    x, prior = histories(w, tick)
    return [x.mean() / 100, prior, np.nan, np.nan]


def agreement(x, freq, *, with_curve=False):
    """Fit observations 0..20, extrapolate 21..30. Zero credit for flat verification."""
    t = np.arange(31)
    phase = 2 * np.pi * freq[:, None] * t / 120
    basis = np.stack(
        [
            np.ones_like(phase),
            np.broadcast_to(t - 10, phase.shape),
            np.cos(phase),
            np.sin(phase),
        ],
        axis=2,
    )
    # Remove the training mean for numerical stability. Retain an intercept.
    y = x - x[:, :21].mean(axis=1, keepdims=True)
    coeff = np.linalg.pinv(basis[:, :21]) @ y[:, :21, None]
    pred = (basis[:, 21:] @ coeff)[:, :, 0]
    variance = np.sum((y[:, 21:] - y[:, 21:].mean(axis=1, keepdims=True)) ** 2, axis=1)
    error = np.sum((y[:, 21:] - pred) ** 2, axis=1)
    skill = 1 - np.divide(error, variance, out=np.ones(len(y)), where=variance > 1e-10)
    r = variable_harmonic(x[:, :21], freq)[0]
    if with_curve:
        return (
            r,
            skill,
            (basis @ coeff)[:, :, 0] + x[:, :21].mean(axis=1, keepdims=True),
        )
    return r, skill


def apply(s, flags, parameters):
    find = {(q["port"], q["utc"]): i for i, q in enumerate(s.rows)}
    ix = np.array([find[q["port"], q["utc"]] for q in flags])
    x = s.x[ix]
    if s.earlier is None:
        s.earlier = np.array([earlier_drivers(q) for q in s.rows]).round(8)
    prior = s.earlier[ix]
    moves = np.ptp(np.lib.stride_tricks.sliding_window_view(x, 6, axis=1), axis=2)
    steady = moves[:, 20:].max(axis=1) <= moves[:, :16].max(axis=1) + 1e-8
    base = np.array([q["fixed_margin"] for q in flags], bool)
    weather = np.array([calm(s.rows[i]) for i in ix]) & s.eligible[ix]
    for j, q in enumerate(flags):
        q["calm_eligible"] = int(weather[j])
        q["steady"] = int(steady[j])
        q["weather"] = int(base[j] and not weather[j])
        q["non_growing"] = int(base[j] and not (weather[j] and steady[j]))
    earlier = np.zeros(len(ix))
    ends = np.array([q["train_end"] for q in flags])
    for end in np.unique(ends):
        for site in SITES:
            use = (ends == end) & (s.port[ix] == site)
            params = [
                q
                for q in parameters
                if int(q["train_end"]) == end and q["port"] == site
            ]
            earlier[use] = frequencies(prior[use], params, ("moving",))["moving"]
    for name in ("fixed", "center", "moving"):
        freq = (
            earlier if name == "moving" else np.array([q[name + "_bin"] for q in flags])
        )
        fit, skill = agreement(x, freq)
        remove = weather & steady & (fit >= 0.5) & (skill >= 0.5)
        for i, q in enumerate(flags):
            q["wave_" + name] = int(base[i] and not remove[i])
            if name == "moving":
                q["wave_alone"] = int(not remove[i])
            q[name + "_fit"] = round(float(fit[i]), 6)
            q[name + "_continuation"] = round(float(skill[i]), 6)
            q["earlier_bin"] = float(earlier[i])
