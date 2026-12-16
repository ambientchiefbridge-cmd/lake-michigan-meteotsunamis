"""Compare exact issue times after imposing the original three-hour watch clock."""

from .cohort import read, save
from .dynamic_replay import PANELS, RULES, decisions
from .priority_features import seasonal
from .resonance_watches import watches
from .transfer import SITES, sample


def run():
    flags = read("dynamic_flags.csv")
    events = read("dynamic_events.csv")
    out, ledger = [], []
    for port in SITES:
        datasets = {
            "summer": sample(port),
            "spring_fall": seasonal(port),
            "extension": seasonal(port, early=True),
            "outer": seasonal(port, outer=True),
        }
        for panel in PANELS:
            rows = [q for q in flags if q["port"] == port and q["panel"] == panel]
            starts = [q for q in events if q["port"] == port and q["panel"] == panel]
            assert rows or panel == "legacy"
            values = {k: {} for k in RULES}
            fp = dict.fromkeys(RULES, 0)
            censored = dict.fromkeys(RULES, 0)

            def dataset(q, panel=panel):
                if panel in ("extension", "outer"):
                    return panel
                return "summer" if 5 <= int(q["month"]) <= 9 else "spring_fall"

            for source, s in datasets.items():
                part = [q for q in rows if dataset(q) == source]
                if not part:
                    continue
                for k, (leads, no, missing) in watches(
                    s, part, decisions(part), RULES
                ).items():
                    assert not values[k].keys() & leads.keys()
                    values[k].update(leads)
                    fp[k] += no
                    censored[k] += missing
            for k in ("guard_fixed", "guard_moving", "guard_wave", "guard_alone"):
                assert values[k] == values["regional"]
                assert fp[k] == fp["regional"] and censored[k] == censored["regional"]
            for q in starts:
                ledger.append(
                    dict(
                        panel=panel,
                        port=port,
                        start=q["start"],
                        **{k: values[k].get(q["start"], "") for k in RULES},
                    )
                )
            for key, data in values.items():
                assert set(data) <= {q["start"] for q in starts}
                for ref in ("regional", "fixed_margin"):
                    old = values[ref]
                    common = data.keys() & old.keys()
                    out.append(
                        {
                            "panel": panel,
                            "port": port,
                            "rule": key,
                            "reference": ref,
                            "swings": len(starts),
                            "hits": len(data),
                            "long": sum(v >= 60 for v in data.values()),
                            "false": fp[key],
                            "censored": censored[key],
                            "saved": fp[ref] - fp[key],
                            "lost": len(old.keys() - data.keys()),
                            "gained": len(data.keys() - old.keys()),
                            "delayed": sum(data[t] < old[t] for t in common),
                            "earlier": sum(data[t] > old[t] for t in common),
                        }
                    )
    save("dynamic_watches.csv", out)
    save("dynamic_watch_leads.csv", ledger)


if __name__ == "__main__":
    run()
