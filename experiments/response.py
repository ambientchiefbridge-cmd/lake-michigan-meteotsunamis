"""Model large half-hour responses to frozen upstream atmospheric forecasts."""

from collections import defaultdict
from datetime import datetime

import numpy as np

from study.cohort import save

from . import response_data as data
from . import upstream_rank as rank
from .forcing_data import LAKE
from .upstream import origin
from .upstream_watches import minute

TRAIN = (rank.CAL, rank.PORT, rank.MEN)
AIR = (*rank.FEATURES[1:], "sign", "north_deg", "sd_hpa")
WATER = ("peak_3h", "range_30m", "range_3h", "rms_1h", "rms_prev_2h", "drift_1h")
MODELS = {"air": AIR, "water": WATER, "combined": AIR + WATER}
POLICIES = (*MODELS, "consensus", "stable")


def key(r):
    return r["port"], int(r["delay"]), r["issue"]


def main_schedule(row):
    return row["port"] not in LAKE or int(row["year"]) < 2022 or row["rule"] == "v09"


def history(w, t):
    """Use only readings with timestamps <= issue minus six minutes."""
    i = t // 6
    past = w[i - 31 : i] if i >= 31 else []
    if len(past) != 31 or not np.isfinite(past).all():
        return None
    cm = np.rint(1000 * (past - past[0])) / 10
    peak = np.ptp(np.lib.stride_tricks.sliding_window_view(cm, 6), axis=1).max()
    steps = np.diff(cm)
    values = [
        peak,
        np.ptp(cm[-6:]),
        np.ptp(cm),
        np.sqrt(np.mean(steps[-10:] ** 2)),
        np.sqrt(np.mean(steps[:-10] ** 2)),
        abs(cm[-1] - cm[-11]),
    ]
    return {
        "prior_cm": round(float(peak), 1),
        **dict(zip(WATER, np.log1p(values), strict=True)),
    }


def response_cm(w, t):
    i = (t + 35) // 6
    target = w[i : i + 15]
    if len(target) != 15 or not np.isfinite(target).all():
        return None
    peak = np.ptp(np.lib.stride_tricks.sliding_window_view(target, 6), axis=1).max()
    return round(100 * float(peak), 1)


def inputs(tracks):
    """Construct one record per forecast independent of how many schedules use it."""
    result = {}
    counts = defaultdict(lambda: [0, 0, 0])
    for tr in tracks:
        site, delay, issue = key(tr)
        date = datetime.fromisoformat(issue)
        y, m = date.year, date.month
        if 5 <= m <= 9:
            m = 5
        clock = minute(issue) - origin(y, m)
        w = data.levels(site, y, m)
        n = counts[site, delay, y]
        n[0] += 1
        past = history(w, clock)
        if past is None:
            n[1] += 1
            continue
        peak = response_cm(w, clock)
        if peak is None:
            n[2] += 1
            continue
        track = {
            k: float(tr[k])
            for k in ("north_deg", "speed_ms", "strength", "support", "eta")
        }
        track.update({k: tr[k] for k in ("minutes", "stations")})
        weather = rank.features(past, track, data.SITES[site])[1:]
        weather.extend(
            [
                int(tr["sign"]),
                track["north_deg"],
                np.std(np.abs([float(v) for v in tr["changes"].split()])),
            ]
        )
        assert key(tr) not in result
        result[key(tr)] = {
            "port": site,
            "delay": delay,
            "issue": issue,
            "year": y,
            **past,
            **dict(zip(AIR, weather, strict=True)),
            "peak_cm": peak,
            "large": int(peak >= 30),
            "verified": tr["on_time"],
        }
    save(
        "response_coverage.csv",
        [
            {
                "port": p,
                "delay": d,
                "year": y,
                "tracks": n,
                "missing_past": a,
                "missing_future_after_complete_past": b,
                "scored": n - a - b,
            }
            for (p, d, y), (n, a, b) in sorted(counts.items())
        ],
    )
    return result


