"""Compare Kewaunee MET with local water changes and a distinct Milwaukee airport proxy."""

from functools import lru_cache

import numpy as np

from .cohort import read
from .crossing import ORIGIN, SIZE, TAGS, changes, offsets, route, tick
from .port_inputs import AIR
from .recovery_features import airport_grid, levels_for
from .shore_inputs import PATH, jobs


def differences(p):
    """Signed change aligned to its midpoint. Never span a missing middle observation."""
    values = np.full(len(p), np.nan)
    d = np.round(p[2:] - p[:-2], 4)
    values[1:-1] = np.where(np.isfinite(p[1:-1]), d, np.nan)
    return values


@lru_cache(maxsize=2)
def series(name, extra):
    w = changes(levels_for(name, extra))
    if name == "Kewaunee":
        p = np.full(SIZE, np.nan)
        with np.load(PATH) as z:
            for _, y, m, file, _ in jobs():
                if extra != (y < 2010 and m in (3, 11)):
                    continue
                a = z[file.split(".")[0]]
                i = tick(y, m)
                p[i : i + len(a)] = a
        return w, differences(p), 6
    assert name == "Milwaukee"
    p = np.full(SIZE // 10 * 12, np.nan)
    for y in range(2000, 2027):
        if extra and y >= 2010:
            continue
        months = (3, 11) if extra else (4, 5, 10) if y < 2010 else (3, 4, 5, 10, 11)
        for m in months:
            a = airport_grid(y, m, extra)[AIR.index("MKE")]
            i = tick(y, m) // 10 * 12
            p[i : i + len(a)] = a
    return w, differences(p), 5


def pressure_times(mids, step, travel):
    """Eligible pressure midpoints. The later endpoint must clear the data cutoff."""
    assert step in (5, 6)
    end = -10 if step == 5 else -6
    pts = np.arange(-int(np.ceil(travel + 12)), 0)
    near = (abs(pts[:, None] - 6 * mids) <= 12).any(axis=1)
    direct = (pts + travel >= 30) & (pts + travel < 90)
    return pts[(near | direct) & (pts % step == 0) & (pts + step <= end)]


def pairs(w, p, step, hours, mids, limit, travel, front, eta, sign, shift=0):
    """Require the same station and pair of measured changes for each gate."""
    assert shift in (0, 60) and max(mids) <= -2
    pts = pressure_times(mids, step, travel)
    water = w[hours[:, None] * 10 + mids - shift // 6]
    pressure = p[hours[:, None] * (60 // step) + (pts - shift) // step]
    usable = np.isfinite(pressure)
    keys = ("paired", "simultaneous", "strong", "uniform", "agree", "oppose", "exact")
    r = {k: np.zeros(len(hours), bool) for k in keys}
    r["complete"] = usable.all(axis=1) & (water >= 0).all(axis=1)
    r["seen"] = usable.any(axis=1)
    r["departure"] = np.zeros(len(hours), int)
    r["pressure_age"] = np.zeros(len(hours), int)
    r["pressure_delta"] = np.full(len(hours), np.nan)
    direct = (pts + travel >= 30) & (pts + travel < 90)
    same = pressure[:, direct] * sign[:, None]
    r["air"] = (same >= 1).any(axis=1)
    r["strong_air"] = (same >= 2).any(axis=1)
    for i, t in enumerate(6 * mids):
        # Pair on actual UTC midpoints. On ties retain the earlier pressure midpoint.
        selected = np.flatnonzero(water[:, i] >= min(100, limit))
        valid = water[selected, i] >= limit
        for j in np.argsort(abs(pts - t), kind="stable"):
            if abs(pts[j] - t) > 12:
                break
            d = pressure[selected, j]
            mask = abs(d) >= 1
            hit = mask & valid
            ix = selected[hit]
            new = ix[~r["paired"][ix]]
            r["paired"][ix] = True
            if shift:
                continue
            r["departure"][new] = -t
            r["pressure_age"][new] = -pts[j]
            r["pressure_delta"][new] = pressure[new, j]
            if abs(pts[j] - t) <= 2.5:
                r["simultaneous"][ix] = True
            r["strong"][selected[valid & (abs(d) >= 2)]] = True
            r["uniform"][selected[mask & (water[selected, i] >= 100)]] = True
            agree = d * sign[selected] >= 1
            r["agree"][selected[hit & agree]] = True
            r["oppose"][selected[hit & (d * sign[selected] <= -1)]] = True
            ok = (
                (abs(pts[j] - front[selected]) <= 15)
                & (eta[selected] >= 30)
                & (eta[selected] < 90)
                & (abs(t + travel - eta[selected]) <= 15)
            )
            r["exact"][selected[hit & agree & ok]] = True
    return r


def evaluate(x):
    limits = {
        q["source"]: round(10 * float(q["threshold_cm"]))
        for q in read("crossing_thresholds.csv")
    }
    c = x.c
    data = {}
    for name in TAGS:
        travel = route(name, c.port)["minutes"]
        args = (
            *series(name, x.extra),
            c.h - ORIGIN,
            offsets(travel),
            limits[name],
            travel,
            x.detail[name]["west"],
            x.pressure["eta_min"],
            x.pressure["sign"],
        )
        obs = pairs(*args)
        old = pairs(*args, shift=60)
        data[name] = {**obs, "old": old["paired"], "old_complete": old["complete"]}
    mke, kwn = data.values()
    ready = x.pressure["ready"]
    local = (c.mag >= 100) & ~c.regional
    four = local & (x.pressure["n_support"] >= 4)
    flags = {}
    coverage = {}
    for name, d in (
        ("kwn", kwn),
        ("pair", {k: mke[k] | kwn[k] for k in kwn if kwn[k].dtype == bool}),
    ):
        main = local & d["paired"]
        assert np.all(~main | x.hit["direct"])
        group = {
            "": main,
            "_same": local & d["simultaneous"],
            "_strong": local & d["strong"],
            "_uniform": local & d["uniform"],
            "_old": local & d["old"],
            "_track": main & x.pressure["track"],
            "_agree": local & d["agree"],
            "_opposite": local & d["oppose"],
            "_exact": local & d["exact"],
            "_air": four & d["air"],
            "_air_strong": four & d["strong_air"],
            "_no_airport": main & ~ready,
        }
        flags.update({name + k: v for k, v in group.items()})
        coverage[name + "_seen"] = d["seen"]
        coverage[name + "_complete"] = kwn["complete"] & (
            mke["complete"] if name == "pair" else True
        )
        coverage[name + "_windows"] = (
            coverage[name + "_complete"]
            & kwn["old_complete"]
            & (mke["old_complete"] if name == "pair" else True)
        )
    return flags, coverage, data
