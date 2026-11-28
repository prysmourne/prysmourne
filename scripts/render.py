import calendar
from datetime import timedelta
from html import escape
from math import cos, pi, sin
from pathlib import Path

from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.ttLib import TTFont
from metrics import load

assets = Path("assets")
font = TTFont("scripts/fonts/BarlowCondensed-Bold.woff")
glyphs, cmap, upm = font.getGlyphSet(), font.getBestCmap(), font["head"].unitsPerEm
black, white, muted = "#090909", "#f4f4f4", "#b0b0b0"
start, end, counts, star_total, repos, langs = load()
language_text = ", ".join(f"{name} {pct:g}%" for name, pct, _ in langs)
period = start.strftime("%b %Y").upper() + " — " + end.strftime("%b %Y").upper()


def display(x, y, value, size, fill=white):
    pen = SVGPathPen(glyphs)
    cursor = 0
    from fontTools.pens.transformPen import TransformPen

    for c in value:
        glyph = glyphs[cmap.get(ord(c), ".notdef")]
        glyph.draw(TransformPen(pen, (1, 0, 0, 1, cursor, 0)))
        cursor += glyph.width
    return f'<path fill="{fill}" transform="translate({x} {y}) scale({size / upm:.5f} {-size / upm:.5f})" d="{pen.getCommands()}"/>'


def txt(x, y, value, size=14, fill=muted, anchor="start", mono=True, weight=400):
    family = "Menlo, Consolas, monospace" if mono else "Arial, Helvetica, sans-serif"
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{escape(str(value))}</text>'


def box(x, y, w, h, color):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{color}"/>'


def star(x, y, r, fill=white):
    points = []
    for i in range(10):
        a = pi * i / 5 - pi / 2
        radius = r * (0.45 if i % 2 else 1)
        points.append(f"{x + radius * cos(a):.2f},{y + radius * sin(a):.2f}")
    return f'<polygon points="{" ".join(points)}" fill="{fill}"/>'


def svg(name, w, h, title, content, bg=black):
    (assets / f"{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img"><title>{escape(title)}</title>\n'
        + box(0, 0, w, h, bg)
        + "\n"
        + "\n".join(content)
        + "\n</svg>\n"
    )


commit_total = sum(counts)

levels = ["#252525", "#515151", "#808080", "#b6b6b6", "#fafafa"]


def heatmap_row(week0, weeks, x, y, step_x, step_y, side, mobile):
    out = []
    for col in range(weeks):
        week = week0 + col
        monday = start + timedelta(weeks=week)
        if col == 0 or (monday.day <= 7 and col >= 2 and col < weeks - 1):
            out.append(
                txt(
                    round(x + col * step_x, 2),
                    y - 8,
                    calendar.month_abbr[monday.month].upper(),
                    11 if mobile else 12,
                )
            )
        for day in range(7):
            n = week * 7 + day
            if n >= len(counts):
                continue
            v = counts[n]
            idx = min(v, 4)
            out.append(box(x + col * step_x, y + day * step_y, side, side, levels[idx]))
    for day, mark in [(0, "M"), (2, "W"), (4, "F")]:
        out.append(
            txt(
                x - 9,
                y + day * step_y + side - 1,
                mark,
                10 if mobile else 12,
                anchor="end",
            )
        )
    return out


