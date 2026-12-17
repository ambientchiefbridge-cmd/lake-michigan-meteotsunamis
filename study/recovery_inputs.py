"""Airport archive for March and November 2000-09 and radar for joint candidates."""

import calendar
import csv
import gzip
import sys
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

import numpy as np

from .archive_ports import bundle
from .cohort import read, root
from .crossing_inputs import request
from .port_inputs import AIR, CACHE, jobs, pressure
from .recovery_evidence import cases, filename
from .season_radar import CROPS
from .season_radar import run as radar
from .shore_inputs import MANIFEST as SHORE

MANIFEST = "recovery_sources.csv"
PATH = root / "inputs" / "recovery.npz"


def queries():
    return [q for q in jobs(range(2000, 2010), (3, 11)) if q[0] == "asos"]


def download():
    CACHE.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(2) as pool, (root / MANIFEST).open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["series", "year", "month", "file", "sha256", "url"])
        for r in pool.map(request, queries()):
            print(r[3], flush=True)
            w.writerow(r)
            f.flush()


def verify(write=False):
    arrays = {}
    for row, (_, y, m, file, url) in zip(read(MANIFEST), queries(), strict=True):
        assert (row["file"], row["url"], int(row["year"]), int(row["month"])) == (
            file,
            url,
            y,
            m,
        )
        if row["sha256"] == "unavailable":
            grid = np.full((len(AIR), 288 * calendar.monthrange(y, m)[1]), np.nan)
        else:
            raw = gzip.decompress((CACHE / file).read_bytes())
            assert sha256(raw).hexdigest() == row["sha256"]
            grid = pressure(raw, y, m)
        arrays[file.split(".")[0]] = grid
    if write:
        np.savez_compressed(PATH, **arrays)
    with np.load(PATH) as z:
        assert set(z.files) == set(arrays)
        for k, v in arrays.items():
            np.testing.assert_array_equal(v, z[k])
    print("Verified", len(arrays), "monthly airport grids.")


def package():
    files = [
        CACHE / r["file"]
        for source in (MANIFEST, SHORE)
        for r in read(source)
        if r["sha256"] != "unavailable"
    ]
    files.extend(
        CROPS[r["port"]].directory / (r["frame"] + ".npz")
        for r in read("recovery_frames.csv")
        if r["sha256_source"] != "unavailable"
    )
    files = sorted(set(files) | {CACHE / filename(q) for q in cases()})
    bundle(files, root.parent / "Recovery-inputs.zip")


if __name__ == "__main__":
    if "--radar" in sys.argv:
        from .recovery_features import radar_targets

        radar(
            download="--download" in sys.argv, extra=radar_targets(), archive="recovery"
        )
    elif "--bundle" not in sys.argv:
        if "--download" in sys.argv:
            download()
        verify("--write" in sys.argv)
    if "--bundle" in sys.argv:
        package()
