"""Issue-time water forecasts and pressure-only revisions on the original clock."""

from collections import defaultdict

import numpy as np

from study.cohort import read, save
from study.network import extra_grid
from study.network_inputs import PATH
from study.recovery_features import airport_grid

from . import evolution as ev
from . import lake, response_data, upstream
from . import nowcast_data as data
from . import nowcast_lake as water
from . import nowcast_motion as motion
from .response import key
from .upstream_watches import minute


def cases():
    candidates = {key(r) for r in data.sample()}
    out = {}
    for tr in response_data.records("tracks") + read("evolution_external.csv"):
        k = key(tr)
        if k in candidates:
            assert k not in out
            out[k] = tr
    assert candidates == set(out)
    return out


def groups(rows):
    periods = defaultdict(list)
    for tr in rows:
        m = int(tr["issue"][5:7])
        periods[int(tr["year"]), 5 if 5 <= m <= 9 else m].append(tr)
    with np.load(PATH) as archive:
        for (y, m), group in sorted(periods.items()):
            grid = np.concatenate(
                [airport_grid(y, m, False), extra_grid(archive, y, m)]
            )
            months = range(5, 10) if m == 5 else [m]
            with np.load(data.INPUT / f"nowcast_wind_{y}.npz") as z:
                raw = np.concatenate([z[f"wind_{y}_{mo:02}"] for mo in months], axis=1)
            assert raw.shape[:2] == grid.shape
            tau = motion.stress(raw)
            start = upstream.origin(y, m)
            for tr in group:
                tick = (minute(tr["issue"]) - start) // 5
                yield tr, grid, tau, tick


def ranges(tr, table, mesh, grid, tick, wind, etas):
    profile = ev.fields(grid, tick, tr, mesh)[0][3]
    # The archived pressure field is oriented by sign. Restore signed pressure
    # before adding the actual eastward and northward stress changes.
    inputs = np.stack([int(tr["sign"]) * profile, *wind])
    curve = water.curve(table, tr["port"], inputs, list(etas.values()), tr["issue"])
    p = water.peak(curve[:, 0])
    full = water.peak(curve.sum(axis=1))
    values = {
        m: round(float(full[i] if "w" in features else p[i]), 5)
        for i, (m, features) in enumerate(motion.MODES.items())
    }
    order = list(motion.MODES)
    values["stress_only"] = round(float(full[order.index("original")]), 5)
    values["wind_timing"] = round(float(p[order.index("wind")]), 5)
    return values


def run(rebuild=True):
    if rebuild:
        water.build()
    with np.load(water.BANK) as z:
        bank = {k: z[k] for k in z.files}
    mesh = ev.Mesh(lake.lake("base"))
    radar = motion.Radar()
    previous = {key(r): float(r["fade"]) for r in read("evolution_predictions.csv")}
    timing, water_rows, diagnostics = [], [], []
    for tr, grid, tau, tick in groups(cases().values()):
        port, d, issue = key(tr)
        head = {"port": port, "delay": d, "issue": issue}
        r = radar.estimate(tr)
        wind, n, dw, nw, changes = motion.update(grid, tau, tick, tr, mesh)
        diagnostics.append(
            {
                **head,
                **r,
                "stress_stations": n,
                "wind_peaks": nw,
                "wind_shift": round(dw, 4) if dw is not None else "",
            }
        )
        for elapsed, (dp, npress) in zip(motion.UPDATES, changes, strict=True):
            etas = motion.estimates(int(tr["eta"]), r, dw, dp)
            timing.append(
                {
                    **head,
                    "update": elapsed,
                    "pressure_peaks": npress,
                    "pressure_shift": round(dp, 4) if dp is not None else "",
                    **etas,
                }
            )
            if elapsed or port not in lake.PORTS:
                continue
            table = bank[tr["speed_ms"] + "_" + tr["north_deg"]]
            values = ranges(tr, table, mesh, grid, tick, wind, etas)
            assert values["original"] == previous[key(tr)], (tr, values)
            water_rows.append({**head, **values})
    save("nowcast_motion.csv", diagnostics)
    save("nowcast_timing.csv", timing)
    save("nowcast_ranges.csv", water_rows)


if __name__ == "__main__":
    run()
