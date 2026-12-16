"""Draw the similarity of the groups over time as two line charts.

The script reads results/similarity_series.csv (pairs of fund groups)
and results/control_similarity.csv (pairs with a control group) and
writes two SVG images to figures/, in the style of heatmap.py:

- similarity_time_en.svg: the average cosine and partial cosine of the
  six pairs of fund groups;
- control_time_en.svg: the average partial cosine of each kind of
  pair: two fund groups, a fund group and a control group, two control
  groups.

Each line is the moving average of the last WINDOW quarters, so that
the trend is not hidden by the changes from one quarter to the next.
The values of every quarter stay in results/.
"""

import csv
from datetime import date
from pathlib import Path

from find_funds import CONTROL
from style import (
    ACCENT, FONT, GRID, HEIGHT, INK, MUTED, SIGNATURE, SURFACE, WIDTH, text,
)

SERIES = Path("results/similarity_series.csv")
CONTROL_SERIES = Path("results/control_similarity.csv")
FIGURES = Path("figures")
WINDOW = 4

# Pairs in each quarter: 6 between the 4 fund groups, 12 between a fund
# group and a control group, 3 between the control groups.
PAIRS = {"fund": 6, "mixed": 12, "control": 3}

# Categorical slots 1 to 3, checked for contrast and color blindness on
# SURFACE. Each kind of pair keeps its color in every figure; the raw
# cosine, shown only as a reference, is neutral gray.
COLORS = {"fund": "#3987e5", "mixed": "#d95926", "control": "#199e70"}
REFERENCE = MUTED

# Plot area and value scale, the same in both figures.
LEFT, RIGHT, TOP, BOTTOM = 150, 830, 540, 1070
Y_MAX = 0.7


def read_rows(path):
    """Return the rows of a results file as a list of dictionaries."""
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def pair_kind(row):
    """Return "fund", "mixed" or "control": how many of the two groups
    of the row are control groups (none, one, two)."""
    controls = (row["group_a"] in CONTROL) + (row["group_b"] in CONTROL)
    return ("fund", "mixed", "control")[controls]


def average_by_period(rows, measure, kind):
    """Return the periods and the average of measure over the pairs of
    kind in each of them, both sorted by period.

    Every period must have the number of pairs given in PAIRS: a
    missing or repeated pair would change the average, so it stops the
    function.
    """
    values = {}
    for row in rows:
        if pair_kind(row) == kind:
            values.setdefault(row["period"], []).append(float(row[measure]))
    periods = sorted(values)
    for period in periods:
        if len(values[period]) != PAIRS[kind]:
            raise ValueError(
                f"{period}: {len(values[period])} pairs of kind {kind}, "
                f"{PAIRS[kind]} expected"
            )
    return periods, [sum(values[p]) / len(values[p]) for p in periods]


def moving_average(values, window=WINDOW):
    """Return the average of each run of window consecutive values.

    The result has window - 1 values fewer than values: its first value
    is the average of the first window values. Fewer values than window
    stop the function.
    """
    if len(values) < window:
        raise ValueError(f"{len(values)} values, at least {window} needed")
    return [
        sum(values[i - window + 1:i + 1]) / window
        for i in range(window - 1, len(values))
    ]


def year_fraction(period):
    """Return the date of period as a number of years, for the x axis:
    for example 2014-03-31 gives 2014.25 and 2026-06-30 gives 2026.5."""
    day = date.fromisoformat(period)
    return day.year + day.month / 12


def scale(value, low, high, start, end):
    """Map value from the interval [low, high] to [start, end]: the
    straight line through (low, start) and (high, end)."""
    return start + (value - low) / (high - low) * (end - start)


def spread(positions, gap):
    """Return the positions moved apart by at least gap, in the same
    order, so that labels at the end of the lines do not overlap."""
    order = sorted(range(len(positions)), key=lambda i: positions[i])
    moved = list(positions)
    for previous, current in zip(order, order[1:]):
        moved[current] = max(moved[current], moved[previous] + gap)
    return moved


