"""Freeze one supervised ranking on the early years of three transfer harbors."""

from collections import defaultdict

import numpy as np
from scipy.special import expit

from study.cohort import save
from study.network import LOCATIONS, NAMES

from .altimeter_data import PORT
from .calumet import CAL
from .forcing_data import MEN
from .upstream import SITES

FEATURES = (
    "prior_cm",
    "support",
    "mean_hpa",
    "span_min",
    "speed_ms",
    "eta_min",
    "nearest_cross_km",
)


def features(row, track, coords=None):
    lat, lon = SITES[row["port"]] if coords is None else coords
    angle = np.radians(track["north_deg"])
    coords = np.array([LOCATIONS[NAMES.index(k)] for k in track["stations"].split()])
    dx = (coords[:, 1] - lon) * 111.2 * np.cos(np.radians(lat))
    dy = (coords[:, 0] - lat) * 111.2
    distance = np.min(np.abs(dx * np.sin(angle) - dy * np.cos(angle)))
    times = [int(t) for t in track["minutes"].split()]
    return [
        row["prior_cm"],
        track["support"],
        track["strength"] / track["support"],
        max(times) - min(times),
        track["speed_ms"],
        track["eta"],
        distance,
    ]


def training(row):
    return (
        row["port"] in (PORT, CAL, MEN)
        and row["year"] < 2022
        and row["delay"] == 10
        and row["outcome"] != "censored"
    )


def fit(values, mask, y):
    """Newton iteration for summed logistic loss with unpenalized intercept."""
    mean = values[mask].mean(axis=0)
    sd = values[mask].std(axis=0)
    sd[sd == 0] = 1
    x = np.column_stack((np.ones(len(values)), (values - mean) / sd))
    a = x[mask]
    target = y[mask].astype(float)
    b = np.zeros(a.shape[1])
    ridge = np.diag([0.0] + [1.0] * (len(b) - 1))
    for _ in range(60):
        p = expit(a @ b)
        grad = a.T @ (p - target) + ridge @ b
        if max(abs(grad)) < 1e-8:
            break
        hessian = (a.T * (p * (1 - p))) @ a + ridge
        b -= np.linalg.solve(hessian, grad)
    else:
        raise ArithmeticError("Fit did not converge")
    scores = expit(x @ b)
    cutoff = scores[mask & y].min()
    return mean, sd, b, scores, cutoff


def rank(tracks, messages, leads, annual):
    lookup = {(t["port"], t["delay"], t["issue"]): t for t in tracks}
    values = np.array(
        [features(r, lookup[r["port"], r["delay"], r["issue"]]) for r in messages]
    )
    train = np.array([training(r) for r in messages])
    useful = np.array([r["outcome"] in ("earlier", "recovered") for r in messages])
    mean, sd, b, scores, cut = fit(values, train, useful)
    save(
        "upstream_model.csv",
        [
            {
                "variable": name,
                "mean": round(mu, 7),
                "sd": round(scale, 7),
                "weight": round(coef, 7),
                "cutoff": round(cut, 9),
                "n": int(train.sum()),
                "useful": int(sum(train & useful)),
            }
            for name, mu, scale, coef in zip(
                ("intercept", *FEATURES), [0, *mean], [1, *sd], b, strict=True
            )
        ],
    )
    grouped = defaultdict(list)

    def key(r):
        return r["port"], r["rule"], r["year"], r["delay"]

    event_groups = defaultdict(list)
    for r in leads:
        event_groups[key(r)].append(r)
    for r, score in zip(messages, scores, strict=True):
        r.update(rank_score=round(float(score), 8), retain=int(score >= cut))
        grouped[key(r)].append(r)
    for base in list(annual):
        mode = base["mode"]
        if mode not in ("advance", "floor"):
            continue
        name = "rank" if mode == "advance" else "rank_floor"
        candidates = [r for r in grouped[key(base)] if mode == "advance" or r["floor"]]
        kept = [r for r in candidates if r["retain"]]
        scored = [r for r in candidates if r["outcome"] != "censored"]
        selected = [r for r in kept if r["outcome"] != "censored"]
        assert len(scored) == base["added"]
        take = {r["start"] for r in selected if r["start"]}
        ev = event_groups[key(base)]
        for e in ev:
            e[name] = e[mode] if e["start"] in take else e["parent"]
            assert e["parent"] <= e[name] <= e[mode]
        bins = np.searchsorted(
            [10, 17, 30, 50], [r["prior_cm"] for r in scored], side="right"
        )
        want = np.array([r["outcome"] == "recovered" for r in scored], bool)
        choose = np.array([r["retain"] for r in scored], bool)
        expected = sum(
            np.sum(want[bins == i]) * np.mean(choose[bins == i])
            for i in np.unique(bins)
        )
        missed = sum(r["outcome"] == "recovered" for r in selected)
        earlier = sum(r["outcome"] == "earlier" for r in selected)
        assert missed + earlier == len(take)
        annual.append(
            dict(
                base,
                mode=name,
                recovered=missed,
                earlier=earlier,
                added=len(selected),
                extra_false=len(selected) - len(take),
                expected=float(expected),
                censored=len(kept) - len(selected),
                long_after=sum(e[name] >= 60 for e in ev),
                lost_vs_local=sum(e[name] < e.get("local", 0) for e in ev),
                lost_vs_unranked=sum(e[name] < e[mode] for e in ev),
                late_gained=sum(e["late23"] and e[name] > 0 for e in ev),
            )
        )
