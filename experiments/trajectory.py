"""Forecast six-minute water trajectories before joining future measurements."""

import numpy as np

from study.cohort import read, root, save

from . import evolution as ev
from . import lake, response_data
from .response import key

BANK = root / "cache" / "trajectory.npz"
# 30 <= start < 360, plus 30 minutes for the last range. The earliest
# arrival is 30 minutes and the oldest pressure increment ends at -25.
RELATIVE = np.arange(-100, 385)
# Earlier samples support a second, simultaneous view from the other shores.
# The suffix used by the existing issue-time forecast stays identical.
HISTORY = root / "cache" / "trajectory_history.npz"
CELLS = root / "cache" / "trajectory_cells.npz"
NATIVE = root / "cache" / "trajectory_native.npz"
EXTENDED = np.arange(-720, RELATIVE[-1] + 1)
BINS = ("p30", "p90", "p150", "p210", "p270", "p330")


def build():
    g = lake.lake("base")
    periods = {r["port"]: 720 / int(r["bin"]) for r in read("energy_sites.csv")}
    checks = []
    result = {}
    cells = {}
    native = {}
    for (port, speed, heading), curve in ev.responses(
        g,
        ev.Mesh(g),
        periods,
        checks,
        relative=EXTENDED,
        unfiltered=cells,
        native=native,
    ):
        result[f"{port}_{speed}_{heading}"] = curve
    assert len(checks) == 546 and len(result) == len(periods) * 91
    BANK.parent.mkdir(exist_ok=True, parents=True)
    assert np.array_equal(EXTENDED[-len(RELATIVE) :], RELATIVE)
    np.savez(HISTORY, **result)
    assert cells.keys() == result.keys()
    np.savez(NATIVE, **native)
    np.savez(CELLS, **{k: v[:, -len(RELATIVE) :] for k, v in cells.items()})
    np.savez(
        BANK, **{name: curve[:, -len(RELATIVE) :] for name, curve in result.items()}
    )
    print("Computed", len(checks), "unit responses", flush=True)


def ranges(curve, profile, eta, issue):
    start = 30 + (-int(issue[-2:])) % 6
    times = start + 6 * np.arange(60)
    ix = times[None, :] - eta - ev.PHASE[:, None] - RELATIVE[0]
    assert ix.min() >= 0 and ix.max() < len(RELATIVE)
    levels = np.einsum("ks,kst->t", profile, curve[:, ix])
    return times[:-5], np.ptp(
        np.lib.stride_tricks.sliding_window_view(levels, 6), axis=1
    )


def summaries(t, values):
    r = np.round(values, 5)
    return {
        **{name: float(r[i * 10 : i * 10 + 10].max()) for i, name in enumerate(BINS)},
        "full": float(r.max()),
        "late": float(r[10:].max()),
        "late_time": int(t[10 + r[10:].argmax()]),
    }


def predict(archive=False):
    keys = {
        key(r)
        for r in read("evolution_messages.csv")
        if (int(r["year"]) < 2010) == archive
    }
    records = [r for r in response_data.records("tracks") if key(r) in keys]
    prior = {key(r): float(r["fade"]) for r in read("evolution_predictions.csv")}
    updated = {
        key(r): int(r["past_motion"]) for r in read("nowcast_calibration_timing.csv")
    }
    with np.load(BANK) as z:
        bank = {k: z[k] for k in z.files}
    predictions = []
    for tr, profiles, _ in ev.tracks(records, ev.Mesh(lake.lake("base"))):
        port, d, issue = k = key(tr)
        keys.remove(k)
        curve = bank[f"{port}_{tr['speed_ms']}_{tr['north_deg']}"]
        t, y = ranges(curve, profiles[3], int(tr["eta"]), issue)
        row = {"port": port, "delay": d, "issue": issue, **summaries(t, y)}
        assert row["p30"] == prior[k]
        if int(tr["year"]) >= 2022:
            _, later = ranges(curve, profiles[3], updated[k], issue)
            info = summaries(t, later)
            row.update(adjusted_short=info["p30"], adjusted_full=info["full"])
        predictions.append(row)
    assert not keys
    save(
        "trajectory_archive_forecasts.csv" if archive else "trajectory_forecasts.csv",
        predictions,
    )
    print("Checked", len(predictions), "short-window forecasts")


if __name__ == "__main__":
    build()
    predict()
