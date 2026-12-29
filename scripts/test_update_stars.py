"""python scripts/test_update_stars.py"""
from datetime import date, timedelta

import starfield
from bands import streak
from starfield import months, window
from update_stars import counts


def reply(days):
    return {"data": {"user": {"contributionsCollection": {"contributionCalendar": {"weeks": [
        {"contributionDays": days[i:i + 7]} for i in range(0, len(days), 7)]}}}}}


def refuses(r):
    try:
        counts(r)
    except ValueError:
        return True


year = [{"date": str(date(2026, 1, 1) + timedelta(i)), "contributionCount": i} for i in range(370)]
assert counts(reply(year)) == (date(2026, 1, 5), list(range(4, 370)))         # keeps the newest 366, oldest first
assert counts(reply(year[::-1])) == counts(reply(year))   # whatever order they arrive in
assert refuses(reply(year[:365]))                         # too short
assert refuses(reply(year[:200] + year[201:]))            # a missing day
assert refuses({"errors": [{"message": "Bad credentials"}]})
assert streak([0, 1, 2, 0, 3]) == 2 and streak([0]) == 0
assert months(date(2026, 2, 3))[:3] == [(2026, 2), (2026, 1), (2025, 12)] and months(date(2026, 2, 3))[-1] == (2025, 3)
assert min(window({date(2026, 1, 1) + timedelta(i): 0 for i in range(366)})) == date(2026, 2, 1)
starfield.files = lambda *_: None  # the page only, no pictures
page = starfield.draw("me", {date(2026, 1, 1) + timedelta(i): i for i in range(34)})  # up to 3 February
assert page.count("<img") == 12 * 32 and 'from=2026-02-03&amp;to=2026-02-03" title="3 February 2026: 33 contributions"' in page
assert page.count("https://raw.githubusercontent.com/me/me/main/assets/calendar") == 2 * 12 * 32
assert "1 January 2026: no contributions" in page and "2 January 2026: 1 contribution\"" in page and "4 February" not in page
print("ok")
