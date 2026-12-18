"""Score the seven frozen screens. Keep later starts separate from on-time hits."""

from collections import Counter, defaultdict

import numpy as np

from study.cohort import read, save

from . import energy_local, lake, nowcast_test, response, upstream, upstream_rank
from . import response_report as report
from .response import key, main_schedule
from .trajectory import BINS
from .upstream_watches import minute

BASE = (*response.WATER, *lake.PORTS, "sin_month", "cos_month")
MODELS = {"history": BASE, "short_fit": (*BASE, BINS[0]), "path_fit": (*BASE, *BINS)}
RAW = {
    "original": "p30",
    "six_hour": "full",
    "revised": "adjusted_short",
    "revised_full": "adjusted_full",
}
POLICIES = (*RAW, *MODELS)
CLASSES = (
    "on_time",
    "late",
    "short",
    "repeat",
    "range",
    "quiet",
    "intermediate",
    "gap",
)


def inputs(archive=False):
    prefix = "trajectory_archive" if archive else "trajectory"
    forecasts = {key(r): r for r in read(f"{prefix}_forecasts.csv")}
    observed = {key(r): r for r in read(f"{prefix}_observations.csv")}
    assert forecasts.keys() == observed.keys()
    for m in read("evolution_messages.csv"):
        if (int(m["year"]) < 2010) != archive:
            continue
        k = key(m)
        obs = observed[k]
        yield {
            **m,
            **forecasts[k],
            **obs,
            "year": int(m["year"]),
            "delay": int(m["delay"]),
            "prior_cm": float(m["prior_cm"]),
            "large": int(m["large"]),
            "complete": int(obs["complete"]),
            "any_large": int(obs["any_large"]),
            "protected": int(obs["protected"]),
            "late_min": int(obs["late_min"]),
            "late_time": int(forecasts[k]["late_time"]),
        }


def features(r):
    phase = 2 * np.pi * int(r["issue"][5:7]) / 12
    return {
        **{p: int(r["port"] == p) for p in lake.PORTS},
        **{f: float(r[f]) for f in response.WATER},
        **{f: np.log1p(float(r[f])) for f in BINS},
        "sin_month": np.sin(phase),
        "cos_month": np.cos(phase),
    }


def fit(rows, *, transform=features, models=MODELS):
    x = [transform(r) for r in rows]
    train = np.array(
        [
            2010 <= r["year"] <= 2018
            and r["delay"] == 10
            and r["complete"]
            and main_schedule(r)
            for r in rows
        ],
        bool,
    )
    calibrate = np.array([2019 <= r["year"] <= 2021 and main_schedule(r) for r in rows])
    y = np.array([bool(r["any_large"]) for r in rows])
    # An observed crossing is protected even in an incomplete calibration window.
    protect = calibrate & np.array([bool(r["protected"]) for r in rows])
    for name, columns in models.items():
        matrix = np.array([[v[k] for k in columns] for v in x])
        mean, sd, b, scores, _ = upstream_rank.fit(matrix, train, y)
        scores = scores.round(9)
        floor = scores[protect].min()
        for col, mu, sigma, weight in zip(
            ("intercept", *columns), [0, *mean], [1, *sd], b, strict=True
        ):
            yield {
                "model": name,
                "feature": col,
                "mean": round(float(mu), 8),
                "scale": round(float(sigma), 8),
                "coefficient": round(float(weight), 8),
                "fit_n": int(train.sum()),
                "fit_yes": int(y[train].sum()),
                "calibration": int(calibrate.sum()),
                "protected": int(protect.sum()),
                "cutoff": float(floor),
            }
        for r, s in zip(rows, scores, strict=True):
            r[name + "_score"] = float(s)
            r[name] = int(s >= floor)


def decisions(rows, archive=False):
    threshold = float(
        next(r["cutoff"] for r in read("evolution_limits.csv") if r["mode"] == "fade")
    )
    reference = {
        key(r): int(r["past_motion"]) for r in read("nowcast_calibration_messages.csv")
    }
    for r in rows:
        if not (r["year"] < 2010 if archive else r["year"] >= 2022):
            continue
        for mode, col in RAW.items():
            if archive and mode.startswith("revised"):
                continue
            r[mode] = int(float(r[col]) >= threshold)
        assert r["six_hour"] >= r["original"] == int(r["fade"])
        if not archive:
            assert r["revised_full"] >= r["revised"] == reference[key(r)]
        yield r


def interval(rows, values):
    base, years = (2000, 10) if rows[0]["year"] < 2010 else (2022, 5)
    bins = [years * (int(r["issue"][5:7]) - 3) + r["year"] - base for r in rows]
    count = np.bincount(bins, minlength=9 * years)
    total = np.bincount(bins, weights=values, minlength=9 * years)
    pick = nowcast_test.samples(years)
    n = count[pick].sum(axis=1)
    ok = n > 0
    q = np.quantile(total[pick].sum(axis=1)[ok] / n[ok], [0.025, 0.975])
    return {
        "blocks": int((count > 0).sum()),
        "draws": int(ok.sum()),
        "low": round(float(q[0]), 8),
        "high": round(float(q[1]), 8),
    }


