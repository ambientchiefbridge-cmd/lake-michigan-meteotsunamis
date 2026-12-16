"""Post hoc confirmation of pressure flags from below the 15 cm gate."""

from .cohort import read, save
from .priority_metrics import PERIODS, block, pct
from .season_radar import targets
from .transfer import SITES


def run():
    weather = {(q["port"], q["utc"]): q for q in read("quiet_weather.csv")}
    assert set(weather) == set(targets(True))
    rows = read("quiet_candidates.csv")
    for q in rows:
        for k in ("lead", "year", "month", "track", "four", "five", "reverse"):
            q[k] = int(q[k])
        q["range_cm"] = float(q["range_cm"])
        w = weather.get((q["port"], q["utc"]), {})
        for k in ("aim", "match"):
            q[k] = int(w.get(k, 0))
        assert not q["match"] or q["aim"]
    clock = {
        (q["port"], q["period"]): q
        for q in read("priority_cuts.csv")
        if q["model"] == "two_hour"
    }
    output = []
    sweep = []
    for port in SITES:
        for period in PERIODS:
            quiet = [q for q in rows if q["port"] == port and block(q, period)]
            for signal in ("track", "four", "five", "reverse"):
                for floor in (0, 5, 10, 12, 14):
                    group = [q for q in quiet if q[signal] and q["range_cm"] >= floor]
                    sweep.append(
                        {
                            "port": port,
                            "period": period,
                            "signal": signal,
                            "floor": floor,
                            "flags": len(group),
                            "extra_hits": sum(q["lead"] > 0 for q in group),
                            "extra_long": sum(q["lead"] >= 60 for q in group),
                            "extra_false": sum(q["lead"] == 0 for q in group),
                        }
                    )
            base = clock[port, period]
            false0 = int(base["ref_false"])
            starts = int(base["swings"])
            for key in ("track", "aim", "match"):
                extra = [
                    q for q in quiet if q["range_cm"] >= 10 and q["track"] and q[key]
                ]
                hits = sum(q["lead"] > 0 for q in extra)
                long = sum(q["lead"] >= 60 for q in extra)
                added = len(extra) - hits
                for policy in ("regional", "two_hour"):
                    baseline = policy == "regional"
                    fp = (false0 if baseline else int(base["false"])) + added
                    lost = 0 if baseline else int(base["lost"])
                    lost_long = 0 if baseline else int(base["lost_long"])
                    total = int(base["ref_hits"]) - lost + hits
                    assert total <= starts
                    output.append(
                        {
                            "port": port,
                            "period": period,
                            "base": policy,
                            "confirm": key,
                            "starts": starts,
                            "ref_hits": base["ref_hits"],
                            "ref_long": base["ref_long"],
                            "ref_false": false0,
                            "lost": lost,
                            "lost_long": lost_long,
                            "extra_hits": hits,
                            "extra_long": long,
                            "extra_false": added,
                            "hits": total,
                            "long": int(base["ref_long"]) - lost_long + long,
                            "false": fp,
                            "net_saved": false0 - fp,
                            "cut_pct": pct(false0 - fp, false0),
                        }
                    )
    save("quiet_confirmation.csv", output)
    save("quiet_floors.csv", sweep)


if __name__ == "__main__":
    run()
