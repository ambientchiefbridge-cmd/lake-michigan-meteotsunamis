"""Extrapolate a single oscillation. Evaluate at fixed windows and realized crossings."""

from datetime import datetime
from functools import lru_cache

import numpy as np

from study.cohort import read, save
from study.swings import candidates

from .episodes import local_levels
from .shoreline import crossings


def basis(t):
    angle = np.outer(np.arange(2, 11), t) * (2 * np.pi / 30)
    return np.stack((np.sin(angle), np.cos(angle)), axis=-1)


T = np.arange(-31, 0)
DESIGN = np.concatenate(
    [np.broadcast_to(np.stack((T * 0 + 1, T + 16), axis=1), (9, 31, 2)), basis(T)],
    axis=-1,
)
INVERSE = np.linalg.pinv(DESIGN)
FUTURE = basis(np.arange(40))


def project(history, hours):
    """Return oscillation in cm from issue through the last possible crossing."""
    assert history.shape == (31,) and np.isfinite(history).all()
    assert hours in (1, 2, 3)
    y = 100 * (history - history.mean())
    b = INVERSE @ y
    error = np.sum((np.einsum("ijk,ik->ij", DESIGN, b) - y) ** 2, axis=1)
    j = np.argmin(np.round(error, 9))
    coef = b[j, 2:]
    path = FUTURE[j, : 10 + 10 * hours] @ coef
    return int(j + 2), np.linalg.norm(coef), path


@lru_cache(maxsize=12)
def block(port, year, month):
    water = local_levels(port, year, month)
    origin = datetime(year, month, 1)
    endpoints = {(k, "new"): i for k, i, _, _ in candidates(water)}
    for t, r in crossings(water, origin):
        k = int((t - origin).total_seconds() // 360)
        i = int((datetime.fromisoformat(r["cross"]) - origin).total_seconds() // 360)
        tag = "short" if r["reason"] == "reversal" else "repeat"
        endpoints.setdefault((k, tag), i)
    return water, origin, endpoints


def evaluate(delta, actual, envelope):
    """Probability that a random phase has the correct sign and at least half the size."""
    assert abs(actual) >= 30 - 1e-8 and envelope >= abs(delta) - 1e-7
    aligned = delta * np.sign(actual)
    half = abs(actual) / 2
    random_half = 0.0 if envelope <= half else np.arccos(half / envelope) / np.pi
    return {
        "observed_cm": round(float(actual), 1),
        "predicted_cm": round(float(delta), 5) or 0.0,
        "direction": 0.5 if abs(aligned) < 1e-8 else int(aligned > 0),
        "half_size": int(aligned >= half - 1e-8),
        "random_half": round(float(random_half), 7),
    }


def record(r):
    dt = datetime.fromisoformat(r["issue"])
    month = 5 if 5 <= dt.month <= 9 else dt.month
    w, origin, endpoints = block(r["port"], dt.year, month)
    i = int((dt - origin).total_seconds() // 360)
    cycles, amp, path = project(w[i - 31 : i], int(r["hours"]))
    peak = np.ptp(np.lib.stride_tricks.sliding_window_view(path[5:], 6), axis=1).max()
    out = {
        "port": r["port"],
        "rule": r["rule"],
        "split": r["split"],
        "issue": r["issue"],
        "update": int(r["action"] == "update"),
        "observed": r["observed"],
        "cycles": cycles,
        "amplitude_cm": round(float(amp), 5),
        "peak_cm": round(float(peak), 5),
        "predicted_30": int(peak >= 30 - 1e-8),
    }
    if r["observed"] not in ("new", "repeat"):
        return out
    for move in r["motion_starts"].split("|"):
        start, tag = move.rsplit(" ", 1)
        if tag not in ("short", "new"):
            tag = "repeat"
        if (r["observed"] == "repeat") == (tag == "repeat"):
            break
    else:
        raise ValueError(r)
    k = int((datetime.fromisoformat(start) - origin).total_seconds() // 360)
    j = endpoints[k, tag]
    assert 5 <= k - i < len(path) - 5 and 1 <= j - k <= 5
    delta = path[j - i] - path[k - i]
    envelope = 2 * amp * abs(np.sin(np.pi * cycles * (j - k) / 30))
    return dict(
        **out,
        start=start,
        minutes=(k - i) * 6,
        duration=(j - k) * 6,
        **evaluate(delta, (w[j] - w[k]) * 100, envelope),
    )


def measure(group):
    hits = [r for r in group if "direction" in r]
    metrics = {
        "messages": len(group),
        "predicted": sum(r["predicted_30"] for r in group),
    }
    if hits:
        observed = np.array([r["observed_cm"] for r in hits])
        predicted = np.array([r["predicted_cm"] for r in hits])
        skill = 1 - np.sum((predicted - observed) ** 2) / np.sum(observed**2)
        assert len(hits) == len(group)
        metrics.update(
            direction=sum(r["direction"] for r in hits),
            random_direction=len(hits) / 2,
            half_size=sum(r["half_size"] for r in hits),
            random_half=round(sum(r["random_half"] for r in hits), 4),
            skill=round(float(skill), 6),
        )
    return metrics


def scores(rows):
    groups = {}
    for r in rows:
        for subset in ["all", "update"] if r["update"] else ["all"]:
            key = (r["split"], r["rule"], subset, r["observed"])
            groups.setdefault(key, []).append(r)
    for (split, rule, subset, outcome), g in sorted(groups.items()):
        years = sorted({r["issue"][:4] for r in g})
        for year in ["", *years]:
            kept = [r for r in g if r["issue"][:4] != year]
            yield dict(
                split=split,
                rule=rule,
                subset=subset,
                observed=outcome,
                omit_year=year,
                **measure(kept),
            )


def main():
    rows = [
        record(r)
        for r in read("episode_messages.csv")
        if r["split"]
        in ("recent", "transfer", "transfer_early", "south", "south_early")
    ]
    save("episode_phase.csv", rows)
    save("episode_phase_scores.csv", list(scores(rows)))


if __name__ == "__main__":
    main()
