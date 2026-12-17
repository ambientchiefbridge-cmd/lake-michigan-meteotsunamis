"""Optional public-image retrieval for the additional Holland onset comparison."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from study.cohort import read

from .shoreline import CACHE, H
from .shoreline_data import photo, write


def starts():
    t = {
        r["start"]
        for r in read("direction_events.csv")
        if r["port"] == "Holland" and r["start"] >= "2024"
    }
    t.update(
        r["start"]
        for r in read("shoreline_crossings.csv")
        if r["port"] == "Holland"
        and r["rule"] == "v09"
        and r["sample"] == "issue"
        and r["start"] >= "2024"
    )
    return sorted(t)


def requests():
    # Include all hours, even in darkness. 04:00 UTC may be the previous local day.
    return sorted(
        {
            datetime.fromisoformat(t).replace(minute=0) + k * H
            for t in starts()
            for k in range(-3, 5)
        }
    )


def collect():
    CACHE.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(photo, requests()))
        frames = [datetime.fromisoformat(r["utc"]) for r in rows if r["status"] == 200]
        rows.extend(pool.map(lambda t: photo(t, "timex"), frames))
    write("episode_camera.csv", rows)


if __name__ == "__main__":
    collect()
