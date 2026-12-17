"""Station expansion for the v0.8 pressure supplement, retaining the existing clocks."""

from dataclasses import dataclass, field, replace

import numpy as np

from .crossing import ORIGIN, TAGS, offsets, route
from .fronts import THRESHOLD, best, model
from .network_inputs import NEW
from .port_inputs import AIR, COORD
from .recovery_features import SITES, airport_grid
from .shore import pressure_times, series

EARLY = ("RFD", "ORD", "MLI", "LSE", "DBQ", "RST")
ADDED = (*EARLY, *(k for k in NEW if k not in EARLY))
NAMES = (*AIR, *ADDED)
EXTRA_COORDS = tuple(NEW[k] for k in ADDED)
LOCATIONS = tuple(map(tuple, COORD)) + EXTRA_COORDS
OLD = len(AIR)
ALL = len(NAMES)
MKE = AIR.index("MKE")


def available(delta):
    return 5 * np.isfinite(delta).sum(axis=-1) >= 4 * delta.shape[-1]


def differences(grid, ticks):
    end = ticks[:, None] + np.arange(-36, -1)
    assert end.min() >= 2 and end.max() < grid.shape[1]
    return (grid[:, end] - grid[:, end - 2]).transpose(1, 0, 2)


def extra_grid(store, y, m):
    values = np.concatenate(
        [store[f"{y}_{k:02}"] for k in (range(5, 10) if m == 5 else [m])], axis=1
    )
    return values[[tuple(NEW).index(k) for k in ADDED]]


@dataclass
class Reading:
    peak: np.ndarray
    age: np.ndarray

    def directed(self, sign):
        return np.where(
            sign > 0, self.peak[:, 0], np.where(sign < 0, self.peak[:, 1], np.nan)
        )

    def strongest(self):
        return np.max(self.peak, axis=1)


