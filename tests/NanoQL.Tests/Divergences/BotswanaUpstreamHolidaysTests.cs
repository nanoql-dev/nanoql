// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Botswana's holidays under the Public Holidays Act. QuantLib 1.44 holds January 2nd a holiday only on a Monday,
/// misses the Tuesday after Presidents' Day and the Tuesday provisos for October 1st and Boxing Day, and holds Tuesday
/// October 3rd after a Sunday October 1st, as nanoql 2.3.1 did (<c>botswana.cpp:31-68</c>); QuantLib's master follows
/// the Act (#2945, <c>e0247baf5</c>), with thirteen new test lines and May 15th, 2026, which nanoql takes ahead of the
/// pin, as a fix. The lines below are upstream's; QuantLib 1.44's answers are recorded beside them.
/// </summary>
public class BotswanaUpstreamHolidaysTests
{
    [Fact]
    public void TheDaysFollowThePublicHolidaysAct()
    {
        // Upstream: QuantLib's master's lines for #2945 (calendars.cpp's testBotswanaCalendar)
        var calendar = new Botswana();

        // 1.44: a business day on January 2nd, 2025, January 3rd, 2022, July 22nd, 2025, October 2nd, 2018, December
        // 27th, 2022, and May 15th, 2026, and a holiday on October 3rd, 2023, as nanoql 2.3.1 held it too
        Assert.True(calendar.IsHoliday(new Date(2, Month.January, 2025)));
        Assert.True(calendar.IsBusinessDay(new Date(3, Month.January, 2025)));
        Assert.True(calendar.IsHoliday(new Date(3, Month.January, 2022))); // January 2nd on Sunday
        Assert.True(calendar.IsHoliday(new Date(3, Month.January, 2023))); // January 2nd on Monday
        Assert.True(calendar.IsHoliday(new Date(22, Month.July, 2025))); // Tuesday after Presidents' Day
        Assert.True(calendar.IsBusinessDay(new Date(23, Month.July, 2025)));
        Assert.True(calendar.IsHoliday(new Date(2, Month.October, 2018))); // October 1st on Monday
        Assert.True(calendar.IsHoliday(new Date(2, Month.October, 2023))); // October 1st on Sunday
        Assert.True(calendar.IsBusinessDay(new Date(3, Month.October, 2023)));
        Assert.True(calendar.IsHoliday(new Date(27, Month.December, 2021))); // Boxing Day on Sunday
        Assert.True(calendar.IsHoliday(new Date(27, Month.December, 2022))); // Boxing Day on Monday
        Assert.True(calendar.IsHoliday(new Date(15, Month.May, 2026))); // in honour of former President Mogae
        Assert.True(calendar.IsBusinessDay(new Date(15, Month.May, 2025)));
    }
}
