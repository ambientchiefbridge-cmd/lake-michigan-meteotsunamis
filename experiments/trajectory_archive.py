"""Backward transfer with frozen fits and checks for overlapping alerts."""

from study.cohort import read, save

from . import response_data, trajectory, upstream
from . import trajectory_extension as extension
from . import trajectory_labels as labels
from . import trajectory_test as model
from .response import key, main_schedule
from .upstream_watches import minute


def first(rows):
    """At least six hours since the preceding addition at this port and delay."""
    previous = {}
    for r in sorted(rows, key=key):
        port, delay, issue = key(r)
        group = port, delay
        t = minute(issue)
        elapsed = t - previous.get(group, t - 360)
        previous[group] = t
        if elapsed >= 360:
            yield r


def sensitivity(rows, prefix):
    controls = {key(r): r for r in read(f"{prefix}_controls.csv")}
    tight, results = [], []
    for delay in (10, 20):
        selected = list(
            first(r for r in rows if main_schedule(r) and r["delay"] == delay)
        )
        adjusted = {}
        for r in selected:
            if r["start"] or not r["complete"]:
                continue
            p, y, mo = labels.block(key(r))
            water, events = labels.episodes.series(p, y, mo, response_data.levels)
            t = minute(r["issue"]) - upstream.origin(y, mo)
            info = labels.controls(water, t, events, r["prior_cm"], tighter=True)
            assert info["matched"] <= int(controls[key(r)]["matched"])
            adjusted[key(r)] = info
            tight.append({"port": p, "delay": delay, "issue": r["issue"], **info})
        for name, lookup in (("band", controls), ("tight", adjusted)):
            for row in model.matches(selected, delay, lookup):
                results.append({"match": name, **row})
    save(f"{prefix}_first.csv", results)
    save(f"{prefix}_tight_controls.csv", tight)


def frozen(records, table):
    assert [{k: str(v) for k, v in r.items()} for r in records] == read(table)


def test():
    recent = list(model.inputs())
    old = list(model.inputs(archive=True))
    # All old cases are outside training and calibration. Compare every
    # coefficient, scaling factor and threshold against the original run.
    frozen(model.fit(recent + old), "trajectory_models.csv")
    limits = list(extension.thresholds(recent))
    frozen(limits, "trajectory_extension_limits.csv")
    messages = list(model.decisions(old, archive=True))
    prefix = "trajectory_archive"
    policies = ("original", "six_hour", *model.MODELS)
    model.evaluate(messages, policies, prefix, range(2000, 2010))
    extension.compare([r for r in messages if r["original"]], limits, prefix, 259)
    sensitivity(messages, prefix)
    sensitivity([r for r in recent if r["year"] >= 2022], "trajectory")


if __name__ == "__main__":
    trajectory.predict(archive=True)
    labels.run(archive=True)
    test()
