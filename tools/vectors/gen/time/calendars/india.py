# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""The India calendars, one case per market: the name, isWeekend for each weekday, and every holiday that falls on a
weekday from 1 January 1901 to 30 December 2199, the whole range QuantLib's holidayList can walk (it steps past
Date::maxDate() when its range ends on 31 December 2199, a documented divergence). The market is QuantLib's
India::Market integer. tests/NanoQL.Tests/Vectors/Time/Calendars/IndiaVectorTests.cs reads it. The dates QuantLib's
master changes since 1.44 (#3022, #3143), which nanoql takes ahead of the pin, are listed as the case's skip input and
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
MARKETS = [("NSE", 0)]

# (day, month) of the clearing holidays QuantLib's master adds from 2015 to 2022 (#3143)
EARLIER = {
    2015: [
        (17, ql.February), (19, ql.February), (6, ql.March), (1, ql.April), (2, ql.April), (4, ql.May), (1, ql.July),
        (18, ql.August), (17, ql.September), (25, ql.September), (22, ql.October), (11, ql.November), (12, ql.November),
        (25, ql.November), (24, ql.December)],
    2016: [
        (19, ql.February), (7, ql.March), (24, ql.March), (1, ql.April), (8, ql.April), (15, ql.April), (19, ql.April),
        (6, ql.July), (17, ql.August), (5, ql.September), (13, ql.September), (11, ql.October), (12, ql.October),
        (31, ql.October), (14, ql.November), (12, ql.December)],
    2017: [
        (24, ql.February), (13, ql.March), (28, ql.March), (4, ql.April), (10, ql.May), (26, ql.June), (17, ql.August),
        (25, ql.August), (19, ql.October), (20, ql.October), (1, ql.December)],
    2018: [
        (13, ql.February), (19, ql.February), (2, ql.March), (29, ql.March), (30, ql.April), (17, ql.August),
        (22, ql.August), (13, ql.September), (20, ql.September), (18, ql.October), (7, ql.November), (8, ql.November),
        (21, ql.November), (23, ql.November)],
    2021: [
        (1, ql.April), (13, ql.May), (16, ql.August), (19, ql.August), (4, ql.November)],
    2022: [
        (1, ql.April), (9, ql.August), (16, ql.August), (24, ql.October)],
}


def skipped(market, c):
    """The dates QuantLib's master adds: the stock exchange's clearing holidays QuantLib 1.44's data lack, those of 2015
    to 2018, 2021 and 2022 (#3143) and of 2024 and 2025 (#3022)."""
    days = [ql.Date(18, ql.September, 2024), ql.Date(20, ql.November, 2024), ql.Date(1, ql.April, 2025),
            ql.Date(27, ql.August, 2025), ql.Date(8, ql.September, 2025), ql.Date(21, ql.October, 2025)]
    days += [ql.Date(d, m, y) for y, dates in EARLIER.items() for d, m in dates]
    return [d for d in days if c.isBusinessDay(d)]


def cases():
    st = v.settings(ql.Date(15, ql.October, 2026))
    out = []
    for name, market in MARKETS:
        c = ql.India(market) if market is not None else ql.India()
        weekends = False
        skip = sorted(set(d.serialNumber() for d in skipped(market, c)))
        holidays = [d for d in c.holidayList(FROM, TO, weekends) if d.serialNumber() not in set(skip)]
        out.append({"name": "India" + ("." + name if name else ""),
                    "inputs": {"settings": st, "market": market, "from": v.enc(FROM), "to": v.enc(TO),
                               "weekdays": [int(w) for w in WEEKDAYS], "includeWeekEnds": weekends,
                               "skip": skip},
                    "expected": {"name": c.name(), "isWeekend": [c.isWeekend(w) for w in WEEKDAYS],
                                 "holidays": v.enc(holidays)}})
    return out


if __name__ == "__main__":
    v.main(__file__, "ql/time/calendars/india.hpp", cases)
