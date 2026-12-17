"""Outcome-informed alternatives and one-minute increments of reporting delay."""

from functools import lru_cache

import numpy as np

from .fronts import THRESHOLD, best
from .network import ALL, LOCATIONS, MKE, NAMES, OLD, available

SEARCH = (
    "search",
    "search_strength",
    "search_three",
    "separate",
    "separate_three",
    "time_control",
)
TARGETS = ("all", "GRB", "KWN", "FLD")
MARGINS = tuple(f"margin_{target}_{m:02}" for target in TARGETS for m in range(21))


@lru_cache(maxsize=32)
def layout(site, size, lag, omit):
    from .fronts import model

    t = model(site, 0, LOCATIONS[:size])
    use = t.offsets <= -10 - lag
    if omit:
        use[:, MKE] = False
    low = np.where(use, t.offsets, 999).min(1)
    high = np.where(use, t.offsets, -999).max(1)
    observed = np.where(use, t.offsets, 0)
    control = np.where(use, (low + high)[:, None] - t.offsets, 0)
    expected = (t.offsets <= -10) & (t.offsets > -10 - lag)
    if omit:
        expected[:, MKE] = False
    return observed, control, expected, t.specs[:, 2]


def accepts(z, offsets, ok, peak, limit, strong=False):
    """Apply the eligibility checks to each template before reducing to any match."""
    pos = offsets[ok]
    if not len(pos):
        return False
    values = np.where(
        pos != 0, z[np.arange(len(z)), np.where(pos != 0, pos // 5 + 36, 0)], np.nan
    )
    for j, sign in enumerate((1, -1)):
        if not strong and peak[j] < limit:
            continue
        v = sign * values
        mask = v >= THRESHOLD
        span = np.where(mask, pos, -999).max(1) - np.where(mask, pos, 999).min(1)
        enough = (v >= 1.5).sum(1) >= 2 if strong else np.where(mask, v, 0).sum(1) >= 3
        if ((mask.sum(1) >= 3) & (span >= 10) & enough).any():
            return True
    return False


def constrained(delta, site, peaks, lag, high, late, witness, strength):
    z = delta[:, : -(lag // 5)]
    ready = available(z)
    gap = ready[:OLD].sum() < 5
    size = ALL if gap else OLD
    limit = 1 if gap else 2
    search = control = three = False
    if not late and (not gap or high):
        for i, omit in enumerate((True, False)):
            coverage = ready[:size].copy()
            if omit:
                coverage[MKE] = False
            if coverage.sum() < 5:
                continue
            v = z[:size].copy()
            if omit:
                v[MKE] = np.nan
            if (np.abs(v) >= THRESHOLD).any(1).sum() < 3:
                continue
            observed, reverse, expected, eta = layout(site, size, lag, omit)
            eligible = (expected & coverage).any(1)
            if gap:
                eligible &= (eta >= 30) & (eta < 90)
            if peaks[i].max() >= limit:
                search |= accepts(v, observed, eligible, peaks[i], limit)
                control |= accepts(v, reverse, eligible, peaks[i], limit)
            if gap and not omit:
                three |= accepts(v, observed, eligible, peaks[i], limit, strong=True)
    combined = search or strength
    separate = combined if gap else witness
    return np.array(
        [
            late or bit
            for bit in (
                search,
                combined,
                combined or three,
                separate,
                separate or three,
                control,
            )
        ]
    )


def cutoff(target, minutes):
    """Numbers of unavailable 5-minute or 6-minute observations beyond nominal."""

    def steps(station, step):
        extra = minutes if target in ("all", station) else 0
        return (extra + step - 1) // step

    return steps("GRB", 5), steps("KWN", 6), steps("FLD", 5)


CUTS = tuple(cutoff(target, m) for target in TARGETS for m in range(21))
GRB, FLD = NAMES.index("GRB"), NAMES.index("FLD")


def margins(delta, templates, peaks, high):
    # Everything except GRB, KWN, FLD is 20 minutes late. Never shift issue time.
    result = {}
    fit_cache = {}
    for g, k, f in dict.fromkeys(CUTS):
        # KWN's 0,5,10,15,20 minute settings with six-minute sampling omit
        # exactly 0,1,2,3,4 reporting intervals respectively.
        values = peaks[0, 4], peaks[1, k]
        if max(v.max() for v in values) < 1:
            result[g, k, f] = False
            continue
        flags = False
        for i, peak in enumerate(values):
            if peak.max() < 1:
                continue
            if (g, f, i) not in fit_cache:
                z = delta.copy()
                z[:, -4:] = np.nan
                ready = available(delta[:, :-4])
                for station, n in ((GRB, g), (FLD, f)):
                    end = delta.shape[1] - n
                    z[station, :end] = delta[station, :end]
                    ready[station] = available(delta[station, :end])
                gap = ready[:OLD].sum() < 5
                size = ALL if gap else OLD
                if i == 0:
                    z[MKE] = np.nan
                    ready[MKE] = False
                limit = 1 if gap else 2
                direction = None
                if (not gap or high) and ready[:size].sum() >= 5:
                    match = best(z[:size], templates[size].offsets)
                    if match is not None:
                        count, _, sign, row, _ = match
                        eta = templates[size].specs[row, 2]
                        if count >= 4 and (not gap or 30 <= eta < 90):
                            direction = int(sign < 0)
                fit_cache[g, f, i] = (limit, direction)
            limit, direction = fit_cache[g, f, i]
            flags |= direction is not None and peak[direction] >= limit
        result[g, k, f] = flags
    return np.array([result[cut] for cut in CUTS])
