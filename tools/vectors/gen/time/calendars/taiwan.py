# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The Taiwan calendars, one case per market: the name, isWeekend for each weekday, and every holiday that falls on a
weekday from 1 January 1901 to 30 December 2199, the whole range QuantLib's holidayList can walk (it steps past
Date::maxDate() when its range ends on 31 December 2199, a documented divergence). The market is QuantLib's
Taiwan::Market integer. tests/NanoQL.Tests/Vectors/Time/Calendars/TaiwanVectorTests.cs reads it. The dates QuantLib's
master changes since 1.44 (#2920, #3129), which nanoql takes ahead of the pin, are listed as the case's skip input and
left out of the holidays, those where QuantLib 1.44 answers otherwise; the reader leaves them out of nanoql's list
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
MARKETS = [("TSEC", 0)]


# (day, month, weekday) of the moves QuantLib's master writes as rules from 2015
MOVES = [(2, ql.January, ql.Monday), (31, ql.December, ql.Friday), (27, ql.February, ql.Friday),
         (29, ql.February, ql.Monday), (1, ql.March, ql.Monday), (30, ql.April, ql.Friday), (2, ql.May, ql.Monday),
         (9, ql.October, ql.Friday), (11, ql.October, ql.Monday)]

# (day, month) of 2027's holidays that no rule gives
TAIWAN_2027 = [(2, ql.February), (3, ql.February), (4, ql.February), (5, ql.February), (8, ql.February),
               (9, ql.February), (10, ql.February), (5, ql.April), (6, ql.April), (9, ql.June), (15, ql.September)]


def skipped(market, c):
    """The dates QuantLib's master changes (#2920): the moves of New Year's Day, Peace Memorial Day, Labor Day and the
    Double Tenth to a Friday or a Monday from 2015, as rules in place of the year-by-year data's adjusted days, and
    Teachers' Day, Taiwan Retrocession Day and Constitution Day from 2025, each with its own moves; and 2027's other
    holidays (#3129): the Lunar New Year, Children's Day and Tomb-sweeping Day, the Dragon Boat and Mid-Autumn
    Festivals."""
    out = [ql.Date(d, m, 2027) for d, m in TAIWAN_2027]
    for y in range(2015, 2200):
        for d, m, w in MOVES:
            if (d, m) == (29, ql.February) and not ql.Date.isLeap(y):
                continue
            if (d, m) == (1, ql.March) and ql.Date.isLeap(y):
                continue
            day = ql.Date(d, m, y)
            if day.weekday() == w:
                out.append(day)
        if y >= 2025:
            for d, m in ((28, ql.September), (25, ql.October), (25, ql.December)):
                out.append(ql.Date(d, m, y))
                if ql.Date(d - 1, m, y).weekday() == ql.Friday:
                    out.append(ql.Date(d - 1, m, y))
                if ql.Date(d + 1, m, y).weekday() == ql.Monday:
                    out.append(ql.Date(d + 1, m, y))
    return [d for d in out if c.isBusinessDay(d)]


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for name, market in MARKETS:
        c = ql.Taiwan(market) if market is not None else ql.Taiwan()
        start = FROM
        weekends = False
        skip = sorted(set(d.serialNumber() for d in skipped(market, c)))
        holidays = [d for d in c.holidayList(start, TO, weekends) if d.serialNumber() not in set(skip)]
        out.append({"name": "Taiwan" + ("." + name if name else ""),
                    "inputs": {"settings": st, "market": market, "from": v.enc(start), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "includeWeekEnds": weekends,
                               "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/taiwan.hpp", cases)
