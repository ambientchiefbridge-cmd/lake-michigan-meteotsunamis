"""Plot the effect of adding simultaneous gauges in the recent replay."""

from pathlib import Path

from study.cohort import read


def render():
    data = {}
    for group in ("", "decay_"):
        for r in read("wavefield_" + group + "verification.csv"):
            if (
                r["period"] == "2022-2026"
                and r["sample"] == "all"
                and r.get("scope", "all") == "all"
                and r["model"] == "network"
            ):
                data[group, r["window"], r["delay"]] = [
                    float(r[c]) for c in ("low", "gain_vs_local", "high")
                ]
    ink, grey, teal, violet = "#132f49", "#485f74", "#006b62", "#6949a2"
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="990" height="530" viewBox="0 0 990 530" role="img">',
        "<title>Forecast improvement from adding remote gauges</title>",
        "<desc>For forecasts starting 30 to 90 minutes ahead the benefit was positive. After three hours, unit weights increased error and the fitted remote contribution was zero.</desc>",
        '<rect width="100%" height="100%" fill="white"/><g font-family="Arial,sans-serif">',
    ]

    def label(x, y, s, size=15, c=ink, b=400, align="start"):
        svg.append(
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{c}" font-weight="{b}" text-anchor="{align}">{s}</text>'
        )

    def line(x, y, u, v, c, width=1):
        svg.append(
            f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{c}" stroke-width="{width}"/>'
        )

    def x(v):
        return round(645 + v * 177, 2)

    label(29, 36, "Other gauges help most in the first forecast window", 26, ink, 700)
    label(
        29,
        64,
        "Change in mean squared error for signed 30-minute water-level changes, 2022–26 (cm²)",
        17,
        grey,
    )
    for a, color, name in (
        (34, teal, "Fixed weights"),
        (208, violet, "Fitted weights"),
    ):
        line(a, 92, a + 22, 92, color, 4)
        label(a + 32, 97, name, 16, color, 700)
    label(29, 137, "Start ahead", 15, grey, 700)
    label(155, 137, "Delay", 15, grey, 700)
    label(381, 137, "Larger error", 15, grey, 700, "middle")
    label(765, 137, "Smaller error", 15, grey, 700, "middle")
    for tick in (-2, -1.5, -1, -0.5, 0, 0.5, 1):
        line(
            x(tick),
            149,
            x(tick),
            433,
            "#8497a7" if not tick else "#dae4eb",
            2 if not tick else 1,
        )
        label(x(tick), 455, f"{tick:g}", 14, grey, 400, "middle")
    for i, window in enumerate(("30-90", "90-180", "180-360")):
        top = 149 + 96 * i
        line(28, top, 959, top, "#c9d7df")
        label(29, top + 51, window.replace("-", "–") + " min", 16, ink, 700)
        for j, d in enumerate(("10", "20")):
            y = top + 25 + 46 * j
            label(158, y + 5, d + " m", 15, grey)
            for g, c, off in (("", teal, -9), ("decay_", violet, 9)):
                lo, v, hi = data[g, window, d]
                a = y + off
                line(x(lo), a, x(hi), a, c, 2.5)
                svg.append(f'<circle cx="{x(v)}" cy="{a}" r="5" fill="{c}"/>')
                label(955, a + 5, f"{v:+.2f}" if v else "0.00", 15, c, 700, "end")
    label(
        29,
        489,
        "Each point compares all gauges with the local gauge under the same weighting method.",
        16,
        ink,
    )
    label(
        29,
        512,
        "Lines show 95% intervals from month blocks. Fitted remote weight reaches zero after three hours.",
        15,
        grey,
    )
    return "\n".join(svg + ["</g></svg>", ""])


if __name__ == "__main__":
    Path(__file__).with_name("wavefield-skill.svg").write_text(
        render(), encoding="utf-8", newline="\n"
    )
