"""Exploratory training-year deletion check. No selection or adjustment of published fits."""

import numpy as np

from .cohort import save
from .harbor import add_modes, annual, history, peak
from .resonance import MODELS, SITES, fit


def audit(rows):
    train = [q for q in rows if 2010 <= q["year"] <= 2021 and q["range_cm"] < 30]
    targets = [q for q in rows if q["year"] < 2010 or q["year"] > 2021]
    x = np.stack([history(q) for q in train])
    z = np.stack([history(q) for q in targets])
    groups = np.array(
        [
            "recent"
            if q["year"] >= 2022
            else "extension"
            if q["month"] in (4, 10)
            else "archive"
            for q in targets
        ]
    )
    lead = np.array([int(q["lead"] or 0) for q in targets])
    two = np.array([bool(q["two_hour"]) for q in targets])
    large = np.array([q["range_cm"] >= 30 for q in targets])
    results = []
    for omit in range(2010, 2022):
        years = [y for y in range(2010, 2022) if y != omit]
        modes = {
            p: peak(np.mean([annual(p, y)[1] for y in years], axis=0))[0] for p in SITES
        }
        use = [i for i, q in enumerate(train) if q["year"] in years]
        model, cuts = fit(
            add_modes([train[i] for i in use], x[use], modes), MODELS["joint"]
        )
        score = model.apply(add_modes(targets, z, modes))
        for panel in ("recent", "archive", "extension"):
            test = groups == panel
            for cut in ("all", "margin"):
                keep = two & (large | (score >= cuts[cut]))
                lost = test & (lead > 0) & ~keep
                results.append(
                    {
                        "panel": panel,
                        "omitted": omit,
                        "cut": cut,
                        "threshold": cuts[cut],
                        "ludington_bin": modes["Ludington"],
                        "holland_bin": modes["Holland"],
                        "ref_hits": int((test & (lead > 0)).sum()),
                        "lost": int(lost.sum()),
                        "lost_long": int((lost & (lead >= 60)).sum()),
                        "extra_saved": int((test & two & ~keep & (lead == 0)).sum()),
                        "losses": " | ".join(
                            f"{targets[i]['port']} {targets[i]['start']} ({lead[i]} min)"
                            for i in np.flatnonzero(lost)
                        ),
                    }
                )
    save("resonance_stability.csv", results)


if __name__ == "__main__":
    from .resonance import inputs

    audit(inputs()[0])
