# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The Japanese calendar: its name, isWeekend for each weekday, and every holiday that falls on a weekday from 1 January
1901 to 30 December 2199, the whole range holidayList can walk (it steps past Date::maxDate() when its range ends on
31 December 2199). tests/NanoQL.Tests/Vectors/Time/Calendars/JapanVectorTests.cs reads it. The dates QuantLib's
master changes since 1.44 (#3033), which nanoql takes ahead of the pin, are listed as the case's skip input and left
out of the holidays, those where QuantLib 1.44 answers otherwise; the reader leaves them out of nanoql's list too."""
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



def leap_count(y, master):
    """The equinoxes' count of leap years since 2000, in C++'s integer division: QuantLib 1.44 adds the century years
    where QuantLib's master subtracts them (#3033)."""
    n = y - 2000
    century, quad = int(n / 100), int(n / 400)
    return int(n / 4) - century + quad if master else int(n / 4) + century - quad


def equinox_holiday(day, ve, ae):
    """Whether the vernal or the autumnal equinox, or the day between Respect for the Aged Day and the autumnal
    equinox, makes the day a holiday, with the equinoxes' days ve and ae (japan.cpp)."""
    d, m, w, y = day.dayOfMonth(), day.month(), day.weekday(), day.year()
    return ((m == ql.March and (d == ve or (d == ve + 1 and w == ql.Monday)))
            or (m == ql.September and w == ql.Tuesday and d + 1 == ae and 16 <= d <= 22 and y >= 2003)
            or (m == ql.September and (d == ae or (d == ae + 1 and w == ql.Monday))))


def skipped(c):
    """The dates QuantLib's master changes (#3033): the equinoxes and the days around them where the corrected count
    of leap years moves them (from 2100); May 4th before 1986 but a Monday from 1973; and May 6th as a Monday
    substitute before 1973 and as a Tuesday or Wednesday one before 2007."""
    out = []
    for y in range(1901, 2200):
        moving = (y - 2000) * 0.242194
        old, new = [(int(20.69115 + moving - n), int(23.09 + moving - n))
                    for n in (leap_count(y, False), leap_count(y, True))]
        if old != new:
            for m in (ql.March, ql.September):
                for d in range(1, 31):
                    day = ql.Date(d, m, y)
                    if m == ql.September and day.weekday() == ql.Monday and 15 <= d <= 21 and y >= 2003:
                        continue  # Respect for the Aged Day, a holiday whichever the equinox
                    a, b = equinox_holiday(day, *old), equinox_holiday(day, *new)
                    if (a and not b and c.isHoliday(day)) or (b and not a and c.isBusinessDay(day)):
                        out.append(day)
        may4, may6 = ql.Date(4, ql.May, y), ql.Date(6, ql.May, y)
        if not (y >= 1986 or (may4.weekday() == ql.Monday and y >= 1973)) and c.isHoliday(may4):
            out.append(may4)
        w6 = may6.weekday()
        if not ((w6 == ql.Monday and y >= 1973) or (w6 in (ql.Tuesday, ql.Wednesday) and y >= 2007)) and \
                c.isHoliday(may6):
            out.append(may6)
    # a weekend day is in no case's list of weekday holidays
    return [d for d in out if d.weekday() not in (ql.Saturday, ql.Sunday)]


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    c = ql.Japan()
    skip = sorted(set(d.serialNumber() for d in skipped(c)))
    holidays = [d for d in c.holidayList(FROM, TO, False) if d.serialNumber() not in set(skip)]
    return [
        {"name": "Japan",
         "inputs": {"settings": st, "from": v.enc(FROM), "to": v.enc(TO), "weekdays": [int(w) for w in WEEKDAYS],
                    "skip": skip},
         "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                      "holidays": v.enc(holidays)}},
    ]


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/japan.hpp", cases)
