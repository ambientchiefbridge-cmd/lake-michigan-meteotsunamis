"""Distant coastal radiation experiment on the existing lake grid."""

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

from study.cohort import read, root, save

from . import evolution as ev
from . import lake, response_data, trajectory

EAST = ("Port Inland", "Ludington", "Holland")
BANK = root / "cache" / "returns.npz"


def boundary(g):
    """Normal long-wave volume flux divided by cell area and water level."""
    dx, dy = (
        np.min(np.diff(np.unique(g.xy[:, 0]))),
        np.min(np.diff(np.unique(g.xy[:, 1]))),
    )
    i, j = g.k.nonzero()
    x = np.bincount(i[g.xy[j, 0] != g.xy[i, 0]], minlength=len(g.h))
    y = np.bincount(i[g.xy[j, 1] != g.xy[i, 1]], minlength=len(g.h))
    return np.sqrt(g.h * lake.G) * ((2 - x) / dx + (2 - y) / dy)


def routes(g):
    """Fastest eight-neighbor water paths without cutting across dry corners."""
    dx, dy = [np.min(np.diff(np.unique(g.xy[:, i]))) for i in (0, 1)]
    xy = np.rint((g.xy - g.xy.min(axis=0)) / [dx, dy]).astype(int)
    cells = {tuple(pt): j for j, pt in enumerate(xy)}
    i, j = [], []
    for (x, y), a in cells.items():
        for u, v in ((1, 0), (0, 1), (1, -1), (1, 1)):
            b = cells.get((x + u, y + v))
            if b is not None and (x + u, y) in cells and (x, y + v) in cells:
                i.append(a)
                j.append(b)
    s = 1 / np.sqrt(g.h * lake.G)
    cost = np.linalg.norm(g.xy[i] - g.xy[j], axis=1) * (s[i] + s[j]) / 120
    graph = coo_matrix((cost, (i, j)), shape=g.k.shape).tocsr()
    _, nodes, _ = lake.points(g)
    durations = dijkstra(graph, directed=False, indices=nodes)[:, nodes]
    assert np.isfinite(durations).all()
    for a, p in enumerate(lake.PORTS):
        candidates = [q for q in lake.PORTS if (q in EAST) != (p in EAST)]
        q = min(
            candidates,
            key=lambda q: abs(response_data.SITES[q][0] - response_data.SITES[p][0]),
        )
        yield {
            "port": p,
            "opposite": q,
            "minutes": round(float(durations[a, lake.PORTS.index(q)]), 3),
        }


def build():
    g = lake.lake("base")
    mesh = ev.Mesh(g)
    save("returns_paths.csv", list(routes(g)))
    loss = boundary(g)
    longitude = g.xy[:, 0] / lake.EAST - 88
    bank, checks = {}, []
    for side, mask in (("west", longitude < -87.2), ("east", longitude > -86.55)):
        print("Radiating", side, "shore", flush=True)
        periods = {
            r["port"]: 720 / int(r["bin"])
            for r in read("energy_sites.csv")
            if (r["port"] in EAST) == (side == "west")
        }
        balance = []
        rate = loss * mask
        for (p, speed, heading), a in ev.responses(
            g, mesh, periods, balance, relative=trajectory.RELATIVE, outflow=rate
        ):
            bank[f"{p}_{speed}_{heading}"] = a
        assert len(balance) == 546
        checks.extend(
            {"shore": side, "cells": int((rate > 0).sum()), **r} for r in balance
        )
    assert len(bank) == 91 * len(lake.PORTS)
    BANK.parent.mkdir(exist_ok=True, parents=True)
    np.savez(BANK, **bank)
    save("returns_balance.csv", checks)


if __name__ == "__main__":
    build()
