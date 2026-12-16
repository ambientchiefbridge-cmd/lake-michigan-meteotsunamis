"""Recenter the v0.2.0 radar and depth algorithm on Holland. No tuning."""

import csv
import itertools
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from hashlib import sha256

import numpy as np
from scipy.ndimage import gaussian_filter

from . import features
from .cohort import read, records, root
from .port_inputs import holland
from .radar import dates, key, retrieve

HOL = (42.7733, -86.2128)
DIR = root / "radar" / "holland"
SCALE = 111.2 * math.cos(math.radians(HOL[0]))
Y, X = np.mgrid[:400, :500]
LAT, LON = 45 - Y * 0.01, -90 + X * 0.01
NORTH = (LAT - HOL[0]) * 111.2
EAST = (LON - HOL[1]) * SCALE
BOX = (abs(NORTH) <= 100) & (EAST >= -210) & (EAST <= -20)
LAKE = (
    (abs(NORTH) <= 75)
    & (EAST >= -120)
    & (EAST <= -10)
    & (features.sample(LON, LAT) >= 10)
)
assert not LAKE[:, :150].any()
WEST = np.roll(LAKE, -150, axis=1)
iy, ix = np.where(BOX)
BOUNDS = (iy.min(), iy.max() + 1, ix.min(), ix.max() + 1)
assert (
    BOUNDS[0] >= 48
    and BOUNDS[1] + 48 <= 400
    and BOUNDS[2] >= 67
    and BOUNDS[3] + 67 <= 500
)


def area(mask):
    return round(float(mask.sum()) * 1.112 * 0.01 * SCALE, 2)


def inspect(t, download=False, manifest=None):
    logged = []
    images = []
    status = {
        "utc": t,
        "status": "missing",
        "area": "",
        "lake": "",
        "west": "",
        "aim": 0,
        "match": 0,
        "speed": "",
        "heading": "",
        "projected": "",
        "km": "",
    }
    for when in reversed(dates(t)):
        file = DIR / (key(when) + ".npz")
        if download:
            r = retrieve(when, DIR, 500)
            logged.append(
                [*r, sha256(file.read_bytes()).hexdigest() if file.is_file() else ""]
            )
            if r[1] == "unavailable":
                return status, logged
        else:
            r = manifest[key(when)]
            if r["sha256_source"] == "unavailable":
                return status, logged
            assert sha256(file.read_bytes()).hexdigest() == r["sha256_local"]
        with np.load(file) as z:
            stamp = str(z["gentime"])
            if stamp and datetime.fromisoformat(stamp).replace(
                tzinfo=None
            ) > datetime.fromisoformat(t):
                status["status"] = "late"
                return status, logged
            grid = z["grid"]
        if not images:
            strong = grid >= 14
            status.update(
                area=area(strong & BOX),
                lake=area(strong & LAKE),
                west=area(strong & WEST),
            )
            if status["area"] < 100:
                status["status"] = "ok"
                return status, logged
        images.append(grid)
    fields = [
        gaussian_filter((g.astype(np.float32) - 10).clip(0, 9), sigma=2)
        for g in images[::-1]
    ]
    vels = np.array(
        [features.velocity(a, b, BOUNDS, SCALE) for a, b in itertools.pairwise(fields)]
    )
    u, v = vels[:, :2].mean(axis=0)
    speed = math.hypot(u, v)
    head = math.degrees(math.atan2(v, u))
    stable = (
        vels[:, 2].min() >= 0.45
        and np.linalg.norm(vels[0, :2] - vels[1, :2]) <= 12
        and u > 0
        and speed >= 5
    )
    km = features.depthmetrics(speed, head, *HOL)[3] if stable else None
    x, y = EAST[BOX & strong], NORTH[BOX & strong]
    sec = np.clip(-1000 * (x * u + y * v) / (u * u + v * v + 1.0e-9), 22 * 60, 130 * 60)
    projected = area(np.hypot(x + 0.001 * sec * u, y + 0.001 * sec * v) <= 30)
    aim = bool(stable and projected >= 100)
    status.update(
        status="ok",
        aim=int(aim),
        match=int(aim and (km or 0) >= 10),
        speed=round(speed, 2),
        heading=round(head, 2),
        projected=projected,
        km=km if km is not None else "",
    )
    return status, logged


def run(download=False):
    issues = [q["utc"] for q in records(range(1998, 2027), holland) if q["active"]]
    print("Active hours", len(issues), flush=True)
    rows = []
    log = []
    manifest = None if download else {q["frame"]: q for q in read("holland_frames.csv")}
    with ThreadPoolExecutor(4) as pool:
        for i, (r, meta) in enumerate(
            pool.map(lambda t: inspect(t, download, manifest), issues)
        ):
            rows.append(r)
            log.extend(meta)
            if i % 100 == 0:
                print(i, r["utc"], flush=True)
    if download:
        with (root / "holland_frames.csv").open("w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(
                [
                    [
                        "frame",
                        "sha256_source",
                        "generated",
                        "nonzero",
                        "max_index",
                        "url",
                        "sha256_local",
                    ],
                    *log,
                ]
            )
        with (root / "holland_weather.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    assert [{k: str(v) for k, v in r.items()} for r in rows] == read(
        "holland_weather.csv"
    )
    print("Checked all", len(rows), "classifications.")


if __name__ == "__main__":
    run("--download" in sys.argv)
