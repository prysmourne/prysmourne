from html import escape
from pathlib import Path

from metrics import language_shares

START = "<!-- languages:start -->"
END = "<!-- languages:end -->"


def update_languages(shares):
    readme = Path("README.md")
    before, rest = readme.read_text().split(START)
    _, after = rest.split(END)
    # The SVG is decorative. The values below it are also available as text.
    offset = 0
    segments = []
    for index, (_, tenths) in enumerate(shares):
        segments.append(
            f'  <rect class="tone-{index}" x="{offset}" width="{tenths}" height="4"/>'
        )
        offset += tenths
    bar = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="300" height="4" viewBox="0 0 1000 4" preserveAspectRatio="none">',
        "  <style>",
        "    .tone-0{fill:#393939}.tone-1{fill:#747474}.tone-2{fill:#999}.tone-3{fill:#bdbdbd}",
        "    @media(prefers-color-scheme:dark){.tone-0{fill:#c5c5c5}.tone-1{fill:#8e8e8e}.tone-2{fill:#666}.tone-3{fill:#484848}}",
        "  </style>",
        *segments,
        "</svg>",
    ]
    Path("assets/languages.svg").write_text("\n".join(bar) + "\n")
    block = ""
    if shares:
        legend = " · ".join(
            f"{escape(name)} {tenths / 10:g}%" for name, tenths in shares
        )
        block = f'<img src="./assets/languages.svg" width="300" height="4" alt=""><br>\n<sub>{legend}</sub>\n'
    readme.write_text(f"{before}{START}\n{block}{END}{after}")


if __name__ == "__main__":
    update_languages(language_shares())
