# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The Argentina calendars, one case per market: the name, isWeekend for each weekday, and every holiday that falls on a
weekday from 1 January 1901 to 30 December 2199, the whole range QuantLib's holidayList can walk (it steps past
Date::maxDate() when its range ends on 31 December 2199, a documented divergence). The market is QuantLib's
Argentina::Market integer. tests/NanoQL.Tests/Vectors/Time/Calendars/ArgentinaVectorTests.cs reads it. The dates
QuantLib's master changes since 1.44 (#3196), which nanoql takes ahead of the pin, are listed as the case's skip input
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
MARKETS = [("Merval", 0)]


def good_friday(c, y):
    """Good Friday: the calendar's one Friday holiday from March 20th to April 23rd."""
    first = ql.Date(20, ql.March, y)
    fridays = [first + i for i in range(35) if (first + i).weekday() == ql.Friday and c.isHoliday(first + i)]
    assert len(fridays) == 1, (y, fridays)
    return fridays[0]


def skipped(market, c):
    """The dates QuantLib's master changes (#3196): Christmas; Carnival's Monday and Tuesday from 2010; March 24th from
    2008; Malvinas Day from 2007, on March 31st in 2020; General Belgrano's day on June 20th from 2012, in place of
    June's third Monday; General Guemes' day from 2016, June 17th or its Monday; the bridge day of June 19th, 2023; and
    National Sovereignty Day from 2011."""
    added, removed = [], []
    for y in range(1901, 2200):
        added.append(ql.Date(25, ql.December, y))
        if y >= 2010:
            added += [good_friday(c, y) - 46, good_friday(c, y) - 45]
        if y >= 2008:
            added.append(ql.Date(24, ql.March, y))
        if y >= 2007:
            added.append(ql.Date(31, ql.March, y) if y == 2020 else ql.Date(2, ql.April, y))
        if y >= 2012:
            june = {ql.Date(20, ql.June, y).serialNumber()}
            if y >= 2016:
                june |= {ql.Date(d, ql.June, y).serialNumber() for d in (15, 16, 17, 21)
                         if ql.Date(d, ql.June, y).weekday() == ql.Monday}
                if ql.Date(17, ql.June, y).weekday() == ql.Friday:
                    june.add(ql.Date(17, ql.June, y).serialNumber())
            if y == 2023:
                june.add(ql.Date(19, ql.June, y).serialNumber())
            added += [ql.Date(n) for n in june]
            removed += [ql.Date(d, ql.June, y) for d in range(15, 22)
                        if ql.Date(d, ql.June, y).weekday() == ql.Monday
                        and ql.Date(d, ql.June, y).serialNumber() not in june]
        if y >= 2011:
            first = 22 if y <= 2016 else 18
            added += [ql.Date(d, ql.November, y) for d in range(first, first + 7)
                      if ql.Date(d, ql.November, y).weekday() == ql.Monday]
    return [d for d in added if c.isBusinessDay(d)] + [d for d in removed if c.isHoliday(d)]


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for name, market in MARKETS:
        c = ql.Argentina(market) if market is not None else ql.Argentina()
        weekends = False
        skip = sorted(set(d.serialNumber() for d in skipped(market, c)))
        holidays = [d for d in c.holidayList(FROM, TO, weekends) if d.serialNumber() not in set(skip)]
        out.append({"name": "Argentina" + ("." + name if name else ""),
                    "inputs": {"settings": st, "market": market, "from": v.enc(FROM), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "includeWeekEnds": weekends,
                               "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/argentina.hpp", cases)
