"""Keep the original alerts and count the cost of optional later valid times."""

from collections import Counter, defaultdict
from math import comb, prod

import numpy as np

from study.cohort import read, save

from . import response_report, upstream
from . import trajectory_test as model
from .response import main_schedule
from .trajectory_labels import band
from .upstream_watches import minute

SLOTS = ("peak_slot", "middle_slot")
MODES = ("blanket", *model.MODELS, *SLOTS)


def thresholds(rows):
    for delay in (10, 20):
        calibration = [
            r
            for r in rows
            if 2019 <= r["year"] <= 2021
            and r["delay"] == delay
            and main_schedule(r)
            and int(r["fade"])
        ]
        for mode in model.MODELS:
            values = np.array([r[mode + "_score"] for r in calibration])
            cut = round(float(np.quantile(values, 0.9)), 10)
            yield {
                "delay": delay,
                "mode": mode,
                "n": len(values),
                "above": int((values >= cut).sum()),
                "cutoff": cut,
            }


def window(mode, r, cuts):
    if mode in SLOTS:
        start = int(r["late_time"]) // 30 * 30 if mode == "peak_slot" else 210
        assert 90 <= start < 360
        return start, start + 30
    if mode == "blanket" or r[mode + "_score"] >= cuts[r["delay"], mode]:
        return 90, 360
    return None


def length(intervals):
    total = 0
    last = -1
    for start, end in sorted(intervals):
        total += max(0, end - max(start, last))
        last = max(last, end)
    return total


def probability(group_counts, selected, options, mode):
    """Exact chance of covering an event at least once, allowing repeats."""
    if mode in SLOTS:
        return 1 - (8 / 9) ** len(options)
    return 1 - prod(
        comb(group_counts[k] - selected[k], m) / comb(group_counts[k], m)
        for k, m in Counter(options).items()
    )


def evaluate(rows, events, cuts, mode):
    current = defaultdict(list)
    extra = defaultdict(list)
    matched = defaultdict(list)
    choices = defaultdict(list)
    n, used = Counter(), Counter()
    hits = gaps = minutes = quiet = 0
    for r in rows:
        p = r["port"]
        at = minute(r["issue"])
        current[p].append((at + 30, at + 90))
        group = p, r["year"], band(r["prior_cm"])
        n[group] += 1
        slot = window(mode, r, cuts)
        if slot:
            begin, end = slot
            extra[p].append((at + begin, at + end))
            minutes += end - begin
            used[group] += 1
            gaps += 1 - r["complete"]
            quiet += r["class"] == "quiet"
        if r["class"] != "late":
            continue
        lead = r["late_min"]
        event = p, upstream.utc(at + lead)
        assert event in events
        choices[event].append(group)
        if slot and begin <= lead < end:
            matched[event].append(lead)
            hits += 1
    added = sum(length(old + extra[p]) - length(old) for p, old in current.items())
    opportunities = {k: probability(n, used, v, mode) for k, v in choices.items()}
    revised = {k: max([old, *matched.get(k, [])]) for k, old in events.items()}
    assert all(revised[k] >= old for k, old in events.items())
    count = sum(used.values())
    new = sum(old == 0 and revised[k] > 0 for k, old in events.items())
    earlier = sum(0 < old < revised[k] for k, old in events.items())
    return {
        "messages": len(rows),
        "selected": count,
        "matched": hits,
        "no_match": count - hits - gaps,
        "incomplete": gaps,
        "quiet": quiet,
        "gross_hours": minutes / 60,
        "added_hours": round(added / 60, 3),
        "distinct_late": len(matched),
        "new": new,
        "earlier": earlier,
        "reached": sum(v > 0 for v in revised.values()),
        "long": sum(v >= 60 for v in revised.values()),
        "null_distinct": round(sum(opportunities.values()), 4),
        "null_new": round(
            sum(v for k, v in opportunities.items() if events[k] == 0), 4
        ),
    }, revised


def compare(retained, limits, source="trajectory", expected_starts=312):
    cuts = {(r["delay"], r["mode"]): r["cutoff"] for r in limits}
    leads = read(f"{source}_leads.csv")
    ledger, summary = [], []
    choices = []
    for r in retained:
        record = {
            k: r[k]
            for k in ("port", "year", "delay", "rule", "issue", "class", "late_min")
        }
        for mode in MODES:
            slot = window(mode, r, cuts)
            record[mode] = slot[0] if slot else ""
        choices.append(record)
    save(f"{source}_extension_slots.csv", choices)
    for rule, select in (
        ("primary", main_schedule),
        ("plain", lambda r: r["rule"] == "gauge17"),
    ):
        for d in (10, 20):
            base = [r for r in retained if r["delay"] == d and select(r)]
            original = {
                (r["port"], r["start"]): int(r["original"])
                for r in leads
                if int(r["delay"]) == d and select(r)
            }
            assert len(original) == expected_starts
            updated = {k: {"original": v} for k, v in original.items()}
            for kind, year, part in response_report.subsets(base, annual=True):
                years = {r["year"] for r in part}
                events = {k: v for k, v in original.items() if int(k[1][:4]) in years}
                for mode in MODES:
                    metrics, revised = evaluate(part, events, cuts, mode)
                    summary.append(
                        {
                            "rule": rule,
                            "delay": d,
                            "mode": mode,
                            "sample": kind,
                            "year": year,
                            "starts": len(events),
                            **metrics,
                        }
                    )
                    if kind == "all":
                        for k, v in revised.items():
                            updated[k][mode] = v
            for (p, start), values in updated.items():
                ledger.append(
                    {"rule": rule, "delay": d, "port": p, "start": start, **values}
                )
    save(f"{source}_extension_scores.csv", summary)
    save(f"{source}_extension_leads.csv", ledger)


def run():
    rows = list(model.inputs())
    list(model.fit(rows))
    limits = list(thresholds(rows))
    save("trajectory_extension_limits.csv", limits)
    compare([r for r in model.decisions(rows) if r["original"]], limits)


if __name__ == "__main__":
    run()
