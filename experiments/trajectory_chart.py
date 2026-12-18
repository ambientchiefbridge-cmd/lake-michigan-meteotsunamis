"""Show the predeclared first-message check in both periods."""

from pathlib import Path

from study.cohort import read

OUT = Path(__file__).with_name("trajectory-first.svg")


def render():
    ink, gray, teal, gold = "#152f48", "#486278", "#006c65", "#994501"
    doc = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="940" height="508" viewBox="0 0 940 508" role="img">',
        "<title>Qualifying late starts after first airport alerts versus matched dates</title>",
        "<desc>Late starts were more frequent after first alerts in both the recent replay and the earlier archive.</desc>",
        '<rect width="940" height="508" fill="white"/><g font-family="Arial,sans-serif">',
    ]

    def text(x, y, s, size=16, weight=400, color=ink, align="start"):
        doc.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" text-anchor="{align}">{s}</text>'
        )

    def line(x1, y1, x2, y2, c, width=1):
        doc.append(
            f'<path d="M{x1} {y1} L{x2} {y2}" fill="none" stroke="{c}" stroke-width="{width}"/>'
        )

    text(
        30, 39, "How often did a new swing begin 90 minutes to 6 hours later?", 25, 700
    )
    text(
        30,
        69,
        "First airport alerts with no on-time start, matched by harbor, clock time and recent gauge motion",
        17,
        400,
        gray,
    )
    text(30, 110, "Data delay", 15, 700, gray)
    text(176, 110, "Matched days", 15, 700, gold)
    text(502, 110, "After alert", 15, 700, teal)
    text(808, 110, "Starts / alerts", 15, 700, gray, "middle")
    for i in range(0, 16, 5):
        x = 180 + 32 * i
        line(x, 124, x, 400, "#d7e0e7")
        text(x, 423, f"{i}%", 15, 400, gray, "middle")
    for i, (name, source) in enumerate(
        [
            ("2022–26   ·   Nine harbors", "trajectory_first.csv"),
            ("2000–09   ·   Four harbors", "trajectory_archive_first.csv"),
        ]
    ):
        group = [
            r
            for r in read(source)
            if r["site"] == r["sample"] == "all" and r["match"] == "tight"
        ]
        assert len(group) == 2
        y = 147 + i * 141
        text(30, y, name, 17, 700)
        for j, r in enumerate(group):
            cy = y + 37 + 49 * j
            a, b = [float(r[k]) * 100 for k in ("control_rate", "observed_rate")]
            xa, xb = [round(180 + v * 32, 2) for v in (a, b)]
            text(30, cy + 5, r["delay"] + " min", 16, 400, gray)
            line(xa, cy, xb, cy, "#afc9cb", 4)
            doc.append(
                f'<rect x="{xa - 6:.2f}" y="{cy - 6}" width="12" height="12" fill="{gold}"/>'
            )
            doc.append(f'<circle cx="{xb}" cy="{cy}" r="7" fill="{teal}"/>')
            text(xa - 14, cy + 6, f"{a:.2f}%", 16, 700, gold, "end")
            text(xb + 15, cy + 6, f"{b:.2f}%", 16, 700, teal)
            text(
                808,
                cy + 6,
                f"{r['observed_late']} / {r['matched']}",
                17,
                700,
                ink,
                "middle",
            )
    line(30, 440, 910, 440, "#c9d6dd")
    text(
        30,
        463,
        "The comparison uses the first addition after a six-hour gap. Prior peak motion must match within 2 cm.",
        15,
        400,
        gray,
    )
    text(
        30,
        487,
        "Both delays replay overlapping cases. A later gauge swing can have a different cause from the original alert.",
        15,
        400,
        gray,
    )
    doc.append("</g></svg>")
    return "\n".join(doc) + "\n"


if __name__ == "__main__":
    OUT.write_text(render(), encoding="utf-8", newline="\n")
