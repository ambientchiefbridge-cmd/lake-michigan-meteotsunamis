"""Source audit for paired pressure and water observations on the Wisconsin shore."""

import calendar
import csv
import gzip
import sys
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

import numpy as np

from .audit_gauges import grid
from .cohort import read, root
from .crossing_inputs import queries, request
from .port_inputs import CACHE

PATH = root / "inputs" / "shore_pressure.npz"
MANIFEST = "shore_pressure_sources.csv"
IDS = {"KWN": "9087069"}


def jobs():
    for extra in (False, True):
        for _, y, m, file, url in queries(extra):
            if not file.startswith("KEW"):
                continue
            yield (
                "p",
                y,
                m,
                file.replace("KEWw_", "KWNp_"),
                url.replace("station=9087068", "station=9087069")
                .replace("product=water_level", "product=air_pressure")
                .replace("&datum=IGLD", ""),
            )


def download():
    CACHE.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(2) as pool, (root / MANIFEST).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["series", "year", "month", "file", "sha256", "url"])
        for i, r in enumerate(pool.map(request, jobs()), 1):
            w.writerow(r)
            f.flush()
            if i % 25 == 0:
                print(i, r[3], flush=True)


def verify(write=False):
    arrays = {}
    for row, (s, y, m, file, url) in zip(read(MANIFEST), jobs(), strict=True):
        assert (
            row["series"],
            row["file"],
            row["url"],
            int(row["year"]),
            int(row["month"]),
        ) == (s, file, url, y, m)
        if row["sha256"] == "unavailable":
            values = np.full(240 * calendar.monthrange(y, m)[1], np.nan)
        else:
            raw = gzip.decompress((CACHE / file).read_bytes())
            assert sha256(raw).hexdigest() == row["sha256"]
            values = grid(raw, s, y, m, IDS[file[:3]])
        arrays[file.split(".")[0]] = values
    if write:
        np.savez_compressed(PATH, **arrays)
    with np.load(PATH) as z:
        assert set(z.files) == set(arrays)
        for k, v in arrays.items():
            np.testing.assert_array_equal(v, z[k])
    print("Verified", len(arrays), "monthly gauge pressure grids.")


if __name__ == "__main__":
    if "--download" in sys.argv:
        download()
    verify("--write" in sys.argv)
