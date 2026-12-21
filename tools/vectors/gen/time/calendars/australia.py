# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The Australia calendars, one case per market: the name, isWeekend for each weekday, and every holiday that falls on a
weekday from 1 January 1901 to 30 December 2199, the whole range QuantLib's holidayList can walk (it steps past
Date::maxDate() when its range ends on 31 December 2199, a documented divergence). The market is QuantLib's
Australia::Market integer. tests/NanoQL.Tests/Vectors/Time/Calendars/AustraliaVectorTests.cs reads it. The dates
QuantLib's master changes since 1.44 (#3133), which nanoql takes ahead of the pin, are listed as the case's skip input
and left out of the holidays, those where QuantLib 1.44 answers otherwise; the reader leaves them out of nanoql's list
too."""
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
MARKETS = [("Settlement", 0), ("ASX", 1)]


def added_holidays():
    """The settlement calendar's holidays QuantLib's master adds (#3133): the Monday after a Sunday April 25th up to
    2010, April 26th, 2011, April 27th, 2026, April 26th, 2027, and September 7th, 2007."""
    mondays = [ql.Date(26, ql.April, y) for y in range(1901, 2011)]
    return [d for d in mondays if d.weekday() == ql.Monday] + [
        ql.Date(7, ql.September, 2007), ql.Date(26, ql.April, 2011), ql.Date(27, ql.April, 2026),
        ql.Date(26, ql.April, 2027)]


def skipped(market, c):
    """The dates QuantLib's master changes: added_holidays(), in the settlement calendar alone."""
    if market != int(ql.Australia.Settlement):
        return []
    return [d for d in added_holidays() if c.isBusinessDay(d)]


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for name, market in MARKETS:
        c = ql.Australia(market) if market is not None else ql.Australia()
        weekends = False
        skip = sorted(set(d.serialNumber() for d in skipped(market, c)))
        holidays = [d for d in c.holidayList(FROM, TO, weekends) if d.serialNumber() not in set(skip)]
        out.append({"name": "Australia" + ("." + name if name else ""),
                    "inputs": {"settings": st, "market": market, "from": v.enc(FROM), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "includeWeekEnds": weekends,
                               "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/australia.hpp", cases)
