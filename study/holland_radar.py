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


class Footprint:
    """Native IEM crop coordinates and west-of-port masks for either harbor."""

    def __init__(self, site, top, directory):
        self.site = site
        self.top = top
        self.directory = directory
        self.scale = 111.2 * math.cos(math.radians(site[0]))
        y, x = np.mgrid[:400, :500]
        lat, lon = (50 - top * 0.01) - y * 0.01, -90 + x * 0.01
        self.north = (lat - site[0]) * 111.2
        self.east = (lon - site[1]) * self.scale
        self.box = (abs(self.north) <= 100) & (self.east >= -210) & (self.east <= -20)
        self.lake = (
            (abs(self.north) <= 75)
            & (self.east >= -120)
            & (self.east <= -10)
            & (features.sample(lon, lat) >= 10)
        )
        assert not self.lake[:, :150].any()
        self.west = np.roll(self.lake, -150, axis=1)
        iy, ix = np.where(self.box)
        self.bounds = (iy.min(), iy.max() + 1, ix.min(), ix.max() + 1)
        if site == (features.LAT, features.LON):
            # Preserve the exact original cross-correlation bounds.
            self.bounds = (116, 295, 94, 331)
        a, b, c, d = self.bounds
        assert a >= 48 and b + 48 <= 400 and c >= 67 and d + 67 <= 500

    def area(self, mask):
        return round(float(mask.sum()) * 1.112 * 0.01 * self.scale, 2)


HOLLAND = Footprint(HOL, 500, DIR)
LAKE, WEST = HOLLAND.lake, HOLLAND.west


def inspect(t, download=False, manifest=None, site=HOLLAND):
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
        file = site.directory / (key(when) + ".npz")
        if download:
            r = retrieve(when, site.directory, site.top)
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
                area=site.area(strong & site.box),
                lake=site.area(strong & site.lake),
                west=site.area(strong & site.west),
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
        [
            features.velocity(a, b, site.bounds, site.scale)
            for a, b in itertools.pairwise(fields)
        ]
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
    km = features.depthmetrics(speed, head, *site.site)[3] if stable else None
    x, y = site.east[site.box & strong], site.north[site.box & strong]
    sec = np.clip(-1000 * (x * u + y * v) / (u * u + v * v + 1.0e-9), 22 * 60, 130 * 60)
    projected = site.area(np.hypot(x + 0.001 * sec * u, y + 0.001 * sec * v) <= 30)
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
