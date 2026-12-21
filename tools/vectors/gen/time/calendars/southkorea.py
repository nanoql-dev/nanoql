# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The SouthKorea calendars, one case per market: the name, isWeekend for each weekday, and every holiday that falls on
a weekday from 1 January 1901 to 30 December 2199, the whole range QuantLib's holidayList can walk (it steps past
Date::maxDate() when its range ends on 31 December 2199, a documented divergence). The dates a documented divergence
changes are listed as the case's skip input and left out of the holidays; the reader leaves them out of nanoql's list
too. The market is QuantLib's SouthKorea::Market integer.
tests/NanoQL.Tests/Vectors/Time/Calendars/SouthKoreaVectorTests.cs reads it. The dates QuantLib's master changes
since 1.44 (#3037, #3170), which nanoql takes ahead of the pin, join the skip input, those where QuantLib 1.44 answers
otherwise."""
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
MARKETS = [("Settlement", 0), ("KRX", 1)]


def skipped(market, c):
    """The date the fix changes: the 2025 presidential election day, which QuantLib's master adds (#2894)."""
    out = [ql.Date(3, ql.June, 2025)]
    # QuantLib's master's 2026 changes (#3037): Constitution Day again from 2026, its substitute and Labour Day's on the
    # following Monday, the local election of June 3rd, 2026, and a substitute holiday on May 3rd, 2039
    added = [ql.Date(3, ql.June, 2026), ql.Date(3, ql.May, 2039)]
    # the temporary holidays it moves from the exchange's calendar to the settlement one, which KRX's follows (#3170)
    added += [ql.Date(6, ql.May, 2016), ql.Date(2, ql.October, 2017)]
    for y in range(2026, 2200):
        added.append(ql.Date(17, ql.July, y))
        for d, m in ((18, ql.July), (19, ql.July), (2, ql.May), (3, ql.May)):
            if ql.Date(d, m, y).weekday() == ql.Monday:
                added.append(ql.Date(d, m, y))
    return out + [d for d in added if c.isBusinessDay(d)]


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for name, market in MARKETS:
        c = ql.SouthKorea(market) if market is not None else ql.SouthKorea()
        start = FROM
        weekends = False
        skip = sorted(set(d.serialNumber() for d in skipped(market, c)))
        holidays = [d for d in c.holidayList(start, TO, weekends) if d.serialNumber() not in set(skip)]
        out.append({"name": "SouthKorea" + ("." + name if name else ""),
                    "inputs": {"settings": st, "market": market, "from": v.enc(start), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "includeWeekEnds": weekends,
                               "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/southkorea.hpp", cases)
