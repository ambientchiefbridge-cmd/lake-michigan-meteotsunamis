"""Forecast inputs locked to the original issue minute. No event matching here."""

import numpy as np

from study.cohort import read, root, save

from . import evolution as ev
from . import lake, phase, response_data, returns, trajectory, upstream
from .response import key
from .upstream_watches import minute

PATH = root / "cache" / "returns_traces.npz"
FUTURE = phase.basis(np.arange(66))
GROUPS = {
    "R": ("open_early", "open_late", "change_early", "change_late"),
    "C": ("amplitude", "explained", "recent_crossing", "projected"),
    "S": ("following_count", "following_strength", "coverage"),
}


def continuing(history, begin):
    """Extrapolate the previous three hours' fitted cycle, dropping the trend."""
    assert history.shape == (31,) and np.isfinite(history).all()
    y = 100 * (history - history.mean())
    b = phase.INVERSE @ y
    error = ((np.einsum("ijk,ik->ij", phase.DESIGN, b) - y) ** 2).sum(axis=1)
    j = int(np.argmin(error.round(9)))
    coef = b[j, 2:]
    path = FUTURE[j, begin : begin + 60] @ coef
    base = phase.DESIGN[0, :, :2]
    resid = y - base @ np.linalg.lstsq(base, y, rcond=None)[0]
    den = resid @ resid
    r2 = max(0, 1 - error[j] / den) if den > 1e-8 else 0
    h = np.lib.stride_tricks.sliding_window_view(y, 6)
    return path, {
        "cycles": j + 2,
        "amplitude": float(np.linalg.norm(coef)),
        "explained": float(r2),
        "recent_crossing": int(np.ptp(h, axis=1).max() >= 30 - 1e-8),
        "projected": float(spans(path).max()),
    }


def trailing(past, tick, tr):
    """Largest coherent later pulse already visible upstream of the target."""
    lag = int(tr["delay"]) // 5
    assert past.shape[1] == tick - lag + 1
    shift = (
        ev.travel(tr["port"], int(tr["speed_ms"]), int(tr["north_deg"]))
        + int(tr["eta"]) // 5
    )
    j = np.flatnonzero((shift >= -36) & (shift <= -lag))
    ends = tick + shift[j, None] + np.arange(8, 37)
    valid = (ends >= 2) & (ends < past.shape[1])
    idx = ends.clip(2, past.shape[1] - 1)
    delta = past[j[:, None], idx] - past[j[:, None], idx - 2]
    valid &= np.isfinite(delta)
    signed = np.vstack(
        [np.where(valid, delta, 0).T, np.where(valid, -delta, 0).T]
    ).round(6)
    support = signed >= 0.75
    counts = support.sum(axis=1)
    strength = np.where(support, signed, 0).sum(axis=1)
    return {
        "following_count": int(counts.max()),
        "following_strength": float(strength[counts == counts.max()].max()),
        "coverage": float(valid.sum() / valid.size),
    }


def spans(path):
    return np.ptp(np.lib.stride_tricks.sliding_window_view(path, 6), axis=1)


def predict(curve, profile, eta, begin):
    t = 6 * begin[0] - begin[1] + 6 * np.arange(60)
    assert 30 <= t[0] < 36
    ix = t[None, :] - eta - ev.PHASE[:, None] - trajectory.RELATIVE[0]
    assert ix.min() >= 0 and ix.max() < len(trajectory.RELATIVE)
    return np.einsum("ks,kst->t", profile, curve[:, ix])


def evaluate(tr, profile, tick, water, past, closed, opened):
    t = tick * 5
    i = t // 6
    begin = (t + 35) // 6
    c, coeff = continuing(water[i - 31 : i], begin - i)
    b, a = [predict(q, profile, int(tr["eta"]), (begin, t)) for q in (closed, opened)]
    values = {**coeff, **trailing(past, tick, tr)}
    for name, y in (("closed", b), ("open", a), ("change", b - a)):
        r = spans(y)
        values[name + "_early"] = float(r[:10].max())
        values[name + "_late"] = float(r[10:].max())
    return values, np.stack([b, a, c])


def run():
    targets = {
        key(r): r
        for name in ("trajectory", "trajectory_archive")
        for r in read(name + "_forecasts.csv")
    }
    rows = [t for t in response_data.records("tracks") if key(t) in targets]
    mesh = ev.Mesh(lake.lake("base"))
    with np.load(trajectory.BANK) as z:
        closed = {k: z[k] for k in z.files}
    with np.load(returns.BANK) as z:
        opened = {k: z[k] for k in z.files}
    ledger, paths = [], []
    for tr, profiles, _, past in ev.tracks(rows, mesh, include_past=True):
        port, d, issue = k = key(tr)
        old = targets.pop(k)
        y, m = int(issue[:4]), int(issue[5:7])
        m = 5 if 5 <= m <= 9 else m
        tick = (minute(issue) - upstream.origin(y, m)) // 5
        w = response_data.levels(port, y, m)
        tag = f"{port}_{tr['speed_ms']}_{tr['north_deg']}"
        values, path = evaluate(
            tr, int(tr["sign"]) * profiles[3], tick, w, past, closed[tag], opened[tag]
        )
        assert round(values["closed_early"], 5) == float(old["p30"])
        assert round(values["closed_late"], 5) == float(old["late"])
        ledger.append(
            {
                "port": port,
                "delay": d,
                "issue": issue,
                **{c: round(v, 7) for c, v in values.items()},
            }
        )
        paths.append(path)
    assert not targets
    np.savez(PATH, paths=np.array(paths).round(7))
    save("returns_features.csv", ledger)


if __name__ == "__main__":
    run()