for mobile in (False, True):
    w = 400 if mobile else 800
    name = "activity-compact" if mobile else "activity"
    x = 16 if mobile else 24
    p = [display(x, 33 if mobile else 47, "COMMIT HISTORY", 29 if mobile else 43)]
    p += [
        txt(
            w - x,
            32 if mobile else 44,
            f"{commit_total:,} commits",
            14 if mobile else 20,
            white,
            "end",
        )
    ]
    if mobile:
        p += heatmap_row(0, 26, 34, 66, 13.48, 9, 7.7, True)
        p += heatmap_row(26, 26, 34, 155, 13.48, 9, 7.7, True)
        foot, divide, stats_top, stats_end = 239, 253, 279, 363
    else:
        p += heatmap_row(0, 52, 45, 85, 14.06, 12, 10.8, False)
        foot, divide, stats_top, stats_end = 196, 213, 249, 346
    p.append(txt(x, foot, period, 11 if mobile else 13))
    cell = 8 if mobile else 10
    legend_end = w - x
    p.append(txt(legend_end, foot, "4+", 11 if mobile else 13, anchor="end"))
    legend_x = legend_end - (18 if mobile else 22) - 5 * (cell + 3)
    p.append(txt(legend_x - 6, foot, "0", 11 if mobile else 13, anchor="end"))
    for i, col in enumerate(levels):
        p.append(box(legend_x + i * (cell + 3), foot - cell + 1, cell, cell, col))
    p.append(box(x, divide, w - 2 * x, 1, "#636363"))
    split = 128 if mobile else 250
    right = split + (15 if mobile else 29)
    p.append(
        box(
            split,
            divide + 15 if mobile else divide + 22,
            1,
            stats_end - divide - (30 if mobile else 46),
            "#424242",
        )
    )
    size = 18 if mobile else 24
    p.extend(
        [
            display(x, stats_top, "STARS EARNED", size),
            display(right, stats_top, "MOST USED LANGUAGES", size),
        ]
    )
    p += [
        star(
            x + (10 if mobile else 16),
            stats_top + (29 if mobile else 46),
            10 if mobile else 16,
        ),
        display(
            x + (26 if mobile else 40),
            stats_top + (43 if mobile else 66),
            str(star_total),
            47 if mobile else 77,
        ),
    ]
    full = w - x - right
    prev = 0
    bar_y = stats_top + (12 if mobile else 17)
    for _, pct, col in langs:
        block = full * pct / 100
        if block > 0:
            p.append(
                box(
                    right + prev,
                    bar_y,
                    max(
                        0.1,
                        block - min(2, block / 5)
                        if prev + block < full - 0.01
                        else block,
                    ),
                    11 if mobile else 17,
                    col,
                )
            )
        prev += block
    for i, (lang, pct, col) in enumerate(langs):
        pos = right + ((i % 2) * full / 2 if mobile else i * full / 4)
        line_y = bar_y + (29 + 19 * (i // 2) if mobile else 44)
        p.append(box(pos, line_y - 7, 6 if mobile else 8, 6 if mobile else 8, col))
        p.append(
            txt(
                round(pos + (10 if mobile else 12), 2),
                line_y,
                f"{lang} {pct:g}%",
                12 if mobile else 14.5,
                white,
                mono=False,
            )
        )
    svg(
        name,
        w,
        stats_end,
        f"{commit_total} commits in public project default branches over 52 weeks. {star_total} stars earned. Most used languages: {language_text}.",
        p,
    )

# These adjacent images form a single white strip with independent Telegram link.
svg(
    "repositories",
    560,
    50,
    "Popular repositories",
    [display(24, 35, "POPULAR REPOSITORIES", 32, black)],
    "#eeeeee",
)
arrow = '<path d="M0 12 12 0M1 0h11v11" stroke="currentColor" stroke-width="2" fill="none"/>'
svg(
    "telegram",
    240,
    50,
    "Telegram @prysmourne",
    [
        txt(194, 33, "Telegram", 22, black, "end", False, 600),
        f'<g transform="translate(204 19)" color="{black}">{arrow}</g>',
    ],
    "#eeeeee",
)
svg(
    "repositories-compact",
    280,
    40,
    "Popular repositories",
    [display(16, 28, "POPULAR REPOSITORIES", 24, black)],
    "#eeeeee",
)
svg(
    "telegram-compact",
    120,
    40,
    "Telegram @prysmourne",
    [
        txt(87, 25, "Telegram", 15, black, "end", False, 600),
        f'<g transform="translate(95 15) scale(.8)" color="{black}">{arrow}</g>',
    ],
    "#eeeeee",
)


def repo_alt(name, lang, stars, desc):
    return (
        f"{name}{' (pinned)' if name == 'ZET' else ''} · {lang} · {stars} stars. {desc}"
    )


for rank, (name, lang, stars, desc) in enumerate(repos, 1):
    for mobile in (False, True):
        w, h = (400, 72) if mobile else (800, 88)
        x = 16 if mobile else 24
        title_y = 30 if mobile else 39
        p = [display(x, title_y, name, 29 if mobile else 36)]
        if name == "ZET":
            pos = 61 if mobile else 81
            p += [
                f'<path d="M4 0h7l-1 5 3 3H2l3-3zM7.5 8v5" fill="none" stroke="#bdbdbd" stroke-width="1.4" stroke-linejoin="round" transform="translate({pos} {title_y - 15})"/>'
            ]
        limit = 43 if mobile else 63
        summary = desc if len(desc) <= limit else desc[: limit - 1].rstrip() + "…"
        p.append(
            txt(
                x,
                54 if mobile else 65,
                summary,
                12.9 if mobile else 18,
                "#bebebe",
                mono=False,
            )
        )
        sx = w - x - (45 if mobile else 59)
        p += [
            star(sx, title_y - (6 if mobile else 9), 7 if mobile else 10),
            txt(
                sx + 11 if mobile else sx + 17,
                title_y,
                stars,
                16 if mobile else 20,
                white,
            ),
        ]
        p += [
            txt(
                w - x,
                54 if mobile else 65,
                lang,
                12.5 if mobile else 15,
                "#bbbbbb",
                "end",
            )
        ]
        p += [box(x, h - 1, w - 2 * x, 1, "#3a3a3a")]
        svg(
            f"repo-{rank}" + ("-compact" if mobile else ""),
            w,
            h,
            repo_alt(name, lang, stars, desc),
            p,
        )


def picture(asset, alt, href=None, width=100):
    pic = f'<picture><source media="(max-width: 560px)" srcset="./assets/{asset}-compact.svg"><img src="./assets/{asset}.svg" width="{width}%" align="top" alt="{escape(alt, quote=True)}"></picture>'
    return f'<a href="{href}">{pic}</a>' if href else pic


alt = f"Commit history: {commit_total} commits by prysmourne on default branches of public original projects, {start} to {end}. Stars earned: {star_total}. Most used languages by code size: {language_text}."
items = [
    '<img src="./assets/prysmourne.gif" alt="prysmourne" align="top" width="100%">',
    picture("activity", alt),
    picture("repositories", "Popular repositories", width=70)
    + picture("telegram", "Telegram @prysmourne", "https://t.me/prysmourne", width=30),
]
for rank, (name, lang, stars, desc) in enumerate(repos, 1):
    items.append(
        picture(
            f"repo-{rank}",
            repo_alt(name, lang, stars, desc),
            f"https://github.com/prysmourne/{name}",
        )
    )
Path("README.md").write_text("<div>\n" + "<br>\n".join(items) + "\n</div>\n")
print(
    f"{start} to {end}: {commit_total} public project commits, {star_total} stars. {language_text}."
)
