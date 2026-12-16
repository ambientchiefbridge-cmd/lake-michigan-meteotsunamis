"""Build a continuous hourly test set for the phase two rule."""

import csv

import numpy as np

from . import swings as study
from .radar import root

results = root.parent / "results"


def save(f, rows):
    results.mkdir(exist_ok=True)
    with (results / f).open("w", encoding="utf-8", newline="") as out:
        w = csv.DictWriter(
            out,
            lineterminator="\n",
            fieldnames=list(dict.fromkeys(k for r in rows for k in r)),
        )
        w.writeheader()
        w.writerows(rows)


def read(f):
    folder = root if (root / f).is_file() else results
    with (folder / f).open(encoding="utf-8-sig") as inp:
        return list(csv.DictReader(inp))


def ludington(year):
    with np.load(root / "inputs" / f"{year}.npz") as g:
        return g["w"], g["p"]


def records(years=range(2006, 2027), load=ludington, month=5):
    rows = []
    for year in years:
        w, p = load(year)
        byhour = np.arange(40, len(w) - 30, 10)
        sw = study.candidates(w)

        # Compute predictors before masking any unusable outcome hours.
        windows = np.lib.stride_tricks.sliding_window_view
        valid = np.isfinite(windows(w, 61)[byhour - 31]).all(axis=1)
        ranges = np.ptp(windows(w, 6), axis=1)
        severity = windows(ranges, 26)[byhour - 31].max(axis=1)
        last = windows(ranges, 6)[byhour - 11].max(axis=1)
        earlier = windows(ranges, 16)[byhour - 31].max(axis=1)
        press = abs(np.diff(windows(p, 11)[byhour - 11], axis=1)).max(axis=1)
        for j, i in enumerate(byhour):
            if not valid[j]:
                continue
            event = next(((k, f, m, r) for k, f, m, r in sw if 5 <= k - i < 15), None)
            t = study.stamp(year, i, month)
            rows.append(
                dict(
                    utc=t,
                    year=year,
                    range_cm=round(100 * float(severity[j]), 1),
                    last_hour_cm=round(100 * float(last[j]), 1),
                    earlier_cm=round(100 * float(earlier[j]), 1),
                    pressure=round(float(press[j]), 2) if np.isfinite(press[j]) else "",
                    active=int(severity[j] >= 0.15 - 1e-8),
                    event=int(bool(event)),
                    start=study.stamp(year, event[0], month) if event else "",
                    lead=6 * (event[0] - i) if event else "",
                    cross_lead=6 * (event[1] - i) if event else "",
                    move_cm=round(event[2] * 100, 1) if event else "",
                )
            )
    return rows
