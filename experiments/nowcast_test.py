"""Evaluate issue-time cancellations and subsequent timing guidance separately."""

from collections import defaultdict
from functools import cache

import numpy as np

from study.cohort import read, save

from . import evolution_data as external
from . import nowcast_motion as motion
from . import response_data as data
from . import response_report as report
from .response import key, main_schedule
from .upstream import origin
from .upstream_watches import minute

DIRECT = (*motion.MODES, "stress_only", "wind_timing")
POLICIES = (*DIRECT, "agreement")


def recent(name):
    return [r for r in read(name + ".csv") if int(r["year"]) >= 2022]


def decisions():
    scores = {key(r): r for r in read("nowcast_ranges.csv")}
    floor = float(
        next(r["cutoff"] for r in read("evolution_limits.csv") if r["mode"] == "fade")
    )
    used = set()
    for m in recent("evolution_messages"):
        k = key(m)
        used.add(k)
        keep = {mode: int(float(scores[k][mode]) >= floor) for mode in DIRECT}
        assert keep["original"] == int(m["fade"])
        yield {
            **{
                k: m[k]
                for k in (
                    "port",
                    "rule",
                    "year",
                    "delay",
                    "issue",
                    "outcome",
                    "start",
                    "lead",
                    "peak_cm",
                )
            },
            "prior_cm": float(m["prior_cm"]),
            "large": int(m["large"]),
            **keep,
            "agreement": max(keep["original"], keep["all_three"]),
        }
    assert used == set(scores)


def warnings(
    messages=None, policies=POLICIES, prefix="nowcast", years=range(2022, 2027)
):
    if messages is None:
        messages = list(decisions())
    save(f"{prefix}_messages.csv", messages)
    alerts, events = defaultdict(list), defaultdict(list)
    for m in messages:
        alerts[report.clock(m)].append(m)
    for r in read("evolution_leads.csv"):
        if int(r["year"]) in years:
            events[report.clock(r)].append({**r, "rank_floor": r["previous"]})
    annual, ledger = [], []
    for base in data.clocks():
        if int(base["year"]) not in years:
            continue
        k = report.clock(base)
        base.pop("false", None)
        group = alerts.pop(k, [])
        for row in report.evaluate_year(
            base, events.pop(k, []), group, ledger, policies
        ):
            mode = row["mode"]
            false = [m for m in group if m["outcome"] == "false"]
            row["new_cancellations"] = (
                sum(m["original"] and not m[mode] for m in false)
                if mode in policies
                else 0
            )
            row["restored_false"] = (
                sum(not m["original"] and m[mode] for m in false)
                if mode in policies
                else 0
            )
            annual.append(row)
    assert not alerts and not events
    save(f"{prefix}_leads.csv", ledger)
    save(f"{prefix}_scores.csv", list(report.summary(annual, policies)))


