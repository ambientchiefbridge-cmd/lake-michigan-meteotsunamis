"""Apply the frozen six pressure screens to a new gauge at the Straits."""

from collections import defaultdict
from functools import lru_cache

import numpy as np
from scipy.special import expit

from study.cohort import read, results, save
from study.swings import candidates, stamp

from . import canal, energy, lake, response, response_data, upstream, upstream_rank
from . import evolution as ev
from . import response_report as report
from .canal import MACK
from .response import key
from .upstream_watches import minute

YEARS = range(2019, 2027)
levels = lru_cache(maxsize=12)(canal.levels)


def step_ranges(g, period):
    target, nodes, _ = lake.points(g, ev.STRAITS)
    for angle in ev.ANGLES:
        v = lake.vector(angle)
        along = g.xy @ v
        for speed in ev.SPEEDS:
            finish = (along - along.min()) / speed + 600
            at = ((target @ v)[0] - along.min()) / speed + 600
            t, x, w, e, m = lake.simulate(
                g, finish, nodes, max(finish.max(), at) + 5400
            )
            assert abs(w - e) < 1e-9 * w and abs(m) < 1e-12
            yield (
                (speed, angle),
                energy.ranges(t, lake.oscillator(x[:, 0], g.dt, period), at),
            )


def predictions(raw):
    g = lake.lake("base")
    mesh = ev.Mesh(g)
    (site,) = lake.periods([MACK], levels)
    period = 720 / site["bin"]
    _, nodes, d = lake.points(g, ev.STRAITS)
    save(
        "mackinaw_site.csv",
        [
            {
                **site,
                "offset_m": round(float(d[0])),
                "depth_m": round(float(g.h[nodes[0]]), 2),
            }
        ],
    )
    bank = dict(ev.responses(g, mesh, {MACK: period}, []))
    fixed = dict(step_ranges(g, period))
    for tr, profiles, coverage in ev.tracks(raw, mesh):
        speed, angle = tr["speed_ms"], tr["north_deg"]
        i = 30 + (-int(tr["issue"][-2:])) % 6 - tr["eta"] - energy.OFFSETS[0]
        step = fixed[speed, angle][i] * tr["strength"] / tr["support"]
        changes = ev.water(tr, profiles, bank[MACK, speed, angle])
        yield {
            **{k: tr[k] for k in ("port", "year", "delay", "issue")},
            **coverage,
            **{
                k: round(float(v), 5)
                for k, v in zip(ev.FAMILIES, [step, *changes], strict=True)
            },
        }


def observed(tr):
    month = int(tr["issue"][5:7])
    m = 5 if 5 <= month <= 9 else month
    w = levels(MACK, tr["year"], m)
    clock = minute(tr["issue"]) - upstream.origin(tr["year"], m)
    past = response.history(w, clock)
    peak = response.response_cm(w, clock)
    if past is None or peak is None:
        return {}
    return {"prior_cm": past["prior_cm"], "peak_cm": peak, "large": int(peak >= 30)}


def rank(tr, m, coef):
    values = [1, *upstream_rank.features(m, tr, ev.STRAITS[MACK])]
    score = expit(
        sum(
            (x - float(r["mean"])) / float(r["scale"]) * float(r["coefficient"])
            for r, x in zip(coef, values, strict=True)
        )
    )
    return float(score)


def evaluate(tracks, forecasts, proposals):
    by_time = {key(r): r for r in tracks}
    assert len(by_time) == len(forecasts) == len(tracks)
    coef = [r for r in read("response_models.csv") if r["model"] == "previous"]
    assert [r["variable"] for r in coef] == ["intercept", *upstream_rank.FEATURES]
    cutoff = float(coef[0]["cutoff"])
    limits = {r["mode"]: float(r["cutoff"]) for r in read("evolution_limits.csv")}
    assert set(limits) == set(ev.FAMILIES)
    for k, r in forecasts.items():
        r.update(observed(by_time[k]))
        r["selected"] = 0
    for m in proposals:
        if m["outcome"] == "censored":
            continue
        k = key(m)
        forecast = forecasts[k]
        assert forecast["prior_cm"] == m["prior_cm"]
        score = rank(by_time[k], m, coef)
        forecast["rank"] = round(score, 10)
        if not m["floor"] or score < cutoff:
            continue
        forecast["selected"] = 1
        yield {
            **m,
            "rank": round(score, 10),
            "peak_cm": forecast["peak_cm"],
            "large": forecast["large"],
            **{mode: int(forecast[mode] >= limits[mode]) for mode in ev.FAMILIES},
        }