def skill(group, delay):
    ok = [r for r in group if r["complete"]]
    false = [r for r in ok if not r["start"]]
    for sample, part in [
        ("any", ok),
        ("late", false),
        ("quiet_or_late", [r for r in false if r["class"] in ("late", "quiet")]),
    ]:
        for kind, year, records in report.subsets(part, annual=True):
            y = np.array(
                [
                    bool(r["any_large"] if sample == "any" else r["late_min"])
                    for r in records
                ]
            )
            sites = np.array([r["port"] for r in records])
            for name in (*MODELS, "p30", "late"):
                col = name + "_score" if name in MODELS else name
                s = np.array([float(r[col]) for r in records])
                metrics = report.performance(y, s)
                pairs, within = energy_local.local_auc(y, s, sites)
                uncertainty = {}
                if name not in MODELS or sample != "any":
                    metrics["brier"] = ""
                if kind == "all" and sample == "any" and name == "path_fit":
                    ref = np.array([r["short_fit_score"] for r in records])
                    gain = (ref - y) ** 2 - (s - y) ** 2
                    uncertainty = {
                        "brier_gain": round(float(gain.mean()), 8),
                        **interval(records, gain),
                    }
                yield {
                    "delay": delay,
                    "target": sample,
                    "sample": kind,
                    "year": year,
                    "model": name,
                    **metrics,
                    "pairs": pairs,
                    "within_auc": within,
                    **uncertainty,
                }


def matches(group, delay, controls):
    groups = defaultdict(list)
    for r in group:
        if not r["start"] and r["complete"]:
            for site in ("all", r["port"]):
                groups[site].append(r)
    for site, rows in groups.items():
        for sample, y, part in report.subsets(rows, annual=True):
            if site != "all" and sample != "all":
                continue
            use = [r for r in part if int(controls[key(r)]["matched"])]
            if not use:
                continue
            counts = [controls[key(r)] for r in use]
            observed = np.array([int(r["late_min"] > 0) for r in use])
            expected = np.array(
                [int(c["control_late"]) / int(c["matched"]) for c in counts]
            )
            gain = observed - expected
            late = [r for r in part if r["late_min"]]
            result = {}
            if late:
                gap = np.array([abs(r["late_min"] - r["late_time"]) for r in late])
                base = np.array([abs(r["late_min"] - 225) for r in late])
                result = {
                    "timed": len(late),
                    "mae": round(float(gap.mean()), 4),
                    "midpoint_mae": round(float(base.mean()), 4),
                    "within30": int((gap <= 30).sum()),
                    "midpoint_within30": int((base <= 30).sum()),
                }
            yield {
                "site": site,
                "delay": delay,
                "sample": sample,
                "year": y,
                "complete_false": len(part),
                "matched": len(use),
                "control_dates": sum(int(c["matched"]) for c in counts),
                "observed_late": int(observed.sum()),
                "expected_late": round(float(expected.sum()), 4),
                "observed_rate": round(float(observed.mean()), 6),
                "control_rate": round(float(expected.mean()), 6),
                "excess": round(float(gain.mean()), 6),
                **result,
                **(interval(use, gain) if sample == site == "all" else {}),
            }


def associations(group, delay, starts, policies=POLICIES):
    events = defaultdict(list)
    for r in group:
        if r["class"] == "late":
            start = upstream.utc(minute(r["issue"]) + r["late_min"])
            events[r["port"], start].append(r)
    for (port, start), rows in sorted(events.items()):
        head = {
            "port": port,
            "delay": delay,
            "start": start,
            "year": int(start[:4]),
            "standard_lead": starts.get((port, delay, start), ""),
            "messages": len(rows),
            "first_issue": min(r["issue"] for r in rows),
            "earliest": max(r["late_min"] for r in rows),
        }
        for name in policies:
            head[name] = max((r["late_min"] for r in rows if r[name]), default=0)
        yield head


def counts(group, delay, policies=POLICIES):
    for sample, y, rows in report.subsets(group, annual=True):
        for mode in ("all", *policies):
            chosen = rows if mode == "all" else [r for r in rows if not r[mode]]
            labels = Counter(r["class"] for r in chosen)
            yield {
                "delay": delay,
                "sample": sample,
                "year": y,
                "removed_by": mode,
                "n": len(chosen),
                **{k: labels[k] for k in CLASSES},
                "large_any": sum(r["any_large"] for r in chosen),
                "protected_all": sum(r["protected"] for r in chosen),
                "renewed": sum(int(r["renewed_min"]) > 0 for r in chosen),
                "gap_with_start": sum(
                    r["class"] == "gap" and bool(r["start"] or r["late_min"])
                    for r in chosen
                ),
            }


def evaluate(messages, policies, prefix, years):
    nowcast_test.warnings(messages, policies, prefix, years)
    controls = {key(r): r for r in read(f"{prefix}_controls.csv")}
    starts = {
        (r["port"], int(r["delay"]), r["start"]): int(r["fade"])
        for r in read("evolution_leads.csv")
        if main_schedule(r)
    }
    results = defaultdict(list)
    for d in (10, 20):
        part = [r for r in messages if main_schedule(r) and r["delay"] == d]
        results["matches"].extend(matches(part, d, controls))
        results["events"].extend(associations(part, d, starts, policies))
        results["counts"].extend(counts(part, d, policies))
        results["skill"].extend(skill(part, d))
    for k, rows in results.items():
        save(f"{prefix}_{k}.csv", rows)


def run():
    rows = list(inputs())
    save("trajectory_models.csv", list(fit(rows)))
    evaluate(list(decisions(rows)), POLICIES, "trajectory", range(2022, 2027))


if __name__ == "__main__":
    run()
