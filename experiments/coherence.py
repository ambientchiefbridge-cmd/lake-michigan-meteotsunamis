"""Past airport evidence and independent post-issue barometer checks."""

from collections import defaultdict
from functools import lru_cache

import numpy as np

from study.buoys import GRID
from study.cohort import save
from study.download_offshore import STATIONS
from study.network import LOCATIONS, NAMES, extra_grid
from study.network_inputs import PATH
from study.priority_features import observations
from study.recovery_features import airport_grid
from study.shore_inputs import PATH as SHORE

from . import coherence_data as source
from . import response_data as data
from . import upstream
from .forcing_data import LAKE, series
from .response import AIR
from .upstream_rank import PORT
from .upstream_watches import minute

HARBORS = (*LAKE, PORT)
MUSK = "Muskegon"
EAST = {**{s: data.SITES[s] for s in HARBORS}, MUSK: (43.228, -86.339)}
WEST = {"Kewaunee": (44.465, -87.4958), source.WEST: (43.388, -87.867)}
BUOYS = {"45007": (42.674, -87.026), "45002": (45.344, -86.411)}
EXTRA = (
    "growth",
    "width",
    "offset",
    "cosine",
    "profile_coverage",
    "fraction",
    "observable",
)


@lru_cache(maxsize=100)
def frame(port, angle):
    lat, lon = EAST[port]
    a = np.radians(angle)
    axes = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    scale = np.array([111.2 * np.cos(np.radians(lat)), 111.2])

    def xy(loc):
        return (np.asarray(loc)[..., ::-1] - [lon, lat]) * scale @ axes

    return xy(LOCATIONS), {name: xy(loc) for name, loc in {**WEST, **BUOYS}.items()}


def profile(grid, tick, tr):
    """Read aligned changes ending by the cutoff. Earlier history has no extrapolation."""
    lag = int(tr["delay"]) // 5
    speed, angle, eta, sign = (
        int(tr[k]) for k in ("speed_ms", "north_deg", "eta", "sign")
    )
    coords, _ = frame(tr["port"], angle)
    offsets = eta // 5 + np.rint(coords[:, 0] * 1000 / (speed * 300)).astype(int)
    available = (offsets >= -36) & (offsets <= -lag)
    j = np.flatnonzero(available)
    t = tick + offsets[j]
    assert min(t) >= 2 and max(t) <= tick - lag
    steps = np.round(grid[j, t] - grid[j, t - 2], 6) * sign
    ok = np.isfinite(steps)
    match = steps >= 0.75
    s = j[match]
    strength = steps[match]
    assert [NAMES[i] for i in s] == tr["stations"].split()
    assert np.array_equal(offsets[s] * 5, [int(v) for v in tr["minutes"].split()])
    np.testing.assert_allclose(
        strength, sign * np.array(tr["changes"].split(), float), atol=1e-6, rtol=0
    )
    mid = (min(offsets[s]) + max(offsets[s])) / 2
    late = offsets[s] > mid
    growth = strength[late].mean() - strength[~late].mean()
    levels = grid[:, : tick - lag + 1]
    times = tick + offsets[s, None] + np.arange(-6, 1)
    trace = levels[s[:, None], np.maximum(times, 0)]
    valid = (times[:, 0] >= 0) & np.isfinite(trace).all(axis=1)
    # Six steps along each 30-minute pressure history, aligned by passage time.
    cos = 0.0
    if valid.sum() >= 2:
        v = np.diff(trace[valid], axis=1)
        v /= np.linalg.norm(v, axis=1)[:, None]
        cos = (v @ v.T)[np.triu_indices(len(v), 1)].mean()
    cross = coords[s, 1]
    values = [
        len(s),
        strength.mean(),
        np.ptp(offsets[s]) * 5,
        speed,
        eta,
        min(abs(cross)),
        sign,
        angle,
        strength.std(),
        growth,
        np.ptp(cross),
        abs(cross.mean()),
        cos,
        valid.mean(),
        len(s) / ok.sum(),
        ok.sum(),
    ]
    return dict(zip(AIR + EXTRA, values, strict=True))


def path(tr):
    """Choose by geometry alone, including when the selected instrument is missing."""
    _, xy = frame(tr["port"], int(tr["north_deg"]))

    def earlier(name):
        return round(-xy[name][0] * 1000 / (60 * int(tr["speed_ms"])))

    def nearest(names, lo, hi):
        valid = [s for s in names if lo <= earlier(s) <= hi and abs(xy[s][1]) <= 100]
        return min(valid, key=lambda s: abs(xy[s][1])) if valid else ""

    west = nearest(WEST, 15, 180)
    travel = earlier(west) if west else 0
    buoy = nearest(BUOYS, 1, travel - 1)
    return west, travel, buoy, earlier(buoy) if buoy else 0


