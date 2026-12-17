"""Added airport barometers from five-minute IEM samples, with source verification."""

import csv
import gzip
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

import numpy as np
import requests

from .archive_ports import bundle
from .cohort import read, root
from .crossing_inputs import request
from .port_inputs import CACHE, jobs, pressure

PATH = root / "inputs" / "network.npz"
MANIFEST = "network_sources.csv"
NEW = {
    "RFD": (42.1915, -89.0876),
    "ORD": (41.9602, -87.9316),
    "MLI": (41.4485, -90.5075),
    "LSE": (43.8792, -91.2530),
    "ENW": (42.5950, -87.9381),
    "UGN": (42.4255, -87.8633),
    "LNR": (43.2119, -90.1798),
    "DPA": (41.9078, -88.2486),
    "DBQ": (42.3984, -90.7091),
    "RST": (43.9041, -92.4916),
    "IMT": (45.8184, -88.1146),
    "RHI": (45.6312, -89.4675),
    "EAU": (44.8658, -91.4843),
}


def queries():
    names = "&".join("station=" + s for s in NEW)
    for kind, y, m, file, url in jobs(range(2000, 2027), range(3, 12)):
        if kind == "asos":
            yield (
                kind,
                y,
                m,
                "network_" + file,
                url.split("?")[0] + "?" + names + "&tz=" + url.split("&tz=")[1],
            )


def capture(job):
    row = request(job)
    if row[4] == "unavailable":
        # Keep verified empty responses distinct from a failed transfer.
        path = CACHE / row[3]
        if path.exists():
            raw = gzip.decompress(path.read_bytes())
        else:
            res = requests.get(row[-1], timeout=65)
            res.raise_for_status()
            raw = res.content
        if raw.strip() != b"station,station_name,lat,lon,valid(UTC),pres1,pres2,pres3":
            raise ValueError("Unresolved download", row[3])
        path.write_bytes(gzip.compress(raw, mtime=0))
        row[4] = sha256(raw).hexdigest()
    return row


def download():
    CACHE.mkdir(exist_ok=True, parents=True)
    with ThreadPoolExecutor(3) as pool, (root / MANIFEST).open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["series", "year", "month", "file", "sha256", "url"])
        for i, row in enumerate(pool.map(capture, queries()), 1):
            writer.writerow(row)
            f.flush()
            if i % 10 == 0:
                print(i, row[3], flush=True)


def rebuild(write=False, follow=False):
    arrays = {}
    for i, (s, y, m, file, url) in enumerate(queries()):
        while True:
            manifest = read(MANIFEST)
            if i < len(manifest):
                break
            if not follow:
                raise ValueError("incomplete manifest")
            time.sleep(3)
        q = manifest[i]
        assert (q["series"], int(q["year"]), int(q["month"]), q["file"], q["url"]) == (
            s,
            y,
            m,
            file,
            url,
        )
        raw = gzip.decompress((CACHE / file).read_bytes())
        assert sha256(raw).hexdigest() == q["sha256"]
        values = pressure(raw, y, m, tuple(NEW), np.asarray(list(NEW.values())))
        arrays[f"{y}_{m:02}"] = values
        if (i + 1) % 20 == 0:
            print("verified", i + 1, flush=True)
    assert len(arrays) == len(manifest)
    if write:
        np.savez_compressed(PATH, **arrays)
    with np.load(PATH) as z:
        assert set(z.files) == set(arrays)
        for k, v in arrays.items():
            np.testing.assert_array_equal(z[k], v)
    print("Verified", len(arrays), "monthly grids.")


def package():
    files = [
        CACHE / q["file"] for f in (MANIFEST, "network_legacy.csv") for q in read(f)
    ]
    from .network_evidence import previous

    files.extend(CACHE / k for k in previous())
    bundle(files, root.parent / "Network-inputs.zip")


if __name__ == "__main__":
    if "--download" in sys.argv:
        download()
    if "--verify" in sys.argv or "--write" in sys.argv or len(sys.argv) == 1:
        rebuild("--write" in sys.argv, "--follow" in sys.argv)
    if "--bundle" in sys.argv:
        package()
