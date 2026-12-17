"""Verify the weakly confirmed gap additions, including held-back measurements."""

import csv
import sys
from datetime import datetime, timedelta
from statistics import median

import numpy as np

from .archive_ports import bundle
from .audit_gauges import grid
from .cohort import read, root, save
from .crossing_clocks import SITES
from .fronts import model
from .network import LOCATIONS, NAMES
from .port_inputs import CACHE
from .recovery_evidence import filename, source, sources
from .swings import candidates

LEVEL = "LUDw_2001_04.json.gz"


def airport_changes(issue, files, hashes):
    raw = {}
    for file in files:
        rows = csv.reader(source(file, hashes).decode().splitlines())
        next(rows)
        start = (issue - timedelta(minutes=190)).strftime("%Y-%m-%d %H:%M")
        end = (issue - timedelta(minutes=10)).strftime("%Y-%m-%d %H:%M")
        for station, _, _, _, time, *cells in rows:
            if start <= time <= end:
                values = [
                    float(v)
                    for v in cells
                    if v not in ("M", "", "None") and 24 < float(v) < 32
                ]
                if any(
                    abs(x - y) <= 0.0400000001
                    for i, x in enumerate(values)
                    for y in values[:i]
                ):
                    minutes = round(
                        (datetime.fromisoformat(time) - issue).total_seconds() / 60
                    )
                    raw[station, minutes] = median(values) * 33.86388667
    return {
        (s, t): raw[s, t] - raw[s, t - 10]
        for s, t in raw
        if t >= -180 and (s, t - 10) in raw
    }


def predict(changes, site):
    """Input may not contain the readings at the projected, held-back times."""
    assert max(t for s, t in changes) <= -30
    ready = {
        s for s in NAMES if sum((s, t) in changes for t in range(-180, -29, 5)) >= 25
    }
    assert len(ready) >= 5 and len(ready.intersection(NAMES[:7])) < 5
    template = model(site, 0, LOCATIONS)
    fits = []
    for i, ((speed, angle, eta), offsets) in enumerate(
        zip(template.specs, template.offsets, strict=True)
    ):
        if not 30 <= eta < 90:
            continue
        expected = [
            (s, int(t)) for s, t in zip(NAMES, offsets) if -30 < t <= -10 and s in ready
        ]
        if not expected:
            continue
        for sign in (1, -1):
            support = [
                (s, int(t), changes[s, t])
                for s, t in zip(NAMES, offsets)
                if (s, t) in changes and sign * changes[s, t] >= 0.75
            ]
            if len(support) < 3 or sum(abs(v) >= 1.5 for _, _, v in support) < 2:
                continue
            times = [t for _, t, _ in support]
            if max(times) - min(times) < 10:
                continue
            priority = (len(support), sum(abs(v) for _, _, v in support), sign, -i)
            fits.append((priority, support, expected, (speed, angle, eta)))
    assert fits
    return max(fits, key=lambda t: t[0]), len(fits)


def verify_level(q, hashes):
    w = grid(source(LEVEL, hashes), "w", 2001, 4)
    issue = datetime.fromisoformat(q["utc"])
    tick = 240 * (issue.day - 1) + 10 * issue.hour
    local = round(
        float(100 * max(np.ptp(w[i : i + 6]) for i in range(tick - 31, tick - 5))), 1
    )
    assert local >= 15
    [(k, j, drop, reversal)] = [t for t in candidates(w) if 5 <= t[0] - tick < 15]
    assert (k - tick) * 6 == int(q["lead"]) == 36
    assert (issue + timedelta(minutes=(k - tick) * 6)).strftime("%Y-%m-%d %H:%M") == q[
        "start"
    ]
    return {
        "local_cm": local,
        "lead_min": (k - tick) * 6,
        "cross_min": (j - tick) * 6,
        "change_cm": round(100 * drop, 1),
        "reversal_cm": round(100 * reversal, 1),
    }


def run(write=False, package=False):
    hashes = sources() | {r["file"]: r["sha256"] for r in read("network_sources.csv")}
    files = {LEVEL}
    checks = []
    for q in read("timing_flags.csv"):
        if q["20_separate_three"] != "1" or q["20_separate"] != "0":
            continue
        pair = filename(q), "network_" + filename(q)
        files.update(pair)
        changes = airport_changes(datetime.fromisoformat(q["utc"]), pair, hashes)
        visible = {k: v for k, v in changes.items() if k[1] <= -30}
        (priority, support, expected, (speed, angle, eta)), count = predict(
            visible, SITES[q["port"]]
        )
        sign = priority[2]
        # Only now unblind the measurements in the 20-minute withheld interval.
        actual = [changes.get(key) for key in expected]
        values = {k: q[k] for k in ("port", "panel", "utc", "start", "active")}
        row = {
            **values,
            "alternatives": count,
            "speed_ms": int(speed),
            "heading": int(angle),
            "eta": int(eta),
            "sign": sign,
            "stations": " ".join(s for s, _, _ in support),
            "offsets": " ".join(str(t) for _, t, _ in support),
            "observed_hpa": " ".join(str(round(v, 4)) for _, _, v in support),
            "predicted": " ".join(s for s, t in expected),
            "predicted_offsets": " ".join(str(t) for s, t in expected),
            "held_hpa": " ".join(
                str(round(v, 4)) if v is not None else "missing" for v in actual
            ),
            "available": sum(v is not None for v in actual),
            "agree": sum(v is not None and v * sign >= 0.75 for v in actual),
        }
        if q["start"] and q["active"] == "0" and q["0_nominal"] == "0":
            assert q["start"] == "2001-04-05 20:36" and q["port"] == "Ludington"
            row.update(verify_level(q, hashes))
        checks.append(row)
    assert len(checks) == 8 and sum("lead_min" in q for q in checks) == 1
    if write:
        save("timing_audit.csv", checks)
    expected = read("timing_audit.csv")
    for a, b in zip(checks, expected, strict=True):
        assert {k: str(v) for k, v in a.items()} == {
            k: v for k, v in b.items() if v != "" or k in a
        }
    print("Verified", len(checks), "issues from", len(files), "source files.")
    if package:
        bundle([CACHE / f for f in files], root.parent / "Timing-inputs.zip")


if __name__ == "__main__":
    run("--write" in sys.argv, "--bundle" in sys.argv)
