"""Download or verify the Sturgeon Bay Canal and Green Bay East transfer inputs."""

import argparse
import gzip
from hashlib import sha256

import numpy as np

from study.cohort import read, root
from study.port_inputs import CACHE, jobs

from .forcing_data import decode, populate
from .shoreline_data import write

CANAL = "Sturgeon Bay Canal"
COORD = (44.794693, -87.313920)
STATION = "9087072"
MANIFEST = "canal_sources.csv"
PATH = root / "inputs" / "canal.npz"
GREEN = "Green Bay East"
MACK = "Mackinaw City"
SOURCES = {
    CANAL: (STATION, "SBC", MANIFEST, PATH),
    MACK: ("9075080", "MAC", "mackinaw_sources.csv", root / "inputs" / "mackinaw.npz"),
    GREEN: (
        "9087077",
        "GBE",
        "green_bay_sources.csv",
        root / "inputs" / "green_bay.npz",
    ),
}


def queries(port=CANAL):
    station, tag, _, _ = SOURCES[port]
    for k, y, m, name, url in jobs(range(2010, 2027), range(3, 12)):
        if k == "w":
            yield k, y, m, name.replace("HOL", tag), url.replace("9087031", station)


def build(download, save, port=CANAL):
    station, _, source, path = SOURCES[port]
    if download:
        CACHE.mkdir(parents=True, exist_ok=True)
        populate(list(queries(port)))
    manifest = []
    grids = {}
    for k, y, m, file, url in queries(port):
        raw = gzip.decompress((CACHE / file).read_bytes())
        arr, duplicates = decode(raw, k, y, m, station)
        grids[f"{y}_{m:02}"] = arr
        manifest.append(
            {
                "file": file,
                "sha256": sha256(raw).hexdigest(),
                "url": url,
                "valid": str(int(np.isfinite(arr).sum())),
                "duplicate_times": str(duplicates),
            }
        )
    if save:
        write(source, manifest)
        np.savez_compressed(path, **grids)
    assert read(source) == manifest
    with np.load(path) as store:
        assert set(store.files) == set(grids)
        for key, grid in grids.items():
            np.testing.assert_array_equal(grid, store[key])
    print("Verified", len(manifest), port, "months.")


def levels(port, y, m):
    months = range(5, 10) if m == 5 else [m]
    with np.load(SOURCES[port][-1]) as data:
        return np.concatenate([data[f"{y}_{j:02}"] for j in months])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--download", action="store_true")
    cli.add_argument("--write", action="store_true")
    group = cli.add_mutually_exclusive_group()
    group.add_argument("--green-bay", action="store_true")
    group.add_argument("--mackinaw", action="store_true")
    args = cli.parse_args()
    build(
        args.download,
        args.write,
        MACK if args.mackinaw else GREEN if args.green_bay else CANAL,
    )
