"""Build pressure-work forecasts without reading any evaluation outcomes."""

from datetime import datetime

import numpy as np

from study.cohort import save

from . import lake, response_data
from .lake import PORTS

SPEEDS = range(15, 46, 5)
ANGLES = range(-60, 61, 10)
MODES = (
    "coupled",
    "pressure",
    "work",
    "flat",
    "lake",
    "fixed",
    "reverse",
    "swapped",
    "fine",
)
# Minutes from front arrival to the first six-minute target timestamp.
OFFSETS = np.arange(-55, 6)
TIMES = 60 * (OFFSETS[:, None] + 6 * np.arange(15))


def ranges(t, trace, arrival):
    """All ten half-hour windows, aligned to response.response_cm. Return cm."""
    times = TIMES + arrival
    assert times.max() <= t[-1]
    values = np.interp(times, t, trace, left=0)
    windows = np.lib.stride_tricks.sliding_window_view(values, 6, axis=1)
    return 100 * np.ptp(windows, axis=2).max(axis=1)


def passages(g, name, periods, responses):
    targets, nodes, _ = lake.points(g)
    for angle in ANGLES:
        direction = lake.vector(angle) * (-1 if name == "reverse" else 1)
        along = g.xy @ direction
        for speed in SPEEDS:
            finish = (along - along.min()) / speed + 600
            arrivals = (targets @ direction - along.min()) / speed + 600
            until = max(finish.max(), arrivals.max()) + 5400
            t, traces, work, energy, mean = lake.simulate(g, finish, nodes, until)
            # Include dry-boundary and pressure-work checks in every replay.
            assert work > 0 and abs(work - energy) < 1e-9 * work and abs(mean) < 1e-12
            yield {
                "grid": name,
                "speed_ms": speed,
                "north_deg": angle,
                "cells": len(g.h),
                "courant": round(float(g.courant), 6),
                "seconds": int(t[-1]),
                "work_j": round(float(work)),
                "energy_j": round(float(energy)),
                "balance_pass": 1,
                "volume_pass": 1,
            }
            for i, port in enumerate(PORTS):
                rec = responses.setdefault((speed, angle, port), {})
                trace = traces[:, i]

                if name == "flat":
                    rec[name] = ranges(t, trace, arrivals[i])
                    continue
                y = lake.oscillator(trace, g.dt, periods[port])
                rec["coupled" if name == "base" else name] = ranges(t, y, arrivals[i])
                if name == "base":
                    rec["work"] = work / 1e9
                    rec["lake"] = ranges(t, trace, arrivals[i])
                    other = PORTS[(i + 1) % len(PORTS)]
                    swapped = lake.oscillator(trace, g.dt, periods[other])
                    rec["swapped"] = ranges(t, swapped, arrivals[i])


def predict(track, responses):
    p = track["port"]
    speed, angle, eta = (int(track[k]) for k in ("speed_ms", "north_deg", "eta"))
    offset = 30 + (-datetime.fromisoformat(track["issue"]).minute) % 6 - eta
    i = int(offset - OFFSETS[0])
    assert 0 <= i < len(OFFSETS)
    a = float(track["strength"]) / int(track["support"])
    sim = responses[speed, angle, p]
    row = {
        k: track[k] for k in ("port", "delay", "issue", "speed_ms", "north_deg", "eta")
    }
    for mode in MODES:
        if mode == "work":
            value = sim[mode] * a**2
        elif mode == "pressure":
            value = a
        elif mode == "fixed":
            value = responses[30, angle, p]["coupled"][i] * a
        else:
            value = sim[mode][i] * a
        row[mode] = round(float(value), 5)
    return row


def run():
    sites = list(lake.periods())
    periods = {r["port"]: 720 / r["bin"] for r in sites}
    balance, responses = [], {}
    for name in ("base", "flat", "reverse", "fine"):
        print("Simulating", name, flush=True)
        g = lake.lake("fine" if name == "fine" else "base", flat=name == "flat")
        if name in lake.GRIDS:
            _, nodes, distances = lake.points(g)
            for r, j, d in zip(sites, nodes, distances, strict=True):
                r[name + "_offset_m"] = round(float(d))
                r[name + "_depth_m"] = round(float(g.h[j]), 2)
        balance.extend(passages(g, name, periods, responses))
    save("energy_sites.csv", sites)
    save("energy_balance.csv", balance)
    # Illustration only. 1 hPa, arrival 60 minutes after a six-minute issue.
    save(
        "energy_field.csv",
        [
            {
                "speed_ms": speed,
                "north_deg": angle,
                "work_gj": round(float(responses[speed, angle, PORTS[0]]["work"]), 3),
                **{
                    p: round(
                        float(responses[speed, angle, p]["coupled"][-30 - OFFSETS[0]]),
                        3,
                    )
                    for p in PORTS
                },
            }
            for angle in reversed(ANGLES)
            for speed in SPEEDS
        ],
    )
    from .energy_figure import draw

    draw()
    save(
        "energy_predictions.csv",
        [predict(r, responses) for r in response_data.records("tracks")],
    )


if __name__ == "__main__":
    run()
