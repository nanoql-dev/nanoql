# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The Poland calendars, one case per market: the name, isWeekend for each weekday, and every holiday that falls on a
weekday from 1 January 1901 to 30 December 2199, the whole range QuantLib's holidayList can walk (it steps past
Date::maxDate() when its range ends on 31 December 2199, a documented divergence). The market is QuantLib's
Poland::Market integer. tests/NanoQL.Tests/Vectors/Time/Calendars/PolandVectorTests.cs reads it. The dates QuantLib's
master changes since 1.44 (#3035), which nanoql takes ahead of the pin, are listed as the case's skip input and left
out of the holidays, those where QuantLib 1.44 answers otherwise; the reader leaves them out of nanoql's list too."""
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
MARKETS = [("Settlement", 0), ("WSE", 1)]


def added_holidays():
    """The settlement calendar's holidays QuantLib's master adds (#3035): Christmas Eve from 2025."""
    return [ql.Date(24, ql.December, y) for y in range(2025, 2200)]


def skipped(market, c):
    """The dates QuantLib's master changes: added_holidays(), in the settlement calendar alone (the exchange's closes
    Christmas Eve every year already)."""
    if market != int(ql.Poland.Settlement):
        return []
    return [d for d in added_holidays() if c.isBusinessDay(d)]


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for name, market in MARKETS:
        c = ql.Poland(market) if market is not None else ql.Poland()
        start = FROM
        weekends = False
        skip = sorted(set(d.serialNumber() for d in skipped(market, c)))
        holidays = [d for d in c.holidayList(start, TO, weekends) if d.serialNumber() not in set(skip)]
        out.append({"name": "Poland" + ("." + name if name else ""),
                    "inputs": {"settings": st, "market": market, "from": v.enc(start), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "includeWeekEnds": weekends,
                               "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/poland.hpp", cases)
