import datetime as dt
import random

import numpy as np

from . import features as feat
from . import radar
from .cohort import read
from .radar import dates, key


def chosen():
    allrows = read("hourly.csv")
    quiet = [q["utc"] for q in allrows if q["active"] == q["event"] == "0"]
    rng = random.Random(89266)
    sub = set(rng.sample(quiet, 1500))
    events = [q["utc"] for q in allrows if q["event"] == "1"]
    active = [q["utc"] for q in allrows if q["active"] == "1" and q["event"] == "0"]
    rng.shuffle(active)
    times = events + active + sorted(sub)
    return times


def strong(a):
    iy, ix = np.where(a >= 14)
    x = (-90 + 0.01 * ix - feat.LON) * feat.kmLon
    y = (46 - 0.01 * iy - feat.LAT) * 111.2
    return round(
        float(((abs(y) <= 100) & (x >= -210) & (x <= -20)).sum())
        * 1.112
        * 0.01
        * feat.kmLon,
        2,
    )


def get(t):
    f = radar.frames / (key(t) + ".npz")
    if not f.exists():
        radar.retrieve(t)
    return f


def one(t, offline=False):
    times = dates(t)

    rec = dict(
        utc=t,
        status="missing",
        area="",
        aim="",
        match="",
        km="",
        speed="",
        heading="",
        projected="",
    )
    for s in times[::-1]:
        path = radar.frames / (key(s) + ".npz") if offline else get(s)
        if not path.exists():
            return rec
        with np.load(path) as f:
            gt = str(f["gentime"])
            if gt and dt.datetime.fromisoformat(gt).replace(
                tzinfo=None
            ) > dt.datetime.fromisoformat(t):
                rec["status"] = "late"
                return rec
            if s == times[-1]:
                rec["area"] = strong(f["grid"])
                if rec["area"] < 100:
                    return dict(rec, status="ok", aim=0, match=0)
    m = feat.motion(t)
    assert m["radar"] == "ok" and rec["area"] == m["echo_area"]
    return dict(
        rec,
        status="ok",
        aim=int(m["radar_aim"]),
        match=int(m["radar_aim"] and (m["echo_match20_km"] or 0) >= 10),
        km=m["echo_match20_km"],
        speed=m["radar_speed"],
        heading=m["radar_heading"],
        projected=m["projected_area"],
    )
