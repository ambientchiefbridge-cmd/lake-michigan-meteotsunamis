"""Rebuild a small subset of public NOAA MADIS hourly files for the timing audit."""

import argparse
import csv
import gzip
import io
from datetime import UTC, datetime, timedelta
from hashlib import sha256

import numpy as np
import requests
from scipy.io import netcdf_file

from .cohort import read, root
from .network import LOCATIONS, NAMES

BASE = "https://madis-data.ncep.noaa.gov/madisPublic/data/archive"
CACHE = root / "cache" / "madis"
PATH = root / "inputs" / "madis.npz"
MANIFEST = root / "madis_sources.csv"
CUTOFF = "2015-10-28"
# These hours are absent from the two archived directory listings.
GAPS = {f"20230405_{h:02}00" for h in range(5, 9)} | {
    f"20240417_{h:02}00" for h in range(5)
}


def issues():
    return {
        datetime.fromisoformat(r["utc"]).replace(tzinfo=UTC)
        for r in read("timing_flags.csv")
        if r["0_nominal"] == "1" and r["utc"] >= CUTOFF
    }


def hours(issue):
    # First ten-minute change ends at -180, requiring the previous hour too.
    return [issue - timedelta(hours=h) for h in (4, 3, 2, 1)]


def extract(raw, hour):
    """Rows are airports in NAMES order. Keep the value, receipt lag and QC code."""
    grid = np.full((3, len(NAMES), 12), np.nan)
    with netcdf_file(io.BytesIO(raw), mmap=False) as nc:
        v = nc.variables
        assert v["altimeter"].units == b"pascal"
        ids = v["stationId"][:].copy().view("S6").ravel()
        for j, (station, (lat, lon)) in enumerate(zip(NAMES, LOCATIONS, strict=True)):
            for k in np.flatnonzero(ids == ("K" + station).encode()):
                assert abs(v["latitude"][k] - lat) < 0.05
                assert abs(v["longitude"][k] - lon) < 0.05
                obs = v["observationTime"][k]
                dt = obs - hour.timestamp()
                assert 0 <= dt < 3600 and dt % 300 == 0
                i = int(dt // 300)
                value = float(v["altimeter"][k])
                if not 80000 < value < 110000:
                    continue
                assert np.isnan(grid[0, j, i]), (station, obs)
                lag = v["receivedTime"][k] - obs
                grid[:, j, i] = (
                    value / 100,
                    lag if 0 <= lag < 1e9 else np.nan,
                    int(v["altimeterDD"][k] == b"V"),
                )
    return grid


def rebuild(download=False, write=False):
    if download:
        CACHE.mkdir(parents=True, exist_ok=True)
    manifest, arrays = [], {}
    for t in sorted({h for issue in issues() for h in hours(issue)}):
        key = f"{t:%Y%m%d_%H00}"
        url = f"{BASE}/{t:%Y/%m/%d}/LDAD/hfmetar/netCDF/{key}.gz"
        if key in GAPS:
            manifest.append({"hour": key, "sha256_netcdf": "unavailable", "url": url})
            continue
        path = CACHE / (key + ".gz")
        if download and not path.exists():
            r = requests.get(url, timeout=60)
            r.raise_for_status()
            if not gzip.decompress(r.content).startswith(b"CDF"):
                raise ValueError(url)
            path.write_bytes(r.content)
        raw = gzip.decompress(path.read_bytes())
        manifest.append(
            {"hour": key, "sha256_netcdf": sha256(raw).hexdigest(), "url": url}
        )
        arrays[key] = extract(raw, t)
    if write:
        np.savez_compressed(PATH, **arrays)
        with MANIFEST.open("w", newline="", encoding="utf-8") as f:
            out = csv.DictWriter(f, fieldnames=list(manifest[0]), lineterminator="\n")
            out.writeheader()
            out.writerows(manifest)
    assert read(MANIFEST.name) == manifest
    with np.load(PATH) as z:
        assert set(z.files) == set(arrays)
        for k, v in arrays.items():
            np.testing.assert_array_equal(z[k], v, err_msg=k)
    print("Verified", len(arrays), "MADIS hours.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--write", action="store_true")
    rebuild(**vars(parser.parse_args()))
