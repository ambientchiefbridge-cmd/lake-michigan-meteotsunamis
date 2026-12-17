"""Collect and verify the two Wisconsin water-level series for the crossing test."""

import calendar
import csv
import gzip
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

import numpy as np
import requests

from .audit_gauges import grid
from .cohort import read, root
from .port_inputs import CACHE, fetch, jobs
from .season_inputs import PORTS

WEST = {
    "Milwaukee": ("MKE", "9087057", 43.00200, -87.88760),
    "Kewaunee": ("KEW", "9087068", 44.46397, -87.50103),
}
INPUT = root / "inputs" / "wisconsin.npz"
SOURCES = "crossing_sources.csv"
EXTRA = root / "inputs" / "crossing_check.npz"
ALL_PORTS = {**WEST, **PORTS}
workers = threading.local()


def queries(check=False):
    for y in range(1998, 2027):
        months = (
            range(5, 10) if y < 2000 else range(4, 11) if y < 2010 else range(3, 12)
        )
        if check:
            if not 2000 <= y <= 2009:
                continue
            months = (3, 11)
        for series, year, m, file, url in jobs([y], months):
            if series != "w":
                continue
            for tag, station, *_ in (ALL_PORTS if check else WEST).values():
                yield (
                    series,
                    year,
                    m,
                    file.replace("HOL", tag),
                    url.replace("station=9087031", "station=" + station),
                )


def request(job):
    if not hasattr(workers, "client"):
        workers.client = requests.Session()
    return fetch(job, workers.client)


def download(check=False):
    CACHE.mkdir(exist_ok=True, parents=True)
    with (
        ThreadPoolExecutor(3) as pool,
        (root / ("crossing_check_sources.csv" if check else SOURCES)).open(
            "w", newline=""
        ) as f,
    ):
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["series", "year", "month", "file", "sha256", "url"])
        for i, row in enumerate(pool.map(request, queries(check)), 1):
            writer.writerow(row)
            f.flush()
            if i % 25 == 0:
                print(i, row[3], flush=True)


def rebuild(write=False, check=False):
    ids = {v[0]: v[1] for v in ALL_PORTS.values()}
    source = "crossing_check_sources.csv" if check else SOURCES
    target = EXTRA if check else INPUT
    arrays = {}
    for r, job in zip(read(source), queries(check), strict=True):
        series, y, m, file, url = job
        assert (r["file"], r["url"], int(r["year"]), int(r["month"])) == (
            file,
            url,
            y,
            m,
        )
        if r["sha256"] == "unavailable":
            w = np.full(240 * calendar.monthrange(y, m)[1], np.nan)
        else:
            raw = gzip.decompress((CACHE / file).read_bytes())
            assert sha256(raw).hexdigest() == r["sha256"]
            w = grid(raw, series, y, m, ids[file[:3]])
        arrays[file.split(".")[0]] = w
    if write:
        np.savez_compressed(target, **arrays)
    with np.load(target) as z:
        assert set(z.files) == set(arrays)
        for k, v in arrays.items():
            np.testing.assert_array_equal(z[k], v, err_msg=k)
    print("Verified", len(arrays), "monthly water-level grids.")


if __name__ == "__main__":
    if "--download" in sys.argv:
        download("--check" in sys.argv)
    rebuild("--write" in sys.argv, "--check" in sys.argv)
