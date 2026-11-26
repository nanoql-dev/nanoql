# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The Thailand calendar, one case: the name, isWeekend for each weekday, and every holiday that falls on a weekday from
1 January 1901 to 30 December 2199, the whole range QuantLib's holidayList can walk (it steps past Date::maxDate()
when its range ends on 31 December 2199, a documented divergence).
tests/NanoQL.Tests/Vectors/Time/Calendars/ThailandVectorTests.cs reads it. The dates QuantLib's master changes since
1.44 (#3038), which nanoql takes ahead of the pin, are listed as the case's skip input and left out of the holidays,
those where QuantLib 1.44 answers otherwise; the reader leaves them out of nanoql's list too."""
import os
import sys

_dir = os.path.dirname(os.path.abspath(__file__))
while not os.path.isfile(os.path.join(_dir, "vectors.py")):
    _dir = os.path.dirname(_dir)
sys.path.insert(0, _dir)

import QuantLib as ql  # noqa: E402

import vectors as v  # noqa: E402

FROM, TO = ql.Date(1, ql.January, 1901), ql.Date(30, ql.December, 2199)
WEEKDAYS = [ql.Sunday, ql.Monday, ql.Tuesday, ql.Wednesday, ql.Thursday, ql.Friday, ql.Saturday]
MARKETS = [(None, None)]


ADDED = [(2, ql.June, 2025), (11, ql.August, 2025), (2, ql.January, 2026), (3, ql.March, 2026), (1, ql.June, 2026),
         (29, ql.July, 2026), (16, ql.October, 2026), (22, ql.February, 2027), (20, ql.May, 2027), (19, ql.July, 2027)]


def added_holidays():
    """The holidays QuantLib's master adds (#3038): 2025's two additional special holidays, and the 2026 and 2027
    data."""
    return [ql.Date(d, m, y) for d, m, y in ADDED]


def skipped(market, c):
    """The dates QuantLib's master changes: added_holidays()."""
    return [d for d in added_holidays() if c.isBusinessDay(d)]


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for name, market in MARKETS:
        c = ql.Thailand(market) if market is not None else ql.Thailand()
        start = FROM
        weekends = False
        skip = sorted(set(d.serialNumber() for d in skipped(market, c)))
        holidays = [d for d in c.holidayList(start, TO, weekends) if d.serialNumber() not in set(skip)]
        out.append({"name": "Thailand" + ("." + name if name else ""),
                    "inputs": {"settings": st, "market": market, "from": v.enc(start), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "includeWeekEnds": weekends,
                               "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/thailand.hpp", cases)
