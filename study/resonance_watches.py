"""Exploratory audit of how removals change the original three-hour watch clock."""

import numpy as np

from .cohort import read, save
from .priority_features import seasonal
from .resonance import SITES, WINDOWS
from .resonance_metrics import choices, includes
from .transfer import sample

RULES = (
    "regional",
    "two_hour",
    "joint_margin",
    "joint_margin_two",
    "joint_all_two",
    "joint_p95_two",
)


def watches(s, flags, policies=None, rules=RULES):
    """Use the original three-hour refractory interval, censoring and credit window."""
    h = np.array([q["utc"] for q in flags], dtype="datetime64[h]").astype(int)
    ix = np.searchsorted(s.h, h)
    assert np.array_equal(s.h[ix], h) and np.all(s.regional[ix])
    if policies is None:
        policies = choices(flags)
    scores = {}
    for key in rules:
        selected = np.zeros(len(s.h), bool)
        selected[ix] = policies[key]
        yes, j, no, unknown = s.messages(selected, 3)
        leads = {
            s.r[m]["start"]: int(s.lead[m] + 60 * (s.h[m] - s.h[i]))
            for i, m in zip(yes, j, strict=True)
        }
        assert len(leads) == len(j)
        scores[key] = (leads, len(no), len(unknown))
    return scores


def run():
    flags = read("resonance_flags.csv")
    events = read("resonance_events.csv")
    counts, ledger = [], []
    for site in SITES:
        datasets = (sample(site), seasonal(site), seasonal(site, early=True))
        for panel in WINDOWS:
            rows = [q for q in flags if q["panel"] == panel and q["port"] == site]
            cases = [q for q in events if q["panel"] == panel and q["port"] == site]
            values = {key: {} for key in RULES}
            fp = dict.fromkeys(RULES, 0)
            censored = dict.fromkeys(RULES, 0)
            used = 0
            for i, s in enumerate(datasets):
                if i == 2 and panel != "extension":
                    continue
                if i == 1 and panel in ("archive", "extension"):
                    continue
                if i == 0 and panel == "extension":
                    continue
                use = [q for q in rows if (int(q["month"]) in (4, 10)) == bool(i)]
                assert all(includes(q, panel) for q in use)
                used += len(use)
                for k, (leads, no, unknown) in watches(s, use).items():
                    values[k].update(leads)
                    fp[k] += no
                    censored[k] += unknown
            assert used == len(rows)
            for q in cases:
                ledger.append(
                    dict(
                        panel=panel,
                        port=site,
                        start=q["start"],
                        **{k: values[k].get(q["start"], "") for k in RULES},
                    )
                )
            for k, d in values.items():
                assert set(d) <= {q["start"] for q in cases}
                for ref in ("regional", "two_hour"):
                    old = values[ref]
                    same = old.keys() & d.keys()
                    counts.append(
                        {
                            "panel": panel,
                            "port": site,
                            "rule": k,
                            "reference": ref,
                            "swings": len(cases),
                            "caught": len(d),
                            "long": sum(v >= 60 for v in d.values()),
                            "false": fp[k],
                            "censored": censored[k],
                            "saved": fp[ref] - fp[k],
                            "lost": len(old.keys() - d.keys()),
                            "gained": len(d.keys() - old.keys()),
                            "delayed": sum(d[t] < old[t] for t in same),
                            "earlier": sum(d[t] > old[t] for t in same),
                        }
                    )
    save("resonance_watches.csv", counts)
    save("resonance_watch_leads.csv", ledger)


if __name__ == "__main__":
    run()
