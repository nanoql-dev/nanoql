# SPDX-FileCopyrightText: 2026 The nanoql Authors
# SPDX-License-Identifier: Apache-2.0
"""Vectors for QuantLib's WIBOR, the Warsaw interbank offered rate (ql/indexes/ibor/wibor.hpp): Wibor at 1D and 3M, one
case each, as tools/vectors/gen/indexes/ibor/euribor.py writes them, with its DATES and index_forecast_case: the
name, conventions and fixing calendar, the fixing, value and maturity dates, and the forecasts on its two curves. The
wheel's classes are QuantLib-SWIG's proxies of the C++ classes of those names, their constructors QuantLib's. Read
back by tests/NanoQL.Tests/Vectors/Indexes/Ibor/WiborVectorTests.cs. Each case's "skip" input lists the outputs that
move when the wheel's Polish settlement calendar carries the holidays QuantLib's master adds (#3035,
tools/vectors/gen/time/calendars/poland.py's added_holidays(), taken ahead of the pin), as [output, date index] or
["forecast", curve index, date index]; each is null, and the reader nulls the same entries."""
import importlib.util
import os
import sys

_dir = os.path.dirname(os.path.abspath(__file__))
while not os.path.isfile(os.path.join(_dir, "vectors.py")):
    _dir = os.path.dirname(_dir)
sys.path.insert(0, _dir)

import QuantLib as ql  # noqa: E402

import vectors as v  # noqa: E402

_spec = importlib.util.spec_from_file_location("wheel_euribor",
                                               os.path.join(v.GEN_ROOT, "indexes", "ibor", "euribor.py"))
eur = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(eur)

_spec = importlib.util.spec_from_file_location("wheel_poland",
                                               os.path.join(v.GEN_ROOT, "time", "calendars", "poland.py"))
poland = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(poland)

SKIPPED = ["fixingDate", "valueDate", "maturityDate"]


def moved(base, fixed):
    """The entries of a case's date and forecast outputs that differ between the two runs."""
    out = [[name, i] for name in SKIPPED for i, (a, b) in enumerate(zip(base[name], fixed[name])) if a != b]
    out += [["forecast", k, i] for k, (ra, rb) in enumerate(zip(base["forecast"], fixed["forecast"]))
            for i, (a, b) in enumerate(zip(ra, rb)) if a != b]
    return out


def build():
    return [
        eur.index_forecast_case({"type": "Wibor", "tenor": eur.tenor_spec((1, ql.Days))},
                                lambda h: ql.Wibor(ql.Period(1, ql.Days), h)),
        eur.index_forecast_case({"type": "Wibor", "tenor": eur.tenor_spec((3, ql.Months))},
                                lambda h: ql.Wibor(ql.Period(3, ql.Months), h)),
    ]


def cases():
    base = build()
    calendar = ql.Poland(ql.Poland.Settlement)
    added = poland.added_holidays()
    for d in added:
        calendar.addHoliday(d)
    try:
        fixed = build()
    finally:
        for d in added:
            calendar.removeHoliday(d)
    for b, f in zip(base, fixed):
        if "forecast" not in b["expected"]:
            continue
        skip = moved(b["expected"], f["expected"])
        for entry in skip:
            if entry[0] == "forecast":
                b["expected"]["forecast"][entry[1]][entry[2]] = None
            else:
                b["expected"][entry[0]][entry[1]] = None
        b["inputs"]["skip"] = skip
    return base


if __name__ == "__main__":
    v.main(__file__, "ql/indexes/ibor/wibor.hpp", cases)
