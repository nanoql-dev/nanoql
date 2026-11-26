# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The United States calendars, one case per market (all seven): the name, isWeekend for each weekday, and every holiday
that falls on a weekday from 1 January 1901 to 30 December 2199, the whole range holidayList can walk (it steps past
Date::maxDate() when its range ends on 31 December 2199). The market is QuantLib's UnitedStates::Market integer.
tests/NanoQL.Tests/Vectors/Time/Calendars/UnitedStatesVectorTests.cs reads it. The dates QuantLib's master changes
since 1.44 (#3034), which nanoql takes ahead of the pin, are listed as each case's skip input and left out of the
holidays, those where QuantLib 1.44 answers otherwise; the reader leaves them out of nanoql's list too."""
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
MARKETS = ["Settlement", "NYSE", "GovernmentBond", "NERC", "LiborImpact", "FederalReserve", "SOFR"]



def added_holidays(market):
    """The holidays QuantLib's master adds (#3034): September 12th, 2001, the closure following the September 11
    attacks, in the government bond market's calendar and the SOFR fixing calendar, which derives from it."""
    if market in (ql.UnitedStates.GovernmentBond, ql.UnitedStates.SOFR):
        return [ql.Date(12, ql.September, 2001)]
    return []


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for m in MARKETS:
        market = getattr(ql.UnitedStates, m)
        c = ql.UnitedStates(market)
        skip = sorted(set(d.serialNumber() for d in added_holidays(market) if c.isBusinessDay(d)))
        holidays = [d for d in c.holidayList(FROM, TO, False) if d.serialNumber() not in set(skip)]
        out.append({"name": "UnitedStates." + m,
                    "inputs": {"settings": st, "market": int(market), "from": v.enc(FROM), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/unitedstates.hpp", cases)
