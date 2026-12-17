"""Gauge changes aligned by a direct long-wave travel-time approximation."""

from dataclasses import dataclass

import numpy as np

from .cohort import save
from .crossing_inputs import INPUT, WEST, queries
from .features import sample as depth_at
from .priority_features import observations
from .transfer import SITES

ORIGIN = np.datetime64("1997-01-01T00", "h").astype(int)
SIZE = 10 * (np.datetime64("2027-01-01T00", "h").astype(int) - ORIGIN)
TAGS = ("Milwaukee", "Kewaunee")
TIMINGS = ("direct", "hour_old", "day_old", "swapped", "delay12", "floor10")
MISSING = -1


def tick(year, month):
    return 10 * (np.datetime64(f"{year}-{month:02}-01T00", "h").astype(int) - ORIGIN)


def route(source, target, floor=5, *, site=None):
    """Use equally spaced midpoint depths. Report cells affected by the depth floor."""
    a, b = WEST[source][2:]
    x, y = SITES[target] if site is None else site
    distance = 111.2 * np.hypot(x - a, (y - b) * np.cos((a + x) * np.pi / 360))
    n = int(distance * 4)
    u = (np.arange(n) + 0.5) / n
    depth = depth_at(b + (y - b) * u, a + (x - a) * u)
    minutes = (
        distance * 1000 / 60 * np.mean(1 / np.sqrt(9.81 * np.maximum(floor, depth)))
    )
    return {
        "source": source,
        "target": target,
        "source_lat": a,
        "source_lon": b,
        "target_lat": x,
        "target_lon": y,
        "distance_km": round(float(distance), 4),
        "floor_m": floor,
        "minutes": round(float(minutes), 5),
        "samples": n,
        "dry": int((depth <= 0).sum()),
        "interior_dry": int((depth[20:-20] <= 0).sum()),
        "raised": int((depth < floor).sum()),
    }


def offsets(minutes, extra=0, old=0):
    """Integer offsets to the source midpoint relative to issue, in six-minute ticks."""
    if old % 6 or extra % 6 or min(extra, old) < 0:
        raise ValueError("Delays must be nonnegative multiples of six minutes")
    mid = np.arange(-int(np.ceil(minutes / 6)) - 2, 0)
    selected = (
        (mid * 6 + minutes >= 30)
        & (mid * 6 + minutes < 90)
        & ((mid + 1) * 6 <= -6 - extra)
    )
    return mid[selected] - old // 6


def changes(w):
    """Integer tenths of cm, aligned to each interval's midpoint. Never fill gaps."""
    out = np.full(len(w), MISSING, dtype=np.int16)
    ok = np.isfinite(w)
    good = ok[:-2] & ok[1:-1] & ok[2:]
    out[np.flatnonzero(good) + 1] = np.rint(
        1000 * np.abs(w[2:][good] - w[:-2][good])
    ).astype(np.int16)
    return out


def levels(name):
    w = np.full(SIZE, np.nan)
    if name in WEST:
        with np.load(INPUT) as z:
            for _, y, m, file, _ in queries():
                if not file.startswith(WEST[name][0]):
                    continue
                values = z[file.split(".")[0]]
                start = tick(y, m)
                w[start : start + len(values)] = values
    else:
        for y in range(1998, 2027):
            months = (5,) if y < 2000 else (4, 5, 10) if y < 2010 else (3, 4, 5, 10, 11)
            for m in months:
                values = observations(name, y, m)[0]
                start = tick(y, m)
                w[start : start + len(values)] = values
    return w


def calibration(values, name):
    # Both endpoints must fall within the training season.
    train = np.concatenate(
        [values[tick(y, 4) + 1 : tick(y, 11) - 1] for y in range(2010, 2022)]
    )
    usable = train[train >= 0]
    cutoff = int(np.ceil(np.percentile(usable, 99)))
    assert cutoff > 0
    return {
        "source": name,
        "first": 2010,
        "last": 2021,
        "n": len(usable),
        "possible": len(train),
        "threshold_cm": cutoff / 10,
        "exceedances": int((usable >= cutoff).sum()),
    }


@dataclass
class Signal:
    peak: np.ndarray
    complete: np.ndarray
    age: np.ndarray

    def exceeds(self, threshold):
        return self.peak >= threshold


def scan(v, ticks, mid):
    """Take the largest observed change. The earliest tied midpoint wins."""
    assert len(mid) and np.max(mid) <= -2
    index = ticks[:, None] + mid
    if np.any(index < 0) or np.any(index >= len(v)):
        raise ValueError("Source record out of bounds")
    x = v[index]
    max_index = x.argmax(axis=1)
    peak = x[np.arange(len(ticks)), max_index]
    age = np.where(peak < 0, MISSING, -6 * mid[max_index])
    return Signal(peak, np.all(x >= 0, axis=1), age)


def setup():
    data, limits = {}, {}
    stats = []
    for name in (*TAGS, *SITES):
        data[name] = changes(levels(name))
        r = calibration(data[name], name)
        stats.append(r)
        limits[name] = round(10 * r["threshold_cm"])
    save("crossing_thresholds.csv", stats)
    routes = []
    for target in SITES:
        for name in TAGS:
            for floor in (5, 10):
                q = route(name, target, floor)
                mid = offsets(q["minutes"])
                q.update(
                    intervals=len(mid),
                    oldest_min=int(-6 * mid[0]),
                    newest_min=int(-6 * mid[-1]),
                )
                routes.append(q)
    save("crossing_routes.csv", routes)
    return data, limits


def signals(port, hours, data):
    (other,) = set(SITES) - {port}
    ticks = 10 * (hours - ORIGIN)
    out = {}
    for i, name in enumerate(TAGS):
        t = route(name, port)["minutes"]
        swap = route(TAGS[1 - i], port)["minutes"]
        for key, mid in {
            "direct": offsets(t),
            "hour_old": offsets(t, old=60),
            "day_old": offsets(t, old=1440),
            "swapped": offsets(swap),
            "delay12": offsets(t, extra=12),
            "floor10": offsets(route(name, port, 10)["minutes"]),
        }.items():
            out[key, name] = scan(data[name], ticks, mid)
    # Latest hour of source readings through issue minus six minutes.
    out["neighbor", other] = scan(data[other], ticks, np.arange(-10, -1))
    return out
