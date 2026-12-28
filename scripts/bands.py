"""Draws the page's lettering as SVG, wide and phone versions: the name with the stack, and the statistics.

    python scripts/bands.py        # the intro; the statistics are drawn by update_stars.py

Letters are outlines (glyphs.json), because GitHub loads no fonts. Every word here is repeated in the README's alt text.
"""
import base64
import json
import re
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
FONT = json.loads((HERE / "glyphs.json").read_text(encoding="utf-8"))
ADV, CAP = FONT["advance"] / 1000, FONT["cap"] / 1000
PAGE, CREAM, EMBER, TEXT = "#0d1117", "#ffedcf", "#ff9a3c", "#c3b5a6"
WIDE, PHONE = 1000, 480
INTRO, STATS = {WIDE: 430, PHONE: 480}, {WIDE: 410, PHONE: 480}  # band heights; the sky slices are cut to these
LABEL, CELL = 10, 2.9  # the star calendar: per cent of the width for a month's name and for each of its 31 days
ROW = {WIDE: 42, PHONE: 40}  # height of a month
STACK = [("java", "Java"), ("spring", "Spring Boot"), ("csharp", "C#"), ("dotnetcore", "ASP.NET Core"), ("nodejs", "Node.js"),
         ("nextjs", "Next.js"), ("typescript", "TypeScript"), ("react", "React"), ("microsoftsqlserver", "SQL Server"), ("redis", "Redis")]


def width(s, size, track=0):
    return len(s) * size * (ADV + track) - size * track


def text(s, x, y, size, fill=TEXT, weight=400, anchor=0, track=0):
    """One line with its baseline at y. anchor 0 starts at x, .5 centres on it, 1 ends at it."""
    x, k, d = x - width(s, size, track) * anchor, size / 1000, []
    for i, ch in enumerate(s):
        left = x + i * size * (ADV + track)
        for op, *v in FONT[str(weight)][ch]:
            d.append(op + " ".join(f"{(left if j % 2 == 0 else y) + n * k:.1f}" for j, n in enumerate(v)))
    return f'<path fill="{fill}" d="{"".join(d)}"/>'


def sky(name, w, h):
    """The night sky behind a band: a slice of one picture that runs from the black hole down to the sleeping cat."""
    file = HERE / "galaxy" / f"sky-{name}{'' if w == WIDE else '-phone'}.webp"
    with Image.open(file) as im:
        if im.size != (w, h):
            raise ValueError(f"{file.name} is {im.size}, the band is {w}x{h}")
    return file.read_bytes()


def svg(name, w, h, body):
    file = f"{name}{'' if w == WIDE else '-phone'}"
    (ASSETS / f"{file}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}"><rect width="{w}" height="{h}" fill="{PAGE}"/>'
        f'<image width="{w}" height="{h}" href="data:image/webp;base64,{base64.b64encode(sky(name, w, h)).decode()}"/>{body}</svg>\n', encoding="utf-8", newline="\n")


def logo(slug, x, y, size):
    s = (ASSETS / "stack" / f"{slug}.svg").read_text(encoding="utf-8")
    return re.sub(r'^<svg fill="[^"]*"', f'<svg fill="{EMBER}" x="{x}" y="{y}" width="{size}" height="{size}"', s.strip())


def intro(w):
    if w == WIDE:
        m, h, size, base, role, line = 56, INTRO[w], 136, 150, 28, 216
        cols, icon, label, row, first = 5, 38, 16, 70, 288
    else:
        m, h, size, base, role, line = 24, INTRO[w], 74, 86, 23, 132
        cols, icon, label, row, first = 2, 40, 20, 54, 186
    body = text("KAZUTO", w / 2, base, size, CREAM, 300, anchor=.5, track=.34) + text("Backend / AI Developer", w / 2, line, role, TEXT, anchor=.5)
    need = [icon + 8 + max(width(t, label) for _, t in STACK[c::cols]) for c in range(cols)]  # each column as wide as its longest name
    gap = (w - 2 * m - sum(need)) / (cols - 1)
    for i, (slug, title) in enumerate(STACK):
        x, y = m + sum(need[:i % cols]) + i % cols * gap, first + i // cols * row
        body += logo(slug, round(x - icon * .07), y, icon) + text(title, x + icon + 8, y + icon / 2 + label * CAP / 2, label, CREAM)
    svg("intro", w, h, body)


def streak(counts):
    best = run = 0
    for n in counts:
        run = run + 1 if n else 0
        best = max(best, run)
    return best


def sample(x, y, count, scale=1):
    """One day-star, in the calendar and in the key above it."""
    if not count:
        return f'<circle cx="{x}" cy="{y}" r="1.5" fill="#b58a6b"/>'
    k = min(count, 20) ** .5
    return f'<circle cx="{x}" cy="{y}" r="{(3 + 1.7 * k) * scale:.1f}" fill="{EMBER}" opacity=".22"/><circle cx="{x}" cy="{y}" r="{(1.2 + .62 * k) * scale:.1f}" fill="#fff0d8"/>'


def stats(counts, w):
    """The heading above the star calendar. counts: the days the calendar shows, oldest first."""
    m, small, num, head = (56, 18, 92, 40) if w == WIDE else (24, 18, 62, 32)
    figures = [(sum(counts), "contributions", "in 12 months"), (sum(n > 0 for n in counts), "active days", f"out of {len(counts)}"),
               (streak(counts), "days in a row", "longest streak"), (max(counts), "in one day", "busiest day")]
    cols = 4 if w == WIDE else 2
    step, body = (w - 2 * m) / cols, text("Contributions", m, 56 if w == WIDE else 42, head, CREAM, 700)
    for i, (n, a, b) in enumerate(figures):
        x, y = m + i % cols * step, (168 if w == WIDE else 118) + i // cols * 134
        body += text(str(n), x - num * .05, y, num, CREAM, 700, track=-.03) + text(a, x, y + 36, small + 2, CREAM) + text(b, x, y + 60, small, TEXT)
    y += 60 + (54 if w == WIDE else 46)
    body += text("Each star is one day. Point at it to see the date and the count." if w == WIDE else "Each star is one day. Tap to open.", m, y, small + (2 if w == WIDE else 0), CREAM)
    y += 36
    x = m + 8
    for n, label in ((0, "0"), (1, "1"), (3, "3"), (8, "8"), (20, "20+")):
        body += sample(x, y - small * .33, n) + text(label, x + 18, y, small)
        x += 18 + width(label, small) + 28
    body += text("contributions", x - 14, y, small)
    for d in (1, 5, 10, 15, 20, 25, 30):  # over the calendar's columns
        body += text(str(d), w * (LABEL + (d - .5) * CELL) / 100, STATS[w] - 10, 15, TEXT, anchor=.5)
    svg("stats", w, STATS[w], body)


if __name__ == "__main__":
    for w in (WIDE, PHONE):
        intro(w)
