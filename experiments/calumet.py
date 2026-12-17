"""Original, verified NOAA six-minute water levels for the southern transfer."""

import argparse
import gzip
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

import numpy as np

from study.audit_gauges import grid
from study.cohort import read, root
from study.crossing_inputs import request
from study.port_inputs import CACHE, jobs

from .shoreline_data import write

CAL = "Calumet Harbor"
STATION = "9087044"
SOURCE = "calumet_sources.csv"
PATH = root / "inputs" / "calumet.npz"


def sources():
    for kind, y, m, f, url in jobs(range(2010, 2027), range(3, 12)):
        if kind == "w":
            yield (kind, y, m, f.replace("HOL", "CAL"), url.replace("9087031", STATION))


def build(download=False, save=False):
    if download:
        CACHE.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(3) as pool:
            for item in pool.map(request, sources()):
                if item[4] == "unavailable":
                    raise RuntimeError(item[3])
    manifest = []
    arrays = {}
    for _, y, m, f, url in sources():
        data = gzip.decompress((CACHE / f).read_bytes())
        water = grid(data, "w", y, m, STATION)
        arrays[f"{y}_{m:02}"] = water
        manifest.append(
            {
                "file": f,
                "sha256": sha256(data).hexdigest(),
                "url": url,
                "valid": str(int(np.isfinite(water).sum())),
            }
        )
    if save:
        write(SOURCE, manifest)
        np.savez_compressed(PATH, **arrays)
    assert read(SOURCE) == manifest
    with np.load(PATH) as z:
        assert set(z.files) == set(arrays)
        for k, w in arrays.items():
            np.testing.assert_array_equal(w, z[k])
    print("Verified", len(arrays), "Calumet months.")


def levels(year, month):
    group = range(5, 10) if month == 5 else [month]
    with np.load(PATH) as z:
        return np.concatenate([z[f"{year}_{m:02}"] for m in group])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--download", action="store_true")
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    build(args.download, args.write)
