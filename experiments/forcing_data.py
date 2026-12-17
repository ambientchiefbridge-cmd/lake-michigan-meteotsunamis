"""Optional NOAA download and verification for the five-site weather test."""

import argparse
import gzip
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from hashlib import sha256
from threading import Lock
from time import monotonic, sleep

import numpy as np

from study.audit_gauges import grid
from study.cohort import read, root
from study.crossing_inputs import request
from study.port_inputs import CACHE, jobs
from study.priority_features import observations

from .altimeter_data import GAUGE, PORT
from .calumet import CAL, STATION
from .episodes import local_levels
from .shoreline_data import write

MEN = "Menominee"
LAKE = ("Ludington", "Holland")
SITES = {
    "Ludington": ("LUD", "9087023"),
    "Holland": ("HOL", "9087031"),
    PORT: ("PIN", GAUGE),
    CAL: ("CAL", STATION),
    MEN: ("MEN", "9087088"),
}
SOURCE = "forcing_sources.csv"


def path(port):
    return root / "inputs" / f"forcing_{SITES[port][0]}.npz"


def queries(port):
    tag, station = SITES[port]
    start = 2022 if port in LAKE else 2010
    for kind, y, m, file, url in jobs(range(start, 2027), range(3, 12)):
        url = url.replace("station=9087031", "station=" + station)
        file = file.replace("HOL", tag)
        if kind == "w" and port == MEN:
            yield kind, y, m, file, url
        if kind == "p":
            if port not in LAKE:
                yield kind, y, m, file, url
            yield (
                "wind",
                y,
                m,
                file.replace("p_", "wind_"),
                url.replace("air_pressure", "wind"),
            )


def populate(wanted):
    """Pace requests across workers and pause the batch after repeated failures."""
    lock = Lock()
    ready = monotonic()

    def fetch_one(job):
        nonlocal ready
        if (CACHE / job[3]).is_file():
            return job[3]
        for _ in range(3):
            with lock:
                sleep(max(0, ready - monotonic()))
                ready = monotonic() + 0.72
            if request(job)[4] != "unavailable":
                return job[3]
            with lock:
                ready = monotonic() + 75
        raise RuntimeError(job[3])

    with ThreadPoolExecutor(2) as pool:
        for i, _ in enumerate(pool.map(fetch_one, wanted), 1):
            if i % 50 == 0:
                print(i, "of", len(wanted), "checked", flush=True)


def decode(raw, kind, y, m, station):
    """Discard every report at ambiguous timestamps. Keep strict station and flag checks."""
    obj = json.loads(raw)
    records = obj.get("data", [])
    times = Counter(row["t"] for row in records)
    duplicate = sum(n > 1 for n in times.values())
    if duplicate:
        obj["data"] = [row for row in records if times[row["t"]] == 1]
        raw = json.dumps(obj).encode()
    return grid(raw, kind, y, m, station), duplicate


def build(download=False, save=False):
    if download:
        CACHE.mkdir(parents=True, exist_ok=True)
        wanted = [job for port in SITES for job in queries(port)]
        assert len(wanted) == len({j[3] for j in wanted})
        populate(wanted)
    manifest = []
    for port, (_, station) in SITES.items():
        arrays = {}
        for kind, y, m, file, url in queries(port):
            raw = gzip.decompress((CACHE / file).read_bytes())
            arr, duplicate = decode(raw, kind, y, m, station)
            arrays[f"{kind}_{y}_{m:02}"] = arr
            manifest.append(
                {
                    "port": port,
                    "series": kind,
                    "duplicate_times": str(duplicate),
                    "file": file,
                    "sha256": sha256(raw).hexdigest(),
                    "valid": str(int(np.isfinite(arr).sum())),
                    "url": url,
                }
            )
        if save:
            np.savez_compressed(path(port), **arrays)
        with np.load(path(port)) as loaded:
            assert set(loaded.files) == set(arrays)
            for k, v in arrays.items():
                np.testing.assert_array_equal(loaded[k], v, err_msg=k)
    if save:
        write(SOURCE, manifest)
    assert read(SOURCE) == manifest
    print("Verified", len(manifest), "monthly grids.")


@lru_cache(maxsize=20)
def series(port, y, m):
    months = range(5, 10) if m == 5 else [m]
    with np.load(path(port)) as data:

        def load(kind):
            return np.concatenate([data[f"{kind}_{y}_{m0:02}"] for m0 in months])

        w = load("w") if port == MEN else local_levels(port, y, m)
        p = observations(port, y, m)[1] if port in LAKE else load("p")
        wind = load("wind")
    assert w.shape == p.shape == wind.shape
    return w, p, wind


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--download", action="store_true")
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    build(args.download, args.write)
