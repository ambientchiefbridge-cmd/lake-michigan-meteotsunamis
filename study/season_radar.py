"""Gather or audit both seasonal radar windows. Only previous gauge activity selects frames."""

import csv
import sys
from concurrent.futures import ThreadPoolExecutor

from .cohort import read, root
from .holland_radar import Footprint, inspect
from .season_inputs import clock
from .transfer import SITES

CROPS = {
    k: Footprint(site, 400 if k == "Ludington" else 500, root / "radar" / "season" / k)
    for k, site in SITES.items()
}


def run(download=False):
    manifest = {port: {} for port in SITES}
    if not download:
        for r in read("season_frames.csv"):
            manifest[r["port"]][r["frame"]] = r

    def job(item):
        port, t = item
        status, frames = inspect(t, download, manifest[port], CROPS[port])
        return {"port": port, **status}, [[port, *r] for r in frames]

    issues = [(port, q["utc"]) for port in SITES for q in clock(port) if q["active"]]
    print(len(issues), "gauge-active issues", flush=True)
    rows = []
    log = []
    with ThreadPoolExecutor(4) as pool:
        for i, (r, frames) in enumerate(pool.map(job, issues)):
            rows.append(r)
            log.extend(frames)
            if i % 100 == 0:
                print(i, r["port"], r["utc"], flush=True)
    if download:
        with (root / "season_frames.csv").open("w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows(
                [
                    [
                        "port",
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
        with (root / "season_weather.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    assert [{k: str(v) for k, v in r.items()} for r in rows] == read(
        "season_weather.csv"
    )
    print("Verified", len(rows), "seasonal radar checks.")


if __name__ == "__main__":
    run("--download" in sys.argv)
