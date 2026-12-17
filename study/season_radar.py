"""Gather or audit both seasonal radar windows. Only previous gauge activity selects frames."""

import csv
import sys
from concurrent.futures import ThreadPoolExecutor

from .cohort import read, root
from .holland_radar import Footprint, inspect
from .season_inputs import clock, group
from .transfer import SITES

CROPS = {
    k: Footprint(site, 400 if k == "Ludington" else 500, root / "radar" / "season" / k)
    for k, site in SITES.items()
}


def targets(quiet, early=False, outer=False):
    if quiet:
        return [
            (q["port"], q["utc"])
            for q in read("quiet_candidates.csv")
            if q["track"] == "1" and 10 <= float(q["range_cm"]) < 15
        ]
    return [
        (port, q["utc"])
        for port in SITES
        for q in clock(port, early, outer)
        if q["active"]
    ]


def run(
    download=False,
    quiet=False,
    early=False,
    outer=False,
    extra=None,
    archive="crossing_check",
):
    assert not (quiet and (early or outer))
    prefix = (
        archive if extra is not None else ("quiet" if quiet else group(early, outer))
    )
    manifest = {port: {} for port in SITES}
    if not download:
        for r in read(f"{prefix}_frames.csv"):
            manifest[r["port"]][r["frame"]] = r

    def job(item):
        port, t = item
        status, frames = inspect(t, download, manifest[port], CROPS[port])
        return {"port": port, **status}, [[port, *r] for r in frames]

    issues = targets(quiet, early, outer) if extra is None else extra
    assert len(issues) == len(set(issues))
    print(len(issues), prefix, "issues", flush=True)
    rows = []
    log = []
    with ThreadPoolExecutor(2 if quiet and download else 4) as pool:
        for i, (r, frames) in enumerate(pool.map(job, issues)):
            rows.append(r)
            log.extend(frames)
            if i % 100 == 0:
                print(i, r["port"], r["utc"], flush=True)
    if download:
        with (root / f"{prefix}_frames.csv").open("w", newline="") as f:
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
        with (root / f"{prefix}_weather.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
            w.writeheader()
            w.writerows(rows)
    assert [{k: str(v) for k, v in r.items()} for r in rows] == read(
        f"{prefix}_weather.csv"
    )
    print("Verified", len(rows), "seasonal radar checks.")


if __name__ == "__main__":
    run(
        "--download" in sys.argv,
        "--quiet" in sys.argv,
        "--early" in sys.argv,
        "--outer" in sys.argv,
    )
