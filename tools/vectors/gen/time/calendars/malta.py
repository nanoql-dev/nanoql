# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The Malta calendars, one case per market: the name, isWeekend for each weekday, and every holiday that falls on a
weekday from 1 January 1901 to 30 December 2199, the whole range QuantLib's holidayList can walk (it steps past
Date::maxDate() when its range ends on 31 December 2199, a documented divergence). The dates a documented divergence
changes are listed as the case's skip input and left out of the holidays; the reader leaves them out of nanoql's list
too. isWeekend is read on the weekdays whose answer the divergence leaves alone, Fridays and Sundays left out. The
market is QuantLib's Malta::Market integer. tests/NanoQL.Tests/Vectors/Time/Calendars/MaltaVectorTests.cs reads it.
The dates QuantLib's master changes since 1.44 (#3048), which nanoql takes ahead of the pin, join the skip input,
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
WEEKDAYS = [ql.Monday, ql.Tuesday, ql.Wednesday, ql.Thursday, ql.Saturday]
MARKETS = [("MSE", 0)]


def skipped(market, c):
    """The dates the fix changes: every Friday and Sunday, whose weekend QuantLib's Friday-and-Saturday override
    swaps."""
    out = []
    d = FROM
    while d <= TO:
        if d.weekday() in (ql.Friday, ql.Sunday):
            out.append(d)
        d += 1
    # QuantLib's master's January 2nd and Sette Giugno, June 7th (#3048)
    added = [ql.Date(d, m, y) for y in range(1901, 2200) for d, m in ((2, ql.January), (7, ql.June))]
    return out + [d for d in added if c.isBusinessDay(d)]


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for name, market in MARKETS:
        c = ql.Malta(market) if market is not None else ql.Malta()
        start = FROM
        weekends = False
        skip = sorted(set(d.serialNumber() for d in skipped(market, c)))
        holidays = [d for d in c.holidayList(start, TO, weekends) if d.serialNumber() not in set(skip)]
        out.append({"name": "Malta" + ("." + name if name else ""),
                    "inputs": {"settings": st, "market": market, "from": v.enc(start), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "includeWeekEnds": weekends,
                               "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/malta.hpp", cases)
