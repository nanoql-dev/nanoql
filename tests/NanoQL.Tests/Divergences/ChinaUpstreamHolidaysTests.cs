// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// China's 2027 holidays and the interbank market's 2027 working weekends. QuantLib 1.44's year-by-year data end in
/// 2026 (<c>china.cpp:74-203</c>, <c>:382</c>); QuantLib's master adds 2027's (#3047, <c>f1c3dc87e</c>), with the
/// dates in both test cases' lists, which nanoql takes ahead of the pin, as a fix. The dates below are upstream's added
/// lines; QuantLib 1.44's answers are recorded beside them.
/// </summary>
public class ChinaUpstreamHolidaysTests
{
    [Fact]
    public void TheShanghaiStockExchangesHolidaysIn2027()
    {
        // Upstream: QuantLib's master's lines for #3047 (calendars.cpp's testChinaSSE)
        // China Shanghai Securities Exchange holiday list in the year 2027; 1.44's list holds January 1st alone
        Date[] expectedHol =
        [
            new(1, Month.January, 2027),
            new(5, Month.February, 2027),
            new(8, Month.February, 2027),
            new(9, Month.February, 2027),
            new(10, Month.February, 2027),
            new(11, Month.February, 2027),
            new(12, Month.February, 2027),
            new(5, Month.April, 2027),
            new(3, Month.May, 2027),
            new(4, Month.May, 2027),
            new(5, Month.May, 2027),
            new(9, Month.June, 2027),
            new(15, Month.September, 2027),
            new(1, Month.October, 2027),
            new(4, Month.October, 2027),
            new(5, Month.October, 2027),
            new(6, Month.October, 2027),
            new(7, Month.October, 2027),
        ];

        Calendar c = new China(ChinaMarket.SSE);
        Assert.Equal(expectedHol, c.HolidayList(new Date(1, Month.January, 2027), new Date(31, Month.December, 2027)));
    }

    [Fact]
    public void TheInterbankMarketsWorkingWeekendsIn2027()
    {
        // Upstream: QuantLib's master's lines for #3047 (calendars.cpp's testChinaIB)
        // China Inter Bank working weekends list in the year 2027; 1.44: weekend holidays
        Date[] workingWeekends =
        [
            new(31, Month.January, 2027),
            new(14, Month.February, 2027),
            new(8, Month.May, 2027),
            new(26, Month.September, 2027),
            new(9, Month.October, 2027),
        ];

        Calendar c = new China(ChinaMarket.IB);
        foreach (Date date in workingWeekends)
        {
            Assert.True(c.IsBusinessDay(date), $"{date}");
        }
    }
}
