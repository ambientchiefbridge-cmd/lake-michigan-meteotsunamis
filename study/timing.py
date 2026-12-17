"""Replay the pressure component with a separate observation cutoff per station."""

from dataclasses import dataclass
from itertools import combinations

import numpy as np

from .crossing import ORIGIN, TAGS, route
from .crossing_clocks import SITES
from .fronts import THRESHOLD, best, model
from .network import (
    ALL,
    LOCATIONS,
    MKE,
    NAMES,
    OLD,
    available,
    corroboration,
    differences,
    extra_grid,
    reading,
)
from .port_inputs import AIR
from .recovery_features import airport_grid
from .shore import series
from .timing_search import MARGINS, SEARCH, constrained, margins

DELAYS = (5, 10, 15, 20)
PRIORITY = tuple(sorted((*AIR, "KWN")))
SOURCES = {"+".join(k): k for size in (1, 2, 3) for k in combinations(PRIORITY, size)}
SOURCES.update(airports=NAMES, added=NAMES[OLD:], core=PRIORITY)
EARLY = (
    "primary",
    "three",
    "expected",
    "sum",
    "witness",
    "expand",
    "strong",
    "primary_strong",
    "three_strong",
)
PROFILES = ("late", *SOURCES)
RULES = (*PROFILES, *EARLY, *SEARCH)
ON_TIME = np.array(
    [[name in SOURCES.get(rule, ()) for name in (*NAMES, "KWN")] for rule in PROFILES]
)
LABELS = [(0, "nominal")] + [(lag, name) for lag in DELAYS for name in RULES]
LABELS.extend((20, k) for k in MARGINS)
ENDS = np.arange(-180, -9, 5)


@dataclass
class Track:
    sign: int
    size: int
    eta: int
    strength: float
    large: int
    row: int
    stations: tuple
    times: tuple


