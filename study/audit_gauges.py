"""Rebuild all observed grids from the archived NOAA JSON and verify every value."""

import calendar
import gzip
import hashlib
import json

import numpy as np

from .cohort import read, root


def grid(raw, series, year, month, station="9087023"):
    doc = json.loads(raw)
    result = np.full(calendar.monthrange(year, month)[1] * 240, np.nan)
    if "data" not in doc:
        assert "No data" in str(doc)
        return result
    assert str(doc["metadata"]["id"]) == station
    entries = doc["data"]
    origin = np.datetime64(f"{year}-{month:02d}-01T00:00")
    minutes = (
        np.array([a["t"] for a in entries], dtype="datetime64[m]") - origin
    ).astype(int)
    assert (
        min(minutes) >= 0
        and max(minutes) < len(result) * 6
        and len(set(minutes)) == len(entries)
    )
    field = "s" if series == "wind" else "v"
    flags = {"wind": ["0,0"], "w": ["0,0,0,0", "0,0,1,0"], "p": ["0,0,0"]}[series]
    for t, a in zip(minutes, entries):
        if (
            t % 6
            or not a.get(field)
            or a.get("f") not in flags
            or a.get("q", "v") != "v"
        ):
            continue
        result[t // 6] = float(a[field])
    return result


def jobs():
    for series, name in [
        ("w", "earlier_sources"),
        ("p", "pressure_sources"),
        ("wind", "wind_sources"),
        (None, "gauge_sources"),
    ]:
        for r in read(name + ".csv"):
            y, m = int(r["year"]), int(r["month"])
            field = series or r["series"][-1]
            digest = r.get("sha256") or r["SHA256_decompressed"]
            yield field, y, m, digest


def verify():
    count = 0
    for series, y, m, digest in jobs():
        raw = gzip.decompress(
            (root / "cache" / f"LUD{series}_{y}_{m:02}.json.gz").read_bytes()
        )
        assert hashlib.sha256(raw).hexdigest() == digest
        got = grid(raw, series, y, m)
        key = series
        filename = str(y)
        if series == "wind" or (y < 2006 and series == "p"):
            filename = "wind" if series == "wind" else "earlier_pressure"
            key = str(y)
        start = (
            int(
                (np.datetime64(f"{y}-{m:02}-01") - np.datetime64(f"{y}-05-01")).astype(
                    int
                )
            )
            * 240
        )
        with np.load(root / "inputs" / (filename + ".npz")) as f:
            want = f[key][start : start + len(got)]
        np.testing.assert_array_equal(want, got, err_msg=f"{series} {y}-{m}")
        count += 1
    print(
        f"Verified {count} original monthly NOAA responses against all saved observation grids."
    )


if __name__ == "__main__":
    verify()
