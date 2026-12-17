"""Independent replay on an earlier March and November archive."""

import sys
from dataclasses import replace

import numpy as np

from .archive_ports import bundle
from .cohort import read, records, root, save
from .crossing import SIZE, TAGS, changes, tick
from .crossing_clocks import assemble, outcomes
from .crossing_inputs import ALL_PORTS, CACHE, EXTRA, SOURCES
from .crossing_replay import counts, total
from .fading import history, ledger, screens, stations
from .renewals import compare
from .score import Set
from .season_radar import CROPS
from .season_radar import run as radar
from .transfer import SITES


def months(port):
    with np.load(EXTRA) as z:
        for y in range(2000, 2010):
            for m in (3, 11):
                yield y, m, z[f"{ALL_PORTS[port][0]}w_{y}_{m:02}"]


def rows(port):
    return [
        r
        for y, m, w in months(port)
        for r in records([y], lambda _, v=w: (v, np.full_like(v, np.nan)), m)
    ]


def package():
    files = [
        CACHE / r["file"]
        for source in (SOURCES, "crossing_check_sources.csv")
        for r in read(source)
        if r["sha256"] != "unavailable"
    ]
    files.extend(
        CROPS[r["port"]].directory / (r["frame"] + ".npz")
        for r in read("crossing_check_frames.csv")
        if r["sha256_source"] != "unavailable"
    )
    bundle(files, root.parent / "Crossing-inputs.zip")


def extra_clock(port, weather):
    values = rows(port)
    if port in SITES:
        assert sorted(weather) == [r["utc"] for r in values if r["active"]]
        for r in values:
            r.update(weather.get(r["utc"], {}))
    hours = np.array([r["utc"] for r in values], dtype="datetime64[h]").astype(int)
    mag = np.array([round(r["range_cm"] * 10) for r in values])
    match = np.array([r.get("match") == "1" for r in values])
    regional = mag >= 190
    if port in SITES:
        s = Set([{k: str(v) for k, v in r.items()} for r in values])
        regional = s.policy("depth", 19)
        for i in np.flatnonzero(s.policy("depth", 17) & ~regional):
            a, b = values[i]["lake"], values[i]["west"]
            regional[i] = a == "" or b == "" or max(float(a), float(b)) >= 100
    table = np.column_stack(
        [
            hours,
            [r["year"] for r in values],
            mag,
            match,
            regional,
            [r["lead"] or 0 for r in values],
        ]
    )
    c = assemble(port, table)
    assert np.all(c.panel == "outer")
    return c


def run():
    raw = {}
    for name in ALL_PORTS:
        w = np.full(SIZE, np.nan)
        for y, m, v in months(name):
            i = tick(y, m)
            w[i : i + len(v)] = v
        raw[name] = w
    data = {k: changes(v) for k, v in raw.items()}
    limits = {
        q["source"]: round(10 * float(q["threshold_cm"]))
        for q in read("crossing_thresholds.csv")
    }
    radar_rows = read("crossing_check_weather.csv")
    counts_all, details, coverage, activity = [], [], [], []
    for dataset, ports, parent in (
        ("regional", SITES, "regional"),
        ("east", SITES, "gauge"),
        ("west", TAGS, "gauge"),
    ):
        annual = []
        for port in ports:
            weather = {q["utc"]: q for q in radar_rows if q["port"] == port}
            c = extra_clock(port, weather)
            if parent == "gauge":
                c = replace(c, regional=c.mag >= 190, match=np.zeros(len(c.h), bool))
            last, two = history(raw[port], c)
            hit, complete, peaks = stations(c, data, limits)
            rules = screens(c, last, two, hit, complete, parent)
            base = outcomes(c, c.regional)
            result, log = compare(c, base, rules, hit, complete, parent)
            screening = {k: outcomes(c, v) for k, v in rules.items()}
            for a in ledger(
                c, last, two, hit, complete, peaks, screening, rules, parent
            ):
                a["panel"] = "March" if a["utc"][5:7] == "03" else "November"
                activity.append({"dataset": dataset, **a})
            result["direct_guard"] = screening["direct_guard"]
            # Keep months distinct, including years with hours but zero swings.
            group = replace(c, year=100 * c.year + c.month)
            for r in counts(group, result, parent):
                r["panel"] = "March" if r["year"] % 100 == 3 else "November"
                r["year"] //= 100
                annual.append(r)
            for q in log:
                if q["rule"] == "combined":
                    q["panel"] = "March" if q["utc"][5:7] == "03" else "November"
                    details.append({"dataset": dataset, **q})
            if dataset != "east":
                for m in (3, 11):
                    a = c.month == m
                    ok = complete["direct"] & a
                    radar_month = [
                        q["status"] for t, q in weather.items() if int(t[5:7]) == m
                    ]
                    coverage.append(
                        {
                            "port": port,
                            "month": m,
                            "hours": a.sum(),
                            "swings": (a & c.truth).sum(),
                            "both": ok.sum(),
                            "both_swings": (ok & c.truth).sum(),
                            "radar_hours": len(radar_month),
                            "radar_ok": radar_month.count("ok"),
                            "radar_missing": radar_month.count("missing"),
                            "radar_late": radar_month.count("late"),
                        }
                    )
        for q in total(annual, ["rule"]):
            if q["panel"] == "tests":
                q["panel"] = "check"
            counts_all.append({"dataset": dataset, **q})
    save("crossing_check_counts.csv", counts_all)
    save("crossing_check_coverage.csv", coverage)
    save("crossing_check_audit.csv", details)
    save("crossing_check_fade.csv", activity)


if __name__ == "__main__":
    if "--radar" in sys.argv:
        radar(
            download="--download" in sys.argv,
            extra=[
                (port, r["utc"]) for port in SITES for r in rows(port) if r["active"]
            ],
        )
    if "--bundle" in sys.argv:
        package()
    if len(sys.argv) == 1:
        run()
