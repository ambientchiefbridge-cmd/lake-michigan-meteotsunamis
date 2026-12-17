"""Classify strong arrivals without access to any future instrument readings."""

from collections import defaultdict

import numpy as np

from study.cohort import read, save

from . import response_data as data
from . import response_report as report
from .coherence import AIR, EXTRA, HARBORS, MUSK
from .forcing_data import LAKE
from .response import key, main_schedule
from .upstream_rank import fit

POLICIES = ("endpoint", "crossing", "joint", "observed")
MODELS = {
    "basic": (AIR, "strong"),
    "endpoint": (AIR + EXTRA, "strong"),
    "crossing": (AIR + EXTRA, "same"),
}


def calibrators(messages):
    return {
        key(m)
        for m in messages
        if m["port"] in HARBORS
        and 2010 <= int(m["year"]) <= 2021
        and (m["large"] == "1" or m["start"])
    }


def classify(rows, protected):
    train = np.array(
        [
            r["port"] in HARBORS and 2010 <= r["year"] <= 2018 and r["delay"] == 10
            for r in rows
        ]
    )
    lock = np.array([key(r) in protected for r in rows])
    assert {key(r) for r in rows if key(r) in protected} == protected
    coefficients = []
    for model, (columns, outcome) in MODELS.items():
        active = np.array([bool(r["west"]) or model != "crossing" for r in rows])
        calibration = active & lock
        use = train & active & np.array([r[outcome] != "" for r in rows])
        y = np.array([r[outcome] == "1" for r in rows])
        if not (use & y).any():
            for r in rows:
                r[model + "_score"] = None
                r[model] = 1
            continue
        values = np.array([[float(r[c]) for c in columns] for r in rows])
        mean, sd, b, scores, _ = fit(values, use, y)
        cut = scores[calibration].min() if model != "basic" and calibration.any() else 0
        for name, mu, scale, weight in zip(
            ("intercept", *columns), [0, *mean], [1, *sd], b, strict=True
        ):
            coefficients.append(
                {
                    "model": model,
                    "variable": name,
                    "mean": round(float(mu), 8),
                    "sd": round(float(scale), 8),
                    "weight": round(float(weight), 8),
                    "fitted": int(use.sum()),
                    "positive": int((use & y).sum()),
                    "protected": int(calibration.sum()) if model != "basic" else "",
                    "cutoff": round(float(cut), 10) if model != "basic" else "",
                }
            )
        for r, s, apply in zip(rows, scores, active, strict=True):
            r[model + "_score"] = float(s) if apply else None
            if model != "basic":
                r[model] = int(not apply or s >= cut)
    for r in rows:
        r["joint"] = max(r["endpoint"], r["crossing"])
        r["observed"] = int(
            r["available_west"] == "" or float(r["available_west"]) > 0.9
        )
    return coefficients


def forecast_row(r):
    return {
        **{
            k: r[k]
            for k in (
                "port",
                "year",
                "delay",
                "issue",
                "strong",
                "west",
                "same",
                "available_west",
            )
        },
        **{
            m + "_score": round(r[m + "_score"], 9)
            if r[m + "_score"] is not None
            else ""
            for m in MODELS
        },
        **{k: r[k] for k in POLICIES},
    }


def scores(rows, target, truth):
    for model in MODELS:
        if truth == "strong" and model == "crossing":
            continue
        sample = [r for r in rows if r[model + "_score"] is not None]
        if not sample:
            continue
        y = np.array([r[truth] == "1" for r in sample])
        s = np.array([r[model + "_score"] for r in sample])
        fields = report.performance(y, s)
        if truth != MODELS[model][1] or target == "given_west":
            fields["brier"] = fields["mean_score"] = ""
        yield {"target": target, "model": model, **fields}


