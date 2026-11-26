# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The China calendars, one case per market: the name, isWeekend for each weekday, and every holiday that falls on a
weekday from 1 January 1901 to 30 December 2199, the whole range QuantLib's holidayList can walk (it steps past
Date::maxDate() when its range ends on 31 December 2199, a documented divergence). The interbank market's list holds
its weekend days too (includeWeekEnds = true), so its working weekends, weekend days that are business days, are read
by their absence. The market is QuantLib's China::Market integer.
tests/NanoQL.Tests/Vectors/Time/Calendars/ChinaVectorTests.cs reads it. The dates QuantLib's master changes since
1.44 (#3047), which nanoql takes ahead of the pin, are listed as the case's skip input and left out of the holidays,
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
MARKETS = [("SSE", 0), ("IB", 1)]


HOLIDAYS_2027 = [(5, ql.February), (8, ql.February), (9, ql.February), (10, ql.February), (11, ql.February),
                 (12, ql.February), (5, ql.April), (3, ql.May), (4, ql.May), (5, ql.May), (9, ql.June),
                 (15, ql.September), (1, ql.October), (4, ql.October), (5, ql.October), (6, ql.October),
                 (7, ql.October)]
WORKING_WEEKENDS_2027 = [(31, ql.January), (14, ql.February), (8, ql.May), (26, ql.September), (9, ql.October)]


def skipped(market, c):
    """The dates QuantLib's master changes (#3047): the 2027 holidays, both markets; and the interbank market's 2027
    working weekends, which its case's list holds as weekend holidays."""
    out = [d for d in (ql.Date(d, m, 2027) for d, m in HOLIDAYS_2027) if c.isBusinessDay(d)]
    if market == int(ql.China.IB):
        out += [d for d in (ql.Date(d, m, 2027) for d, m in WORKING_WEEKENDS_2027) if c.isHoliday(d)]
    return out


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for name, market in MARKETS:
        c = ql.China(market) if market is not None else ql.China()
        weekends = market == int(ql.China.IB)
        skip = sorted(set(d.serialNumber() for d in skipped(market, c)))
        holidays = [d for d in c.holidayList(FROM, TO, weekends) if d.serialNumber() not in set(skip)]
        out.append({"name": "China" + ("." + name if name else ""),
                    "inputs": {"settings": st, "market": market, "from": v.enc(FROM), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "includeWeekEnds": weekends,
                               "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/china.hpp", cases)
