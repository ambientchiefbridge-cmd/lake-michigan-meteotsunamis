"""Spring and fall observations. Keep every month on its own UTC clock."""

import calendar
import csv
import gzip
import sys
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

import numpy as np

from .audit_gauges import grid
from .cohort import read, records, root
from .port_inputs import AIR, CACHE, fetch, jobs, pressure

YEARS = range(2010, 2027)
MONTHS = (4, 10)
PORTS = {"Ludington": ("LUD", "9087023"), "Holland": ("HOL", "9087031")}
INPUT = root / "inputs" / "april_october.npz"
EARLY = root / "inputs" / "early_seasons.npz"
OUTER = root / "inputs" / "march_november.npz"
NEW_MONTHS = (3, 11)


def group(early=False, outer=False):
    if early and outer:
        raise ValueError("Choose only one archive")
    return "outer" if outer else ("early" if early else "season")


def source(year, month=None):
    if month in NEW_MONTHS:
        return OUTER
    return EARLY if year < 2010 else INPUT


def queries(early=False, outer=False):
    for s, y, m, file, url in jobs(
        range(2000, 2010) if early else YEARS, NEW_MONTHS if outer else MONTHS
    ):
        if s == "asos":
            yield s, y, m, file, url
        else:
            for tag, station in PORTS.values():
                yield (
                    s,
                    y,
                    m,
                    file.replace("HOL", tag),
                    url.replace("station=9087031", "station=" + station),
                )


def download(early=False, outer=False):
    CACHE.mkdir(exist_ok=True, parents=True)
    with (
        ThreadPoolExecutor(3) as pool,
        (root / (group(early, outer) + "_sources.csv")).open("w", newline="") as f,
    ):
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["series", "year", "month", "file", "sha256", "url"])
        for i, r in enumerate(pool.map(fetch, queries(early, outer))):
            out.writerow(r)
            f.flush()
            if i % 20 == 0:
                print(i, r[3], flush=True)


def rebuild(write=False, early=False, outer=False):
    arrays = {}
    ids = dict(PORTS.values())
    for r, (s, y, m, file, url) in zip(
        read(group(early, outer) + "_sources.csv"),
        queries(early, outer),
        strict=True,
    ):
        assert (r["file"], r["url"]) == (file, url)
        if r["sha256"] == "unavailable":
            days = calendar.monthrange(y, m)[1]
            a = np.full((len(AIR), 288 * days) if s == "asos" else 240 * days, np.nan)
        else:
            raw = gzip.decompress((CACHE / file).read_bytes())
            assert sha256(raw).hexdigest() == r["sha256"]
            a = (
                pressure(raw, y, m)
                if s == "asos"
                else grid(raw, s, y, m, ids[file[:3]])
            )
        arrays[file.split(".")[0]] = a
    target = OUTER if outer else (EARLY if early else INPUT)
    if write:
        np.savez_compressed(target, **arrays)
    with np.load(target) as z:
        assert set(arrays) == set(z.files)
        for k, v in arrays.items():
            np.testing.assert_array_equal(z[k], v, err_msg=k)
    print("Verified", len(arrays), "monthly sources.")


def data(port, year, month):
    tag = PORTS[port][0]
    with np.load(source(year, month)) as z:
        return tuple(z[f"{tag}{s}_{year}_{month:02}"] for s in "wp")


def clock(port, early=False, outer=False):
    return [
        q
        for y in (range(2000, 2010) if early else YEARS)
        for m in (NEW_MONTHS if outer else MONTHS)
        for q in records([y], lambda yr, month=m: data(port, yr, month), m)
    ]


if __name__ == "__main__":
    if "--download" in sys.argv:
        download("--early" in sys.argv, "--outer" in sys.argv)
    rebuild("--write" in sys.argv, "--early" in sys.argv, "--outer" in sys.argv)
