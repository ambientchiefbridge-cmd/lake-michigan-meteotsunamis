"""Verify pressure predictions at two stations excluded from fitting."""

from collections import defaultdict

import numpy as np

from study.cohort import read, save

from . import evolution as ev
from . import evolution_data as source
from . import lake, response_report, upstream
from .upstream_watches import minute

OFFSETS = {"early": -60, "arrival": 0, "late": 60}


def positions(arrival):
    """Ten-minute endpoints whose entire difference falls inside +/-30 minutes."""
    return np.arange(-20 + (-arrival) % 10, 31, 10)


def local(tr, profiles, mesh):
    # Each interval consists of two five-minute increments. A symmetric
    # ten-minute step is halfway complete after the first five minutes.
    jump = float(tr["strength"]) / int(tr["support"])
    step = np.where(np.isin(ev.PHASE, [-5, 0]), jump / 2, 0)
    increments = np.vstack([step, mesh.target[tr["port"]] @ profiles])
    ends = positions(minute(tr["arrival"]))
    j = (ends - ev.PHASE[0]) // 5
    return ends, increments[:, j] + increments[:, j - 1]


def predict():
    raw, _ = upstream.prepare(source.SITES, source.YEARS)
    save("evolution_external.csv", raw)
    mesh = ev.Mesh(lake.lake("base"))
    for tr, profiles, coverage in ev.tracks(raw, mesh):
        ends, values = local(tr, profiles, mesh)
        head = {k: tr[k] for k in ("port", "year", "delay", "issue", "arrival", "sign")}
        for j, end in enumerate(ends):
            yield {
                **head,
                "phase": int(end),
                **{
                    k: round(float(v), 6)
                    for k, v in zip(ev.FAMILIES, values[:, j], strict=True)
                },
            }


def measurements(path, records):
    series = {}
    with np.load(path) as z:
        for p in source.SITES:
            for y in source.YEARS:
                a = np.concatenate([z[f"{p}_{y}_{m:02}"] for m in range(3, 12)])
                series[p, y] = np.where(a >= 0, a.astype(float), np.nan)
    windows = defaultdict(list)
    for r in records:
        windows[ev.key(r)].append(r)
    for (p, delay, issue), part in windows.items():
        r = part[0]
        year = int(r["year"])
        level = series[p, year]
        center = minute(r["arrival"]) - upstream.origin(year, 3)
        ends = positions(center)
        assert [int(v["phase"]) for v in part] == list(ends)
        observed = {}
        for tag, offset in OFFSETS.items():
            idx = (center + offset + ends) // 10
            if idx.min() < 1 or idx.max() >= len(level):
                continue
            delta = int(r["sign"]) * (level[idx] - level[idx - 1]) / 10
            if np.isfinite(delta).all():
                observed[tag] = delta
        yield {
            "port": p,
            "delay": delay,
            "year": year,
            "issue": issue,
            "ends": ends,
            "pred": np.array([[float(a[m]) for a in part] for m in ev.FAMILIES]),
            "observed": observed,
            "near": abs(ends) <= 15,
        }


def compare(part, tag):
    known = [r for r in part if tag in r["observed"]]
    if not known:
        return
    truth = np.concatenate([r["observed"][tag] for r in known])
    strong = np.array([r["observed"][tag][r["near"]].max() > 0.9 for r in known])
    estimates = np.concatenate([r["pred"] for r in known], axis=1)
    maximum = np.array([r["pred"][:, r["near"]].max(axis=1) for r in known]).T
    for i, m in enumerate((*ev.FAMILIES, "zero")):
        s = estimates[i] if m != "zero" else np.zeros_like(truth)
        rank = maximum[i] if m != "zero" else np.zeros(len(known))
        stats = response_report.performance(strong, rank)
        corr = (
            np.corrcoef(truth, s)[0, 1] if np.std(truth) > 0 and np.std(s) > 0 else None
        )
        yield {
            "timing": tag,
            "model": m,
            "forecasts": len(part),
            "complete": len(known),
            "steps": len(truth),
            "strong": int(strong.sum()),
            "auc": stats["auc"],
            "average_precision": stats["average_precision"],
            "mae": round(float(np.abs(truth - s).mean()), 6),
            "rmse": round(float(np.mean((truth - s) ** 2) ** 0.5), 6),
            "correlation": round(float(corr), 6) if corr is not None else "",
        }


def assess(windows):
    groups = defaultdict(list)
    for r in windows:
        for p in (r["port"], "both"):
            groups[p, r["delay"]].append(r)
    for (p, d), rows in sorted(groups.items()):
        for sample, year, part in response_report.subsets(rows, annual=True):
            head = {"scope": p, "delay": d, "sample": sample, "year": year}
            for result in compare(part, "arrival"):
                yield {**head, "set": "available", **result}
            shared = [r for r in part if len(r["observed"]) == len(OFFSETS)]
            for tag in OFFSETS:
                for result in compare(shared, tag):
                    yield {**head, "set": "shared", **result}


def verification_rows(windows):
    """Keep future observations in a different table from pressure predictions."""
    for r in windows:
        for i, phase in enumerate(r["ends"]):
            yield {
                "port": r["port"],
                "delay": r["delay"],
                "issue": r["issue"],
                "phase": int(phase),
                **{
                    tag: float(r["observed"][tag][i]) if tag in r["observed"] else ""
                    for tag in OFFSETS
                },
            }


def run():
    save("evolution_air.csv", list(predict()))
    windows = list(measurements(source.PATH, read("evolution_air.csv")))
    save("evolution_measured.csv", list(verification_rows(windows)))
    save("evolution_weather.csv", list(assess(windows)))


if __name__ == "__main__":
    run()
