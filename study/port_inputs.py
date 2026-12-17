"""Rebuild the Holland gauge and seven Wisconsin barometer grids from public records."""

import calendar
import csv
import gzip
import hashlib
import itertools
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests

from .audit_gauges import grid
from .cohort import read, root

AIR = ("MKE", "SBM", "MSN", "GRB", "FLD", "RAC", "OSH")
COORD = np.array(
    [
        (42.9472, -87.8967),
        (43.7698, -87.8517),
        (43.1406, -89.3453),
        (44.4794, -88.1367),
        (43.7712, -88.4884),
        (42.7611, -87.8136),
        (43.9844, -88.557),
    ]
)
CACHE = root / "cache" / "ports"
PATH = root / "inputs" / "ports.npz"


def jobs(years=range(1998, 2027), months=range(5, 10)):
    for y in years:
        for m in months:
            for series, product in (
                ("w", "water_level"),
                ("p", "air_pressure"),
                ("asos", ""),
            ):
                if series != "w" and y < 2000:
                    continue
                if series == "asos":
                    base = (
                        "https://mesonet.agron.iastate.edu/cgi-bin/request/asos1min.py"
                    )
                    params = {
                        "station": AIR,
                        "tz": "UTC",
                        "year1": y,
                        "month1": m,
                        "day1": 1,
                        "year2": y,
                        "month2": m + 1,
                        "day2": 1,
                        "vars": ["pres1", "pres2", "pres3"],
                        "sample": "5min",
                        "what": "download",
                        "delim": "comma",
                        "gis": "yes",
                    }
                    file = f"asos_{y}_{m:02}.csv.gz"
                else:
                    base = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"
                    params = {
                        "station": 9087031,
                        "product": product,
                        "begin_date": f"{y}{m:02}01",
                        "end_date": f"{y}{m:02}{calendar.monthrange(y, m)[1]}",
                        "time_zone": "gmt",
                        "units": "metric",
                        "format": "json",
                        "application": "LakeMichiganResearch",
                    }
                    if series == "w":
                        params["datum"] = "IGLD"
                    file = f"HOL{series}_{y}_{m:02}.json.gz"
                yield (
                    series,
                    y,
                    m,
                    file,
                    requests.Request("GET", base, params=params).prepare().url,
                )


def fetch(job, client=requests):
    series, y, m, file, url = job
    path = CACHE / file
    for i in range(4):
        try:
            if path.exists():
                raw = gzip.decompress(path.read_bytes())
            else:
                time.sleep(0.35)
                res = client.get(url, timeout=65)
                res.raise_for_status()
                raw = res.content
            if series == "asos":
                if (
                    not raw.startswith(
                        b"station,station_name,lat,lon,valid(UTC),pres1,pres2,pres3"
                    )
                    or len(raw) < 10000
                ):
                    raise ValueError(raw[:120])
            else:
                doc = json.loads(raw)
                if "data" not in doc and "No data" not in str(doc):
                    raise ValueError(str(doc)[:120])
            if not path.exists():
                path.write_bytes(gzip.compress(raw, compresslevel=5, mtime=0))
            return [series, y, m, file, hashlib.sha256(raw).hexdigest(), url]
        except (requests.RequestException, ValueError) as e:
            if i == 3:
                print("Unavailable", file, str(e)[:120], flush=True)
                return [series, y, m, file, "unavailable", url]
            time.sleep(2**i)


def download():
    CACHE.mkdir(exist_ok=True, parents=True)
    with (
        ThreadPoolExecutor(3) as pool,
        (root / "port_sources.csv").open("w", newline="") as f,
    ):
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["series", "year", "month", "file", "sha256", "url"])
        for i, r in enumerate(pool.map(fetch, jobs())):
            out.writerow(r)
            f.flush()
            if i % 20 == 0:
                print(i, r[3], flush=True)


def pressure(raw, y, m, stations=AIR, coordinates=COORD):
    """Five-minute median if at least two valid sensors agree."""
    out = np.full((len(stations), calendar.monthrange(y, m)[1] * 288), np.nan)
    rows = csv.reader(raw.decode().splitlines())
    assert next(rows)[4:] == ["valid(UTC)", "pres1", "pres2", "pres3"]
    for key, _, lat, lon, t, *v in rows:
        if not t.startswith(f"{y}-{m:02}-"):
            continue
        j = stations.index(key)
        if (
            abs(float(lat) - coordinates[j, 0]) > 0.001
            or abs(float(lon) - coordinates[j, 1]) > 0.001
        ):
            raise ValueError("Station moved")
        assert int(t[14:16]) % 5 == 0
        i = (int(t[8:10]) - 1) * 288 + int(t[11:13]) * 12 + int(t[14:16]) // 5
        s = sorted(
            float(x) for x in v if x not in ("M", "", "None") and 24 < float(x) < 32
        )
        if len(s) >= 2 and min(b - a for a, b in itertools.pairwise(s)) <= 0.04 + 1e-10:
            out[j, i] = (sum(s) / 2 if len(s) == 2 else s[1]) * 33.86388667
    return out


def rebuild(write=False):
    manifest = read("port_sources.csv")
    assert len(manifest) == len(list(jobs()))
    arrays = {}
    for row, (s, y, m, file, url) in zip(manifest, jobs()):
        assert (row["file"], row["url"]) == (file, url)
        if row["sha256"] == "unavailable":
            n = calendar.monthrange(y, m)[1]
            a = np.full((len(AIR), 288 * n) if s == "asos" else 240 * n, np.nan)
        else:
            raw = gzip.decompress((CACHE / file).read_bytes())
            assert hashlib.sha256(raw).hexdigest() == row["sha256"]
            a = pressure(raw, y, m) if s == "asos" else grid(raw, s, y, m, "9087031")
        arrays.setdefault(s + str(y), []).append(a)
    data = {k: np.concatenate(v, axis=-1) for k, v in arrays.items()}
    if write:
        np.savez_compressed(PATH, **data)
    with np.load(PATH) as z:
        assert set(z.files) == set(data)
        for k, v in data.items():
            np.testing.assert_array_equal(z[k], v, err_msg=k)
    print(
        "Checked",
        len(manifest),
        "station-month requests and",
        len(data),
        "summer arrays.",
    )


def holland(year):
    with np.load(PATH) as z:
        w = z[f"w{year}"]
        return w, z[f"p{year}"] if year >= 2000 else np.full_like(w, np.nan)


if __name__ == "__main__":
    if "--download" in sys.argv:
        download()
    rebuild("--write" in sys.argv)
