"""Post-issue diagnostics. No evidence generated here enters an alert decision."""

from collections import defaultdict
from functools import lru_cache

import numpy as np

from study.cohort import read, save
from study.priority_features import observations
from study.shore_inputs import PATH as SHORE
from study.swings import candidates

from . import coherence_data, forcing_data, response_data, returns_features, upstream
from .response import key
from .trajectory_labels import block
from .upstream_watches import minute

DRAWS = 10000
TESTS = (
    "sensitive",
    "opposite_motion",
    "return_support",
    "phase_direction",
    "continuing",
    "later_track",
    "later_weather",
)


@lru_cache(maxsize=32)
def pressure(p, y, m):
    months = range(5, 10) if m == 5 else [m]
    if p == "Milwaukee":
        with np.load(coherence_data.PATH) as z:
            x = np.concatenate([z[f"PWAW3_{y}_{mo:02}"] for mo in months])
        return "Port Washington", 10, np.where(x >= 0, x / 10, np.nan)
    if p in ("Kewaunee", "Sturgeon Bay Canal"):
        with np.load(SHORE) as z:
            x = np.concatenate([z[f"KWNp_{y}_{mo:02}"] for mo in months])
        return "Kewaunee MET", 6, x
    if p in forcing_data.LAKE:
        return p, 6, observations(p, y, m)[1]
    if p in forcing_data.SITES:
        return p, 6, forcing_data.series(p, y, m)[1]
    raise ValueError(p)


def weather(source, t, eta, tracks, lead):
    """Only a later track that projects passage before onset can be supported."""
    _, step, levels = source
    possible, confirmed, missing = [], [], []
    for at, arrival, sign in tracks:
        if (
            at <= t
            or arrival < t + eta + 60
            or not t + lead - 90 <= arrival <= t + lead
        ):
            continue
        possible.append(arrival - t)
        left = (arrival - 20 + step - 1) // step
        right = min(arrival + 20, t + lead) // step
        x = levels[left - 1 : right + 1]
        if left < 1 or right >= len(levels) or not np.isfinite(x).all():
            missing.append(arrival - t)
        elif (np.diff(x).round(3) * sign > 0.9).any():
            confirmed.append(arrival - t)
    return {
        "later_track": int(bool(possible)),
        "later_weather": int(bool(confirmed)),
        "pressure_unknown": int(bool(missing) and not confirmed),
        "second_etas": " ".join(map(str, possible)),
        "supported_etas": " ".join(map(str, confirmed)),
    }


def opposite_motion(w, when):
    # Test centered half-hour ranges within 30 minutes of the earlier arrival.
    a = int(np.ceil((when - 30 - 15) / 6))
    b = int(np.floor((when + 30 - 15) / 6))
    if a < 0 or b + 5 >= len(w) or not np.isfinite(w[a : b + 6]).all():
        return {"opposite_cm": "", "opposite_motion": 0, "opposite_unknown": 1}
    peak = round(float(100 * returns_features.spans(w[a : b + 6]).max()), 1)
    return {
        "opposite_cm": peak,
        "opposite_motion": int(peak >= 10),
        "opposite_unknown": 0,
    }


def signature(trace, explained, j, duration, change):
    b, a, c = trace
    state = b[j : j + 6]
    opened = a[j : j + 6]
    peak, weak, diff = [
        round(float(np.ptp(x)), 5) for x in (state, opened, state - opened)
    ]
    signed = round(float((c[j + duration] - c[j]) * np.sign(change)), 6)
    return {
        "closed_cm": peak,
        "open_cm": weak,
        "difference_cm": diff,
        "sensitive": int(peak > weak and 2 * diff >= peak),
        "aligned_cm": signed,
        "phase_direction": int(signed > 0),
        "continuing": int(explained >= 0.5 and 2 * signed >= abs(change)),
    }


