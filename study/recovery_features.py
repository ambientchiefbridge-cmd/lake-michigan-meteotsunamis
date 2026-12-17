"""Join the frozen seven-airport detector with individual cross-lake travel windows."""

from dataclasses import dataclass

import numpy as np

from .cohort import read
from .crossing import ORIGIN, SIZE, TAGS, changes, levels, offsets, route, scan, tick
from .crossing_check import extra_clock, months
from .crossing_clocks import SITES, Clock, Result, clock, outcomes, stamp
from .crossing_inputs import WEST
from .fading import history, screens, stations
from .port_inputs import AIR, PATH
from .quiet import search
from .recovery_inputs import PATH as CHECK
from .renewals import candidates, slots
from .season_inputs import source


def airport_grid(y, m, extra):
    if y < 2000:
        return None
    if m == 5:
        with np.load(PATH) as z:
            return z[f"asos{y}"]
    with np.load(CHECK if extra else source(y, m)) as z:
        return z[f"asos_{y}_{m:02}"]


def tracks(c, extra, needed=None, exclude=None):
    """Restrict optional matching to candidate hours. Mask any held-out airport before fitting."""
    empty = np.zeros(len(c.h), bool)
    flags = {
        k: empty.copy()
        for k in (
            "ready",
            "late_ready",
            "track",
            "late",
            "depth",
            "reverse",
            "unordered",
        )
    }
    attrs = {
        k: np.zeros(len(c.h), int)
        for k in ("eta_min", "speed_ms", "north_deg", "n_support", "sign")
    }
    reports = {}
    periods = c.year * 100 + np.where((c.month >= 5) & (c.month <= 9), 5, c.month)
    for period in np.unique(periods):
        y, m = divmod(int(period), 100)
        ix = np.flatnonzero(periods == period)
        if needed is not None:
            ix = ix[needed[ix]]
        if not len(ix):
            continue
        grid = airport_grid(y, m, extra)
        if grid is None:
            continue
        if exclude is not None:
            grid = grid.copy()
            grid[AIR.index(exclude)] = np.nan
        start = np.datetime64(f"{y}-{m:02}-01T00", "h").astype(int)
        ticks = 12 * (c.h[ix] - start)
        flags["ready"][ix], found = search(grid, ticks, SITES[c.port])
        for j, q in found.items():
            i = ix[j]
            for k in ("track", "depth", "reverse", "unordered"):
                flags[k][i] = bool(q[k])
            if q["track"]:
                reports[i] = q
                for k, values in attrs.items():
                    values[i] = int(q[k])
        if needed is None:
            flags["late_ready"][ix], found = search(grid, ticks, SITES[c.port], 20)
            for j, q in found.items():
                flags["late"][ix[j]] = bool(q["track"])
    return {**flags, **attrs}, reports


def source_eta(site, station, eta, speed, angle):
    """Project the same pressure template onto a Wisconsin gauge, in minutes from issue."""
    lat, lon = site
    y, x = station
    a = np.radians(angle)
    km = 111.2 * (
        (x - lon) * np.cos(np.radians(lat)) * np.cos(a) + (y - lat) * np.sin(a)
    )
    return eta + km * 1000 / (60 * speed)


def aligned(values, threshold, mids, travel, eta, west):
    # The identical observed interval must support both timing comparisons.
    valid = (values >= threshold) & (eta[:, None] >= 30) & (eta[:, None] < 90)
    at_target = valid & (abs(mids * 6 + travel - eta[:, None]) <= 15)
    both = at_target & (abs(mids * 6 - west[:, None]) <= 15)
    return at_target, both


def timing(c, pressure, data, limits):
    ticks = 10 * (c.h - ORIGIN)
    idx = np.flatnonzero(pressure["track"])
    eta, speed, heading = [
        pressure[k][idx] for k in ("eta_min", "speed_ms", "north_deg")
    ]
    detail = {}
    for name in TAGS:
        t = route(name, c.port)["minutes"]
        mids = offsets(t)
        v = data[name]
        main = scan(v, ticks, mids)
        late = scan(v, ticks, offsets(t, extra=12))
        west = source_eta(SITES[c.port], WEST[name][2:], eta, speed, heading)
        x = v[ticks[idx, None] + mids]
        matches = aligned(x, limits[name], mids, t, eta, west)
        d = {
            "signal": main.exceeds(limits[name]),
            "absolute": main.exceeds(100),
            "peak": main.peak,
            "age": main.age,
            "complete": main.complete,
            "late": late.exceeds(limits[name]),
            "west": np.full(len(ticks), np.nan),
        }
        d["west"][idx] = np.round(west, 2)
        for key, matrix in zip(("aligned", "coupled"), matches, strict=True):
            age = np.full(len(ticks), -1)
            age[idx] = np.where(
                matrix.any(axis=1), -6 * mids[matrix.argmax(axis=1)], -1
            )
            d[key] = age
        detail[name] = d
    return detail


def levels_for(name, extra):
    if not extra:
        return levels(name)
    w = np.full(SIZE, np.nan)
    for year, month, v in months(name):
        i = tick(year, month)
        w[i : i + len(v)] = v
    return w


@dataclass
class Replay:
    c: Clock
    extra: bool
    regional: Result
    base: Result
    active: np.ndarray
    hit: dict
    complete: dict
    pressure: dict
    reports: dict
    detail: dict


def activity(hours, duration):
    """At issue time, include all scheduled minutes of incomplete watches too."""
    return np.maximum.accumulate(hours + duration) > hours


def contexts(for_radar=False, *, include_check=True):
    limits = {
        q["source"]: round(10 * float(q["threshold_cm"]))
        for q in read("crossing_thresholds.csv")
    }
    for extra in (False, True) if include_check else (False,):
        data = {k: changes(levels_for(k, extra)) for k in TAGS}
        for port in SITES:
            if extra:
                archive = {
                    q["utc"]: q
                    for q in read("crossing_check_weather.csv")
                    if q["port"] == port
                }
                c = extra_clock(port, archive)
            else:
                c = clock(port)
            hit, complete, peaks = stations(c, data, limits)
            local = (c.mag >= 100) & (c.mag < 150)
            pressure, reports = tracks(
                c, extra, local & hit["direct"] if for_radar else None
            )
            if for_radar:
                yield c, local & hit["direct"] & pressure["track"]
                continue
            last, two = history(levels_for(port, extra), c)
            rules = screens(c, last, two, hit, complete, "regional")
            original = outcomes(c, c.regional)
            skip = candidates(c, original, rules["two_hour"], hit, complete)
            base, duration = slots(c, original, rules["direct_guard"] & ~skip)
            active = activity(c.h, duration)
            assert np.all(active[base.watch > 0])
            detail = timing(c, pressure, data, limits)
            for k in TAGS:
                np.testing.assert_array_equal(peaks[k], detail[k]["peak"])
            yield Replay(
                c,
                extra,
                original,
                base,
                active,
                hit,
                complete,
                pressure,
                reports,
                detail,
            )


def radar_targets():
    return [
        (c.port, stamp(c.h[i])) for c, x in contexts(True) for i in np.flatnonzero(x)
    ]
