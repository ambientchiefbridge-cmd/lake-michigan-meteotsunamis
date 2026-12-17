"""Check whether the requested five-minute pressure product covers 1998 and 1999."""

import csv
import gzip
import sys
import time
from hashlib import sha256

import requests

from .cohort import read, root
from .network_inputs import queries
from .port_inputs import AIR, CACHE

MANIFEST = "network_legacy.csv"


def source():
    for year in (1998, 1999):
        for _, y, m, _, url in queries():
            if y != 2000 or not 5 <= m <= 9:
                continue
            stations = "&".join("station=" + s for s in AIR)
            yield (
                f"early_asos_{year}_{m:02}.csv.gz",
                url.replace("=2000", "=" + str(year)).replace(
                    "?station=", "?" + stations + "&station="
                ),
            )


def download():
    CACHE.mkdir(parents=True, exist_ok=True)
    with requests.Session() as client, (root / MANIFEST).open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["file", "sha256", "rows", "url"])
        for file, url in source():
            path = CACHE / file
            if not path.exists():
                for attempt in range(4):
                    try:
                        time.sleep(0.5)
                        r = client.get(url, timeout=40)
                        r.raise_for_status()
                        if not r.content.startswith(
                            b"station,station_name,lat,lon,valid(UTC),pres1,pres2,pres3"
                        ):
                            raise ValueError(r.content[:70])
                        path.write_bytes(gzip.compress(r.content, mtime=0))
                        break
                    except (ValueError, requests.RequestException):
                        if attempt == 3:
                            raise
                        time.sleep(2**attempt)
            raw = gzip.decompress(path.read_bytes())
            writer.writerow(
                [file, sha256(raw).hexdigest(), len(raw.splitlines()) - 1, url]
            )
            f.flush()


def verify():
    for q, (file, url) in zip(read(MANIFEST), source(), strict=True):
        assert (q["file"], q["url"]) == (file, url)
        raw = gzip.decompress((CACHE / file).read_bytes())
        assert sha256(raw).hexdigest() == q["sha256"]
        assert len(raw.splitlines()) - 1 == int(q["rows"])
        print(file, q["rows"])


if __name__ == "__main__":
    if "--download" in sys.argv:
        download()
    verify()
