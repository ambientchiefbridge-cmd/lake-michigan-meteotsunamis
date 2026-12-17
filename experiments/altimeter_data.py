"""Fetch or verify the Port Inland and airport data used by the fixed transfer."""

import argparse
import calendar
import csv
import gzip
import time
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

import numpy as np
import requests

from study.audit_gauges import grid
from study.cohort import read, root
from study.crossing_inputs import request
from study.network import NAMES
from study.port_inputs import CACHE, jobs

YEARS = range(2022, 2027)
MONTHS = range(3, 12)
PORT = "Port Inland"
SITE = (45.96989, -85.87150)
GAUGE = "9087096"
MANIFEST = "altimeter_sources.csv"


def path(y):
    return root / "inputs" / f"altimeter_{y}.npz"


def sources():
    for kind, y, m, file, url in jobs(YEARS, MONTHS):
        if kind != "w":
            continue
        yield "water", y, m, file.replace("HOL", "PIN"), url.replace("9087031", GAUGE)
        args = {
            "station": NAMES,
            "data": "alti",
            "year1": y,
            "month1": m,
            "day1": 1,
            "year2": y,
            "month2": m + 1,
            "day2": 1,
            "tz": "Etc/UTC",
            "format": "onlycomma",
            "latlon": "no",
            "elev": "no",
            "missing": "M",
            "trace": "T",
            "direct": "no",
            "report_type": 1,
        }
        link = (
            requests.Request(
                "GET",
                "https://mesonet.agron.iastate.edu/cgi-bin/request/asos.py",
                params=args,
            )
            .prepare()
            .url
        )
        yield "alti", y, m, f"hf_{y}_{m:02}.csv.gz", link


def fetch(job):
    kind, y, m, file, url = job
    if kind == "water":
        result = request(("w", y, m, file, url))
        if result[4] == "unavailable":
            raise RuntimeError(file)
        return
    file = CACHE / file
    if file.is_file():
        return
    for attempt in range(4):
        try:
            time.sleep(5 + attempt * 12)
            r = requests.get(url, timeout=110)
            if r.status_code == 429:
                pause = r.headers.get("Retry-After", "")
                time.sleep(max(60, int(pause) if pause.isdigit() else 0))
            r.raise_for_status()
            if (
                not r.content.startswith(b"station,valid,alti")
                or len(r.content) < 10000
            ):
                raise ValueError(r.content[:100])
            file.write_bytes(gzip.compress(r.content, compresslevel=3, mtime=0))
            return
        except (ValueError, requests.RequestException) as exc:
            print(file.name, attempt, str(exc)[:100], flush=True)
            if attempt == 3:
                raise


def download():
    CACHE.mkdir(parents=True, exist_ok=True)

    def batch(kind):
        for job in sources():
            if job[0] == kind:
                fetch(job)
                print(job[3], flush=True)

    with ThreadPoolExecutor(2) as pool:
        list(pool.map(batch, ("water", "alti")))


def decode(raw, y, m):
    """Integer hundredths of an inch. Zero is unavailable, never interpolated."""
    data = np.zeros((len(NAMES), calendar.monthrange(y, m)[1] * 288), dtype=np.uint16)
    seen = np.zeros_like(data, dtype=bool)
    lookup = {s: j for j, s in enumerate(NAMES)}
    rows = csv.reader(raw.decode().splitlines())
    assert next(rows) == ["station", "valid", "alti"]
    for s, t, a in rows:
        if not t.startswith(f"{y}-{m:02}-") or len(t) != 16:
            raise ValueError(t)
        minute = int(t[-2:])
        assert minute % 5 == 0
        i = (int(t[8:10]) - 1) * 288 + int(t[11:13]) * 12 + minute // 5
        j = lookup[s]
        if seen[j, i]:
            raise ValueError("duplicate", s, t)
        seen[j, i] = True
        if a in ("M", ""):
            continue
        v = float(a)
        assert abs(v * 100 - round(v * 100)) < 1e-6
        if 800 < v * 33.86388667 < 1100:
            data[j, i] = round(v * 100)
    return data


def rebuild(write=False):
    manifest = []
    for y in YEARS:
        arrays = {}
        for kind, year, m, file, url in sources():
            if year != y:
                continue
            raw = gzip.decompress((CACHE / file).read_bytes())
            manifest.append(
                {
                    "series": kind,
                    "year": str(y),
                    "month": str(m),
                    "file": file,
                    "sha256": sha256(raw).hexdigest(),
                    "url": url,
                }
            )
            arrays[f"{kind}_{m:02}"] = (
                grid(raw, "w", y, m, GAUGE) if kind == "water" else decode(raw, y, m)
            )
        if write:
            np.savez_compressed(path(y), **arrays)
        with np.load(path(y)) as z:
            assert set(z.files) == set(arrays)
            for k, v in arrays.items():
                np.testing.assert_array_equal(z[k], v, err_msg=k)
        print("Verified", y, path(y).stat().st_size, flush=True)
    if write:
        with (root / MANIFEST).open("w", newline="", encoding="utf-8") as f:
            out = csv.DictWriter(f, fieldnames=list(manifest[0]), lineterminator="\n")
            out.writeheader()
            out.writerows(manifest)
    assert read(MANIFEST) == manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.download:
        download()
    rebuild(args.write)
