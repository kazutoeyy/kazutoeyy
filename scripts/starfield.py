"""The star calendar: a row per month, a star per day. Every day is its own <img>, so GitHub shows a tooltip with the date and the count.

All days share one file: calendar.svg holds the whole sky with its stars, and calendar.svg#r2c7 shows only the third month's eighth day.
The month names are a second file, because a view is stretched to the proportions of its file.
"""
import base64
import html
import io
from datetime import date, timedelta

from PIL import Image

import bands


def months(last):
    """The twelve calendar months up to last, newest first, as (year, month)."""
    n = last.year * 12 + last.month - 1
    return [((n - i) // 12, (n - i) % 12 + 1) for i in range(12)]


def window(counts):
    """The days the calendar shows: from the first of the oldest month to today."""
    start = date(*months(max(counts))[-1], 1)
    return {d: n for d, n in counts.items() if d >= start}


def draw(login, counts):
    """counts: {date: contributions}. Writes assets/calendar*.svg and returns the calendar's HTML."""
    profile, shown = f"https://github.com/{login}", [date(y, m, 1) for y, m in months(max(counts))]
    grid = []  # per month: its first day, its total, and 31 days, None where there is none
    for start in shown:
        days = [start + timedelta(i) for i in range(31)]
        days = [d if d.month == start.month and d in counts else None for d in days]
        grid.append((start, sum(counts[d] for d in days if d), days))
    for w in (bands.WIDE, bands.PHONE):
        files(grid, counts, w)

    # The full address: a relative one goes through a redirect, and Firefox would follow it again for each of the 384 tiles.
    assets = f"https://raw.githubusercontent.com/{login}/{login}/main/assets"

    def tile(url, words, file, view, width):
        words = html.escape(words)
        title = f' title="{words}"' if words else ""  # the tooltip; it also names the link for screen readers
        return (f'<a href="{html.escape(url)}"{title}><picture><source media="(max-width: 600px)" srcset="{assets}/{file}-phone.svg#{view}">'
                f'<img align="top" width="{width}%" src="{assets}/{file}.svg#{view}" alt=""></picture></a>')

    rows = []
    for r, (start, total, days) in enumerate(grid):
        last = max((d for d in days if d), default=start)
        row = tile(f"{profile}?tab=overview&from={start}&to={last}", f"{start:%B %Y}: {total} contribution{'' if total == 1 else 's'}", "calendar-labels", f"r{r}", bands.LABEL)
        for c, d in enumerate(days):
            url, words = profile, ""
            if d:
                url, words = f"{profile}?tab=overview&from={d}&to={d}", f"{d.day} {d:%B %Y}: {counts[d] or 'no'} contribution{'' if counts[d] == 1 else 's'}"
            row += tile(url, words, "calendar", f"r{r}c{c}", bands.CELL)
        rows.append(row)
    return "<br>".join(rows)


def files(grid, counts, w):
    phone = w == bands.PHONE
    h, left, cell = bands.ROW[w], w * bands.LABEL / 100, w * bands.CELL / 100
    names, stars, views = "", "", ""
    for r, (start, total, days) in enumerate(grid):
        size, y = 14, r * h + h / 2
        names += bands.text(f"{start:%b}" if phone else f"{start:%b %Y}", left - 8, y - 1, size, bands.CREAM, anchor=1)
        names += bands.text(str(total), left - 8, y + 14, size, bands.EMBER, 700, anchor=1)
        for c, d in enumerate(days):
            views += f'<view id="r{r}c{c}" viewBox="{left + c * cell:.2f} {r * h} {cell:.2f} {h}"/>'
            if d:
                stars += bands.sample(round(left + (c + .5) * cell, 2), y, counts[d], .8 if phone else 1)
    tall = h * len(grid)
    sky, strip = bands.sky("calendar", w, tall), io.BytesIO()
    cut = int(left) + 2  # the names need only the left edge of the sky
    Image.open(io.BytesIO(sky)).convert("RGB").crop((0, 0, cut, tall)).save(strip, "WEBP", quality=92, method=6)
    for file, width, view, body, wide, data in (("calendar", cell, views, stars, w, sky), ("calendar-labels", left, "".join(f'<view id="r{r}" viewBox="0 {r * h} {left:.2f} {h}"/>' for r in range(len(grid))), names, cut, strip.getvalue())):
        (bands.ASSETS / f"{file}{'-phone' if phone else ''}.svg").write_text(
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.2f}" height="{h}" viewBox="0 0 {width:.2f} {h}">{view}'
            f'<rect width="{wide}" height="{tall}" fill="{bands.PAGE}"/><image width="{wide}" height="{tall}" href="data:image/webp;base64,{base64.b64encode(data).decode()}"/>{body}</svg>\n', encoding="utf-8", newline="\n")
