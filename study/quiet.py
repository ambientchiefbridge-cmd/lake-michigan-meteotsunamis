"""Incremental pressure triggers over the full clock when the parent gauge is quiet."""

import numpy as np

from .cohort import read, records, save
from .fronts import detect, model
from .port_inputs import PATH, holland
from .priority_metrics import PERIODS, block, pct
from .season_inputs import INPUT, YEARS, clock
from .transfer import SITES

RULES = (
    "track",
    "depth",
    "four",
    "four_depth",
    "five",
    "reverse",
    "unordered",
    "delay20",
)


def search(grid, ticks, site, late=0):
    """Vectorize the necessary coverage and sign tests. Reuse the original tracker."""
    ends = ticks[:, None] + np.arange(-36, -1 - late // 5)
    assert ends.min() >= 2 and ends.max() < grid.shape[1]
    d = (grid[:, ends] - grid[:, ends - 2]).transpose(1, 0, 2)
    ready = (np.isfinite(d).sum(axis=2) * 5 >= 4 * d.shape[2]).sum(axis=1) >= 5
    possible = ((d >= 0.75).any(axis=2).sum(axis=1) >= 3) | (
        (d <= -0.75).any(axis=2).sum(axis=1) >= 3
    )
    proposals = {
        int(i): detect(d[i], model(site, late))
        for i in np.flatnonzero(ready & possible)
    }
    return ready, proposals


def cases(rows, grid, y, m, port):
    base = np.datetime64(f"{y}-{m:02}-01T00", "h").astype(int)
    ticks = 12 * (
        np.array([r["utc"] for r in rows], dtype="datetime64[h]").astype(int) - base
    )
    ready, found = search(grid, ticks, SITES[port])
    late, second = search(grid, ticks, SITES[port], 20)
    for i, r in enumerate(rows):
        q = found.get(i, {})
        n = int(q.get("n_support") or 0)
        depth = q.get("depth", 0)
        yield {
            "port": port,
            "year": y,
            "month": int(r["utc"][5:7]),
            "utc": r["utc"],
            "range_cm": r["range_cm"],
            "available": int(ready[i]),
            "delayed_available": int(late[i]),
            "track": q.get("track", 0),
            "depth": depth,
            "four": int(n >= 4),
            "four_depth": int(n >= 4 and depth),
            "five": int(n >= 5),
            "reverse": q.get("reverse", 0),
            "unordered": q.get("unordered", 0),
            "delay20": second.get(i, {}).get("track", 0),
            "support": n,
            "eta": q.get("eta_min", ""),
            "start": r["start"],
            "lead": int(r["lead"] or 0),
        }


def all_quiet(port):
    summer = read("hourly.csv") if port == "Ludington" else records(YEARS, holland)
    groups = {}
    for r in summer + clock(port):
        year = int(r["year"])
        if year < 2010 or int(r["active"]):
            continue
        m = int(r["utc"][5:7])
        groups.setdefault((year, m if m in (4, 10) else 5), []).append(r)
    with np.load(PATH) as old, np.load(INPUT) as new:
        for (year, m), rows in sorted(groups.items()):
            grid = old[f"asos{year}"] if m == 5 else new[f"asos_{year}_{m:02}"]
            yield from cases(rows, grid, year, m, port)


def run():
    ledger = []
    summaries = []
    for port in SITES:
        data = list(all_quiet(port))
        ledger.extend(q for q in data if q["lead"] or q["unordered"] or q["delay20"])
        assert all(float(q["range_cm"]) < 15 for q in data)
        years = np.array([int(r["year"]) for r in data])
        leads = np.array([r["lead"] for r in data])
        sources = {
            k: np.array([r[k] for r in data], bool)
            for k in (*RULES, "available", "delayed_available")
        }
        for period in PERIODS:
            use = np.array([block(q, period) for q in data])
            for name in RULES:
                avail = sources[
                    "delayed_available" if name == "delay20" else "available"
                ]
                flags = use & sources[name]
                assert not (flags & ~avail).any()
                hits = leads[flags & (leads > 0)]
                fp = int(flags.sum()) - len(hits)
                summaries.append(
                    {
                        "port": port,
                        "period": period,
                        "rule": name,
                        "hours": int(use.sum()),
                        "covered": int((use & avail).sum()),
                        "starts": int((use & (leads > 0)).sum()),
                        "observable_starts": int((use & avail & (leads > 0)).sum()),
                        "extra_hits": len(hits),
                        "long": int((hits >= 60).sum()),
                        "median_min": float(np.median(hits)) if len(hits) else "",
                        "extra_false": fp,
                        "precision_pct": pct(len(hits), len(hits) + fp),
                        "hit_years": len(np.unique(years[flags & (leads > 0)])),
                    }
                )
    save("quiet_checks.csv", summaries)
    save("quiet_candidates.csv", ledger)


if __name__ == "__main__":
    run()
