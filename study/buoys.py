"""Build 10-minute NDBC grids and pre-issue forcing indicators."""

import gzip
import hashlib
import sys

import numpy as np

from .cohort import read, root
from .download_offshore import CACHE, STATIONS

TICKS = 153 * 24 * 6
GRID = root / "inputs" / "offshore.npz"


def ocean_grids():
    # Years, stations, May--September ticks, (pressure, speed, direction).
    result = np.full((15, len(STATIONS), TICKS, 3), np.nan, dtype=float)
    seen = np.zeros(result.shape[:-1], bool)
    for row in read("offshore_sources.csv"):
        if row["status"] != "ok":
            continue
        year = int(row["year"])
        st = STATIONS.index(row["station"])
        src = CACHE / row["url"].split("/")[-1]
        b = gzip.decompress(src.read_bytes())
        assert hashlib.sha256(b).hexdigest() == row["sha256_raw"]
        fields = b.split(b"\n", 1)[0].decode().split()
        assert fields[:5] == ["#YY", "MM", "DD", "hh", "mm"], (src, fields)
        cols = [fields.index(x) for x in ("PRES", "WSPD", "WDIR")]
        raw = np.loadtxt(
            b.splitlines(), comments="#", usecols=[0, 1, 2, 3, 4] + cols, ndmin=2
        )
        raw = raw[
            (raw[:, 0] == year)
            & (raw[:, 1] >= 5)
            & (raw[:, 1] <= 9)
            & (raw[:, 4] % 10 == 0)
        ]
        if not len(raw):
            continue
        if row["month"] != "0":
            assert (raw[:, 1] == int(row["month"])).all()
        days = np.array([0, 31, 61, 92, 123])[raw[:, 1].astype(int) - 5] + raw[:, 2] - 1
        indices = ((days * 24 + raw[:, 3]) * 6 + raw[:, 4] / 10).astype(int)
        assert np.all((indices >= 0) & (indices < TICKS))
        assert not seen[year - 2012, st, indices].any()
        local = result[year - 2012, st]
        seen[year - 2012, st, indices] = True
        measures = raw[:, 5:].copy()
        for j, (lo, hi) in enumerate([(850, 1100), (0, 75), (0, 360)]):
            measures[(measures[:, j] < lo) | (measures[:, j] > hi), j] = np.nan
        # Drop duplicated instants rather than pick among reports.
        ix, n = np.unique(indices, return_counts=True)
        local[indices] = measures
        local[ix[n > 1]] = np.nan
    return result


def signals(grid, origins, extra_delay=0):
    """One row per issue. No interpolation, no reports at or after issue."""
    assert extra_delay >= 0 and extra_delay % 10 == 0
    ix = np.asarray(origins)[:, None] + np.arange(-6, 0) - extra_delay // 10
    history = grid[ix.clip(0, len(grid) - 1)].copy()
    history[(ix < 0) | (ix >= len(grid))] = np.nan
    pressure, speed, direction = history.transpose(2, 0, 1)
    good = np.isfinite(history).all(axis=-1)
    adjacent = good[:, :-1] & good[:, 1:]
    ready = (
        (good.sum(axis=1) >= 4) & good[:, -2:].any(axis=1) & (adjacent.sum(axis=1) >= 2)
    )
    u = -speed * np.sin(np.deg2rad(direction))
    v = -speed * np.cos(np.deg2rad(direction))

    def maximum(values, mask):
        return np.where(ready, np.where(mask, values, -np.inf).max(axis=1), np.nan)

    dp = maximum(abs(np.diff(pressure)), adjacent)
    wind = maximum(speed, good)
    dv = maximum(np.hypot(np.diff(u), np.diff(v)), adjacent)
    return np.column_stack([dp, wind, dv])


def main():
    result = ocean_grids()
    if "--write" in sys.argv:
        # All selected NDBC fields have at most one decimal place.
        encoded = np.where(np.isnan(result), -1, np.rint(result * 10)).astype(np.int16)
        np.savez_compressed(GRID, observations=encoded, stations=STATIONS)
    with np.load(GRID) as g:
        assert tuple(g["stations"]) == STATIONS
        loaded = g["observations"]
        np.testing.assert_array_equal(np.where(loaded < 0, np.nan, loaded / 10), result)
    for j, sid in enumerate(STATIONS):
        print(sid, np.isfinite(result[:, j]).sum(axis=(0, 1)))


if __name__ == "__main__":
    main()
