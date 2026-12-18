"""Plot the first warning lost by the held-year timing correction."""

from pathlib import Path

import numpy as np

from study.cohort import read

from . import evolution as ev
from . import lake, nowcast, response_data
from . import nowcast_lake as water
from .response import key

OUT = Path(__file__).with_name("nowcast-window.svg")


def rolling(levels):
    return np.ptp(np.lib.stride_tricks.sliding_window_view(levels, 6), axis=1)


def example():
    row = next(
        r
        for r in read("nowcast_horizon.csv")
        if r["mode"] == "held_motion" and r["delay"] == "10" and int(r["original_lead"])
    )
    port, _, issue = key(row)
    assert (port, issue) == ("Calumet Harbor", "2022-07-11 02:30")
    tr, grid, _, tick = next(nowcast.groups([nowcast.cases()[key(row)]]))
    profile = ev.fields(grid, tick, tr, ev.Mesh(lake.lake("base")))[0][3]
    with np.load(water.BANK) as z:
        table = z[tr["speed_ms"] + "_" + tr["north_deg"]]
    t = int(row["eta"])
    a, b, c = water.curve(
        table,
        port,
        np.stack([profile] * 3),
        [int(row["original_eta"]), t, t - 30],
        issue,
    )[:, 0]
    np.testing.assert_allclose(b[5:], c[:10])
    start = (5 * tick + 35) // 6
    gauge = response_data.levels(port, 2022, 5)[start : start + 20]
    measured = rolling(gauge) * 100
    corrected = rolling(np.r_[b, c[-5:]])
    assert round(measured[:10].max(), 1) == float(row["observed_cm"])
    assert round(corrected[:10].max(), 5) == float(row["modeled_cm"])
    assert round(corrected[10:].max(), 5) == float(row["later_modeled_cm"])
    return measured, rolling(a), corrected


def render():
    obs, original, revised = example()
    ink, teal, rust, blue = "#17354c", "#08766b", "#bd4527", "#2458bc"
    out = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="920" height="592" viewBox="0 0 920 592" role="img">',
        "<title>Calumet Harbor, July 11, 2022. A 41-minute shift erased 54 minutes of notice.</title>",
        "<desc>The gauge recorded a 40.7 cm range. The original response crossed the modeled threshold inside the warning window. With the correction it first crossed at 102 minutes, outside that window.</desc>",
        '<rect width="920" height="592" fill="#ffffff"/>',
        '<g font-family="Arial, sans-serif" fill="#17354c">',
    ]

    def label(x, y, s, size=15, weight=400, anchor="start", color=ink):
        out.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{color}">{s}</text>'
        )

    def line(x1, y1, x2, y2, col, dash="none"):
        out.append(
            f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{col}" stroke-width="1.5" stroke-dasharray="{dash}"/>'
        )

    def series(values, base, factor, color):
        pts = [
            (90 + 52 * i, round(base - factor * float(v), 1))
            for i, v in enumerate(values)
        ]
        coords = " ".join(f"{x},{y}" for x, y in pts)
        out.append(
            f'<polyline points="{coords}" stroke="{color}" stroke-width="3" fill="none"/>'
        )
        for x, y in pts:
            out.append(f'<circle cx="{x}" cy="{y}" r="4.2" fill="{color}"/>')

    label(32, 38, "A timing correction erased 54 minutes of notice in replay", 26, 700)
    label(
        32,
        66,
        "Calumet Harbor   /   11 July 2022   /   Simulated issue at 02:30 UTC   /   10-minute reporting delay",
        16,
    )
    label(90, 105, "Observed half-hour range (cm)", 17, 700, color=teal)
    label(482, 105, "Scored", 15, 700, "middle")
    label(728, 105, "Later windows", 15, 700, "middle")
    label(90, 330, "Modeled range (cm)", 17, 700)
    label(330, 330, "Original timing", 16, 700, color=blue)
    label(505, 330, "Corrected timing", 16, 700, color=rust)
    for base, factor, levels, threshold in [
        (270, 3, [0, 15, 30, 45], 30),
        (500, 300, [0, 0.15, 0.3, 0.45], 0.16234),
    ]:
        out.append(
            f'<rect x="90" y="{base - 150}" width="520" height="150" fill="#f0f6f9"/><rect x="610" y="{base - 150}" width="260" height="150" fill="#fff4e3"/>'
        )
        for level in levels:
            y = int(base - level * factor)
            label(76, y + 5, str(level), 14, 400, "end")
            line(90, y, 870, y, "#cfdae0")
        line(610, base - 150, 610, base, ink, "5 4")
        y = round(base - factor * threshold, 2)
        line(90, y, 870, y, ink, "5 4")
        label(860, y - 7, "30 cm" if threshold == 30 else "0.16234", 14, 700, "end")
    series(obs, 270, 3, teal)
    series(original, 500, 300, blue)
    series(revised, 500, 300, rust)
    for i in range(0, 16, 2):
        label(90 + 52 * i, 525, str(30 + i * 6), 15, 700 if i == 10 else 400, "middle")
    label(
        480,
        554,
        "Minutes from issue to start of each 30-minute window",
        16,
        700,
        "middle",
    )
    label(
        480,
        578,
        "Dark lines mark the threshold in each panel and the 90-minute cutoff.",
        14,
        400,
        "middle",
    )
    out.append("</g></svg>")
    return "\n".join(out) + "\n"


if __name__ == "__main__":
    OUT.write_text(render(), encoding="utf-8", newline="\n")
