// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Poland's Christmas Eve, a public holiday since 2025. QuantLib 1.44's settlement calendar holds December 24th a
/// business day (<c>poland.cpp:41-71</c>), where the exchange's closes it every year; QuantLib's master adds it from
/// 2025 (#3035, <c>9401e93fd</c>), with ten new test lines, which nanoql takes ahead of the pin, as a fix. The lines
/// below are upstream's; QuantLib 1.44's answers are recorded beside them.
/// </summary>
public class PolandUpstreamHolidaysTests
{
    [Fact]
    public void ChristmasEveIsASettlementHolidayFrom2025()
    {
        // Upstream: QuantLib's master's lines for #3035 (calendars.cpp's testPolandCalendars)
        Calendar settlement = new Poland(PolandMarket.Settlement);
        Calendar exchange = new Poland(PolandMarket.WSE);

        // Christmas Eve became a settlement holiday in 2025.
        Assert.True(settlement.IsBusinessDay(new Date(24, Month.December, 2024)));
        Assert.True(exchange.IsHoliday(new Date(24, Month.December, 2024)));
        foreach (int year in new[] { 2025, 2026 })
        {
            // QuantLib's master: a settlement holiday (1.44: a business day)
            Assert.True(settlement.IsHoliday(new Date(24, Month.December, year)));
            Assert.True(exchange.IsHoliday(new Date(24, Month.December, year)));
            Assert.True(settlement.IsBusinessDay(new Date(23, Month.December, year)));
            Assert.True(exchange.IsBusinessDay(new Date(23, Month.December, year)));
        }
    }
}
