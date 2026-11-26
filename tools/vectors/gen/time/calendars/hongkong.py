# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The HongKong calendars, one case per market: the name, isWeekend for each weekday, and every holiday that falls on a
weekday from 1 January 1901 to 30 December 2199, the whole range QuantLib's holidayList can walk (it steps past
Date::maxDate() when its range ends on 31 December 2199, a documented divergence). The market is QuantLib's
HongKong::Market integer. tests/NanoQL.Tests/Vectors/Time/Calendars/HongKongVectorTests.cs reads it. The dates
QuantLib's master changes since 1.44 (#3039), which nanoql takes ahead of the pin, are listed as the case's skip
input and left out of the holidays, those where QuantLib 1.44 answers otherwise; the reader leaves them out of
nanoql's list too."""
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
MARKETS = [("HKEx", 0)]


HOLIDAYS_2027 = [(8, ql.February), (9, ql.February), (5, ql.April), (13, ql.May), (9, ql.June), (16, ql.September),
                 (8, ql.October)]


def skipped(market, c):
    """The dates QuantLib's master changes (#3039): December 27th when Christmas falls on a weekend (a Monday or a
    Tuesday), every year; 2027's holidays; 2012's Mid-Autumn festival moved to October 2nd, Buddha's birthday of 2019
    and the day after Easter Monday of 2021, added; and May 10th, 2012, removed."""
    added = [d for d in (ql.Date(27, ql.December, y) for y in range(1901, 2200))
             if d.weekday() in (ql.Monday, ql.Tuesday)]
    added += [ql.Date(d, m, 2027) for d, m in HOLIDAYS_2027]
    added += [ql.Date(2, ql.October, 2012), ql.Date(13, ql.May, 2019), ql.Date(6, ql.April, 2021)]
    removed = [ql.Date(10, ql.May, 2012)]
    return [d for d in added if c.isBusinessDay(d)] + [d for d in removed if c.isHoliday(d)]


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for name, market in MARKETS:
        c = ql.HongKong(market) if market is not None else ql.HongKong()
        weekends = False
        skip = sorted(set(d.serialNumber() for d in skipped(market, c)))
        holidays = [d for d in c.holidayList(FROM, TO, weekends) if d.serialNumber() not in set(skip)]
        out.append({"name": "HongKong" + ("." + name if name else ""),
                    "inputs": {"settings": st, "market": market, "from": v.enc(FROM), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "includeWeekEnds": weekends,
                               "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/hongkong.hpp", cases)
