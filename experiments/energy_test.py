"""Rank large responses and audit every proposed suppression on the same clocks."""

from collections import defaultdict

import numpy as np

from study.cohort import read, save

from . import response_data as data
from . import response_report as report
from .energy import MODES
from .response import key, main_schedule

POLICIES = (*MODES, "crossing", "stacked", "either")


def calibration_set(messages):
    calibration = [
        m for m in messages if main_schedule(m) and 2010 <= int(m["year"]) <= 2021
    ]
    protected = [m for m in calibration if m["start"] or int(m["large"])]
    return calibration, protected


def thresholds(messages, scores, modes=MODES, units=None):
    calibration, protected = calibration_set(messages)
    for mode in modes:
        limit = min(scores[key(m)][mode] for m in protected)
        yield {
            "mode": mode,
            "calibration": len(calibration),
            "protected": len(protected),
            "cutoff": limit,
            "units": units
            or (
                "probability"
                if mode not in MODES
                else {"work": "GJ", "pressure": "hPa"}.get(mode, "cm")
            ),
            "removed": sum(scores[key(m)][mode] < limit for m in calibration),
        }


def decisions(m, scores, limits, *, direct=True):
    keep = {mode: int(scores[mode] >= cutoff) for mode, cutoff in limits.items()}
    if direct:
        keep.update(
            crossing=int(m["crossing"]),
            stacked=min(keep["coupled"], int(m["crossing"])),
            either=max(keep["coupled"], keep["fine"]),
        )
    return {
        **{
            k: m[k]
            for k in (
                "port",
                "rule",
                "delay",
                "year",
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
    }


def warnings(messages, scores, *, conditional=(), fits=0, prefix=None, units=None):
    prefix = prefix or ("energy_local" if conditional else "energy")
    policies = conditional or POLICIES
    if fits:
        policies = (*policies, *("stable_" + p for p in conditional))
    cutoffs = list(thresholds(messages, scores, conditional or MODES, units))
    save(f"{prefix}_limits.csv", cutoffs)
    limits = {r["mode"]: r["cutoff"] for r in cutoffs}
    alerts, events = defaultdict(list), defaultdict(list)
    for m in messages:
        if conditional and m["crossing"] == "0":
            assert not m["start"] and m["large"] == "0"
            continue
        forecast = scores[key(m)]
        record = decisions(m, forecast, limits, direct=not conditional)
        if fits:
            for model in conditional:
                votes = forecast["votes_" + model]
                record["votes_" + model] = votes
                record["stable_" + model] = int(votes < fits)
                assert record["stable_" + model] >= record[model]
        alerts[report.clock(m)].append(record)
    save(f"{prefix}_messages.csv", [r for rows in alerts.values() for r in rows])
    for e in read("response_leads.csv"):
        events[report.clock(e)].append({**e, "rank_floor": e["previous"]})
    ledger, annual = [], []
    for base in data.clocks():
        k = report.clock(base)
        if conditional:
            # The original upstream assertion predates the crossing filter.
            base.pop("false", None)
        annual.extend(
            report.evaluate_year(
                base, events.pop(k, []), alerts.pop(k, []), ledger, policies
            )
        )
    assert not alerts and not events
    save(f"{prefix}_leads.csv", ledger)
    save(f"{prefix}_scores.csv", list(report.summary(annual, policies)))


def rankings(rows, scores):
    pairs = {key(r) for r in read("coherence_tracks.csv") if r["same"] == "1"}
    groups = defaultdict(list)
    for r in rows:
        year = int(r["issue"][:4])
        for p in ("all", r["port"]):
            groups[p, report.period(year), int(r["delay"])].append({**r, "year": year})
    for (port, era, delay), records in sorted(groups.items()):
        for sample, year, use in report.subsets(records, annual=True):
            for name, part in (
                ("all", use),
                ("supplement", [r for r in use if r["supplement"] == "1"]),
                ("paired", [r for r in use if key(r) in pairs]),
            ):
                if not part:
                    continue
                y = np.array([r["large"] == "1" for r in part])
                for mode in MODES:
                    s = np.array([scores[key(r)][mode] for r in part])
                    stats = report.performance(y, s)
                    yield {
                        "scope": port,
                        "period": era,
                        "delay": delay,
                        "sample": sample,
                        "year": year,
                        "set": name,
                        "mode": mode,
                        **{
                            k: stats[k]
                            for k in ("n", "large", "rate", "auc", "average_precision")
                        },
                    }


def run():
    raw = read("energy_predictions.csv")
    scores = {key(r): {m: float(r[m]) for m in MODES} for r in raw}
    assert len(scores) == len(raw)
    warnings(read("coherence_messages.csv"), scores)
    save("energy_skill.csv", list(rankings(read("response_predictions.csv"), scores)))


if __name__ == "__main__":
    run()
