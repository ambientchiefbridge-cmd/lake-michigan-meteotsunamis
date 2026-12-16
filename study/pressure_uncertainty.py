"""Resample summers, preserving repeats and the paired structure of comparisons."""

import numpy as np

from .cohort import read, save
from .transfer import PERIODS, SITES


def summarize():
    records = read("propagation_flags.csv")
    out = []
    rng = np.random.default_rng(73521)
    for port in SITES:
        for name in ("development", "recent", "archive", "pressure_years", "extended"):
            start, end = PERIODS[name]
            years = range(start, end + 1)
            values = []
            for year in years:
                rows = [
                    r
                    for r in records
                    if r["port"] == port and r["utc"].startswith(str(year))
                ]

                def group(key, rows=rows):
                    return [
                        r for r in rows if r["available"] == "1" and r["track"] == key
                    ]

                t, c = group("1"), group("0")

                # Separate track association from classification gains.
                def hits(seq):
                    return sum(int(r["event"]) for r in seq)

                rejected = [r for r in rows if r["keep_track"] == "0"]
                a = [r for r in t if r["local_min"] not in ("", "0")]
                diff = sum(
                    int(abs(int(r["eta_min"]) - int(r["local_min"])) <= 15)
                    - int(abs(60 - int(r["local_min"])) <= 15)
                    for r in a
                )
                values.append(
                    [
                        len(t),
                        hits(t),
                        len(c),
                        hits(c),
                        len(rows) - hits(rows),
                        len(rejected) - hits(rejected),
                        hits(rows),
                        hits(rows) - hits(rejected),
                        len(a),
                        diff,
                    ]
                )
            values = np.array(values)
            index = rng.integers(0, len(years), size=(20000, len(years)))
            stats = np.vstack((values.sum(axis=0), values[index].sum(axis=1))).T
            x, h, y, k, false, saved, events, caught, jumps, better = stats
            with np.errstate(invalid="ignore", divide="ignore"):
                measures = {
                    "swing_rate_gap_pp": 100 * (h / x - k / y),
                    "false_reduction_pct": 100 * saved / false,
                    "retained_pct": 100 * caught / events,
                    "arrival_within15_gain_pp": 100 * better / jumps,
                }
            for measure, arr in measures.items():
                finite = arr[1:][np.isfinite(arr[1:])]
                # Keep intervals blank if any draw was undefined.
                lo, hi = (
                    np.percentile(finite, [2.5, 97.5])
                    if len(finite) == 20000
                    else [None, None]
                )
                out.append(
                    {
                        "port": port,
                        "period": name,
                        "measure": measure,
                        "estimate": round(float(arr[0]), 3)
                        if np.isfinite(arr[0])
                        else "",
                        "finite_draws": len(finite),
                        "p025": round(float(lo), 3) if lo is not None else "",
                        "p975": round(float(hi), 3) if hi is not None else "",
                    }
                )
    save("propagation_resampling.csv", out)


if __name__ == "__main__":
    summarize()
