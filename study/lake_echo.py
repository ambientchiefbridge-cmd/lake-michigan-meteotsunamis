"""Compute open-water echo area offline, using only the last frame before each check."""

import csv
import sys
from datetime import datetime
from hashlib import sha256
from io import BytesIO

import numpy as np

from .cohort import read, root
from .features import LAT, LON, kmLon, sample
from .radar import dates, frames, key


def water_mask():
    y, x = np.mgrid[0:400, 0:500]
    lon = -90 + x * 0.01
    lat = 46 - y * 0.01
    west = (LON - lon) * kmLon
    north = (lat - LAT) * 111.2
    return (
        (sample(lon, lat) >= 10) & (west >= 10) & (west <= 120) & (np.abs(north) <= 75)
    )


def compute():
    valid = water_mask()
    manifest = {q["input"]: q for q in read("radar_manifest.csv")}
    issues = sorted(
        q["utc"]
        for f in ("weather", "earlier_weather", "earlier_quiet_cases")
        for q in read(f + ".csv")
    )
    assert len(set(issues)) == len(issues) == 12960
    for issue in issues:
        nominal = dates(issue)[-1]
        k = key(nominal)
        row = [issue, k]
        if k not in manifest:
            yield row + ["missing", "", ""]
            continue
        raw = (frames / (k + ".npz")).read_bytes()
        assert sha256(raw).hexdigest() == manifest[k]["sha256_local"]
        with np.load(BytesIO(raw)) as src:
            gt = str(src["gentime"])
            if gt and datetime.fromisoformat(gt).replace(
                tzinfo=None
            ) > datetime.fromisoformat(issue):
                yield row + ["late", "", ""]
                continue
            values = src["grid"][valid]
        # Use the same planar pixel-area approximation as the original storm test.
        yield row + [
            "ok",
            round(float((values >= 14).sum()) * 1.112 * 0.01 * kmLon, 2),
            int((values > 0).sum()),
        ]


def run():
    f = root / "lake_echo.csv"
    rows = list(compute())
    header = ["utc", "frame", "status", "area35_km2", "nonzero_pixels"]
    if "--write" in sys.argv:
        with f.open("w", newline="") as out:
            csv.writer(out, lineterminator="\n").writerows([header, *rows])
    with f.open() as src:
        assert list(csv.reader(src)) == [header, *[list(map(str, r)) for r in rows]]
    print(
        "Verified",
        len(rows),
        "lake echo records;",
        sum(r[2] == "ok" for r in rows),
        "eligible latest frames.",
    )


if __name__ == "__main__":
    run()
