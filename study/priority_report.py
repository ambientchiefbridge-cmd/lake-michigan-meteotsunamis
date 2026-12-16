"""Generate a self-contained report for the two-season replay."""

import json

from .cohort import read, root


def build_priority():
    events = read("priority_events.csv")
    evidence = {(r["port"], r["utc"]): r for r in read("quiet_weather.csv")}
    quiet = {(r["port"], r["utc"]): r for r in read("quiet_candidates.csv")}
    for r in events:
        key = (r["port"], r["utc"])
        q = quiet.get(key, {})
        m = evidence.get(key, {})
        r["track"] = q.get("track", "")
        r["aim"] = m.get("aim", "")
        r["match"] = m.get("match", "")
    tables = {
        name: read("priority_" + name + ".csv")
        for name in ("rank", "tiers", "cuts", "paired")
    }
    tables.update(
        events=events,
        extra=read("quiet_confirmation.csv"),
        quiet=read("quiet_checks.csv"),
    )
    payload = json.dumps(tables, separators=(",", ":")).replace("<", r"\u003c")
    template = (root.parent / "study" / "priority.template").read_text(encoding="utf8")
    (root.parent / "reports" / "Priority.html").write_text(
        template.replace("@@PAYLOAD@@", payload), encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    build_priority()
