"""Public IEM N0R grids. Retain native byte values and source hashes for a regional window."""

import datetime as dt
import hashlib
import io
import threading
import time
from pathlib import Path

import numpy as np
import requests
from PIL import Image

root = Path(__file__).resolve().parents[1] / "data"
frames = root / "radar"


def dates(t):
    end = dt.datetime.fromisoformat(t) - dt.timedelta(minutes=6)
    end = end.replace(minute=end.minute - end.minute % 5)
    return [end - dt.timedelta(minutes=m) for m in (40, 20, 0)]


def key(t):
    return t.strftime("%Y%m%d%H%M")


def url(t):
    return t.strftime(
        "https://mesonet.agron.iastate.edu/archive/data/%Y/%m/%d/GIS/uscomp/n0r_%Y%m%d%H%M.png"
    )


thread = threading.local()


def retrieve(t, directory=frames, top=400):
    name = key(t)
    u = url(t)
    f = directory / (name + ".npz")
    if not f.exists():
        directory.mkdir(exist_ok=True, parents=True)
        if not hasattr(thread, "s"):
            thread.s = requests.Session()
        for j in range(3):
            try:
                time.sleep(0.12)
                r = thread.s.get(u, timeout=26)
                r.raise_for_status()
                im = Image.open(io.BytesIO(r.content))
                assert im.size == (6000, 2600) and im.mode == "P", (im.size, im.mode)
                # Default NW center is (-90,46), or (-90,45) for Holland.
                vals = np.array(im.crop((3600, top, 4100, top + 400)))
                assert vals.max() <= 21
                np.savez_compressed(
                    f,
                    grid=vals,
                    sha=hashlib.sha256(r.content).hexdigest(),
                    gentime=str(im.info.get("gentime", "")),
                )
                break
            except Exception as e:
                if j == 2 or ("404" in str(e)):
                    print(name, repr(e)[:120], flush=True)
                    return [name, "unavailable", "", "", "", u]
                time.sleep(2**j)
    with np.load(f) as a:
        return [
            name,
            str(a["sha"]),
            str(a["gentime"]),
            np.count_nonzero(a["grid"]),
            int(a["grid"].max()),
            u,
        ]
