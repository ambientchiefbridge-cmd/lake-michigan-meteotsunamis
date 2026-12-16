"""Generate a single offline HTML file with observed and fitted six-minute histories."""

import json

import numpy as np

from .cohort import read, root
from .continuation import agreement
from .harbor import history


def waveforms():
    for q in read("dynamic_flags.csv"):
        if q["wave_alone"]=="1" and not q["lead"]:
            continue
        x = history(q)[None, :]
        r, b, curve = agreement(x, np.array([float(q["earlier_bin"])]), with_curve=True)
        assert abs(r[0] - float(q["moving_fit"])) <= 1e-6
        assert abs(b[0] - float(q["moving_continuation"])) <= 1e-6
        mean = x[0, :21].mean()
        yield {
            "panel": q["panel"],
            "port": q["port"],
            "utc": q["utc"],
            "lead": q["lead"],
            "removed": 1-int(q["wave_alone"]),
            "opening": int(q["opening"]),
            "period": round(720 / float(q["earlier_bin"]), 2),
            "measured": (x[0] - mean).round(2).tolist(),
            "fit": (curve[0] - mean).round(2).tolist(),
            "r2": round(100 * r[0], 1),
            "skill": round(100 * b[0], 1),
            "calm": int(q["calm_eligible"]),
            "steady": int(q["steady"]),
        }


def build_dynamic():
    def table(key):
        return read("dynamic_" + key + ".csv")

    counts = {}
    for q in table("counts"):
        if q["group"] != "All":
            continue
        counts.setdefault(q["panel"] + "|" + q["port"], {})[q["rule"]] = [
            int(q[k])
            for k in ("false", "hits", "long", "swings", "hours", "removed", "restored")
        ]
    tables = {
        "counts": counts,
        "waves": list(waveforms()),
        "events": table("events"),
        "watches": [q for q in table("watches") if q["reference"] == "fixed_margin"],
        "times": table("watch_leads"),
    }
    data = json.dumps(tables, separators=(",", ":"), allow_nan=False).replace(
        "<", r"\u003c"
    )
    template = (root.parent / "study" / "dynamic.template").read_text(encoding="utf8")
    (root.parent / "reports" / "Dynamic.html").write_text(
        template.replace("@@DATA@@", data), encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    build_dynamic()