def match(z, template):
    """Only values remaining after the reporting cutoff can support a fit."""
    b = best(z, template.offsets)
    if b is None:
        return None
    n, strength, sign, row, mask = b
    times = template.offsets[row, mask]
    values = sign * z[mask, times // 5 + 36]
    return Track(
        sign,
        n,
        int(template.specs[row, 2]),
        strength,
        int((values >= 1.5).sum()),
        row,
        tuple(np.array(NAMES[: len(z)])[mask]),
        tuple(map(int, times)),
    )


def missing_fourth(t, template, ready, lag):
    expected = template.offsets[t.row]
    return bool(np.any((expected <= -10) & (expected > -10 - lag) & ready))


def visible(delta, lag, on_time):
    values = delta.copy()
    if lag:
        values[~on_time, -(lag // 5) :] = np.nan
    return values


def fits(delta, lag, fast, selected, template, omit):
    """Share a fit only when all visible changes above threshold are identical.

    Schedules must agree on the cutoff of every station with a qualifying change
    in the withheld interval. Other stations give best() the same support either way.
    Coverage and confirmation are checked separately for each schedule.
    """
    if not len(selected):
        return
    n = template.offsets.shape[1]
    z = delta[:n].copy()
    if omit:
        z[MKE] = np.nan
    ok = np.abs(z) >= THRESHOLD
    if ok.any(1).sum() < 3:
        return
    changing = ok[:, -lag // 5 :].any(1) if lag else np.zeros(n, bool)
    ids = (fast[selected, :n] & changing) @ (1 << np.arange(n))
    for code in np.unique(ids):
        group = selected[ids == code]
        observed = visible(z, lag, fast[group[0], :n])
        t = match(observed, template)
        if t is not None:
            assert not omit or "MKE" not in t.stations
            yield group, t


def earlier(t, confirmed, expected, witness, gap):
    # Alternative rules are supplements. None may remove an existing pressure flag.
    three = confirmed and t.size >= 3
    strong = gap and t.size >= 4 and t.large >= 2
    primary = three and expected and t.strength >= 3
    return {
        "primary": primary,
        "three": three,
        "expected": three and expected,
        "sum": three and t.strength >= 3,
        "witness": three and witness,
        "strong": strong,
        "primary_strong": primary or strong,
        "three_strong": three or strong,
    }


def evidence(site, template, t, name, gap, lag, peak, expected, witness, accepted):
    speed, angle, eta = template.specs[t.row]
    return {
        "delay": lag,
        "branch": name,
        "site_lat": site[0],
        "gap": int(gap),
        "stations": " ".join(t.stations),
        "offsets": " ".join(map(str, t.times)),
        "support": t.size,
        "sign": t.sign,
        "strength_hpa": round(t.strength, 4),
        "strong_changes": t.large,
        "speed_ms": speed,
        "heading": angle,
        "eta": eta,
        "confirm_hpa": round(peak, 4) if np.isfinite(peak) else "",
        "expected": int(expected),
        "witness": int(witness),
        "accepted": int(accepted),
    }


def evaluate(delta, site, templates, peaks, lag, high, trace=False):
    """Outputs follow PROFILES, then EARLY. Index 0 has uniform latency."""
    fast = ON_TIME if lag else np.ones((1, ALL + 1), bool)
    end = len(ENDS) - lag // 5
    ready = np.where(fast[:, :ALL], available(delta), available(delta[:, :end]))
    gap = ready[:, :OLD].sum(1) < 5
    flags = np.zeros(len(fast), bool)
    variants = dict.fromkeys(EARLY, False)
    log = []
    for i, name in enumerate(TAGS):
        omit = name == "Milwaukee"
        confirm = np.where(
            fast[:, MKE if omit else ALL, None], peaks[i, 0], peaks[i, 1]
        )
        usable = ready.copy()
        if omit:
            usable[:, MKE] = False
        for sparse, size in ((False, OLD), (True, ALL)):
            if sparse and not high:
                continue
            limit = 1 if sparse else 2
            enough = usable[:, :size].sum(1) >= 5
            eligible = (gap == sparse) & enough & (confirm.max(1) >= limit)
            if sparse and gap[0] and enough[0] and not omit:
                # Strength-only control does not need any shore observation.
                eligible[0] = True
            if trace and (gap[0] == sparse) and enough[0]:
                eligible[0] = True
            template = templates[size]
            for group, t in fits(
                delta, lag, fast, np.flatnonzero(eligible), template, omit
            ):
                direction = int(t.sign < 0)
                timed = not sparse or 30 <= t.eta < 90
                if timed and t.size >= 4:
                    flags[group] |= confirm[group, direction] >= limit
                if group[0] != 0:
                    continue
                peak = confirm[0, direction]
                expected = missing_fourth(t, template, usable[0, :size], lag)
                witness = False
                if not sparse:
                    outside = visible(delta[OLD:], lag, fast[0, OLD:ALL])
                    witness = bool(
                        corroboration(
                            outside, site, template.specs[t.row, :2], t.eta, t.sign
                        )[1]
                    )
                if trace:
                    log.append(
                        evidence(
                            site,
                            template,
                            t,
                            name,
                            sparse,
                            lag,
                            peak,
                            expected,
                            witness,
                            timed and t.size >= 4 and peak >= limit,
                        )
                    )
                if timed:
                    for k, v in earlier(
                        t, peak >= limit, expected, witness, sparse and not omit
                    ).items():
                        variants[k] |= v
        if lag and not gap[0] and confirm[0].max() >= 2 and usable[0].sum() >= 5:
            for _, t in fits(delta, lag, fast, np.array([0]), templates[ALL], omit):
                variants["expand"] |= bool(
                    t.size >= 4 and confirm[0, int(t.sign < 0)] >= 2
                )
    if not lag:
        return flags, log
    extra = constrained(
        delta,
        site,
        peaks[:, 1],
        lag,
        high,
        flags[0],
        variants["witness"],
        variants["strong"],
    )
    return np.r_[flags, [flags[0] or variants[k] for k in EARLY], extra], log


def confirmation(c, extra):
    signals = []
    for name in TAGS:
        _, p, step = series(name, extra)
        travel = route(name, c.port)["minutes"]
        signals.append(
            np.stack(
                [
                    reading(p, step, c.h - ORIGIN, travel, latency=lag).peak
                    for lag in (0, *DELAYS)
                ],
                axis=1,
            )
        )
    return np.stack(signals, axis=1)


def records(x, store):
    c = x.c
    peaks = confirmation(c, x.extra)
    site = SITES[c.port]
    templates = {n: model(site, 0, LOCATIONS[:n]) for n in (OLD, ALL)}
    periods = c.year * 100 + np.where((c.month >= 5) & (c.month <= 9), 5, c.month)
    eligible = (
        (c.mag >= 100)
        & ~c.regional
        & ((peaks[:, :, 0].max((1, 2)) >= 2) | (c.mag >= 150))
    )
    for period in np.unique(periods):
        y, m = divmod(int(period), 100)
        if y < 2000:
            continue
        # Monotone prefilter for the union of all schedules. A delayed reading
        # cannot exceed the nominal maximum over its superset of intervals.
        ix = np.flatnonzero((periods == period) & eligible)
        if not len(ix):
            continue
        start = np.datetime64(f"{y}-{m:02}-01T00", "h").astype(int)
        grid = np.concatenate((airport_grid(y, m, x.extra), extra_grid(store, y, m)))
        changes = differences(grid, 12 * (c.h[ix] - start))
        always = available(changes[:, :OLD])
        for lag in DELAYS:
            always &= available(changes[:, :OLD, : -(lag // 5)])
        need = (peaks[ix, :, 0].max((1, 2)) >= 2) | (always.sum(1) < 5)
        possible = (np.abs(changes) >= THRESHOLD).any(2).sum(1) >= 3
        for j in np.flatnonzero(need & possible):
            i = ix[j]
            flags, log = [], []
            for k, lag in enumerate((0, *DELAYS)):
                bits, info = evaluate(
                    changes[j],
                    site,
                    templates,
                    peaks[i][:, [0, k]],
                    lag,
                    c.mag[i] >= 150,
                    True,
                )
                flags.extend(bits)
                log.extend(info)
            margin = margins(changes[j], templates, peaks[i], c.mag[i] >= 150)
            assert margin[0] == flags[LABELS.index((20, "FLD+GRB+KWN"))]
            assert margin[20] == flags[LABELS.index((20, "late"))]
            flags.extend(margin)
            yield i, np.array(flags), log
