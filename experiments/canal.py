"""Download or independently verify the Sturgeon Bay Canal transfer input."""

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


def queries():
    for k, y, m, name, url in jobs(range(2010, 2027), range(3, 12)):
        if k == "w":
            yield k, y, m, name.replace("HOL", "SBC"), url.replace("9087031", STATION)


def build(download, save):
    if download:
        CACHE.mkdir(parents=True, exist_ok=True)
        populate(list(queries()))
    manifest = []
    grids = {}
    for k, y, m, file, url in queries():
        raw = gzip.decompress((CACHE / file).read_bytes())
        arr, duplicates = decode(raw, k, y, m, STATION)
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
        write(MANIFEST, manifest)
        np.savez_compressed(PATH, **grids)
    assert read(MANIFEST) == manifest
    with np.load(PATH) as store:
        assert set(store.files) == set(grids)
        for key, grid in grids.items():
            np.testing.assert_array_equal(grid, store[key])
    print("Verified", len(manifest), "Sturgeon Bay Canal months.")


def levels(port, y, m):
    assert port == CANAL
    months = range(5, 10) if m == 5 else [m]
    with np.load(PATH) as data:
        return np.concatenate([data[f"{y}_{j:02}"] for j in months])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--download", action="store_true")
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    build(args.download, args.write)