def prepare(rows, messages):
    train = set()
    protected = set()
    for m in messages:
        if m["outcome"] == "censored":
            continue
        k = key(m)
        r = rows[k]
        assert r["prior_cm"] == float(m["prior_cm"])
        assert int(m["floor"]) == (r["prior_cm"] >= 10)
        if r["port"] in TRAIN and 2010 <= r["year"] <= 2021 and r["delay"] == 10:
            train.add(k)
            useful = int(m["outcome"] in ("recovered", "earlier"))
            r["useful"] = useful
            if int(m["floor"]) and (r["large"] or useful):
                protected.add(k)
    return train, protected


def fit_models(rows, train, protected):
    keys = list(rows)
    old = np.array([k in train for k in keys])
    mask = np.array(
        [
            v["port"] in TRAIN and 2010 <= v["year"] <= 2018 and v["delay"] == 10
            for v in rows.values()
        ]
    )
    cal = np.array([k in protected for k in keys])
    assert cal.any() and (old[cal]).all()
    coefficients = []
    omitted = {f"omit_{v}": ("year", v) for v in range(2010, 2019)}
    omitted.update({f"omit_{p}": ("port", p) for p in TRAIN})
    variants = {k: MODELS["combined"] for k in omitted}
    for name, columns in {"previous": rank.FEATURES, **MODELS, **variants}.items():
        x = np.array([[r[c] for c in columns] for r in rows.values()])
        legacy = name == "previous"
        y = np.array(
            [r.get("useful", 0) if legacy else r["large"] for r in rows.values()], bool
        )
        fit = old if legacy else mask
        if name in omitted:
            field, omit = omitted[name]
            fit = mask & np.array([r[field] != omit for r in rows.values()])
        mu, sd, b, scores, cutoff = rank.fit(x, fit, y)
        if not legacy:
            cutoff = scores[cal].min()
        for field, mean, scale, weight in zip(
            ("intercept", *columns), [0, *mu], [1, *sd], b, strict=True
        ):
            coefficients.append(
                {
                    "model": name,
                    "variable": field,
                    "mean": round(float(mean), 8),
                    "scale": round(float(scale), 8),
                    "coefficient": round(float(weight), 8),
                    "cutoff": round(float(cutoff), 10),
                    "train_n": int(fit.sum()),
                    "train_yes": int((y & fit).sum()),
                    "protected": int((y & fit).sum() if legacy else cal.sum()),
                }
            )
        for r, s in zip(rows.values(), scores, strict=True):
            r[f"{name}_score"] = float(s)
            r[name] = int(s >= cutoff)
    for r in rows.values():
        r["consensus"] = max(r[m] for m in MODELS)
        r["refit_keeps"] = sum(r[m] for m in omitted)
        r["stable"] = int(r["combined"] or r["refit_keeps"] > 0)
    return coefficients


def predictions(rows, messages):
    proposals, retained = set(), set()
    for m in messages:
        if m["outcome"] == "censored":
            continue
        k = key(m)
        r = rows[k]
        if "retain" in m:
            assert r["previous"] == int(m["retain"]), m
            assert abs(r["previous_score"] - float(m["rank_score"])) <= 5.1e-9
        if main_schedule(m):
            proposals.add(k)
            if int(m["floor"]) and r["previous"]:
                retained.add(k)
    for k, r in rows.items():
        r["proposed"] = int(k in proposals)
        r["supplement"] = int(k in retained)
        yield {
            **{
                j: r[j]
                for j in (
                    "port",
                    "delay",
                    "issue",
                    "prior_cm",
                    "peak_cm",
                    "large",
                    "verified",
                    "proposed",
                    "supplement",
                )
            },
            **{j + "_score": round(r[j + "_score"], 8) for j in ("previous", *MODELS)},
            **{j: r[j] for j in ("previous", *POLICIES, "refit_keeps")},
        }


def main():
    from .response_report import evaluate

    rows = inputs(data.records("tracks"))
    messages = data.records("messages")
    train, protected = prepare(rows, messages)
    save("response_models.csv", fit_models(rows, train, protected))
    save("response_predictions.csv", list(predictions(rows, messages)))
    evaluate(rows, messages)


if __name__ == "__main__":
    main()
