"""Fetch the historical NDBC files used for the offshore comparison."""

import calendar
import csv
import gzip
import hashlib
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

DATA = Path(__file__).resolve().parents[1] / "data"
CACHE = DATA / "cache" / "ndbc"
BASE = "https://www.ndbc.noaa.gov/data/"
STATIONS = ("45024", "45161", "45029", "45002", "45007")


def jobs():
    for sid in STATIONS:
        for year in range(2012, 2026):
            yield sid, year, 0, BASE + f"historical/stdmet/{sid}h{year}.txt.gz"
        for m in range(5, 10):
            yield (
                sid,
                2026,
                m,
                BASE + f"stdmet/{calendar.month_abbr[m]}/{sid}{m}2026.txt.gz",
            )


def download(job):
    sid, year, m, url = job
    f = CACHE / url.rsplit("/", 1)[-1]
    for k in range(3):
        try:
            if not f.exists():
                time.sleep(0.4 + 1.5 * k)
                response = requests.get(url, timeout=25)
                if response.status_code == 404:
                    return sid, year, m, "absent", 0, "", url
                response.raise_for_status()
                body = response.content
            else:
                body = f.read_bytes()
            raw = gzip.decompress(body)
            if b"WSPD" not in raw[:180]:
                raise ValueError("unexpected meteorological record")
            if not f.exists():
                f.write_bytes(body)
            return (
                sid,
                year,
                m,
                "ok",
                len(raw.splitlines()) - 2,
                hashlib.sha256(raw).hexdigest(),
                url,
            )
        except (OSError, ValueError, EOFError) as exc:
            if k == 2:
                raise RuntimeError(url) from exc


def run():
    CACHE.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as ex:
        rows = list(ex.map(download, jobs()))
    with (DATA / "offshore_sources.csv").open("w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["station", "year", "month", "status", "rows", "sha256_raw", "url"])
        w.writerows(rows)
    print("Found", sum(r[3] == "ok" for r in rows), "of", len(rows))


if __name__ == "__main__":
    run()
