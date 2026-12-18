"""Causal estimates of evolving pressure and the resulting harbor ranges."""

from collections import defaultdict
from functools import cache

import numpy as np

from study.cohort import read, save
from study.network import LOCATIONS, NAMES, extra_grid
from study.network_inputs import PATH
from study.recovery_features import airport_grid

from . import canal, evolution_data, lake, response_data, upstream
from .energy import ANGLES, SPEEDS
from .response import key
from .upstream_watches import minute

PHASE = np.arange(-25, 31, 5)
FAMILIES = ("step", "support", "uniform", "spatial", "fade", "flip")
# Earliest sampled time minus latest increment, through latest minus earliest.
RELATIVE = np.arange(-85, 115)
STRAITS = {canal.MACK: (45.77722, -84.72111)}
SITES = {**response_data.SITES, **evolution_data.SITES, **STRAITS}


def xy(latlon):
    lat, lon = np.asarray(latlon).T
    return np.stack([(lon + 88) * lake.EAST, (lat - 46.09) * lake.NORTH], axis=-1)


class Mesh:
    """North, center and south rows with a west and east endpoint each."""

    def __init__(self, g):
        self.lo = g.xy.min(axis=0)
        self.width = np.ptp(g.xy, axis=0)
        knots = self.lo + self.width * np.array(
            [(x, y) for y in (1, 0.5, 0) for x in (0, 1)]
        )
        d2 = np.sum((knots[:, None, :] - xy(LOCATIONS)) ** 2, axis=-1)
        self.kernel = np.exp(-0.5 * d2 / 125000**2)
        self.load = self.weights(g.xy).T.copy()
        self.target = {p: self.weights(xy(loc)) for p, loc in SITES.items()}
        np.testing.assert_allclose(self.load.sum(axis=0), 1, atol=1e-12)

    def weights(self, points):
        x, y = np.clip((points - self.lo) / self.width, 0, 1).T
        return np.stack(
            [
                a * b
                for a in (
                    np.maximum(2 * y - 1, 0),
                    1 - np.abs(2 * y - 1),
                    np.maximum(1 - 2 * y, 0),
                )
                for b in (1 - x, x)
            ],
            axis=-1,
        )


@cache
def travel(port, speed, angle):
    lat, lon = SITES[port]
    km = (np.asarray(LOCATIONS)[:, ::-1] - [lon, lat]) * [
        111.2 * np.cos(np.radians(lat)),
        111.2,
    ]
    return np.rint(km @ lake.vector(angle) * 1000 / (speed * 300)).astype(int)


def fields(grid, tick, tr, mesh):
    """Restrict the input before indexing any pressure, including trailing phases."""
    lag = int(tr["delay"]) // 5
    past = grid[:, : tick - lag + 1]
    sign = int(tr["sign"])
    shift = (
        travel(tr["port"], int(tr["speed_ms"]), int(tr["north_deg"]))
        + int(tr["eta"]) // 5
    )
    passed = (shift >= -36) & (shift <= -lag)
    station = np.flatnonzero(passed)
    hit = tick + shift[station]
    assert len(station) >= 4 and min(hit) >= 2 and max(hit) < past.shape[1]
    change = sign * np.round(past[station, hit] - past[station, hit - 2], 6)
    support = change >= 0.75
    assert [NAMES[i] for i in station[support]] == tr["stations"].split()
    assert abs(change[support].sum() - float(tr["strength"])) < 1e-5
    end = hit[:, None] + PHASE // 5
    allowed = (end >= 1) & (end < past.shape[1])
    j = end.clip(1, past.shape[1] - 1)
    step = sign * (past[station[:, None], j] - past[station[:, None], j - 1])
    good = allowed & np.isfinite(step)
    delta = np.where(good, step, 0.0)

    def mean(mask):
        avg = delta[mask].sum(axis=0) / np.maximum(1, good[mask].sum(axis=0))
        return np.broadcast_to(avg, (6, len(PHASE)))

    kernel = mesh.kernel[:, station]
    numer = kernel @ delta
    denom = kernel @ good.astype(float)
    spatial = np.divide(numer, denom, out=np.zeros_like(numer), where=denom > 0)
    fade = numer / (1 + denom)
    histories = np.stack(
        (mean(support), mean(slice(None)), spatial, fade, fade[[4, 5, 2, 3, 0, 1]])
    )
    counts = good.sum(axis=0)
    return histories, {
        "passed": len(station),
        "at_jump": int(np.isfinite(change).sum()),
        "tail_30": int(counts[-1]),
        "phases": int((counts > 0).sum()),
    }


