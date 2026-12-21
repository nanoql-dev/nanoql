// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Argentina's holidays since 2007 and Christmas. QuantLib 1.44 has neither Christmas nor Carnival, the Day of
/// Remembrance for Truth and Justice, Malvinas Day, General Güemes' day or National Sovereignty Day, and keeps General
/// Belgrano's day on June's third Monday every year (<c>argentina.cpp:37-62</c>); QuantLib's master adds them,
/// Christmas in every year and each of the others from its first, and moves General Belgrano's day to June 20th from
/// 2012 (#3196, <c>efb5c9bd0</c>), with eighteen new test lines, which nanoql takes ahead of the pin, as a fix. The
/// lines below are upstream's; QuantLib 1.44's answers are recorded beside them.
/// </summary>
public class ArgentinaUpstreamHolidaysTests
{
    [Fact]
    public void TheHolidaysSince2007AndChristmas()
    {
        // Upstream: QuantLib's master's lines for #3196 (calendars.cpp's testArgentinaCalendar)
        Calendar calendar = new Argentina();

        // QuantLib's master: holidays (1.44: business days)
        Assert.True(calendar.IsHoliday(new Date(2, Month.April, 2024))); // Malvinas Day
        Assert.True(calendar.IsHoliday(new Date(20, Month.June, 2024))); // Belgrano
        Assert.True(calendar.IsHoliday(new Date(25, Month.December, 2024)));
        Assert.True(calendar.IsHoliday(new Date(24, Month.March, 2025))); // Truth and Justice
        Assert.True(calendar.IsHoliday(new Date(31, Month.March, 2020))); // Malvinas Day, moved
        Assert.True(calendar.IsHoliday(new Date(15, Month.February, 2010))); // Carnival
        Assert.True(calendar.IsHoliday(new Date(12, Month.February, 2024))); // Carnival
        Assert.True(calendar.IsHoliday(new Date(13, Month.February, 2024))); // Carnival
        Assert.True(calendar.IsHoliday(new Date(17, Month.June, 2022))); // Güemes, on a Friday
        Assert.True(calendar.IsHoliday(new Date(28, Month.November, 2016))); // National Sovereignty
        Assert.True(calendar.IsHoliday(new Date(18, Month.November, 2024))); // National Sovereignty
        Assert.True(calendar.IsHoliday(new Date(24, Month.November, 2025))); // National Sovereignty

        // QuantLib's master: a business day (1.44: a holiday, June's third Monday)
        Assert.True(calendar.IsBusinessDay(new Date(18, Month.June, 2018))); // Güemes on a Sunday

        // holidays in both: 1.44's third Monday of June is General Güemes' Monday in QuantLib's master
        Assert.True(calendar.IsHoliday(new Date(17, Month.June, 2024))); // Güemes
        Assert.True(calendar.IsHoliday(new Date(21, Month.June, 2021))); // Güemes, from Thursday
        Assert.True(calendar.IsHoliday(new Date(16, Month.June, 2025))); // Güemes, from Tuesday

        // business days in both
        Assert.True(calendar.IsBusinessDay(new Date(23, Month.February, 2009))); // before Carnival
        Assert.True(calendar.IsBusinessDay(new Date(20, Month.November, 2025)));
        Assert.True(calendar.IsBusinessDay(new Date(2, Month.April, 2020)));
    }

    [Fact]
    public void GeneralBelgranosDayMovesIn2012AndTheBridgeDayOf2023()
    {
        // Not in upstream's lines: the rule's two sides at 2012, and June 19th, 2023
        Calendar calendar = new Argentina();
        Assert.True(calendar.IsHoliday(new Date(20, Month.June, 2011))); // the third Monday, in both
        Assert.True(calendar.IsBusinessDay(new Date(18, Month.June, 2012))); // the third Monday (1.44: a holiday)
        Assert.True(calendar.IsHoliday(new Date(20, Month.June, 2012))); // a Wednesday (1.44: a business day)
        Assert.True(calendar.IsBusinessDay(new Date(17, Month.June, 2013))); // the third Monday (1.44: a holiday)
        Assert.True(calendar.IsHoliday(new Date(19, Month.June, 2023))); // the bridge day (1.44: the third Monday)
        Assert.True(calendar.IsHoliday(new Date(20, Month.June, 2023))); // a Tuesday (1.44: a business day)
    }

    [Fact]
    public void EachHolidaysFirstYear()
    {
        // Not in upstream's lines: each rule's first date (1.44: business days)
        Calendar calendar = new Argentina();
        Assert.True(calendar.IsHoliday(new Date(2, Month.April, 2007))); // Malvinas Day
        Assert.True(calendar.IsHoliday(new Date(24, Month.March, 2008))); // Truth and Justice
        Assert.True(calendar.IsHoliday(new Date(28, Month.November, 2011))); // National Sovereignty, fourth Monday
        Assert.True(calendar.IsHoliday(new Date(17, Month.June, 2016))); // Güemes, on a Friday
        Assert.True(calendar.IsHoliday(new Date(20, Month.November, 2017))); // National Sovereignty, 18th to 24th
    }
}
