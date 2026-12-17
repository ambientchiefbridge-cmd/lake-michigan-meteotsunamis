"""Check both additional starts directly against original ASOS and NOAA responses."""

import csv
import sys
from datetime import datetime, timedelta
from statistics import median

import numpy as np

from .audit_gauges import grid
from .cohort import read, save
from .recovery_evidence import filename, source, sources
from .swings import candidates


def cases():
    changes = [
        r
        for r in read("network_sensitivity_changes.csv")
        if r["screen"] == "water" and r["supplement"] == "target15"
    ]
    assert len(changes) == 2 and all(
        r["notice08"] == "0" and int(r["notice"]) > 0 and r["port"] == "Ludington"
        for r in changes
    )
    events = {(q["port"], q["utc"]): q for q in read("network_events.csv")}
    for r in changes:
        q = events[r["port"], r["utc"]]
        assert r["notice"] == q["potential_min"] and int(q["old_ready"]) < 5 <= int(
            q["all_ready"]
        )
        yield q


def previous():
    for q in cases():
        yield filename(q)
        yield filename(q).replace("asos_", "LUDw_").replace(".csv", ".json")
        if float(q["Kewaunee_rise"] or 0) >= 1:
            yield filename(q).replace("asos_", "KWNp_").replace(".csv", ".json")


def check(q, hashes):
    issue = datetime.fromisoformat(q["utc"])
    year, month = issue.year, issue.month

    def at(m):
        return (issue + timedelta(minutes=int(m))).strftime("%Y-%m-%d %H:%M")

    def noaa(kind, station):
        file = filename(q).replace("asos_", kind + "_").replace(".csv", ".json")
        return grid(source(file, hashes), kind[-1], year, month, station)

    w = noaa("LUDw", "9087023")
    i = 240 * (issue.day - 1) + issue.hour * 10
    ranges = np.ptp(np.lib.stride_tricks.sliding_window_view(w[i - 31 : i], 6), axis=1)
    assert round(100 * float(ranges.max()), 1) == float(q["local_cm"]) >= 15
    [(k, j, change, rebound)] = [t for t in candidates(w) if 5 <= t[0] - i < 15]
    assert at((k - i) * 6) == q["start"] and (k - i) * 6 == int(q["potential_min"])
    raw = {}
    for file in (filename(q), "network_" + filename(q)):
        rows = csv.reader(source(file, hashes).decode().splitlines())
        next(rows)
        first, last = at(-190), at(-10)
        for s, _, _, _, t, *cells in rows:
            if first <= t <= last:
                v = [
                    float(x)
                    for x in cells
                    if x not in ("M", "", "None") and 24 < float(x) < 32
                ]
                if any(abs(a - b) <= 0.040001 for n, a in enumerate(v) for b in v[:n]):
                    raw[s, t] = median(v) * 33.86388667
    site = "Kewaunee" if float(q["Kewaunee_rise"] or 0) >= 1 else "Milwaukee"
    key = site + "_expanded_"
    assert q[key + "direction"] == "1" and 30 <= int(q[key + "eta"]) < 90
    stations = q[key + "stations"].split()
    assert len(set(stations)) >= 4 and (site != "Milwaukee" or "MKE" not in stations)
    evidence = []
    for s, m in zip(stations, map(int, q[key + "offsets"].split()), strict=True):
        assert -180 <= m <= -10
        rise = raw[s, at(m)] - raw[s, at(m - 10)]
        assert rise >= 0.75
        evidence.append((m - 10, m, s, rise))
    age = int(q[site + "_rise_age"])
    if site == "Milwaukee":
        step = 5
        a, b, c = [raw["MKE", at(t - age)] for t in (-step, 0, step)]
        confirm = "MKE"
    else:
        step = 6
        p = noaa("KWNp", "9087069")
        assert age % 6 == 0
        a, b, c = p[i - age // 6 - 1 : i - age // 6 + 2]
        confirm = "KWN"
    assert np.isfinite(b) and age - step >= (10 if step == 5 else 6)
    assert round(float(c - a), 4) == float(q[site + "_rise"]) >= 1
    evidence.append((-age - step, -age + step, confirm, c - a))
    for left, right, s, rise in sorted(evidence):
        yield {
            "utc": q["utc"],
            "port": q["port"],
            "start": q["start"],
            "lead": q["potential_min"],
            "cross": at(6 * (j - i)),
            "change_cm": round(change * 100, 1),
            "rebound_cm": round(rebound * 100, 1),
            "station": s,
            "role": "confirm" if s == confirm else "track",
            "begin": at(left),
            "end": at(right),
            "rise_hpa": round(float(rise), 4),
        }


def verify(write=False):
    hashes = sources() | {r["file"]: r["sha256"] for r in read("network_sources.csv")}
    rows = [r for q in cases() for r in check(q, hashes)]
    if write:
        save("network_evidence.csv", rows)
    assert [{k: str(v) for k, v in r.items()} for r in rows] == read(
        "network_evidence.csv"
    )
    print("Checked two Ludington starts and", len(rows), "pressure changes.")


if __name__ == "__main__":
    verify("--write" in sys.argv)