def atmospheric_target(levels, issue, sign):
    """Largest on-sign jump ending 30 through 120 minutes after issue.

    The complete observation window is fixed before comparing any forecasts.
    Times are minutes relative to issue. Raw pressure is in tenths of hPa.
    """
    idx = np.arange((issue + 39) // 10, (issue + 120) // 10 + 1)
    if idx[0] < 1 or idx[-1] >= len(levels):
        return None, None
    part = levels[idx[0] - 1 : idx[-1] + 1]
    if (part < 0).any() or not np.isfinite(part).all():
        return None, None
    jumps = sign * np.diff(part.astype(int))
    j = int(jumps.argmax())
    return int(idx[j] * 10 - issue) if jumps[j] > 9 else None, float(jumps[j] / 10)


def targets():
    with np.load(external.PATH) as z:
        arrays = {
            (p, y): np.concatenate([z[f"{p}_{y}_{m:02}"] for m in range(3, 12)])
            for p in external.SITES
            for y in external.YEARS
        }
    for r in read("evolution_external.csv"):
        p, d, issue = key(r)
        year = int(r["year"])
        t, peak = atmospheric_target(
            arrays[p, year], minute(issue) - origin(year, 3), int(r["sign"])
        )
        yield {
            "target": "pressure",
            "port": p,
            "delay": d,
            "issue": issue,
            "year": year,
            "complete": int(peak is not None),
            "peak_hpa": peak,
            "observed": t,
        }
    for r in recent("evolution_messages"):
        if main_schedule(r) and r["start"]:
            p, d, issue = key(r)
            yield {
                "target": "water",
                "port": p,
                "delay": d,
                "issue": issue,
                "year": int(r["year"]),
                "complete": 1,
                "peak_hpa": None,
                "observed": int(r["lead"]),
            }


@cache
def samples(years):
    rng = np.random.default_rng(9075080)
    return (
        np.arange(9)[None, :, None] * years
        + rng.integers(years, size=(10000, 9, years))
    ).reshape(10000, -1)


def bounds(rows, gain):
    years = 4 if rows[0]["target"] == "pressure" else 5
    index = [years * (int(r["issue"][5:7]) - 3) + r["year"] - 2022 for r in rows]
    n = np.bincount(index, minlength=9 * years)
    gains = np.bincount(index, weights=gain, minlength=9 * years)
    pick = samples(years)
    counts = n[pick].sum(axis=1)
    ok = counts > 0
    lo, hi = np.quantile(gains[pick].sum(axis=1)[ok] / counts[ok], [0.025, 0.975])
    return {
        "blocks": int((n > 0).sum()),
        "draws": int(ok.sum()),
        "low": round(float(lo), 4),
        "high": round(float(hi), 4),
    }


def errors(rows, model, interval):
    if not rows:
        return {"n": 0}
    y = np.array([r["observed"] for r in rows])
    a = np.array([r["original"] for r in rows])
    f = np.array([r[model] for r in rows])
    e = f - y
    gain = np.abs(a - y) - np.abs(e)
    revision = {}
    if rows[0]["update"]:
        first = np.array([int(r["initial"][model]) for r in rows])
        delta = np.abs(first - y) - np.abs(e)
        revision = {
            "revised": int((first != f).sum()),
            "gain_since_issue": round(float(delta.mean()), 4),
        }
        if interval:
            stats = bounds(rows, delta)
            revision.update(revision_low=stats["low"], revision_high=stats["high"])
    return {
        "n": len(y),
        "changed": int((a != f).sum()),
        "mae": round(float(np.abs(e).mean()), 4),
        "median_abs": float(np.median(np.abs(e))),
        "bias": round(float(e.mean()), 4),
        "within15": int((abs(e) <= 15).sum()),
        "better": int((gain > 0).sum()),
        "worse": int((gain < 0).sum()),
        "gain": round(float(gain.mean()), 4),
        **(bounds(rows, gain) if interval else {}),
        **revision,
    }


def skill(records):
    groups = defaultdict(list)
    for r in records:
        for site in ("all", r["port"]):
            groups[r["target"], site, r["delay"], r["update"]].append(r)
    for (kind, site, delay, update), rows in sorted(groups.items()):
        for sample, year, part in report.subsets(rows, annual=True):
            if site != "all" and (sample != "all" or update):
                continue
            use = [r for r in part if r["observed"] is not None]
            sets = {"all": use}
            if sample == "all" and site == "all":
                for flag in ("radar", "wind", "pressure", "joint"):
                    sets[flag] = [r for r in use if r[flag + "_used"]]
            for group, subset in sets.items():
                for model in (*motion.MODES, "fixed60"):
                    if update and "p" not in motion.MODES.get(model, ""):
                        continue
                    interval = sample == site == group == "all"
                    yield {
                        "target": kind,
                        "scope": site,
                        "delay": delay,
                        "update": update,
                        "sample": sample,
                        "year": year,
                        "set": group,
                        "model": model,
                        "forecasts": len(part),
                        "complete": sum(r["complete"] for r in part),
                        **errors(subset, model, interval),
                    }


def run():
    warnings()
    inputs = {key(r): r for r in read("nowcast_motion.csv")}
    truth = {key(r): r for r in targets()}
    save("nowcast_targets.csv", list(truth.values()))
    joined = []
    forecasts = read("nowcast_timing.csv")
    initial = {key(r): r for r in forecasts if r["update"] == "0"}
    for r in forecasts:
        k = key(r)
        if k not in truth:
            continue
        a = inputs[k]
        flags = {
            "radar_used": a["radar_status"] == "used",
            "wind_used": a["wind_shift"] != "",
            "pressure_used": r["pressure_shift"] != "",
        }
        joined.append(
            {
                **truth[k],
                "initial": initial[k],
                **flags,
                "joint_used": all(flags.values()),
                "update": int(r["update"]),
                **{m: int(r[m]) for m in motion.MODES},
                "fixed60": 60,
            }
        )
    assert len(joined) == len(truth) * len(motion.UPDATES)
    save("nowcast_arrivals.csv", list(skill(joined)))


if __name__ == "__main__":
    run()
