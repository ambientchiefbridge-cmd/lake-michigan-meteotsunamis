"""Extend the frozen upstream forecast and the plain gauge schedule to three targets."""

from collections import defaultdict
from functools import lru_cache

import numpy as np

from study.cohort import read, save
from study.crossing_inputs import INPUT, WEST

from . import canal, upstream, upstream_watches
from .direction import watch
from .forcing import assign
from .upstream_audit import water

NEW = {
    **{name: coord[2:] for name, coord in WEST.items()},
    canal.GREEN: (44.5390, -88.0011),
}
SITES = {**upstream.SITES, **NEW}


@lru_cache(maxsize=20)
def levels(port, year, month):
    if port == canal.GREEN:
        return canal.levels(port, year, month)
    if port not in WEST:
        return water(port, year, month)
    months = range(5, 10) if month == 5 else [month]
    with np.load(INPUT) as archive:
        return np.concatenate(
            [archive[f"{WEST[port][0]}w_{year}_{m:02}"] for m in months]
        )


def transfer():
    tracks, coverage = upstream.prepare(NEW)
    save("response_transfer_tracks.csv", tracks)
    grouped = defaultdict(list)
    for row in tracks:
        grouped[row["port"], row["year"], row["delay"]].append(
            {**row, "at": upstream_watches.minute(row["issue"])}
        )
    base, messages, leads = [], [], []
    for site in NEW:
        c, result, _, _ = watch(site, range(2010, 2027), load=levels)
        _, _, opened, original, _, _, busy = assign(
            c, (result, None, None), {}, np.ones(len(c.h), bool)
        )
        for year in range(2010, 2027):
            grid = upstream_watches.annual_grid(c, year, coverage, levels)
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
    save("response_transfer_base.csv", base)
    save("response_transfer_messages.csv", messages)
    save("response_transfer_leads.csv", leads)


def records(name):
    return read(f"upstream_{name}.csv") + read(f"response_transfer_{name}.csv")


def clocks():
    for r in read("upstream_scores.csv"):
        if r["sample"] == "only" and r["mode"] == "rank_floor" and r["port"] != "both":
            yield r
    yield from read("response_transfer_base.csv")


if __name__ == "__main__":
    transfer()