def skill(rows):
    for delay in upstream.DELAYS:
        for label, period in (
            ("2019-26", YEARS),
            ("2019-21", range(2019, 2022)),
            ("2022-26", range(2022, 2027)),
        ):
            selected = [r for r in rows if r["delay"] == delay and r["year"] in period]
            for sample, year, sub in report.subsets(selected, annual=True):
                for group in ("all", "selected"):
                    part = [
                        r
                        for r in sub
                        if "large" in r and (group == "all" or r["selected"])
                    ]
                    if not part:
                        continue
                    y = np.array([bool(r["large"]) for r in part])
                    for mode in ev.FAMILIES:
                        stat = report.performance(y, np.array([r[mode] for r in part]))
                        yield {
                            "period": label,
                            "delay": delay,
                            "sample": sample,
                            "year": year,
                            "tracks": len(sub),
                            "set": group,
                            "mode": mode,
                            **{
                                k: stat[k]
                                for k in (
                                    "n",
                                    "large",
                                    "rate",
                                    "auc",
                                    "average_precision",
                                )
                            },
                        }


def water_audit():
    """Check the absence or presence of qualifying starts against the raw ranges."""
    for y in YEARS:
        for m in upstream.MONTHS:
            w = levels(MACK, y, m)
            ranges = np.ptp(np.lib.stride_tricks.sliding_window_view(w, 6), axis=1)
            valid = np.isfinite(ranges)
            high = np.flatnonzero(ranges >= 0.3 - 1e-8) + 5
            i = int(np.nanargmax(ranges)) + 5
            row = {
                "year": y,
                "first_month": m,
                "complete_windows": int(valid.sum()),
                "large_windows": len(high),
                "qualifying_starts": len(candidates(w)),
                "peak_cm": round(100 * float(ranges[i - 5]), 1),
                "peak_end": stamp(y, i, m),
            }
            if len(high):
                j = high[0]
                sign = 1 if w[j] - min(w[j - 5 : j + 1]) >= 0.3 - 1e-8 else -1
                seq = w[j : j + 11] * sign
                row["first_crossing_end"] = stamp(y, j, m)
                row["reversal_cm"] = round(
                    100 * float(max(np.maximum.accumulate(seq) - seq)), 1
                )
            yield row


def run():
    raw, base, proposals, events = response_data.transfer(
        ev.STRAITS, YEARS, load=levels, save_readiness=False
    )
    save("mackinaw_tracks.csv", raw)
    forecasts = {key(r): r for r in predictions(raw)}
    selected = list(evaluate(raw, forecasts, proposals))
    save("mackinaw_predictions.csv", list(forecasts.values()))
    save("mackinaw_skill.csv", list(skill(forecasts.values())))
    save("mackinaw_messages.csv", selected)
    alerts, starts = defaultdict(list), defaultdict(list)
    for m in selected:
        alerts[report.clock(m)].append(m)
    for r in events:
        starts[report.clock(r)].append(r)
    annual, ledger = [], []
    for b in base:
        k = report.clock(b)
        annual.extend(
            report.evaluate_year(
                b, starts.pop(k, []), alerts.pop(k, []), ledger, ev.FAMILIES
            )
        )
    assert not alerts and not starts
    save("mackinaw_windows.csv", list(water_audit()))
    if ledger:
        save("mackinaw_leads.csv", ledger)
    else:
        fields = (
            "port",
            "rule",
            "delay",
            "year",
            "start",
            "parent",
            "previous",
            *ev.FAMILIES,
        )
        (results / "mackinaw_leads.csv").write_text(
            ",".join(fields) + "\n", encoding="utf-8", newline="\n"
        )

    def target(r):
        yield r["port"], r["rule"]

    save(
        "mackinaw_scores.csv",
        list(report.summary(annual, ev.FAMILIES, target))
        + list(report.summary(annual, ev.FAMILIES, target, lambda _: "2019-26")),
    )


if __name__ == "__main__":
    run()