def weather(rows):
    water = {key(r): r for r in read("response_predictions.csv")}
    groups = defaultdict(list)
    for r in rows:
        scopes = (r["port"], "three") if r["port"] in HARBORS else (MUSK,)
        for site in scopes:
            groups[site, report.period(r["year"]), r["delay"]].append(r)
    metrics, counts = [], []
    for (site, period, d), records in sorted(groups.items()):
        for sample, year, part in report.subsets(records, annual=True):
            head = {
                "scope": site,
                "period": period,
                "delay": d,
                "sample": sample,
                "year": year,
            }
            east = [r for r in part if r["strong"]]
            pair = [r for r in part if r["same"]]
            strong = [r for r in pair if float(r["west_hpa"]) > 0.9]
            timing = [r for r in pair if r["before"] and r["after"]]
            buoy = [r for r in pair if r["buoy_hpa"]]
            wet = [(r, water[key(r)]) for r in pair if key(r) in water]
            additions = [(r, w) for r, w in wet if w["supplement"] == "1"]
            pending = [r for r in pair if int(r["west_minute"]) > -d]
            for target, keep, truth in (
                ("arrival", east, "strong"),
                ("pair", pair, "same"),
                ("given_west", strong, "same"),
                ("early_control", timing, "before"),
                ("on_time_control", timing, "same"),
                ("late_control", timing, "after"),
            ):
                metrics.extend({**head, **vals} for vals in scores(keep, target, truth))
            counts.append(
                {
                    **head,
                    "n": len(part),
                    "east": len(east),
                    "strong": sum(int(r["strong"]) for r in east),
                    "paths": sum(bool(r["west"]) for r in part),
                    "both": len(pair),
                    "western_jump": len(strong),
                    "pairs": sum(int(r["same"]) for r in pair),
                    "west_peak_after_cutoff": len(pending),
                    "pairs_after_cutoff": sum(int(r["same"]) for r in pending),
                    "west_available": sum(r["available_west"] != "" for r in part),
                    "paired_water": len(wet),
                    "large": sum(int(w["large"]) for r, w in wet),
                    "paired_hits": sum(int(r["same"]) for r, w in wet),
                    "paired_hits_large": sum(
                        int(r["same"]) * int(w["large"]) for r, w in wet
                    ),
                    "previous_alerts": len(additions),
                    "alerts_large": sum(int(w["large"]) for r, w in additions),
                    "alerts_hits": sum(int(r["same"]) for r, w in additions),
                    "alerts_hits_large": sum(
                        int(r["same"]) * int(w["large"]) for r, w in additions
                    ),
                    "controls": len(timing),
                    **{
                        k: sum(int(r[k]) for r in timing)
                        for k in ("before", "same", "after")
                    },
                    "buoy_complete": len(buoy),
                    "buoy_pairs": sum(int(r["same"]) for r in buoy),
                    "three_hits": sum(
                        r["same"] == "1" and float(r["buoy_hpa"]) > 0.9 for r in buoy
                    ),
                }
            )
    return metrics, counts


def scope(r):
    p = r["port"]
    yield p, r["rule"]
    if p in LAKE:
        yield "pair", r["rule"]
    for name in ("all", "three" if p in HARBORS else "other_six"):
        if main_schedule(r):
            yield name, "primary"
        if r["rule"] == "gauge17":
            yield name, "plain"


def warnings(predictions, messages):
    tracks = {key(r): r for r in predictions}
    assert len(tracks) == len(predictions)
    alerts = defaultdict(list)
    events = defaultdict(list)
    for m in messages:
        tr = tracks[key(m)] if m["port"] in HARBORS else None
        alerts[report.clock(m)].append(
            {
                **{
                    k: m[k]
                    for k in (
                        "port",
                        "rule",
                        "delay",
                        "issue",
                        "outcome",
                        "start",
                        "lead",
                        "year",
                    )
                },
                "prior_cm": float(m["prior_cm"]),
                "peak_cm": m["peak_cm"],
                "large": int(m["large"]),
                **{k: tr[k] if tr else 1 for k in POLICIES},
            }
        )
    save("coherence_messages.csv", [m for group in alerts.values() for m in group])
    for e in read("response_leads.csv"):
        events[report.clock(e)].append({**e, "rank_floor": e["previous"]})
    ledger, annual = [], []
    for base in data.clocks():
        k = report.clock(base)
        annual.extend(
            report.evaluate_year(
                base, events.pop(k, []), alerts.pop(k, []), ledger, POLICIES
            )
        )
    assert not events and not alerts
    save("coherence_leads.csv", ledger)
    save("coherence_scores.csv", list(report.summary(annual, POLICIES, scope)))


def run():
    rows = read("coherence_tracks.csv")
    for r in rows:
        r["delay"] = int(r["delay"])
        r["year"] = int(r["year"])
    messages = read("response_messages.csv")
    save("coherence_models.csv", classify(rows, calibrators(messages)))
    save("coherence_predictions.csv", [forecast_row(r) for r in rows])
    metrics, counts = weather(rows)
    save("coherence_skill.csv", metrics)
    save("coherence_counts.csv", counts)
    warnings(rows, messages)


if __name__ == "__main__":
    run()
