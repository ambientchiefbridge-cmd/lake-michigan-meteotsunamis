"""Test the frozen gauge watch by direction of the eventual swing."""

import argparse
import csv
import gzip
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256

import numpy as np
from scipy.stats import hypergeom

from study.audit_gauges import grid
from study.cohort import read, records, root, save
from study.crossing_clocks import assemble, outcomes
from study.crossing_inputs import request
from study.port_inputs import CACHE, jobs
from study.priority_features import observations
from study.swings import candidates, stamp

from .altimeter import SITES_TEST
from .altimeter_data import GAUGE, MONTHS, PORT, YEARS, path

EARLY = range(2010, 2022)
PATH = root / "inputs" / "port_inland_early.npz"
MANIFEST = "port_inland_sources.csv"


def sources():
    for kind, y, m, f, url in jobs(EARLY, MONTHS):
        if kind == "w":
            yield ("w", y, m, f.replace("HOL", "PIN"), url.replace("9087031", GAUGE))


def verify(download=False, write=False):
    if download:
        CACHE.mkdir(parents=True, exist_ok=True)
        with ThreadPoolExecutor(3) as pool:
            for row in pool.map(request, sources()):
                if row[4] == "unavailable":
                    raise RuntimeError(row[3])
    arrays, manifest = {}, []
    for _, y, m, f, url in sources():
        raw = gzip.decompress((CACHE / f).read_bytes())
        arrays[f"{y}_{m:02}"] = grid(raw, "w", y, m, GAUGE)
        manifest.append({"file": f, "sha256": sha256(raw).hexdigest(), "url": url})
    if write:
        with (root / MANIFEST).open("w", encoding="utf-8", newline="") as f:
            out = csv.DictWriter(f, fieldnames=list(manifest[0]), lineterminator="\n")
            out.writeheader()
            out.writerows(manifest)
        np.savez_compressed(PATH, **arrays)
    assert read(MANIFEST) == manifest
    with np.load(PATH) as z:
        assert set(z.files) == set(arrays)
        for k, v in arrays.items():
            np.testing.assert_array_equal(z[k], v, err_msg=k)
    print("Verified", len(arrays), "Port Inland months.")


def levels(site, y, m):
    if site != PORT:
        return observations(site, y, m)[0]
    months = range(5, 10) if m == 5 else [m]
    prefix = str(y) if y in EARLY else "water"
    with np.load(PATH if y in EARLY else path(y)) as z:
        return np.concatenate([z[f"{prefix}_{k:02}"] for k in months])


def watch(site, years, load=levels, months=(3, 4, 5, 10, 11)):
    rows = []
    events = {}
    for y in years:
        for m in months:
            w = load(site, y, m)
            rows.extend(records([y], lambda _, a=w: (a, np.full_like(a, np.nan)), m))
            for start, end, move, rev in candidates(w):
                events[stamp(y, start, m)] = (
                    stamp(y, end, m),
                    round(move * 100, 1),
                    round(rev * 100, 1),
                )
    h = np.array([r["utc"] for r in rows], dtype="datetime64[h]").astype(int)
    mag = np.array([round(10 * r["range_cm"]) for r in rows])
    c = assemble(
        site,
        np.column_stack(
            (
                h,
                [r["year"] for r in rows],
                mag,
                np.zeros(len(h), int),
                mag >= 170,
                [r["lead"] or 0 for r in rows],
            )
        ),
    )
    result = outcomes(c, c.regional)
    falls = np.zeros(len(h), bool)
    ledger = []
    for i in np.flatnonzero(c.truth):
        r = rows[i]
        crossing, change, rev = events[r["start"]]
        assert change == r["move_cm"] and rev >= 15
        falls[i] = change < 0
        ledger.append(
            {
                "port": site,
                "start": r["start"],
                "crossing": crossing,
                "change_cm": change,
                "reversal_cm": rev,
                "issue": r["utc"],
                "prior_range_cm": r["range_cm"],
                "hourly_minutes": result.hourly[i],
                "notice_minutes": result.watch[i],
            }
        )
    return c, result, falls, ledger


def conditional(groups, upper):
    """Condition on year totals and numbers reached. Convolve independent year draws."""
    dist = np.array([1.0])
    actual = 0
    for n, falls, reached, both in groups:
        if not n:
            continue
        actual += both
        xs = np.arange(min(falls, reached) + 1)
        dist = np.convolve(dist, hypergeom.pmf(xs, n, falls, reached))
    assert np.isclose(dist.sum(), 1)
    tail = dist[actual:].sum() if upper else dist[: actual + 1].sum()
    return round(float(dist @ np.arange(len(dist))), 6), round(float(tail), 8)


def summary(c, result, falls, years, omit):
    keep = np.isin(c.year, [y for y in years if y != omit])
    down = c.truth & falls
    up = c.truth & ~falls
    hit = result.watch > 0

    def count(bits):
        return int((bits & keep).sum())

    groups = []
    for y in years:
        if y != omit:
            use = c.year == y
            groups.append(
                tuple(count(use & b) for b in (c.truth, down, hit, hit & down))
            )
    upper = c.port == PORT
    expected, tail = conditional(groups, upper)
    total = count(hit)
    false = count(result.false_watch)
    diff = None
    if count(down) and count(up):
        diff = round(
            100 * (count(down & hit) / count(down) - count(up & hit) / count(up)), 3
        )
    return {
        "port": c.port,
        "years": f"{years[0]}-{years[-1]}",
        "omitted": omit,
        "hours": int(keep.sum()),
        "starts": count(c.truth),
        "reached": total,
        "falls": count(down),
        "falls_reached": count(down & hit),
        "rises": count(up),
        "rises_reached": count(up & hit),
        "fall_minus_rise_pp": diff,
        "expected_falls": expected,
        "tail_direction": "upper" if upper else "lower",
        "tail": tail,
        "hourly_hits": count(result.hourly > 0),
        "false_hours": count(result.false),
        "false_messages": false,
        "censored": count(result.censored),
        "precision": round(total / (total + false), 6) if total + false else None,
        "false_per_30d": round(720 * false / int(keep.sum()), 4),
    }


def run():
    scores, ledger = [], []
    known = {
        (r["port"], r["start"]): int(r["gauge17"]) for r in read("altimeter_leads.csv")
    }
    for years in (YEARS, EARLY):
        for port in SITES_TEST:
            c, result, falls, rows = watch(port, years)
            if years == YEARS:
                for r in rows:
                    assert known.pop((port, r["start"])) == r["notice_minutes"]
            ledger.extend(rows)
            scores.extend(
                summary(c, result, falls, years, omit) for omit in (None, *years)
            )
    assert not known
    save("direction_scores.csv", scores)
    save("direction_events.csv", ledger)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.verify or args.download or args.write:
        verify(args.download, args.write)
    run()
