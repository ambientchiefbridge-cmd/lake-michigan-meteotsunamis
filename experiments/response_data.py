"""Extend the frozen upstream forecast and the plain gauge schedule to three targets."""

from calendar import monthrange
from collections import defaultdict
from functools import lru_cache

import numpy as np

from study.cohort import read, save
from study.crossing_inputs import INPUT, WEST
from study.priority_features import observations

from . import canal, upstream, upstream_watches
from .direction import watch
from .forcing import assign
from .forcing_data import LAKE
from .upstream_audit import water

NEW = {
    **{name: coord[2:] for name, coord in WEST.items()},
    canal.GREEN: (44.5390, -88.0011),
}
SITES = {**upstream.SITES, **NEW}


@lru_cache(maxsize=20)
def levels(port, year, month):
    if port in LAKE:
        return observations(port, year, month)[0]
    if port == canal.GREEN:
        return canal.levels(port, year, month)
    if port not in WEST:
        return water(port, year, month)
    months = range(5, 10) if month == 5 else [month]
    with np.load(INPUT) as archive:
        return np.concatenate(
            [archive[f"{WEST[port][0]}w_{year}_{m:02}"] for m in months]
        )


def readiness(coverage):
    """All airport ticks before applying gauge eligibility or considering a fitted track."""
    for (y, m, delay), ready in sorted(coverage.items()):
        if y < 2022:
            continue
        start = 0
        for month in range(5, 10) if m == 5 else [m]:
            ticks = 288 * monthrange(y, month)[1]
            yield {
                "year": y,
                "month": month,
                "delay": delay,
                "ticks": ticks,
                "ready": int(ready[start : start + ticks].sum()),
            }
            start += ticks
        assert start == len(ready)


def transfer(sites, years, months=upstream.MONTHS, *, load=levels, save_readiness=True):
    tracks, coverage = upstream.prepare(sites, years, months)
    if 2022 in years and save_readiness:
        save("response_readiness.csv", list(readiness(coverage)))
    grouped = defaultdict(list)
    for row in tracks:
        grouped[row["port"], row["year"], row["delay"]].append(
            {**row, "at": upstream_watches.minute(row["issue"])}
        )
    base, messages, leads = [], [], []
    for site in sites:
        c, result, _, _ = watch(site, years, load=load, months=months)
        _, _, opened, original, _, _, busy = assign(
            c, (result, None, None), {}, np.ones(len(c.h), bool)
        )
        for year in years:
            grid = upstream_watches.annual_grid(c, year, coverage, load)
            ix, _, _, _, _, targets, starts, _ = grid
            parent = original[targets]
            for delay in upstream.DELAYS:
                head = {"port": site, "rule": "gauge17", "year": year, "delay": delay}
                base.append(
                    {
                        **head,
                        "hours": len(ix),
                        "parent_false": int(opened[ix].sum() - (parent > 0).sum()),
                    }
                )
                for start, lead in zip(starts, parent, strict=True):
                    leads.append(
                        {**head, "start": upstream.utc(start), "parent": int(lead)}
                    )
                upstream_watches.decide(
                    grid,
                    busy,
                    parent,
                    grouped[site, year, delay],
                    delay,
                    messages,
                    head,
                )
    return tracks, base, messages, leads


def main():
    pair = {p: SITES[p] for p in LAKE}
    four = {p: SITES[p] for p in (*LAKE, *WEST)}
    parts = [
        transfer(NEW, range(2010, 2027)),
        transfer(pair, range(2010, 2022)),
        transfer(four, range(2000, 2010), (4, 5, 10)),
    ]
    for field, groups in zip(
        ("tracks", "base", "messages", "leads"), zip(*parts, strict=True), strict=True
    ):
        save(
            f"response_transfer_{field}.csv", [row for group in groups for row in group]
        )


def records(name):
    return read(f"upstream_{name}.csv") + read(f"response_transfer_{name}.csv")


def clocks():
    for r in read("upstream_scores.csv"):
        if r["sample"] == "only" and r["mode"] == "rank_floor" and r["port"] != "both":
            yield r
    yield from read("response_transfer_base.csv")


if __name__ == "__main__":
    main()
