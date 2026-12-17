"""Audit every new held-out detection against the underlying individual sensor records."""

import csv
import gzip
import json
from datetime import datetime, timedelta
from hashlib import sha256
from statistics import median

from .cohort import read
from .port_inputs import CACHE


def cases():
    return [r for r in read("shore_events.csv") if r["add_independent"] == "1"]


def filename(q):
    return "asos_" + q["utc"][:7].replace("-", "_") + ".csv.gz"


def sources():
    manifests = [
        "port_sources.csv",
        "season_sources.csv",
        "outer_sources.csv",
        "early_sources.csv",
        "recovery_sources.csv",
        "shore_pressure_sources.csv",
    ]
    return {r["file"]: r["sha256"] for f in manifests for r in read(f)}


def source(file, hashes):
    raw = gzip.decompress((CACHE / file).read_bytes())
    assert sha256(raw).hexdigest() == hashes[file]
    return raw


def event(q):
    site = "Milwaukee" if q["add_independent_mke"] == "1" else "Kewaunee"
    prefix = "other_" if site == "Milwaukee" else ""
    stations = q[prefix + "stations"].split()
    minutes = list(map(int, q["other_times" if prefix else "times_min"].split()))
    sign = int(q[prefix + "sign"])
    delta = float(q[site + "_independent_hpa"])
    age = int(q[site + "_independent_age"])
    step = 5 if prefix else 6
    assert len(stations) >= 4 and len(stations) == len(minutes)
    assert not prefix or "MKE" not in stations
    assert sign * delta >= 2 and age - step >= (10 if prefix else 6)
    return site, stations, minutes, sign, delta, age, step


def verify():
    hashes = sources()
    for q in cases():
        issue = datetime.fromisoformat(q["utc"])
        site, stations, minutes, sign, delta, age, step = event(q)

        def at(m, issue=issue):
            return (issue + timedelta(minutes=m)).strftime("%Y-%m-%d %H:%M")

        rows = csv.reader(source(filename(q), hashes).decode().splitlines())
        next(rows)
        raw = {(r[0], r[4]): r[5:] for r in rows if at(-192) <= r[4] <= at(-10)}

        def pressure(station, m, raw=raw, at=at):
            triple = [
                float(v)
                for v in raw[station, at(m)]
                if v not in ("M", "", "None") and 24 < float(v) < 32
            ]
            assert len(triple) >= 2 and any(
                abs(v - u) <= 0.040001 for i, v in enumerate(triple) for u in triple[:i]
            )
            return median(triple) * 33.86388667

        for s, t in zip(stations, minutes, strict=True):
            assert -180 <= t <= -10
            assert (pressure(s, t) - pressure(s, t - 10)) * sign >= 0.75
        if site == "Milwaukee":
            a, b, c = [pressure("MKE", m - age) for m in (-step, 0, step)]
        else:
            raw = json.loads(
                source(
                    filename(q).replace("asos_", "KWNp_").replace(".csv", ".json"),
                    hashes,
                )
            )
            assert raw["metadata"]["id"] == "9087069"
            vals = {
                r["t"]: float(r["v"])
                for r in raw["data"]
                if r["f"] == "0,0,0" and r.get("v")
            }
            a, b, c = [vals[at(m - age)] for m in (-step, 0, step)]
        assert round(c - a, 4) == delta
        print(
            q["start"],
            site,
            round(a, 3),
            round(b, 3),
            round(c, 3),
            delta,
            len(stations),
        )


if __name__ == "__main__":
    verify()
