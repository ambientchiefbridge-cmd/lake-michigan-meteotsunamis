"""Score signed displacement and range after the issue-only forecast is saved."""

from collections import defaultdict

import numpy as np

from study.cohort import read, save

from . import response_data, response_report, upstream, wavefield
from .response import key, main_schedule
from .trajectory_labels import block
from .upstream_watches import minute
from .wavefield_test import ERAS, interval

WINDOWS = {"30-90": slice(0, 10), "90-180": slice(10, 25), "180-360": slice(25, 55)}
NAMES = ("pressure", "local", "network", "reversed", "remote_reversed")


def losses(paths, observed):
    driven, local, network = paths
    curves = np.array(
        [
            driven,
            driven + local,
            driven + network,
            driven - network,
            driven + 2 * local - network,
        ]
    )
    delta = observed[5:] - observed[:-5]
    errors = delta - (curves[:, 5:] - curves[:, :-5])
    ranges = np.array([wavefield.spans(a) for a in curves])
    actual = wavefield.spans(observed)
    for win, s in WINDOWS.items():
        # Each message has equal weight even when windows overlap.
        yield (
            win,
            np.stack(
                [
                    (errors[:, s] ** 2).mean(axis=1),
                    np.abs(ranges[:, s] - actual[s]).mean(axis=1),
                    ranges[:, s].mean(axis=1),
                    np.full(len(curves), actual[s].mean()),
                ],
                axis=1,
            ),
        )


def sign_test(rows, values):
    # The signed construction and reversed remote correction differ only in
    # the cross term of the squared error. Flip that term for whole months.
    _, idx = np.unique([r["issue"][:7] for r in rows], return_inverse=True)
    monthly = np.bincount(idx, weights=values)
    signs = 2 * np.random.default_rng(9087025).integers(0, 2, (10000, len(monthly))) - 1
    return round(float(np.mean(signs @ monthly >= monthly.sum() - 1e-9)), 6)


def summary(rows, values, names=NAMES, *, detailed=True):
    n = len(rows)
    years = np.array([r["year"] for r in rows])
    net = names.index("network")
    ref = names.index("local")
    for sample, year, part in response_report.subsets(rows, annual=True):
        if not detailed and sample != "all":
            break
        take = (
            years == year
            if sample == "only"
            else years != year
            if sample == "omit"
            else np.ones(n, bool)
        )
        x = values[take]
        assert len(x) == len(part)
        for k, name in enumerate(names):
            loss, mae, estimate, truth = x[:, k].mean(axis=0)
            gain = x[:, ref, 0] - x[:, k, 0]
            diagnostics = {}
            if sample == "all" and detailed:
                diagnostics = interval(part, gain)
                if k == net:
                    diagnostics["sign_tail"] = sign_test(part, x[:, -1, 0] - x[:, k, 0])
            yield {
                "sample": sample,
                "year": year,
                "model": name,
                "n": len(part),
                "mse": round(float(loss), 7),
                "rmse": round(float(np.sqrt(loss)), 7),
                "range_mae": round(float(mae), 7),
                "modeled_range": round(float(estimate), 6),
                "observed_range": round(float(truth), 6),
                "gain_vs_local": round(float(gain.mean()), 7),
                **diagnostics,
            }


def run():
    index = {key(r): i for i, r in enumerate(read("wavefield_features.csv"))}
    with np.load(wavefield.PATH) as z:
        paths = z["paths"]
    assert len(index) == len(paths)
    records, paired, strata = [], [], []
    for prefix, years, _ in ERAS:
        span = f"{years.start}-{years.stop - 1}"
        groups = defaultdict(list)
        for r in read(prefix + "_messages.csv"):
            if r["original"] != "1" or not main_schedule(r) or r["complete"] != "1":
                continue
            p, y, m = block(key(r))
            t = minute(r["issue"]) - upstream.origin(y, m)
            j = (t + 35) // 6
            w = response_data.levels(p, y, m)[j : j + 60]
            assert len(w) == 60 and np.isfinite(w).all()
            forecast = paths[index[key(r)]]
            metrics = dict(losses(forecast, 100 * (w - w[0])))
            groups[int(r["delay"])].append(({**r, "year": y}, metrics))
            paired.append(
                {
                    "port": p,
                    "issue": r["issue"],
                    "delay": r["delay"],
                    "gauges": r["gauges"],
                    **{
                        f"{window}_{name}": round(float(x[i, 0]), 7)
                        for window, x in metrics.items()
                        for i, name in enumerate(NAMES)
                    },
                }
            )
        for d, group in sorted(groups.items()):
            rows = [r for r, _ in group]
            for window in WINDOWS:
                values = np.array([v[window] for _, v in group])
                # Exploratory stratification by outcome. These labels are used
                # only after the forecast, never for fitting or cancellation.
                for hit in (True, False):
                    mask = np.array([bool(r["start"]) == hit for r in rows])
                    if mask.any():
                        sub = [r for i, r in enumerate(rows) if mask[i]]
                        strata.extend(
                            {
                                "period": span,
                                "delay": d,
                                "window": window,
                                "on_time": int(hit),
                                **out,
                            }
                            for out in summary(sub, values[mask], detailed=False)
                        )
                records.extend(
                    {"period": span, "delay": d, "window": window, **out}
                    for out in summary(rows, values)
                )
    save("wavefield_displacement.csv", paired)
    save("wavefield_by_outcome.csv", strata)
    save("wavefield_verification.csv", records)


if __name__ == "__main__":
    run()
