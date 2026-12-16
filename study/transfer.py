"""Apply the unchanged v0.2.0 decision tree at both Lake Michigan harbors."""

import numpy as np

from .cohort import read, records, save
from .features import LAT, LON
from .holland_radar import HOL
from .port_inputs import holland
from .score import Set, data

SITES = {"Ludington": (LAT, LON), "Holland": HOL}
PERIODS = {
    "all": (1998, 2026),
    "early": (1998, 2015),
    "pilot_years": (2016, 2026),
    "pressure_years": (2010, 2026),
    "development": (2010, 2021),
    "recent": (2022, 2026),
    "archive": (2000, 2009),
    "extended": (2000, 2026),
}


def sample(port):
    if port == "Ludington":
        s = Set(data())
        pairs = {
            q["utc"]: (q["lake10"], q["west10"]) for q in read("offshore_pairs.csv")
        }
    else:
        assert port == "Holland"
        radar = {q["utc"]: q for q in read("holland_weather.csv")}
        rows = records(range(1998, 2027), holland)
        assert sorted(radar) == [q["utc"] for q in rows if q["active"]]
        for r in rows:
            r.update(radar.get(r["utc"], {}))
        s = Set([{k: str(v) for k, v in r.items()} for r in rows])
        pairs = {t: (q["lake"], q["west"]) for t, q in radar.items()}
    s.port = port
    s.last = np.array([round(10 * float(q["last_hour_cm"])) for q in s.r])
    s.regional = s.policy("depth", 19)
    s.missing_region = np.zeros(len(s.h), bool)
    border = s.policy("depth", 17) & ~s.regional
    for i in np.flatnonzero(border):
        areas = pairs[s.r[i]["utc"]]
        s.missing_region[i] = "" in areas
        s.regional[i] = s.missing_region[i] or max(map(float, areas)) >= 100
    if port == "Ludington":
        for q in read("offshore_location.csv"):
            if q["region"] == "either10":
                interval = {
                    "historical": (1998, 2011),
                    "development": (2012, 2021),
                    "recent": (2022, 2026),
                    "archive": (2000, 2009),
                    "extended": (2000, 2026),
                    "all": (1998, 2026),
                }[q["period"]]
                mask = s.regional & s.select(interval)
                for field, subset in [
                    ("all_hits", s.event),
                    ("all_long", s.lead >= 60),
                    ("all_false", ~s.event),
                ]:
                    assert sum(mask & subset) == int(q[field])
    return s


def metrics(s, use, flags, ref):
    """Differences relative to a named reference rule on the same clock."""
    pred = flags & use
    truth = s.event & use
    lead = s.lead[truth & pred]
    hits = len(lead)
    long = int((lead >= 60).sum())
    fp = int((pred & ~truth).sum())
    total = int(truth.sum())
    original = ref & use
    prev = int((original & truth).sum())
    prev_long = int((original & (s.lead >= 60)).sum())
    prev_false = int((original & ~truth).sum())
    return {
        "hours": int(use.sum()),
        "swings": total,
        "hits": hits,
        "long": long,
        "median_min": float(np.median(lead)) if hits else "",
        "false": fp,
        "per_30d": round(720 * fp / use.sum(), 3) if use.any() else "",
        "false_share": round(100 * fp / (fp + hits), 3) if fp + hits else "",
        "ref_hits": prev,
        "ref_long": prev_long,
        "ref_false": prev_false,
        "saved": prev_false - fp,
        "cut_pct": round(100 * (1 - fp / prev_false), 3) if prev_false else "",
        "lost": int((truth & original & ~pred).sum()),
        "lost_long": int(((s.lead >= 60) & original & ~pred).sum()),
        "passed": int(
            hits * 10 >= prev * 9 and long * 10 >= prev_long * 9 and fp < prev_false
        )
        if prev_long and prev
        else "",
    }


def transfer(samples):
    overview = []
    ledger = []
    annual = []
    for s in samples:
        v1 = s.policy("depth", 17)
        rules = {
            "gauge": s.active,
            "hybrid17": v1,
            "hybrid19": s.policy("depth", 19),
            "regional": s.regional,
        }
        assert np.all(~s.regional | v1)
        for period, interval in PERIODS.items():
            use = s.select(interval)
            for rule, flags in rules.items():
                ref = s.active if rule in ["gauge", "hybrid17"] else v1
                overview.append(
                    dict(
                        port=s.port,
                        period=period,
                        rule=rule,
                        reference="gauge" if ref is s.active else "hybrid17",
                        missing_region=int((s.missing_region & use).sum()),
                        **metrics(s, use, flags, ref),
                    )
                )
        for y in range(1998, 2027):
            annual.append(
                dict(port=s.port, year=y, **metrics(s, s.y == y, s.regional, v1))
            )
        for i in np.flatnonzero(s.event):
            r = s.r[i]
            ledger.append(
                dict(
                    port=s.port,
                    utc=r["utc"],
                    start=r["start"],
                    lead=r["lead"],
                    range_cm=r["range_cm"],
                    **{k: int(flag[i]) for k, flag in rules.items()},
                    match=int(s.match[i]),
                    missing_region=int(s.missing_region[i]),
                )
            )
    save("transfer.csv", overview)
    save("transfer_events.csv", ledger)
    save("transfer_years.csv", annual)


if __name__ == "__main__":
    transfer([sample(port) for port in SITES])
