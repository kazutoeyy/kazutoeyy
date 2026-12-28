"""Redraws the statistics, the star calendar and the stars around the sleeping cat from the contribution calendar on my profile.

Private work counts only while "Private contributions" is switched on in the profile's contribution settings; GitHub then adds the numbers, never the repo names.

    GITHUB_TOKEN=$(gh auth token) python scripts/update_stars.py

Nothing in assets/ changes unless the whole rebuild succeeds.
"""
import html
import json
import os
import re
import tempfile
import urllib.request
from datetime import date, timedelta
from pathlib import Path

LOGIN, DAYS = "kazutoeyy", 366
ROOT = Path(__file__).resolve().parent.parent
QUERY = "query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"


def fetch():
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", body, {
        "Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json", "User-Agent": "update-stars"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def counts(reply):
    """The first of the last 366 days, and their counts, oldest first. Refuses gaps, so a star can never stand for the wrong day."""
    if reply.get("errors"):
        raise ValueError(f"GitHub refused the query: {reply['errors']}")
    weeks = reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days = sorted((date.fromisoformat(d["date"]), d["contributionCount"]) for w in weeks for d in w["contributionDays"])[-DAYS:]
    if len(days) != DAYS or days[-1][0] - days[0][0] != timedelta(DAYS - 1):
        raise ValueError(f"expected {DAYS} consecutive days, got {len(days)}")
    return days[0][0], [n for _, n in days]


def main():
    from PIL import Image
    import bands
    import starfield
    from day_stars import build
    first, n = counts(fetch())
    with tempfile.TemporaryDirectory(dir=ROOT / "assets") as tmp:  # same disk, so the replace below is atomic
        new, poster = Path(tmp, "sleep.webp"), Path(tmp, "sleep-poster.webp")
        build(ROOT / "scripts/galaxy/plates.webp", ROOT / "scripts/galaxy/stars.json", n, new, poster)
        with Image.open(new) as im, Image.open(poster) as still:
            if im.size != (1000, 400) or still.size != im.size or im.n_frames < 2 or new.stat().st_size > 900_000:
                raise ValueError(f"bad result: {im.size}, {im.n_frames} frames, {new.stat().st_size} bytes")
        for f in (new, poster):
            os.replace(f, ROOT / "assets" / f.name)
    shown = starfield.window({first + timedelta(i): c for i, c in enumerate(n)})
    calendar = starfield.draw(LOGIN, shown)
    for w in (bands.WIDE, bands.PHONE):
        bands.stats(list(shown.values()), w)
    done = list(shown.values())
    alt = f"Contributions in 12 months: {sum(done)} on {sum(c > 0 for c in done)} active days, longest streak {bands.streak(done)} days, busiest day {max(done)}. A calendar follows, one star per day."
    page = (ROOT / "README.md").read_text(encoding="utf-8")
    for pattern, new in ((r'(src="assets/stats\.svg" alt=")[^"]*()', html.escape(alt)), (r"(<!-- calendar -->).*(<!-- /calendar -->)", calendar)):
        page, hits = re.subn(pattern, lambda m: m[1] + new + m[2], page)
        if hits != 1:
            raise ValueError(f"README.md has lost its place for {pattern}")
    (ROOT / "README.md").write_text(page, encoding="utf-8", newline="\n")
    print(f"{sum(c > 0 for c in done)} active days, {sum(done)} contributions")


if __name__ == "__main__":
    main()