def peak(pressure, center, step, sign):
    """Return the strongest signed step and its time or a missing pair."""
    left = (center - 15 + step - 1) // step
    right = (center + 15) // step
    if pressure is None or left < 1 or right >= len(pressure):
        return None, None
    window = pressure[left - 1 : right + 1]
    if not np.isfinite(window).all():
        return None, None
    delta = sign * np.diff(window).round(3)
    i = int(delta.argmax())
    return float(delta[i]), (left + i) * step


def pair(w, e, travel):
    if w[0] is None or e[0] is None:
        return None
    lag = e[1] - w[1]
    return int(
        w[0] > 0.9
        and e[0] > 0.9
        and e[0] >= 0.5 * w[0]
        and lag > 0
        and abs(lag - travel) <= 15
    )


def witness(p, step, center, sign, cutoff):
    if center + 15 > cutoff:
        return None
    return peak(p, center, step, sign)[0]


def verify(tr, clock, instruments):
    sign = int(tr["sign"])
    east = clock + int(tr["eta"])
    west, travel, buoy, before = path(tr)
    e, es = instruments[tr["port"]]
    w, ws = instruments.get(west, (None, 6))
    early = witness(w, ws, east - travel, sign, clock - int(tr["delay"]))
    out = {
        "west": west,
        "travel": travel or None,
        "available_west": early,
        "buoy": buoy,
        "buoy_offset": before or None,
    }
    for name, d in (("before", -60), ("same", 0), ("after", 60)):
        local = peak(e, east + d, es, sign)
        upstream_peak = peak(w, east - travel + d, ws, sign)
        out[name] = pair(upstream_peak, local, travel)
        if d == 0:
            b, bs = instruments.get(buoy, (None, 10))
            mid = peak(b, east - before, bs, sign)
            for tag, (strength, at) in (
                ("west", upstream_peak),
                ("east", local),
                ("buoy", mid),
            ):
                out[tag + "_hpa"] = strength
                out[tag + "_minute"] = at - clock if at is not None else None
            out["strong"] = int(local[0] > 0.9) if local[0] is not None else None
            if tr["port"] != MUSK:
                assert (
                    str(out["strong"] if out["strong"] is not None else "missing")
                    == tr["on_time"]
                )
            if early is not None:
                assert early == upstream_peak[0]
    return out


def instruments(z, kwn, off, y, m):
    months = range(5, 10) if m == 5 else [m]

    def block(store, tag):
        return np.concatenate([store[f"{tag}_{y}_{mo:02}"] for mo in months])

    def decode(x):
        return np.where(x < 0, np.nan, x / 10)

    arrays = {port: (observations(port, y, m)[1], 6) for port in LAKE}
    arrays[source.WEST] = (decode(block(z, source.WEST)), 10)
    arrays["Kewaunee"] = (block(kwn, "KWNp"), 6)
    if y >= 2010:
        arrays[PORT] = (series(PORT, y, m)[1], 6)
        arrays[MUSK] = (decode(block(z, source.EAST)), 10)
    if y >= 2012 and m == 5:
        arrays.update(
            {
                s: (decode(off[y - 2012, i, :, 0]), 10)
                for i, s in enumerate(STATIONS)
                if s in BUOYS
            }
        )
    return arrays


def collect():
    # Generate fresh airport tracks for a site that has never been used for model fitting.
    external, _ = upstream.prepare({MUSK: EAST[MUSK]})
    save("coherence_muskegon.csv", external)
    grouped = defaultdict(list)
    for tr in data.records("tracks") + external:
        if tr["port"] in EAST:
            y = int(tr["year"])
            m = int(tr["issue"][5:7])
            grouped[y, 5 if 5 <= m <= 9 else m].append(tr)
    with (
        np.load(source.PATH) as z,
        np.load(SHORE) as kwn,
        np.load(PATH) as airports,
        np.load(GRID) as store,
    ):
        off = store["observations"]
        assert tuple(store["stations"]) == STATIONS
        for (y, m), tracks in sorted(grouped.items()):
            grid = np.concatenate(
                [airport_grid(y, m, False), extra_grid(airports, y, m)]
            )
            obs = instruments(z, kwn, off, y, m)
            start = upstream.origin(y, m)
            for tr in tracks:
                clock = minute(tr["issue"]) - start
                assert clock % 5 == 0
                yield {
                    "port": tr["port"],
                    "year": y,
                    "delay": int(tr["delay"]),
                    "issue": tr["issue"],
                    "arrival": tr["arrival"],
                    **{
                        k: round(float(v), 7)
                        for k, v in profile(grid, clock // 5, tr).items()
                    },
                    **verify(tr, clock, obs),
                }


if __name__ == "__main__":
    save("coherence_tracks.csv", list(collect()))
