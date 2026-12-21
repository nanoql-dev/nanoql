# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The Indonesia calendars, one case per market: the name, isWeekend for each weekday, and every holiday that falls on a
weekday from 1 January 1901 to 30 December 2199, the whole range QuantLib's holidayList can walk (it steps past
Date::maxDate() when its range ends on 31 December 2199, a documented divergence). Markets the wheel's enum doesn't name
are built by their integers, which the wheel's constructor accepts. The market is QuantLib's Indonesia::Market integer.
tests/NanoQL.Tests/Vectors/Time/Calendars/IndonesiaVectorTests.cs reads it. The dates QuantLib's master changes since
1.44 (#3130), which nanoql takes ahead of the pin, are listed as the case's skip input and left out of the holidays,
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
MARKETS = [("BEJ", 0), ("JSX", 1), ("IDX", 2)]


def skipped(market, c):
    """The dates QuantLib's master adds (#3130): 2027's holidays that no rule gives."""
    days = [
        ql.Date(5, ql.January, 2027), ql.Date(5, ql.February, 2027), ql.Date(8, ql.March, 2027),
        ql.Date(9, ql.March, 2027), ql.Date(10, ql.March, 2027), ql.Date(11, ql.March, 2027),
        ql.Date(12, ql.March, 2027), ql.Date(15, ql.March, 2027), ql.Date(25, ql.March, 2027),
        ql.Date(17, ql.May, 2027), ql.Date(18, ql.May, 2027), ql.Date(19, ql.May, 2027), ql.Date(20, ql.May, 2027),
        ql.Date(24, ql.December, 2027), ql.Date(31, ql.December, 2027),
    ]
    return [d for d in days if c.isBusinessDay(d)]


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for name, market in MARKETS:
        c = ql.Indonesia(market) if market is not None else ql.Indonesia()
        weekends = False
        skip = sorted(set(d.serialNumber() for d in skipped(market, c)))
        holidays = [d for d in c.holidayList(FROM, TO, weekends) if d.serialNumber() not in set(skip)]
        out.append({"name": "Indonesia" + ("." + name if name else ""),
                    "inputs": {"settings": st, "market": market, "from": v.enc(FROM), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "includeWeekEnds": weekends,
                               "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/indonesia.hpp", cases)