def tracks(rows, mesh, *, include_past=False):
    grouped = defaultdict(list)
    for tr in rows:
        m = int(tr["issue"][5:7])
        grouped[int(tr["year"]), 5 if 5 <= m <= 9 else m].append(tr)
    with np.load(PATH) as archive:
        for (y, m), group in sorted(grouped.items()):
            grid = np.concatenate(
                [airport_grid(y, m, False), extra_grid(archive, y, m)]
            )
            start = upstream.origin(y, m)
            for tr in group:
                clock = minute(tr["issue"]) - start
                assert clock % 5 == 0
                values, coverage = fields(grid, clock // 5, tr, mesh)
                if include_past:
                    end = clock // 5 - int(tr["delay"]) // 5 + 1
                    yield tr, values, coverage, grid[:, :end]
                else:
                    yield tr, values, coverage


def responses(
    g,
    mesh,
    periods,
    balance,
    relative=RELATIVE,
    outflow=None,
    *,
    unfiltered=None,
    native=None,
):
    """One five-minute unit step per knot and plane. Linearity covers every history."""
    ports = sorted(periods)
    targets, nodes, _ = lake.points(g, {p: SITES[p] for p in ports})
    for angle in ANGLES:
        direction = lake.vector(angle)
        along = g.xy @ direction
        for speed in SPEEDS:
            finish = (along - along.min()) / speed + 600
            arrival = (targets @ direction - along.min()) / speed + 600
            until = max(finish.max(), arrival.max()) + relative[-1] * 60 + g.dt
            traces = np.empty((len(ports), 6, len(relative)))
            if unfiltered is not None:
                cells = np.empty_like(traces)
            for j, weight in enumerate(mesh.load):
                t, x, w, e, drift = lake.simulate(
                    g, finish, nodes, until, loading=weight, rise=300, outflow=outflow
                )
                assert w > 0 and abs(w - e) < 1e-9 * w and abs(drift) < 1e-12
                balance.append(
                    {
                        "north_deg": angle,
                        "speed_ms": speed,
                        "node": j,
                        "work_kj": round(float(w / 1000)),
                        "energy_kj": round(float(e / 1000)),
                        "volume_pass": 1,
                        "balance_pass": 1,
                    }
                )
                for i, p in enumerate(ports):
                    if native is not None:
                        name = f"{p}_{speed}_{angle}"
                        if j == 0:
                            native[name] = np.empty((6, len(t) + 1))
                        # Preserve the arrival offset and native solver samples.
                        native[name][j, 0] = arrival[i]
                        native[name][j, 1:] = x[:, i]
                    if unfiltered is not None:
                        cells[i, j] = 100 * np.interp(
                            arrival[i] + 60 * relative, t, x[:, i], left=0
                        )
                    y = lake.oscillator(x[:, i], g.dt, periods[p])
                    traces[i, j] = 100 * np.interp(
                        arrival[i] + 60 * relative, t, y, left=0
                    )
            if unfiltered is not None:
                unfiltered.update(
                    {f"{p}_{speed}_{angle}": cells[i] for i, p in enumerate(ports)}
                )
            for p, curve in zip(ports, traces, strict=True):
                yield (p, speed, angle), curve


def water(tr, profiles, curve):
    start = 30 + (-int(tr["issue"][-2:])) % 6 - int(tr["eta"])
    times = start + 6 * np.arange(15)
    index = times[None, :] - PHASE[:, None] - RELATIVE[0]
    assert 0 <= index.min() <= index.max() < len(RELATIVE)
    levels = np.einsum("mks,kst->mt", profiles, curve[:, index])
    windows = np.lib.stride_tricks.sliding_window_view(levels, 6, axis=1)
    return np.ptp(windows, axis=2).max(axis=1)


def run():
    g = lake.lake("base")
    mesh = Mesh(g)
    periods = {r["port"]: 720 / int(r["bin"]) for r in read("energy_sites.csv")}
    balance = []
    bank = dict(responses(g, mesh, periods, balance))
    save("evolution_balance.csv", balance)
    step = {key(r): r["coupled"] for r in read("energy_predictions.csv")}
    forecasts = []
    for tr, profiles, coverage in tracks(response_data.records("tracks"), mesh):
        p, d, issue = key(tr)
        curve = bank[p, int(tr["speed_ms"]), int(tr["north_deg"])]
        results = water(tr, profiles, curve)
        forecasts.append(
            {
                "port": p,
                "delay": d,
                "issue": issue,
                **coverage,
                "step": step.pop(key(tr)),
                **dict(
                    zip(
                        FAMILIES[1:], (round(float(v), 5) for v in results), strict=True
                    )
                ),
            }
        )
    assert not step
    save("evolution_predictions.csv", forecasts)


if __name__ == "__main__":
    run()
