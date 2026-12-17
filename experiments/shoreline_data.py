"""Optional network refresh and extraction. Raw reports and imagery stay local."""

import csv
import gzip
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from hashlib import sha256
from time import sleep

import requests
from PIL import Image

from study.cohort import read

from .shoreline import CACHE, SITES, camera_times, inputs, root, utc


def fetch(name, url, photo=False):
    path = CACHE / name
    for i in range(3):
        if path.exists():
            break
        try:
            resp = requests.get(url, timeout=60)
            if photo and resp.status_code == 404:
                return {"file": name, "url": url, "status": 404, "sha256": ""}
            resp.raise_for_status()
            assert resp.content.startswith(
                (b"\xff\xd8",) if photo else (b"VALID", b"\x1f\x8b")
            )
            path.write_bytes(resp.content)
        except (requests.RequestException, AssertionError):
            if i == 2:
                raise
            sleep(2**i)
    if photo:
        with Image.open(path) as im:
            im.verify()
    return {
        "file": name,
        "url": url,
        "status": 200,
        "sha256": sha256(path.read_bytes()).hexdigest(),
    }


def write(name, rows):
    with (root / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def photo(t, kind="snap"):
    f = f"{t:%Y%m%dT%H%M%S}Z.holland.c1.{kind}.jpg"
    url = (
        f"https://coastalimaging.erdc.dren.mil/holland/Raw/Obliques/c1/{t:%Y_%m_%d}/{f}"
    )
    return dict(utc=utc(t), **fetch(f, url, True))


def pictures(messages, controls):
    times = camera_times(messages, controls)
    print(len(times), "potential camera hours", flush=True)
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(photo, sorted(times)))
    write("shoreline_camera.csv", rows)
    print(sum(row["status"] == 200 for row in rows), "frames")
    maxima(rows)


def maxima(rows):
    with ThreadPoolExecutor(3) as pool:
        frames = [
            datetime.fromisoformat(row["utc"])
            for row in rows
            if str(row["status"]) == "200"
        ]
        write(
            "shoreline_bright.csv", list(pool.map(lambda t: photo(t, "bright"), frames))
        )


COUNTIES = {"Ludington": ["MASON"], "Holland": ["OTTAWA", "ALLEGAN"]}
LOC = {"Ludington": (43.9474, -86.4415), "Holland": (42.7733, -86.2128)}
TERM = re.compile(
    r"\b(?:surf|rip curr\w*|beach\w*|lakeshore|lake shore|coastal|seiche\w*|(?:meteo)?tsunami\w*|inundat\w*|overwash\w*|overtop\w*|surge\w*|pier[s]?|breakwater\w*|wave[s]?|water level\w*|shoreline\w*|swimmer\w*|drown\w*|rapid water|run[- ]?up|undertow)\b",
    re.IGNORECASE,
)


def archives():
    pinned = read("shoreline_sources.csv")
    files = [(r["file"], r["url"]) for r in pinned]
    with ThreadPoolExecutor(3) as pool:
        rows = list(pool.map(lambda z: fetch(*z), files))
    for r, pin in zip(rows, pinned, strict=True):
        if r["sha256"] != pin["sha256"]:
            raise ValueError(f"Source has changed. Review before replacing {r['file']}")
    return rows


def local(port, county, lat, lon, name):
    a, b = LOC[port]
    if (
        any(q in county.upper().split() for q in COUNTIES[port])
        or port.upper() in name.upper()
    ):
        return True
    return bool(
        lat
        and lon
        and ((float(lat) - a) * 111) ** 2 + ((float(lon) - b) * 80) ** 2 <= 15**2
    )


def ncei_time(r, which):
    stamp = r[which + "_YEARMONTH"] + r[which + "_DAY"].zfill(2)
    hm = int(r[which + "_TIME"])
    offset = {"EST": 5, "CST": 6, "EST-5": 5, "CST-6": 6}[r["CZ_TIMEZONE"]]
    return datetime.strptime(stamp, "%Y%m%d") + timedelta(
        hours=offset + hm // 100, minutes=hm % 100
    )


