"""Collect scheduled IEM radar pairs and airport winds without reading outcomes."""

import argparse
import calendar
import csv
import datetime as dt
import gzip
import hashlib
import io
import threading
import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests
from PIL import Image

from study.cohort import read, root
from study.network import LOCATIONS, NAMES
from study.port_inputs import jobs
from study.radar import frames, key, url

from .shoreline_data import write

CACHE = root / "cache" / "nowcast"
YEARS = range(2022, 2027)
INPUT = root / "inputs"
LOCAL = threading.local()
LOCK = threading.Lock()
NEXT = 0.0


def sample():
    return [r for r in read("evolution_messages.csv") if int(r["year"]) >= 2022] + read(
        "evolution_external.csv"
    )


def dates(r):
    end = dt.datetime.fromisoformat(r["issue"]) - dt.timedelta(minutes=int(r["delay"]))
    end -= dt.timedelta(minutes=(end.minute - 10) % 20)
    return (end - dt.timedelta(minutes=20), end)


def wind_jobs():
    stations = "&".join("station=" + s for s in NAMES)
    for kind, y, m, _, address in jobs(YEARS, range(3, 12)):
        if kind == "asos":
            query = (
                address.split("?")[0]
                + "?"
                + stations
                + "&tz="
                + address.split("&tz=")[1]
            )
            yield (
                f"wind_{y}_{m:02}",
                query.replace("pres1&vars=pres2&vars=pres3", "sknt&vars=drct"),
            )


def radar_jobs():
    for t in sorted({t for r in sample() for t in dates(r)}):
        yield key(t), url(t)


def path(name):
    if name.startswith("wind"):
        return CACHE / (name + ".csv.gz")
    original = frames / (name + ".npz")
    return original if original.is_file() else CACHE / (name + ".npz")


def fetch(job):
    global NEXT
    name, address = job
    file = path(name)
    if file.is_file():
        return "cached"
    if not hasattr(LOCAL, "client"):
        LOCAL.client = requests.Session()
    with LOCK:
        time.sleep(max(0, NEXT - time.monotonic()))
        NEXT = time.monotonic() + 0.48
    try:
        r = LOCAL.client.get(address, timeout=60)
        if r.status_code == 429:
            pause = r.headers.get("Retry-After", "")
            with LOCK:
                NEXT = max(
                    NEXT, time.monotonic() + (int(pause) if pause.isdigit() else 30)
                )
        r.raise_for_status()
        if name.startswith("wind"):
            if not r.content.startswith(
                b"station,station_name,lat,lon,valid(UTC),sknt,drct"
            ):
                raise ValueError(r.content[:90])
            file.write_bytes(gzip.compress(r.content, compresslevel=3, mtime=0))
        else:
            with Image.open(io.BytesIO(r.content)) as im:
                if im.size != (6000, 2600) or im.mode != "P":
                    raise ValueError("Unexpected radar geometry")
                grid = np.array(im.crop((3600, 400, 4100, 800)))
                if grid.max() > 21:
                    raise ValueError("Unexpected radar palette")
                np.savez_compressed(
                    file,
                    grid=grid,
                    sha=hashlib.sha256(r.content).hexdigest(),
                    gentime=str(im.info.get("gentime", "")),
                )
        return "ok"
    except (OSError, ValueError) as exc:
        print(name, str(exc)[:140], flush=True)
        return "unavailable"


def collect(kind):
    CACHE.mkdir(exist_ok=True, parents=True)
    planned = list(wind_jobs() if kind == "wind" else radar_jobs())
    pending = [item for item in planned if not path(item[0]).exists()]
    print(kind, len(pending), "missing of", len(planned), flush=True)
    with ThreadPoolExecutor(2 if kind == "wind" else 3) as pool:
        for i, _ in enumerate(pool.map(fetch, pending), 1):
            if i % 25 == 0 or i == len(pending):
                print(
                    i,
                    len(pending),
                    dt.datetime.now().isoformat(timespec="seconds"),
                    flush=True,
                )


def winds(raw, y, m):
    result = np.full((len(NAMES), calendar.monthrange(y, m)[1] * 288, 2), -1, np.int16)
    seen = np.zeros(result.shape[:2], bool)
    duplicates = 0
    rows = csv.reader(io.StringIO(raw.decode()))
    assert next(rows)[4:] == ["valid(UTC)", "sknt", "drct"]
    for name, _, lat, lon, t, speed, direction in rows:
        if not t.startswith(f"{y}-{m:02}-"):
            continue
        j = NAMES.index(name)
        x, y0 = LOCATIONS[j]
        if abs(float(lat) - x) > 0.001 or abs(float(lon) - y0) > 0.001:
            raise ValueError("Wind location changed", name, lat, lon)
        assert int(t[14:16]) % 5 == 0
        i = (int(t[8:10]) - 1) * 288 + int(t[11:13]) * 12 + int(t[14:16]) // 5
        if seen[j, i]:
            result[j, i] = -1
            duplicates += 1
            continue
        seen[j, i] = True
        if speed in ("M", "None", "") or direction in ("M", "None", ""):
            continue
        s, d = float(speed), float(direction)
        if 0 <= s <= 150 and 0 <= d <= 360:
            result[j, i] = round(s * 10), round(d)
    return result, duplicates


def reduce_radar(grid):
    assert grid.shape == (400, 500)
    tiles = grid.astype(np.int16).reshape(100, 4, 125, 4)
    power = (tiles - 10).clip(0, 9).sum(axis=(1, 3))
    count = ((tiles >= 14) & (tiles <= 21)).sum(axis=(1, 3))
    return np.stack([power, count]).astype(np.uint8)


def package(kind, save=False):
    ledger = f"nowcast_{kind}_sources.csv"
    records = []
    expected = {} if save else {r["name"]: r for r in read(ledger)}
    tasks = list(wind_jobs() if kind == "wind" else radar_jobs())
    for year in YEARS:
        arrays = {}
        for name, address in tasks:
            if int(name[:4] if kind == "radar" else name[5:9]) != year:
                continue
            file = path(name)
            r = {
                "name": name,
                "url": address,
                "sha256": "",
                "generation": "",
                "valid": "",
                "duplicates": "",
            }
            records.append(r)
            if not save and not expected[name]["sha256"]:
                continue
            if not file.exists():
                if kind == "wind" or not save:
                    raise FileNotFoundError(file)
                continue
            if kind == "wind":
                raw = gzip.decompress(file.read_bytes())
                a, n = winds(raw, year, int(name[-2:]))
                r.update(
                    sha256=hashlib.sha256(raw).hexdigest(),
                    duplicates=str(n),
                    valid=str(int((a[:, :, 0] >= 0).sum())),
                )
            else:
                with np.load(file) as z:
                    a = reduce_radar(z["grid"])
                    r.update(sha256=str(z["sha"]), generation=str(z["gentime"]))
            arrays[name] = a
        archive = INPUT / f"nowcast_{kind}_{year}.npz"
        if save:
            np.savez_compressed(archive, **arrays)
        with np.load(archive) as z:
            assert set(arrays) == set(z.files)
            for name, a in arrays.items():
                np.testing.assert_array_equal(a, z[name])
        print(archive.name, len(arrays), archive.stat().st_size, flush=True)
    if save:
        write(ledger, records)
    assert read(ledger) == records


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("kind", choices=["radar", "wind"])
    cli.add_argument("--download", action="store_true")
    cli.add_argument("--write", action="store_true")
    opts = cli.parse_args()
    if opts.download:
        collect(opts.kind)
    package(opts.kind, opts.write)
