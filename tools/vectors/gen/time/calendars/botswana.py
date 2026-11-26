# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The Botswana calendar, one case: the name, isWeekend for each weekday, and every holiday that falls on a weekday from
1 January 1901 to 30 December 2199, the whole range QuantLib's holidayList can walk (it steps past Date::maxDate()
when its range ends on 31 December 2199, a documented divergence). The dates a documented divergence changes are
listed as the case's skip input and left out of the holidays; the reader leaves them out of nanoql's list too. The
market is QuantLib's Botswana::Market integer. tests/NanoQL.Tests/Vectors/Time/Calendars/BotswanaVectorTests.cs reads
it. The dates QuantLib's master changes since 1.44 (#2945), which nanoql takes ahead of the pin, join the skip input,
those where QuantLib 1.44 answers otherwise."""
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


def skipped(market, c):
    """The dates the fix changes: the Tuesday after a Monday Boxing Day or a Monday October 1st, 86 from 1901 to
    2199."""
    out = []
    for y in range(1901, 2200):
        for d, m in ((26, ql.December), (1, ql.October)):
            day = ql.Date(d, m, y)
            if day.weekday() == ql.Monday:
                out.append(day + 1)
    # QuantLib's master's January 2nd every year, January 3rd on a Monday, the Tuesday after Presidents' Day and May
    # 15th, 2026, added; and Tuesday October 3rd after a Sunday October 1st, removed (#2945)
    added, removed = [ql.Date(15, ql.May, 2026)], []
    for y in range(1901, 2200):
        added.append(ql.Date(2, ql.January, y))
        if ql.Date(3, ql.January, y).weekday() == ql.Monday:
            added.append(ql.Date(3, ql.January, y))
        added += [ql.Date(d, ql.July, y) for d in range(16, 23) if ql.Date(d, ql.July, y).weekday() == ql.Tuesday]
        if ql.Date(3, ql.October, y).weekday() == ql.Tuesday:
            removed.append(ql.Date(3, ql.October, y))
    return out + [d for d in added if c.isBusinessDay(d)] + [d for d in removed if c.isHoliday(d)]


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for name, market in MARKETS:
        c = ql.Botswana(market) if market is not None else ql.Botswana()
        weekends = False
        skip = sorted(set(d.serialNumber() for d in skipped(market, c)))
        holidays = [d for d in c.holidayList(FROM, TO, weekends) if d.serialNumber() not in set(skip)]
        out.append({"name": "Botswana" + ("." + name if name else ""),
                    "inputs": {"settings": st, "market": market, "from": v.enc(FROM), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "includeWeekEnds": weekends,
                               "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/botswana.hpp", cases)
