"""Two wind checks. Retrospective attribution is separate from forecast inputs."""

import numpy as np

from .cohort import read, root, save
from .score import periods


def prior_wind(w, indices):
    """Max reported wind at ticks -10 through -1. Gaps propagate to the output."""
    indices = np.asarray(indices, dtype=int)
    result = np.full(indices.shape, np.nan)
    ok = (indices >= 10) & (indices <= len(w))
    if ok.any():
        history = np.lib.stride_tricks.sliding_window_view(w, 10)
        result[ok] = history[indices[ok] - 10].max(axis=1)
    return result


def evaluate_wind(s):
    context = {q["start"]: q for q in read("weather_context.csv")}
    pre = np.full(len(s.h), np.nan)
    rows = []
    with np.load(root / "inputs" / "wind.npz") as grids:
        for year in range(2004, 2027):
            w = grids[str(year)]
            sel = np.flatnonzero(s.y == year)
            beginning = np.datetime64(f"{year}-05-01T00", "h").astype(int)
            origins = (s.h[sel] - beginning) * 10
            pre[sel] = prior_wind(w, origins)
            for i in sel[s.event[sel]]:
                k = (s.h[i] - beginning) * 10 + s.lead[i] // 6
                start = s.r[i]["start"]
                section = w[k - 5 : k + 11]
                assert len(section) == 16
                peak = section.max() if np.isfinite(section).all() else None
                pressure = context[start]["group"]
                if peak is None or pressure == "unknown":
                    label = "incomplete"
                elif pressure == "step":
                    label = "both" if peak > 10 else "pressure_only"
                else:
                    label = "wind_only" if peak > 10 else "neither"
                rows.append(
                    dict(
                        year=year,
                        start=start,
                        label=label,
                        wind_peak_ms=peak,
                        pressure_step_hpa=context[start]["pressure_step"],
                        radar_available=int(s.observed[i]),
                        radar_depth=int(s.match[i]),
                        gauge=int(s.active[i]),
                        hybrid=int(s.active[i] and (s.mag[i] >= 170 or s.match[i])),
                        independent=int(s.match[i] or s.mag[i] >= 170),
                    )
                )
    save("wind_events.csv", rows)
    groups = []
    causal = []
    for name in ["development", "recent", "main", "archive"]:
        a, b = periods[name]
        pop = [q for q in rows if a <= q["year"] <= b]
        for label in [
            "pressure_only",
            "wind_only",
            "both",
            "supported",
            "neither",
            "incomplete",
        ]:
            subset = [
                q
                for q in pop
                if (
                    q["label"] == label
                    or (
                        label == "supported"
                        and q["label"] not in ("incomplete", "neither")
                    )
                )
            ]
            groups.append(
                dict(
                    period=name,
                    group=label,
                    n=len(subset),
                    **{
                        key: sum(q[key] for q in subset)
                        for key in [
                            "radar_available",
                            "radar_depth",
                            "gauge",
                            "hybrid",
                            "independent",
                        ]
                    },
                )
            )
        complete = s.select(name) & np.isfinite(pre)
        for rule, mask in [
            ("hybrid", s.policy("depth", 17)),
            ("hybrid_and_prior_wind", s.policy("depth", 17) & (pre > 10)),
        ]:
            issues = mask & complete
            hits = issues & s.event
            causal.append(
                dict(
                    period=name,
                    model=rule,
                    valid_hours=int(complete.sum()),
                    events=int((complete & s.event).sum()),
                    hits=int(hits.sum()),
                    false=int((issues & ~s.event).sum()),
                    lead60=int((hits & (s.lead >= 60)).sum()),
                    median_minutes=float(np.median(s.lead[hits]))
                    if hits.any()
                    else None,
                )
            )
    save("wind_subsets.csv", groups)
    save("wind_gate.csv", causal)