def signatures(row, trace, feature, route, track, tracks):
    p, _, issue = key(feature)
    _, y, m = block(key(feature))
    t = minute(issue) - upstream.origin(y, m)
    k = (t + int(row["earliest"])) // 6
    assert 6 * k == t + int(row["earliest"])
    site = response_data.levels(p, y, m)
    crossing = next(r for r in candidates(site) if r[0] == k)
    duration = crossing[1] - k
    change = round(crossing[2] * 100, 1)
    q = route["opposite"]
    water = response_data.levels(q, y, m)
    eta = int(track["eta"])
    source = pressure(p, y, m)
    explanation = float(feature["explained"])
    first = (t + 35) // 6 * 6 - t
    for j in range(10, 55):
        lead = first + 6 * j
        out = {
            "issue": issue,
            "eta": eta,
            "duration": duration * 6,
            "change_cm": change,
            "opposite": q,
            "travel_min": route["minutes"],
            "barometer": source[0],
            "explained": explanation,
            "lead": lead,
            **signature(trace, explanation, j, duration, change),
            **opposite_motion(water, t + lead - float(route["minutes"])),
            **weather(source, t, eta, tracks, lead),
        }
        out["return_support"] = out["sensitive"] * out["opposite_motion"]
        yield out


def one_period(rows, tracks, lookup, paths, routes, all_tracks):
    groups = defaultdict(list)
    for row in rows:
        p, d, issue = row["port"], int(row["delay"]), row["first_issue"]
        assert minute(row["start"]) - minute(issue) == int(row["earliest"])
        k = (p, d, issue)
        i, feature = lookup[k]
        tests = list(
            signatures(
                row,
                paths[i],
                feature,
                routes[p],
                tracks[k],
                all_tracks[p, d, *block(k)[1:]],
            )
        )
        groups[d, p].append((row, tests))
    rng = np.random.default_rng(9087023)
    evidence, summary = [], []
    nulls = defaultdict(lambda: np.zeros((DRAWS, len(TESTS)), dtype=np.int16))
    counts = defaultdict(lambda: np.zeros(len(TESTS), dtype=int))
    totals = defaultdict(int)
    for (d, p), items in sorted(groups.items()):
        lags = np.array([int(r["earliest"]) for r, _ in items])
        assignments = rng.permuted(np.broadcast_to(lags, (DRAWS, len(lags))), axis=1)
        for i, (row, tests) in enumerate(items):
            leads = np.array([v["lead"] for v in tests])
            actual = tests[list(leads).index(lags[i])]
            matrix = np.array([[v[k] for k in TESTS] for v in tests], dtype=np.int16)
            # Shuffled lags may come from a different alignment of the 5 and
            # 6 minute clocks. Keep the nearest valid start and break ties early.
            index = np.abs(assignments[:, i, None] - leads).argmin(axis=1)
            for scope in (p, "all"):
                nulls[d, scope] += matrix[index]
                counts[d, scope] += matrix[list(leads).index(lags[i])]
                totals[d, scope] += 1
            flags = "".join(
                c
                for c, k in zip(
                    "RCS",
                    ("return_support", "continuing", "later_weather"),
                    strict=True,
                )
                if actual[k]
            )
            evidence.append(
                {
                    "port": p,
                    "delay": d,
                    "start": row["start"],
                    "flags": flags or "unresolved",
                    **actual,
                }
            )
    for (d, scope), observed in sorted(counts.items()):
        for j, k in enumerate(TESTS):
            null = nulls[d, scope][:, j]
            summary.append(
                {
                    "scope": scope,
                    "delay": d,
                    "metric": k,
                    "n": totals[d, scope],
                    "positive": int(observed[j]),
                    "shuffle_mean": round(float(null.mean()), 5),
                    "low": int(np.quantile(null, 0.025, method="lower")),
                    "high": int(np.quantile(null, 0.975, method="higher")),
                    "draws": DRAWS,
                    "as_many": round(float((null >= observed[j]).mean()), 5),
                }
            )
    return evidence, summary


def run():
    lookup = {key(r): (i, r) for i, r in enumerate(read("returns_features.csv"))}
    with np.load(returns_features.PATH) as z:
        paths = z["paths"]
    assert len(lookup) == len(paths)
    routes = {r["port"]: r for r in read("returns_paths.csv")}
    tracks = {key(r): r for r in response_data.records("tracks")}
    all_tracks = defaultdict(list)
    for k, tr in tracks.items():
        p, d, issue = k
        _, y, m = block(k)
        t = minute(issue) - upstream.origin(y, m)
        all_tracks[p, d, y, m].append((t, t + int(tr["eta"]), int(tr["sign"])))
    for prefix in ("returns", "returns_archive"):
        evidence, summary = one_period(
            read(prefix + "_events.csv"), tracks, lookup, paths, routes, all_tracks
        )
        save(prefix + "_evidence.csv", evidence)
        save(prefix + "_permutations.csv", summary)


if __name__ == "__main__":
    run()
