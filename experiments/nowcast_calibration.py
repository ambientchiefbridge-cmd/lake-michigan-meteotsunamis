"""Cross-year arrival calibration using atmospheric measurements alone."""

from collections import defaultdict

import numpy as np

from study.cohort import read, save

from . import evolution as ev
from . import lake, nowcast, response, response_data
from . import nowcast_audit as controls
from . import nowcast_lake as water
from . import nowcast_test as audit
from .response import key, main_schedule

SPLITS = ("held", "past")
WIDTH = {"constant": 1, "available": 3, "motion": 4}
POLICIES = tuple(f"{split}_{name}" for split in SPLITS for name in WIDTH)


def design(original, radar):
    used = radar >= 0
    return np.column_stack(
        (np.ones(len(original)), original, used, np.where(used, radar - 75, 0))
    )


def eligible(row, year, delay, split):
    y = int(row["year"])
    return (
        row["target"] == "pressure"
        and bool(row["observed"])
        and int(row["delay"]) == delay
        and (y != year if split == "held" else y < year)
    )


def estimate(matrix, rows, targets):
    fits = []
    times = {key(r): {} for r in rows}
    groups = defaultdict(list)
    for r in rows:
        groups[int(r["issue"][:4]), int(r["delay"])].append(key(r))
    for (year, delay), cases in sorted(groups.items()):
        test = np.stack([matrix[k] for k in cases])
        for split in SPLITS:
            train = [r for r in targets if eligible(r, year, delay, split)]
            y = np.array([int(r["observed"]) for r in train])
            x = np.array([matrix[key(r)] for r in train])
            for name, width in WIDTH.items():
                params = {}
                if train:
                    coef, _, rank, _ = np.linalg.lstsq(x[:, :width], y, rcond=None)
                    assert rank == width
                    prediction = test[:, :width] @ coef
                    params = {
                        label: round(float(v), 8)
                        for label, v in zip(
                            ["intercept", "airport", "present", "radar_centered"][
                                :width
                            ],
                            coef,
                            strict=True,
                        )
                    }
                else:
                    assert year == 2022 and split == "past"
                    prediction = test[:, 1]
                fits.append(
                    {
                        "split": split,
                        "delay": delay,
                        "year": year,
                        "model": name,
                        "train": len(train),
                        "training_years": " ".join(sorted({r["year"] for r in train})),
                        "forecasts": len(cases),
                        **params,
                    }
                )
                # Avoid machine-dependent half-minute ties in the regression.
                minutes = np.rint(np.round(prediction, 8)).clip(30, 100).astype(int)
                for k, t in zip(cases, minutes, strict=True):
                    times[k][f"{split}_{name}"] = int(t)
    return fits, times


def skill(times, targets):
    groups = defaultdict(list)
    for r in targets:
        if r["observed"]:
            groups[r["target"], int(r["delay"])].append(r)
    for (target, delay), rows in sorted(groups.items()):
        for split in SPLITS:
            use = [r for r in rows if split == "held" or int(r["year"]) > 2022]
            values = {
                name: np.array([times[key(r)][f"{split}_{name}"] for r in use])
                for name in WIDTH
            }
            for name in ("original", "radar"):
                values[name] = np.array([times[key(r)][name] for r in use])
            y = np.array([int(r["observed"]) for r in use])
            gain = np.abs(values["available"] - y) - np.abs(values["motion"] - y)
            interval = audit.bounds([{**r, "year": int(r["year"])} for r in use], gain)
            for record in controls.timing(
                use, values, {"target": target, "delay": delay, "split": split}
            ):
                if record["sample"] == "all" and record["model"] == "motion":
                    record.update(
                        motion_gain=round(float(gain.mean()), 4),
                        motion_low=interval["low"],
                        motion_high=interval["high"],
                    )
                yield record


def beyond(messages, times):
    """Diagnose every additional cancellation, without changing decisions.

    Compare modeled and observed 30-minute ranges in the five consecutive
    windows starting 90 to under 120 minutes after issue.
    """
    plans = ("radar", "held_motion", "past_motion")
    extra = {
        key(m): m
        for m in messages
        if main_schedule(m) and m["original"] and any(not m[p] for p in plans)
    }
    mesh = ev.Mesh(lake.lake("base"))
    floor = float(
        next(r["cutoff"] for r in read("evolution_limits.csv") if r["mode"] == "fade")
    )
    with np.load(water.BANK) as z:
        bank = {k: z[k] for k in z.files}
    for tr, grid, _, tick in nowcast.groups(
        t for k, t in nowcast.cases().items() if k in extra
    ):
        port, delay, issue = k = key(tr)
        m = extra.pop(k)
        y, mo = int(issue[:4]), int(issue[5:7])
        levels = response_data.levels(port, y, 5 if 5 <= mo <= 9 else mo)
        assert response.response_cm(levels, tick * 5) == float(m["peak_cm"])
        i = (tick * 5 + 95) // 6
        after = levels[i : i + 10]
        observed = (
            round(float(water.peak(after)) * 100, 1)
            if len(after) == 10 and np.isfinite(after).all()
            else None
        )
        profile = ev.fields(grid, tick, tr, mesh)[0][3]
        table = bank[tr["speed_ms"] + "_" + tr["north_deg"]]
        for name in plans:
            if m[name]:
                continue
            eta = times[k][name]
            # Moving the time origin forward 30 minutes and retaining samples
            # 5..14 gives exactly five windows at [90,120), on the same grid.
            curves = water.curve(
                table, port, np.stack([profile] * 3), [eta, eta - 30], issue
            )
            inside = round(float(water.peak(curves[0, 0])), 5)
            outside = round(float(water.peak(curves[1, 0, 5:])), 5)
            assert inside < floor
            yield {
                "port": port,
                "delay": delay,
                "issue": issue,
                "mode": name,
                "original_eta": times[k]["original"],
                "eta": eta,
                "original_lead": m["lead"],
                "modeled_cm": inside,
                "later_modeled_cm": outside,
                "passes_later": int(outside >= floor),
                "observed_cm": m["peak_cm"],
                "later_observed_cm": observed,
            }
    assert not extra


def run():
    motion = {key(r): r for r in read("nowcast_motion.csv")}
    issued = {key(r): r for r in read("nowcast_timing.csv") if r["update"] == "0"}
    rows = list(issued.values())
    forecasts, raw = controls.forecasts(rows, motion, issued)
    matrix = dict(zip(issued, design(forecasts["original"], raw), strict=True))
    targets = read("nowcast_targets.csv")
    fits, times = estimate(matrix, rows, targets)
    for k, values in times.items():
        values.update(
            original=int(issued[k]["original"]), radar=int(issued[k]["radar"])
        )
    save("nowcast_calibration_fits.csv", fits)
    save(
        "nowcast_calibration_timing.csv",
        [{"port": p, "delay": d, "issue": t, **v} for (p, d, t), v in times.items()],
    )
    save("nowcast_calibration_arrivals.csv", list(skill(times, targets)))
    lookup = controls.masks(motion, include_missing=True)
    messages = list(audit.decisions())
    for r in messages:
        k = key(r)
        for name, eta in times[k].items():
            keep = int(lookup[k][eta - 30])
            if name in POLICIES:
                r[name] = keep
            else:
                assert keep == r[name]
    audit.warnings(messages, POLICIES, "nowcast_calibration")
    save("nowcast_horizon.csv", list(beyond(messages, times)))


if __name__ == "__main__":
    run()