def chart(title, subtitle, lines, notes):
    """Return the SVG text of one line chart.

    lines is a list of (name, label, color, periods, values): name goes
    in the legend, label next to the last value of the line.
    """
    first = year_fraction(lines[0][3][0])
    last = year_fraction(lines[0][3][-1])

    def x(period):
        return scale(year_fraction(period), first, last, LEFT, RIGHT)

    def y(value):
        return scale(value, 0, Y_MAX, BOTTOM, TOP)

    margin = 70
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" '
        f'height="{HEIGHT}" viewBox="0 0 {WIDTH} {HEIGHT}" '
        f'font-family="{FONT}">',
        '<defs><pattern id="grid" width="40" height="40" '
        'patternUnits="userSpaceOnUse"><path d="M 40 0 L 0 0 0 40" '
        f'fill="none" stroke="{GRID}" stroke-width="1"/></pattern></defs>',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="{SURFACE}"/>',
        f'<rect width="{WIDTH}" height="{HEIGHT}" fill="url(#grid)"/>',
        f'<rect x="{margin}" y="62" width="10" height="10" '
        f'fill="{ACCENT}"/>',
        text(margin + 22, 73, "QUANT OVERLAP / SEC 13F / 2013–2026", 24,
             ACCENT),
        text(margin, 160, title[0], 54, bold=True),
        text(margin, 225, title[1], 54, bold=True),
        text(margin, 290, subtitle[0], 28),
        text(margin, 330, subtitle[1], 28),
    ]

    # Legend: a short line of each color and its name, one per row.
    for i, (name, _, color, _, _) in enumerate(lines):
        ly = 390 + i * 40
        parts.append(
            f'<line x1="{margin}" y1="{ly - 9}" x2="{margin + 36}" '
            f'y2="{ly - 9}" stroke="{color}" stroke-width="6" '
            'stroke-linecap="round"/>'
        )
        parts.append(text(margin + 52, ly, name, 26))

    # Plot area: a plain surface, horizontal lines every 0.1, years below.
    parts.append(
        f'<rect x="{LEFT}" y="{TOP - 20}" width="{RIGHT - LEFT}" '
        f'height="{BOTTOM - TOP + 20}" fill="{SURFACE}"/>'
    )
    for step in range(round(Y_MAX * 10) + 1):
        value = step / 10
        parts.append(
            f'<line x1="{LEFT}" y1="{y(value)}" x2="{RIGHT}" y2="{y(value)}" '
            f'stroke="{"#3a4452" if step == 0 else "#222a35"}" '
            'stroke-width="2"/>'
        )
        parts.append(text(LEFT - 18, y(value) + 8, f"{value:.1f}", 24, MUTED,
                          anchor="end"))
    for year in range(int(first) + 1, int(last) + 1, 2):
        xx = scale(year, first, last, LEFT, RIGHT)
        parts.append(
            f'<line x1="{xx}" y1="{BOTTOM}" x2="{xx}" y2="{BOTTOM + 10}" '
            f'stroke="#3a4452" stroke-width="2"/>'
        )
        parts.append(text(xx, BOTTOM + 42, year, 24, MUTED, anchor="middle"))

    # The lines, then a dot on the last value with a ring of the surface.
    for _, _, color, periods, values in lines:
        points = " ".join(
            f"{x(p):.1f},{y(v):.1f}" for p, v in zip(periods, values)
        )
        parts.append(
            f'<polyline points="{points}" fill="none" stroke="{color}" '
            'stroke-width="5" stroke-linejoin="round" '
            'stroke-linecap="round"/>'
        )
        parts.append(
            f'<circle cx="{x(periods[-1]):.1f}" cy="{y(values[-1]):.1f}" '
            f'r="9" fill="{color}" stroke="{SURFACE}" stroke-width="3"/>'
        )

    # Labels at the end of the lines: the last value and a short name.
    ends = spread([y(line[4][-1]) for line in lines], 62)
    for (_, label, _, _, values), ly in zip(lines, ends):
        parts.append(text(RIGHT + 24, ly + 4, f"{values[-1]:.2f}", 34,
                          bold=True))
        parts.append(text(RIGHT + 24, ly + 32, label, 22, MUTED))

    for i, note in enumerate(notes):
        parts.append(text(margin, BOTTOM + 95 + i * 34, note, 24, MUTED))
    parts.append(text(WIDTH - margin, HEIGHT - 40, SIGNATURE, 26, INK,
                      anchor="end"))
    parts.append("</svg>")
    return "\n".join(parts)


def smoothed(rows, measure, kind):
    """Return the periods and the moving average of the average of
    measure over the pairs of kind."""
    periods, values = average_by_period(rows, measure, kind)
    return periods[WINDOW - 1:], moving_average(values)


SOURCE = [
    "Source: SEC Form 13F, Jun 2013 – Sep 2026. ETFs excluded.",
    "Market: holdings of Vanguard. Each point: average of the",
    "last 4 quarters. Quarterly values: results/ in the repository.",
]


if __name__ == "__main__":
    funds = read_rows(SERIES)
    mixed = read_rows(CONTROL_SERIES)

    figure_1 = chart(
        ["Are the quant funds", "becoming more alike?"],
        ["Average of the 6 pairs of AQR, D. E. Shaw,",
         "Renaissance Technologies and Two Sigma"],
        [
            ("Cosine similarity", "cosine", REFERENCE,
             *smoothed(funds, "cosine", "fund")),
            ("Market removed (partial cosine)", "market removed",
             COLORS["fund"], *smoothed(funds, "partial_cosine", "fund")),
        ],
        SOURCE,
    )
    figure_2 = chart(
        ["Is it only", "the quants?"],
        ["Similarity with the market removed",
         "(partial cosine), average by kind of pair"],
        [
            ("Quant – quant (6 pairs)", "quant–quant", COLORS["fund"],
             *smoothed(funds, "partial_cosine", "fund")),
            ("Quant – multi-manager (12 pairs)", "quant–multi",
             COLORS["mixed"], *smoothed(mixed, "partial_cosine", "mixed")),
            ("Multi-manager – multi-manager (3)", "multi–multi",
             COLORS["control"], *smoothed(mixed, "partial_cosine", "control")),
        ],
        ["Multi-managers: Balyasny, Citadel, Millennium."] + SOURCE,
    )

    FIGURES.mkdir(exist_ok=True)
    for name, figure in (("similarity_time_en", figure_1),
                         ("control_time_en", figure_2)):
        path = FIGURES / f"{name}.svg"
        path.write_text(figure, encoding="utf-8")
        print(f"Saved {path}")
