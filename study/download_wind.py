"""Optional download of NOAA six-minute wind observations at Ludington."""

import calendar
import csv
import gzip
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import requests

DATA = Path(__file__).resolve().parents[1] / "data"
CACHE = DATA / "cache"
API = "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter"


def month(job):
    y, m = job
    days = calendar.monthrange(y, m)[1]
    params = dict(
        station=9087023,
        product="wind",
        begin_date=f"{y}{m:02}01",
        end_date=f"{y}{m:02}{days}",
        time_zone="gmt",
        units="metric",
        format="json",
        application="LakeMichiganResearch",
    )
    url = requests.Request("GET", API, params=params).prepare().url
    f = CACHE / f"LUDwind_{y}_{m:02}.json.gz"
    if f.exists():
        raw = gzip.decompress(f.read_bytes())
    else:
        for attempt in range(4):
            try:
                time.sleep(0.45 + attempt)
                r = requests.get(url, timeout=25)
                r.raise_for_status()
                raw = r.content
                parsed = json.loads(raw)
                if "data" not in parsed and "No data" not in str(parsed):
                    raise ValueError(str(parsed)[:150])
                f.write_bytes(gzip.compress(raw, mtime=0))
                break
            except (ValueError, requests.RequestException):
                if attempt == 3:
                    raise
    doc = json.loads(raw)
    speed = np.full(days * 240, np.nan)
    if "data" in doc:
        assert str(doc["metadata"]["id"]) == "9087023"
        base = np.datetime64(f"{y}-{m:02d}-01T00:00")
        mins = (
            np.array([a["t"] for a in doc["data"]], dtype="datetime64[m]") - base
        ).astype(int)
        assert (
            min(mins) >= 0 and max(mins) < days * 1440 and len(set(mins)) == len(mins)
        )
        for t, a in zip(mins, doc["data"]):
            if t % 6 or a.get("f") != "0,0" or not a.get("s"):
                continue
            speed[t // 6] = float(a["s"])
    return [
        y,
        m,
        int(np.isfinite(speed).sum()),
        hashlib.sha256(raw).hexdigest(),
        url,
    ], speed


def download():
    CACHE.mkdir(exist_ok=True)
    years = range(2004, 2027)
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(month, [(y, m) for y in years for m in range(5, 10)]))
    with (DATA / "wind_sources.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["year", "month", "valid_samples", "sha256", "url"])
        writer.writerows(row for row, _ in results)
    arr = {
        str(y): np.concatenate([vals for row, vals in results if row[0] == y])
        for y in years
    }
    np.savez_compressed(DATA / "inputs" / "wind.npz", **arr)
    print({k: int(np.isfinite(v).sum()) for k, v in arr.items()})


if __name__ == "__main__":
    download()
