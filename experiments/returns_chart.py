"""Two observed traces illustrating the opposite-shore decision at 10 min delay."""

from pathlib import Path

import numpy as np

from study.cohort import read
from study.swings import candidates

from . import response_data, upstream
from .response import key
from .trajectory_labels import block
from .upstream_watches import minute


def render():
    w, h = 1000, 610
    ink, gray, teal, orange = "#112f44", "#486071", "#006e67", "#a43e16"
    doc = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">',
        "<title>Two decisions using prior motion across the lake</title>",
        "<desc>Milwaukee activity kept a 69-minute warning for Holland. A quiet Holland gauge allowed cancellation five hours before a Milwaukee swing.</desc>",
        '<rect width="100%" height="100%" fill="white"/><g font-family="Arial,sans-serif">',
    ]

    def label(x, y, words, size=15, color=ink, weight=400, anchor="start"):
        doc.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{words}</text>'
        )

    def line(x, y, x2, y2, color, width=1):
        doc.append(
            f'<path d="M{x} {y} L{x2} {y2}" stroke="{color}" stroke-width="{width}"/>'
        )

    label(35, 37, "What the opposite shore could tell us at issue time", 26, ink, 700)
    label(
        35,
        63,
        "Ten-minute reporting delay. Each line shows water level in cm relative to that gauge’s last available reading.",
        16,
        gray,
    )
    for x, c, l in (
        (36, teal, "Opposite gauge, available"),
        (295, ink, "Target gauge, observed later"),
        (589, orange, "First qualifying drop"),
    ):
        line(x, 91, x + 25, 91, c, 4)
        label(x + 34, 96, l)
    doc.append('<rect x="825" y="82" width="22" height="16" fill="#d8eaf7"/>')
    label(856, 96, "On-time window")
    for j, (prefix, issue, port, lag) in enumerate(
        [
            ("returns", "2022-09-20 14:45", "Holland", 69),
            ("returns_folds", "2019-10-05 21:30", "Milwaukee", 300),
        ]
    ):
        r = next(
            r
            for r in read(
                prefix + "_veto_messages.csv" if j == 0 else prefix + "_messages.csv"
            )
            if r["port"] == port and r["issue"] == issue and r["delay"] == "10"
        )
        _, y, m = block(key(r))
        t = minute(issue) - upstream.origin(y, m)
        i = t // 6
        site = response_data.levels(port, y, m)
        opposite = response_data.levels(r["opposite"], y, m)
        a, b, change, _ = next(c for c in candidates(site) if c[0] * 6 - t == lag)
        top = 160 + 228 * j

        def x(offset):
            return 358 + offset * 1.65

        def z(cm, top=top):
            return top + 50 - 2.5 * cm

        decision = "Keep" if r["timed_RCS"] == "1" else "Cancel"
        label(35, top - 32, f"{port}   /   {issue} UTC", 18, ink, 700)
        label(
            965,
            top - 32,
            f"{decision}    ·    {r['opposite']} range {r['timed_opposite_cm']} cm",
            17,
            teal if j == 0 else orange,
            700,
            "end",
        )
        doc.append(
            f'<rect x="{x(30)}" y="{top}" width="99" height="140" fill="#d8eaf7"/>'
        )
        for cm in (-30, -20, -10, 0, 10, 20):
            line(47, z(cm), 952, z(cm), "#aabfcd" if cm == 0 else "#e2eaef")
            label(39, z(cm) + 5, str(cm), 13, gray, anchor="end")
        line(358, top, 358, top + 140, gray, 1.5)
        for k in range(-3, 7):
            label(
                x(k * 60),
                top + 158,
                "Issue" if k == 0 else f"{k:+d} h",
                14,
                gray,
                anchor="middle",
            )
        for v, indices, c, width in [
            (opposite, range(i - 31, i), teal, 2.8),
            (site, range(i + int(t % 6 > 0), i + 61), ink, 2.25),
            (site, range(a, b + 1), orange, 4.5),
        ]:
            assert np.isfinite(v[indices]).all()
            pts = " ".join(
                f"{x(k * 6 - t):.2f},{z(100 * (v[k] - v[i - 1])):.2f}" for k in indices
            )
            doc.append(
                f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="{width}" stroke-linejoin="round"/>'
            )
        label(
            x(lag),
            top - 7,
            f"+{lag} min   /   {100 * change:.1f} cm",
            15,
            orange,
            700,
            "middle",
        )
    label(
        35,
        588,
        "Blue spans +30 to under +90 minutes. The Milwaukee drop started outside that window.",
        16,
        gray,
    )
    doc.append("</g></svg>")
    return "\n".join(doc) + "\n"


if __name__ == "__main__":
    Path(__file__).with_name("returns-cases.svg").write_text(
        render(), encoding="utf-8", newline="\n"
    )