def reports(files):
    rows = []
    for file in files:
        f = file["file"]
        ncei = f.startswith("Storm")
        if not (ncei or f.startswith("GRR")):
            continue
        stream = gzip.open if ncei else open
        latest = ""
        count = 0
        with stream(
            CACHE / f, "rt", encoding="utf-8-sig", errors="replace", newline=""
        ) as src:
            for j, r in enumerate(csv.DictReader(src), 1):
                if ncei:
                    if r["STATE"].upper() not in ("MICHIGAN", "LAKE MICHIGAN"):
                        continue
                    name = (
                        r["BEGIN_LOCATION"]
                        + " "
                        + r["END_LOCATION"]
                        + " "
                        + r["CZ_NAME"]
                    )
                    kind = r["EVENT_TYPE"]
                    lat, lon, area = r["BEGIN_LAT"], r["BEGIN_LON"], r["CZ_NAME"]
                    text = r["EVENT_NARRATIVE"]
                    key = r["EVENT_ID"]
                    first = ncei_time(r, "BEGIN")
                    last = ncei_time(r, "END")
                else:
                    name, kind = r["CITY"], r["TYPETEXT"]
                    lat, lon, area = r["LAT"], r["LON"], r["COUNTY"]
                    text = r["REMARK"]
                    key = str(j)
                    first = last = datetime.strptime(r["VALID"], "%Y%m%d%H%M")
                count += 1
                latest = max(latest, utc(first))
                if not TERM.search(kind + " " + text) and not re.search(
                    r"\b(?:high water|strong current\w*|water (?:rose|rising|reced\w*)|lake level\w*|swept|swells?|rogue|swash|flooded beach|water (?:on|over) the)\b",
                    text,
                    re.IGNORECASE,
                ):
                    continue
                for port in SITES:
                    if local(port, area, lat, lon, name + " " + text):
                        rows.append(
                            {
                                "port": port,
                                "file": f,
                                "key": key,
                                "kind": kind,
                                "begin": utc(first),
                                "end": utc(last),
                                "area": area,
                                "place": name.strip(),
                                "detail": text,
                            }
                        )
        file.update(scanned=count, latest=latest)
    return rows


def observations(messages, controls, files):
    # A common ten-minute grid. Retain only endpoints needed for the comparisons.
    out = []
    for port, site in SITES.items():
        windows = set()
        for (p, rule), cases in messages.items():
            if p != port:
                continue
            for w in cases:
                if w.issue.year < 2022:
                    continue
                windows.add(w)
                match = controls.get((port, rule, w))
                if match:
                    windows.add(match)
        needed = {
            w.begin + timedelta(minutes=k * 10)
            for w in windows
            for k in range(-6, w.hours * 6)
        }
        obs = {}
        for file in files:
            name = file["file"]
            if not name.startswith(site):
                continue
            with gzip.open(CACHE / name, "rt") as f:
                col = next(f).split().index("WVHT")
                next(f)
                for line in f:
                    a = line.split()
                    if not a:
                        continue
                    t = datetime(*map(int, a[:5]))
                    if t not in needed or a[col] in ("MM", "99.00", "99.0"):
                        continue
                    cm = round(100 * float(a[col]))
                    assert 0 <= cm < 9900 and obs.get(t, cm) == cm
                    obs[t] = cm
        out.extend(
            {"port": port, "utc": utc(t), "wvht_cm": cm}
            for t, cm in sorted(obs.items())
        )
    return out


def extract(messages, controls):
    files = archives()
    events = reports(files)
    write("shoreline_sources.csv", files)
    # Only locators and standardized fields are replicated. Read narratives at source.
    write(
        "shoreline_reports.csv",
        [
            {k: r[k] for k in ("port", "file", "key", "kind", "begin", "end")}
            for r in events
        ],
    )
    write("shoreline_waves.csv", observations(messages, controls, files))
    return events


def details():
    times = [datetime(2024, 6, 25, h) for h in (11, 12, 13)] + [
        datetime(2026, 4, 28, h) for h in range(11, 21)
    ]
    write(
        "shoreline_detail.csv", [photo(t, k) for t in times for k in ("timex", "var")]
    )


if __name__ == "__main__":
    CACHE.mkdir(parents=True, exist_ok=True)
    messages, controls, _, _ = inputs()
    extract(messages, controls)
    pictures(messages, controls)
    details()
