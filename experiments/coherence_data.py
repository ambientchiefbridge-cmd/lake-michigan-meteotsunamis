"""Independent ten-minute NDBC pressure series for the coherence study."""

import argparse
import calendar
import gzip
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

import numpy as np

from study.cohort import read, root
from study.download_offshore import BASE, CACHE, download

from .shoreline_data import write

PATH = root / "inputs" / "coherence.npz"
MANIFEST = "coherence_sources.csv"
WEST = "PWAW3"
EAST = "MKGM4"


def jobs():
    for name, start in ((WEST, 2000), (EAST, 2010)):
        sid = name.lower()
        for y in range(start, 2026):
            yield name, y, 0, BASE + f"historical/stdmet/{sid}h{y}.txt.gz"
        for m in range(3, 12):
            code = "0123456789abc"[m]
            yield (
                name,
                2026,
                m,
                BASE + f"stdmet/{calendar.month_abbr[m]}/{sid}{code}2026.txt.gz",
            )


def decode(raw, y, m):
    lines = raw.splitlines()
    header = lines[0].decode().split()
    assert header[1:5] == ["MM", "DD", "hh", "mm"]
    col = header.index("PRES" if "PRES" in header else "BAR")
    data = np.loadtxt(lines[1:], comments="#", usecols=(0, 1, 2, 3, 4, col), ndmin=2)
    data = data[(data[:, 0] == y) & (data[:, 1] >= 3) & (data[:, 1] <= 11)]
    if m:
        assert np.all(data[:, 1] == m)
    result = {}
    for mo in [m] if m else range(3, 12):
        a = data[(data[:, 1] == mo) & (data[:, 4] % 10 == 0)]
        tick = ((a[:, 2] - 1) * 144 + a[:, 3] * 6 + a[:, 4] / 10).astype(int)
        out = np.full(144 * calendar.monthrange(y, mo)[1], -1, np.int16)
        assert np.all((tick >= 0) & (tick < len(out)))
        valid = (a[:, 5] >= 850) & (a[:, 5] <= 1100)
        out[tick[valid]] = np.rint(10 * a[valid, 5]).astype(int)
        ix, n = np.unique(tick, return_counts=True)
        out[ix[n > 1]] = -1
        result[mo] = out
    return result


def build(fetch=False, save=False, *, sources=None, archive=PATH, ledger=MANIFEST):
    planned = list(jobs() if sources is None else sources)
    manifest = []
    grids = {}
    if fetch:
        CACHE.mkdir(exist_ok=True, parents=True)
        wanted = planned
        if not save:
            wanted = [
                j
                for j, r in zip(planned, read(ledger), strict=True)
                if r["status"] == "ok"
            ]
        with ThreadPoolExecutor(3) as workers:
            list(workers.map(download, wanted))
    for name, y, m, url in planned:
        path = CACHE / url.rsplit("/", 1)[-1]
        if path.exists():
            raw = gzip.decompress(path.read_bytes())
            arrays = decode(raw, y, m)
            digest = sha256(raw).hexdigest()
        else:
            if save and not fetch:
                raise ValueError("Use --download when creating the source manifest")
            arrays = {}
            digest = ""
        n = 0
        for mo in [m] if m else range(3, 12):
            values = arrays.get(
                mo, np.full(144 * calendar.monthrange(y, mo)[1], -1, np.int16)
            )
            n += int(np.sum(values >= 0))
            grids[f"{name}_{y}_{mo:02}"] = values
        manifest.append(
            {
                "station": name,
                "year": str(y),
                "month": str(m),
                "status": "ok" if digest else "absent",
                "valid": str(n),
                "sha256_raw": digest,
                "url": url,
            }
        )
    if save:
        write(ledger, manifest)
        np.savez_compressed(archive, **grids)
    assert read(ledger) == manifest
    with np.load(archive) as z:
        assert set(grids) == set(z.files)
        for k, v in grids.items():
            np.testing.assert_array_equal(z[k], v)
    print(
        "Verified",
        sum(bool(r["sha256_raw"]) for r in manifest),
        "of",
        len(manifest),
        "requested files.",
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--download", action="store_true")
    cli.add_argument("--write", action="store_true")
    opts = cli.parse_args()
    build(opts.download, opts.write)
