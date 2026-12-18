"""Test whether radar improves through case-specific timing or a generic shift."""

from collections import defaultdict

import numpy as np

from study.cohort import read, save

from . import evolution as ev
from . import lake
from . import nowcast as nc
from . import nowcast_lake as water
from . import nowcast_test as audit
from . import response_report as report
from .response import key, main_schedule

POLICIES = ("interior", "blend60", "blend75")
DRAWS = 10000


def blend(base, raw):
    return np.where(raw < 0, base, np.rint((base + raw) / 2).clip(30, 100)).astype(
        np.int16
    )


def controls(base, raw):
    resolved = (raw > 0) & (raw < 120)
    return {
        "original": base,
        "radar": blend(base, raw),
        "interior": blend(base, np.where(resolved, raw, -1)),
        **{f"blend{t}": blend(base, np.where(raw < 0, -1, t)) for t in (60, 75)},
    }


def shuffle(rows, raw, draws=DRAWS):
    """Preserve the availability mask and the within-site seasonal distribution."""
    rng = np.random.default_rng(9075080)
    groups = defaultdict(list)
    for i, r in enumerate(rows):
        if raw[i] >= 0:
            groups[r["port"], (int(r["issue"][5:7]) - 3) // 3].append(i)
    values = np.broadcast_to(raw, (draws, len(raw))).copy()
    for idx in groups.values():
        values[:, idx] = rng.permuted(values[:, idx], axis=1)
    return values


def masks(motion, include_missing=False):
    """Replay the same pressure profile at all possible integer blended times."""
    mesh = ev.Mesh(lake.lake("base"))
    floor = float(
        next(r["cutoff"] for r in read("evolution_limits.csv") if r["mode"] == "fade")
    )
    with np.load(water.BANK) as z:
        bank = {k: z[k] for k in z.files}
    decisions = {}
    cases = [
        t
        for k, t in nc.cases().items()
        if t["port"] in lake.PORTS and (include_missing or motion[k]["radar_eta"])
    ]
    for tr, grid, _, tick in nc.groups(cases):
        profile = ev.fields(grid, tick, tr, mesh)[0][3]
        table = bank[tr["speed_ms"] + "_" + tr["north_deg"]]
        curves = water.curve(
            table, tr["port"], np.stack([profile] * 3), np.arange(30, 101), tr["issue"]
        )
        # A sign reversal leaves the pressure-only peak-to-trough range unchanged.
        decisions[key(tr)] = [
            round(float(x), 5) >= floor for x in water.peak(curves[:, 0])
        ]
    return decisions


def forecasts(rows, motion, issued):
    raw = np.array(
        [int(motion[key(r)]["radar_eta"] or -1) for r in rows], dtype=np.int16
    )
    original = np.array([int(issued[key(r)]["original"]) for r in rows], dtype=np.int16)
    times = controls(original, raw)
    np.testing.assert_array_equal(
        times["radar"], [int(issued[key(r)]["radar"]) for r in rows]
    )
    return times, raw


def decisions(messages, motion, issued):
    lookup = masks(motion)
    for m in messages:
        row = lookup.get(key(m), [m["original"]] * 71)
        times, _ = forecasts([m], motion, issued)
        for name, eta in times.items():
            keep = int(row[int(eta[0]) - 30])
            if name in POLICIES:
                m[name] = keep
            else:
                assert keep == m[name]
    audit.warnings(messages, POLICIES, "nowcast_audit")
    return lookup


def timing(rows, times, header):
    values = {
        **times,
        "fixed60": np.full(len(rows), 60),
        "fixed75": np.full(len(rows), 75),
    }
    items = [
        {
            **r,
            "year": int(r["year"]),
            "observed": int(r["observed"]),
            "update": 0,
            **{k: int(v[i]) for k, v in values.items()},
        }
        for i, r in enumerate(rows)
    ]
    for sample, year, use in report.subsets(items, annual=True):
        for model in values:
            yield {
                **header,
                "sample": sample,
                "year": year,
                "model": model,
                **audit.errors(use, model, sample == "all"),
            }


def randomization(rows, raw, times, header, lookup):
    forecasts = blend(times["original"], shuffle(rows, raw))
    stats = {
        **header,
        "n": len(rows),
        "used": int((raw >= 0).sum()),
        "at_zero": int((raw == 0).sum()),
        "at_120": int((raw == 120).sum()),
        "draws": DRAWS,
    }
    if header["target"] == "warnings":
        keep = np.array(
            [lookup.get(key(r), [r["original"]] * 71) for r in rows], dtype=bool
        )
        removed = ~keep[np.arange(len(rows)), forecasts - 30]
        false = np.array([r["outcome"] == "false" for r in rows])
        protected = np.array([bool(r["start"]) or bool(r["large"]) for r in rows])
        harmed = removed[:, protected].any(axis=1)
        observed = sum(not r["radar"] for r in rows if r["outcome"] == "false")
        null = removed[:, false].sum(axis=1)
        success = (null >= observed) & ~harmed
        stats["chance_no_harm"] = round(float((~harmed).mean()), 5)
        stats["metric"] = "false_saved"
    else:
        y = np.array([int(r["observed"]) for r in rows])
        observed = np.abs(times["radar"] - y).mean()
        null = np.abs(forecasts - y).mean(axis=1)
        success = null <= observed
        stats["metric"] = "mae_min"
    return {
        **stats,
        "observed": round(float(observed), 4),
        "mean_shuffled": round(float(null.mean()), 4),
        "low": round(float(np.quantile(null, 0.025)), 4),
        "high": round(float(np.quantile(null, 0.975)), 4),
        "equal_or_better": round(float(success.mean()), 5),
    }


def run():
    motion = {key(r): r for r in read("nowcast_motion.csv")}
    issued = {key(r): r for r in read("nowcast_timing.csv") if r["update"] == "0"}
    messages = list(audit.decisions())
    lookup = decisions(messages, motion, issued)
    groups = defaultdict(list)
    for r in read("nowcast_targets.csv"):
        if r["observed"]:
            groups[r["target"], int(r["delay"])].append(r)
    for r in messages:
        if main_schedule(r):
            groups["warnings", int(r["delay"])].append(r)
    arrivals, nulls = [], []
    for (target, delay), rows in sorted(groups.items()):
        head = {"target": target, "delay": delay}
        times, raw = forecasts(rows, motion, issued)
        if target != "warnings":
            arrivals.extend(timing(rows, times, head))
        nulls.append(randomization(rows, raw, times, head, lookup))
    save("nowcast_audit_arrivals.csv", arrivals)
    save("nowcast_audit_null.csv", nulls)


if __name__ == "__main__":
    run()
