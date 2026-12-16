"""Exploratory paired location and timing controls on the disputed hourly flags."""

import csv
import sys
from datetime import datetime

import numpy as np

from .cohort import read, root, save
from .features import kmLon
from .lake_echo import water_mask
from .offshore import BLOCKS
from .radar import dates, frames, key
from .score import Set, data


def area_pair(when, issue, manifest, lake, west):
    digest = manifest.get(key(when), "unavailable")
    if digest == "unavailable":
        return ["", ""]
    file = frames / (key(when) + ".npz")
    with np.load(file) as z:
        assert str(z["sha"]) == digest
        stamp = str(z["gentime"])
        if stamp and datetime.fromisoformat(stamp).replace(
            tzinfo=None
        ) > datetime.fromisoformat(issue):
            return ["", ""]
        grid = z["grid"]
    return [
        round(float(np.count_nonzero(grid[m] >= 14)) * 1.112 * 0.01 * kmLon, 2)
        for m in (lake, west)
    ]


def rebuild(s, write=False):
    path = root / "offshore_pairs.csv"
    rows = []
    lake = water_mask()
    assert not lake[:, :150].any()
    west = np.roll(lake, -150, axis=1)
    assert not (lake & west).any()
    regular = {r["input"]: r["sha256_source"] for r in read("radar_manifest.csv")}
    additional = {
        r["nominal_utc"]: r["sha256_source"] for r in read("extra_frames.csv")
    }
    eligible = s.policy("depth", 17) & ~s.policy("depth", 19)
    echo = {r["utc"]: r["area35_km2"] for r in read("lake_echo.csv")}
    assert len(additional) == eligible.sum()
    for i in np.flatnonzero(eligible):
        t = s.r[i]["utc"]
        _, older, recent = dates(t)
        assert key(older) in additional
        latest = area_pair(recent, t, regular, lake, west)
        assert str(latest[0]) == echo[t]
        rows.append([t, *latest, *area_pair(older, t, additional, lake, west)])
    header = ["utc", "lake10", "west10", "lake30", "west30"]
    if write:
        with path.open("w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([header, *rows])
    with path.open() as f:
        assert list(csv.reader(f)) == [header, *[list(map(str, q)) for q in rows]]
    print("Verified pairs for", len(rows), "borderline checks.")


def compare(s):
    fields = ["lake10", "west10", "lake30", "west30"]
    lookup = {r["utc"]: r for r in read("offshore_pairs.csv")}
    baseline = s.policy("depth", 17)
    affected = baseline & ~s.policy("depth", 19)
    assert set(lookup) == {s.r[i]["utc"] for i in np.flatnonzero(affected)}
    measures = np.full((len(s.h), 4), np.nan)
    for i in np.flatnonzero(affected):
        r = lookup[s.r[i]["utc"]]
        measures[i] = [float(r[k] or np.nan) for k in fields]
    complete = np.isfinite(measures).all(axis=1)
    # Post hoc sensitivity after comparing which starts the two regions rescued.
    fields += ["either10", "either30"]
    measures = np.column_stack(
        [
            measures,
            np.maximum(measures[:, 0], measures[:, 1]),
            np.maximum(measures[:, 2], measures[:, 3]),
        ]
    )
    reference = measures[:, 0] >= 100
    rows = []
    for period in ["development", "recent", "historical", "all"]:
        m = s.select(BLOCKS[period]) if period != "all" else np.ones(len(s.h), bool)
        for k, label in enumerate(fields):
            flags = measures[:, k] >= 100
            paired = m & complete
            deploy = baseline & m & (~affected | np.isnan(measures[:, k]) | flags)
            a = paired & s.event
            z = paired & ~s.event
            rows.append(
                dict(
                    period=period,
                    region=label,
                    borderline=int(sum(affected & m)),
                    paired_hours=int(sum(paired)),
                    paired_starts=int(sum(a)),
                    recovered=int(sum(a & flags)),
                    false_added=int(sum(z & flags)),
                    lake10_only_hits=int(sum(a & reference & ~flags)),
                    alternative_only_hits=int(sum(a & flags & ~reference)),
                    missing=int(sum(affected & m & np.isnan(measures[:, k]))),
                    all_hits=int(sum(deploy & s.event)),
                    median_lead=float(np.median(s.lead[deploy & s.event])),
                    all_false=int(sum(deploy & ~s.event)),
                    all_long=int(sum(deploy & (s.lead >= 60))),
                )
            )
    save("offshore_location.csv", rows)


if __name__ == "__main__":
    sample = Set(data())
    rebuild(sample, "--write" in sys.argv)
    compare(sample)
