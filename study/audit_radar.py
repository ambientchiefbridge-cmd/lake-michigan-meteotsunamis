"""Optional detailed radar replay with no network calls. Extract Radar-inputs.zip under data/ first."""

import hashlib
import sys

from . import fetch
from .cohort import read, root

if __name__ == "__main__":
    for r in read("radar_manifest.csv"):
        f = (root if r["input"] == "depth" else root / "radar") / (r["input"] + ".npz")
        assert hashlib.sha256(f.read_bytes()).hexdigest() == r["sha256_local"], f

    rows = (
        read("weather.csv")
        + read("earlier_weather.csv")
        + read("earlier_quiet_cases.csv")
    )
    if "--all" not in sys.argv:
        events = {
            q["utc"]
            for q in read("hourly.csv") + read("earlier_hours.csv")
            if q["event"] == "1"
        }
        rows = [q for j, q in enumerate(rows) if q["utc"] in events or j % 100 == 0]
    for q in rows:
        a = fetch.one(q["utc"], offline=True)
        for k, v in a.items():
            if k in ["utc", "status"] or v is None or v == "":
                assert ("" if v is None else str(v)) == q[k], (q, k, v)
            else:
                assert abs(float(q[k]) - float(v)) < 1e-5, (q, k, v)
    print("Verified", len(rows), "radar classifications offline.")
