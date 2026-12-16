"""Exploratory robustness checks. Do not choose a new fit from validation outcomes."""

import numpy as np

from .cohort import save
from .priority import fit, training
from .priority_metrics import block, counts, pct


def audit(rows, locked):
    train = [r for r in rows if training(r)]
    runs = [("frozen", locked)]
    for year in range(2010, 2022):
        alternate = fit([r for r in train if r["year"] != year])["full"]
        runs.append((str(year), alternate))
    out = []
    for port in ("Ludington", "Holland"):
        for period in ("new", "recent", "omit_gaps"):
            targets = [
                q
                for q in rows
                if q["port"] == port
                and (
                    block(q, "new")
                    and (q["year"], q["month"]) not in ((2025, 4), (2026, 4))
                    if period == "omit_gaps"
                    else block(q, period)
                )
            ]
            lead = np.array([int(q["lead"] or 0) for q in targets])
            large = np.array([q["range_cm"] >= 30 for q in targets])
            base = counts(np.ones(len(targets), bool), lead)
            for omit, model in runs:
                mask = large | (model.apply(targets) >= model.cut)
                c = counts(mask, lead)
                passed = (
                    c["hits"] * 10 >= 9 * base["hits"]
                    and c["long"] * 10 >= 9 * base["long"]
                    and c["false"] < base["false"]
                )
                out.append(
                    dict(
                        port=port,
                        period=period,
                        omitted=omit,
                        cut=model.cut,
                        ref_hits=base["hits"],
                        ref_long=base["long"],
                        ref_false=base["false"],
                        **c,
                        cut_pct=pct(base["false"] - c["false"], base["false"]),
                        passed=int(passed) if base["long"] else "",
                    )
                )
    save("priority_stability.csv", out)


if __name__ == "__main__":
    from .cohort import read
    from .priority import load_models

    rows = read("priority_flags.csv")
    for q in rows:
        for k in ("year", "month", "event"):
            q[k] = int(q[k])
        q["range_cm"] = float(q["range_cm"])
    audit(rows, load_models()["full"])