def reading(values, step, hours, travel, shift=0, latency=0):
    """Positive rises and positive magnitudes of drops, anchored on observed midpoints."""
    times = pressure_times(offsets(travel), step, travel)
    cut = -10 if step == 5 else -6
    keep = (
        (times + travel >= 30) & (times + travel < 90) & (times + step <= cut - latency)
    )
    pts = times[keep] - shift
    assert len(pts) and min(shift, latency) >= 0 and shift % step == 0
    d = values[hours[:, None] * (60 // step) + pts // step]
    z = np.where(np.isfinite(d), d, -np.inf)
    opposite = np.where(np.isfinite(d), -d, -np.inf)
    winners = np.column_stack((z.argmax(1), opposite.argmax(1)))
    return Reading(np.column_stack((z.max(1), opposite.max(1))), -pts[winners])


@dataclass
class Fit:
    ready: np.ndarray
    support: np.ndarray
    sign: np.ndarray
    eta: np.ndarray
    observable: np.ndarray
    reports: dict = field(default_factory=dict)

    @classmethod
    def blank(cls, n):
        return cls(
            np.zeros(n, bool),
            np.zeros(n, int),
            np.zeros(n, int),
            np.zeros(n, int),
            np.zeros(n, int),
        )


def fit(target, delta, ix, needed, template, omit):
    """Only skip expensive fits on hours ineligible for all rules using this fit."""
    z = delta[:, : template.offsets.shape[1], :]
    if omit:
        z = z.copy()
        z[:, MKE, :] = np.nan
    ready = available(z).sum(axis=1) >= 5
    target.ready[ix] = ready
    possible = ((z >= THRESHOLD).any(axis=2).sum(1) >= 3) | (
        (z <= -THRESHOLD).any(axis=2).sum(1) >= 3
    )
    for j in np.flatnonzero(ready & possible & needed[ix]):
        b = best(z[j], template.offsets)
        if b is None:
            continue
        count, _, sign, row, mask = b
        i = ix[j]
        speed, angle, eta = template.specs[row]
        stations = tuple(NAMES[k] for k in np.flatnonzero(mask))
        assert not omit or "MKE" not in stations
        times = template.offsets[row, mask]
        use = template.offsets[row] != 0
        target.observable[i] = np.isfinite(
            z[j, use, template.offsets[row, use] // 5 + 36]
        ).sum()
        assert count <= target.observable[i]
        target.sign[i] = sign
        target.support[i] = count
        target.eta[i] = eta
        target.reports[i] = (int(speed), int(angle), stations, tuple(map(int, times)))


def corroboration(delta, site, params, eta, sign):
    """Extrapolate a frozen seven-airport track without reusing its supporting stations."""
    lat, lon = site
    speed, angle = params
    a = np.radians(angle)
    xy = (np.asarray(EXTRA_COORDS)[:, ::-1] - [lon, lat]) * [
        111.2 * np.cos(np.radians(lat)),
        111.2,
    ]
    times = eta + 5 * np.rint(
        xy @ [np.cos(a), np.sin(a)] * 1000 / (speed * 60 * 5)
    ).astype(int)
    j = np.flatnonzero((times >= -180) & (times <= -10))
    x = delta[j, times[j] // 5 + 36]
    yes = j[sign * x >= THRESHOLD]
    return int(np.isfinite(x).sum()), tuple(ADDED[k] for k in yes)


@dataclass
class Branch:
    name: str
    current: Reading
    old: Reading
    late: Reading
    fits: dict
    witnesses: dict = field(default_factory=dict)

    def accepts(self, key, n=4, limit=2, reading="current", opposite=False):
        f = self.fits[key]
        v = getattr(self, reading).directed(-f.sign if opposite else f.sign)
        return (f.support >= n) & (v >= limit)


def branches(c, extra):
    result = []
    for name in TAGS:
        _, p, step = series(name, extra)
        args = (p, step, c.h - ORIGIN, route(name, c.port)["minutes"])
        result.append(
            Branch(
                name,
                reading(*args),
                reading(*args, shift=60),
                reading(*args, latency=20),
                {
                    k: Fit.blank(len(c.h))
                    for k in (
                        "original",
                        "expanded",
                        "early",
                        "late",
                        "mask9",
                        "mask16",
                    )
                },
            )
        )
    return result


def delay_inputs(c, extra, sites, templates):
    for b in sites:
        _, p, step = series(b.name, extra)
        travel = route(b.name, c.port)["minutes"]
        for delay in (5, 10, 15, 20):
            args = (p, step, c.h - ORIGIN, travel)
            v = reading(*args, latency=delay)
            for key in ("original", "expanded"):
                t = templates[key]
                # Erase ineligible offsets before indexing the shorter history.
                offsets = np.where(t.offsets <= -10 - delay, t.offsets, 0)
                yield b, delay, key, v, replace(t, offsets=offsets)


def estimate(c, extra, store):
    n = len(c.h)
    local = (c.mag >= 100) & ~c.regional
    sites = branches(c, extra)
    templates = {
        k: model(SITES[c.port], lag, LOCATIONS[:size])
        for k, size, lag in (
            ("original", OLD, 0),
            ("expanded", ALL, 0),
            ("early", OLD + 6, 0),
            ("late", ALL, 20),
            ("mask9", OLD + 6, 0),
            ("mask16", ALL, 0),
        )
    }
    eligible = {}
    for branch in sites:
        viable = branch.current.strongest() >= 2
        eligible[branch.name] = {
            "original": local & viable,
            "early": local & viable,
            "late": local & (branch.late.strongest() >= 1),
            "mask9": local & (branch.current.strongest() >= 1),
            "mask16": local & (branch.current.strongest() >= 1),
            "expanded": (
                local
                if branch.name == "Kewaunee"
                else local
                & ((branch.current.strongest() >= 1) | (branch.old.strongest() >= 1))
            )
            | (~c.regional & viable),
        }
    lagged = list(delay_inputs(c, extra, sites, templates))
    delayed = {lag: np.zeros(n, bool) for lag in (5, 10, 15, 20)}
    periods = c.year * 100 + np.where((c.month >= 5) & (c.month <= 9), 5, c.month)
    ready = np.zeros((n, ALL), bool)
    excursions = np.zeros_like(ready)
    for period in np.unique(periods):
        y, m = divmod(int(period), 100)
        if y < 2000:
            continue
        ix = np.flatnonzero(periods == period)
        start = np.datetime64(f"{y}-{m:02}-01T00", "h").astype(int)
        ticks = 12 * (c.h[ix] - start)
        grid = np.concatenate((airport_grid(y, m, extra), extra_grid(store, y, m)))
        delta = differences(grid, ticks)
        ready[ix] = available(delta)
        excursions[ix] = (np.abs(delta) >= THRESHOLD).any(axis=2)
        masked = delta.copy()
        masked[:, [AIR.index(k) for k in ("SBM", "FLD", "RAC", "OSH")], :] = np.nan
        for branch in sites:
            for key, template in templates.items():
                d = delta[:, :, :-4] if key == "late" else delta
                fit(
                    branch.fits[key],
                    masked if key.startswith("mask") else d,
                    ix,
                    eligible[branch.name][key],
                    template,
                    branch.name == "Milwaukee",
                )
            f = branch.fits["original"]
            for j in np.flatnonzero(f.support[ix] >= 4):
                i = ix[j]
                branch.witnesses[i] = corroboration(
                    delta[j, OLD:], SITES[c.port], f.reports[i][:2], f.eta[i], f.sign[i]
                )
        for branch, lag, key, values, template in lagged:
            v = delta[:, :, : -(lag // 5)]
            old = key == "original"
            gap = available(v[:, :OLD]).sum(1) < 5
            threshold = 2 if old else 1
            ok = (
                ~c.regional[ix]
                & (c.mag[ix] >= (100 if old else 150))
                & (values.strongest()[ix] >= threshold)
                & (~gap if old else gap)
            )
            if not ok.any():
                continue
            result = Fit.blank(len(ix))
            fit(result, v, np.arange(len(ix)), ok, template, branch.name == "Milwaukee")
            observed = np.where(result.sign > 0, values.peak[ix, 0], values.peak[ix, 1])
            got = (result.support >= 4) & (observed >= threshold)
            if not old:
                got &= (result.eta >= 30) & (result.eta < 90)
            delayed[lag][ix] |= got
    return sites, ready, excursions, delayed


def decisions(c, sites):
    free = ~c.regional
    local = free & (c.mag >= 100)
    rules = {}
    for s in sites:
        f = s.fits["expanded"]
        old = local & s.accepts("original")
        hit = local & s.accepts("expanded")
        gap = ~s.fits["original"].ready
        witness = np.ones(len(f.ready), bool)
        for i, (count, names) in s.witnesses.items():
            witness[i] = count < 3 or bool(names)
        five = local & s.accepts("expanded", 5)
        variants = {
            "original": old,
            "expanded": hit,
            "five": five,
            "six": local & s.accepts("expanded", 6),
            "arrival": hit & (f.eta >= 30) & (f.eta < 90),
            "late": local & s.accepts("late", reading="late"),
            "hour_old": local & s.accepts("expanded", reading="old"),
            "opposite": local & s.accepts("expanded", opposite=True),
            "early": local & s.accepts("early"),
            "no_floor": free & s.accepts("expanded"),
            "one_hpa": local & s.accepts("expanded", limit=1),
            "gaps": old | (gap & hit),
            "agreement_gap": (old & (hit | ~f.ready)) | (gap & hit),
            "agreement_gap5": (old & (hit | ~f.ready)) | (gap & five),
            "witness": old & witness,
            "witness_gap": (old & witness) | (gap & hit),
        }
        for k, v in variants.items():
            rules[k] = rules.get(k, False) | v
    rules["union"] = rules["original"] | rules["expanded"]
    rules["intersection"] = rules["original"] & rules["expanded"]
    full = sites[1].fits["expanded"]
    rules["track"] = local & (full.support >= 4)
    rules["track6"] = local & (full.support >= 6)
    return rules
