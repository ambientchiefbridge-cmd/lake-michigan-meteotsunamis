"""Build the self-contained comparison with no external assets."""

import json

from .cohort import read, root


def build_resonance():
    def table(name):
        return read("resonance_" + name + ".csv")

    counts = {}
    for r in table("counts"):
        if r["group"].isnumeric():
            continue
        data = counts.setdefault("|".join([r["panel"], r["port"], r["group"]]), {})
        data[r["rule"]] = [
            int(r[k]) for k in ("false", "hits", "long", "swings", "hours")
        ]
    payload = {
        "counts": counts,
        "events": table("events"),
        "watches": [r for r in table("watches") if r["reference"] == "two_hour"],
        "spectrum": [r for r in table("spectrum") if r["train_end"] == "2021"],
        "support": [r for r in table("support") if r["train_end"] == "2021"],
    }
    text = json.dumps(payload, separators=(",", ":")).replace("<", r"\u003c")
    path = root.parent
    template = (path / "study" / "resonance.template").read_text(encoding="utf8")
    (path / "reports" / "Resonance.html").write_text(
        template.replace("@@DATA@@", text), encoding="utf8", newline="\n"
    )


if __name__ == "__main__":
    build_resonance()
