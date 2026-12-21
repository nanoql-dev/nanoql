// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Taiwan's moves to a Friday or a Monday since 2015, as rules, and Teachers' Day, Taiwan Retrocession Day and
/// Constitution Day from 2025; and 2027's holidays. QuantLib 1.44 lacks the three days, moves its holidays only where
/// its year-by-year data list the adjusted day, and ends its data in 2026 (<c>taiwan.cpp:36-502</c>); QuantLib's master
/// writes the moves as rules in place of the data's adjusted days and adds the three days (#2920, <c>915bfffff</c>),
/// with twenty-three new test lines, and adds 2027's data (#3129, <c>49db97026</c>), with a check of every weekday of
/// the year, which nanoql takes ahead of the pin, as a fix. The lines below are upstream's; QuantLib 1.44's answers are
/// recorded beside them.
/// </summary>
public class TaiwanUpstreamHolidaysTests
{
    [Fact]
    public void TheMovesAndTheThreeHolidaysFrom2025()
    {
        // Upstream: QuantLib's master's lines for #2920 (calendars.cpp's testTaiwanCalendar)
        var calendar = new Taiwan(TaiwanMarket.TSEC);

        // QuantLib's master: holidays (1.44: business days)
        Assert.True(calendar.IsHoliday(new Date(29, Month.September, 2025))); // Teachers' Day (adjusted)
        Assert.True(calendar.IsHoliday(new Date(24, Month.October, 2025))); // Retrocession Day (adjusted)
        Assert.True(calendar.IsHoliday(new Date(25, Month.December, 2025))); // Constitution Day
        Assert.True(calendar.IsHoliday(new Date(28, Month.September, 2026)));
        Assert.True(calendar.IsHoliday(new Date(26, Month.October, 2026)));
        Assert.True(calendar.IsHoliday(new Date(25, Month.December, 2026)));
        Assert.True(calendar.IsHoliday(new Date(24, Month.December, 2027))); // Constitution Day (adjusted)
        Assert.True(calendar.IsHoliday(new Date(1, Month.March, 2027))); // Peace Memorial Day (adjusted)
        Assert.True(calendar.IsHoliday(new Date(30, Month.April, 2027))); // Labor Day (adjusted)
        Assert.True(calendar.IsHoliday(new Date(11, Month.October, 2027))); // Double Tenth (adjusted)
        Assert.True(calendar.IsHoliday(new Date(31, Month.December, 2027))); // New Year's Day (adjusted)

        // business days in both
        Assert.True(calendar.IsBusinessDay(new Date(25, Month.December, 2024)));
        Assert.True(calendar.IsBusinessDay(new Date(24, Month.December, 2021)));
        Assert.True(calendar.IsBusinessDay(new Date(27, Month.February, 2009))); // no adjustment before 2015
        Assert.True(calendar.IsBusinessDay(new Date(1, Month.March, 2032))); // February 28th is a Saturday

        // holidays in both: 1.44's year-by-year data list them, QuantLib's master's rules give them
        Date[] adjusted =
        [
            new(27, Month.February, 2015), new(9, Month.October, 2015), new(29, Month.February, 2016),
            new(2, Month.May, 2016), new(2, Month.January, 2017), new(9, Month.October, 2020),
            new(1, Month.March, 2021), new(30, Month.April, 2021), new(11, Month.October, 2021),
            new(31, Month.December, 2021), new(2, Month.May, 2022), new(2, Month.January, 2023),
            new(27, Month.February, 2026), new(9, Month.October, 2026),
        ];
        foreach (Date date in adjusted)
        {
            Assert.True(calendar.IsHoliday(date), $"{date}");
        }
    }

    [Fact]
    public void AllTheWeekdayHolidaysOf2027()
    {
        // Upstream: QuantLib's master's lines for #3129 (calendars.cpp's testTaiwanCalendar); 1.44 has January 1st
        // alone
        var calendar = new Taiwan(TaiwanMarket.TSEC);
        Date[] holidays2027 =
        [
            new(1, Month.January, 2027), new(2, Month.February, 2027), new(3, Month.February, 2027),
            new(4, Month.February, 2027), new(5, Month.February, 2027), new(8, Month.February, 2027),
            new(9, Month.February, 2027), new(10, Month.February, 2027), new(1, Month.March, 2027),
            new(5, Month.April, 2027), new(6, Month.April, 2027), new(30, Month.April, 2027),
            new(9, Month.June, 2027), new(15, Month.September, 2027), new(28, Month.September, 2027),
            new(11, Month.October, 2027), new(25, Month.October, 2027), new(24, Month.December, 2027),
            new(31, Month.December, 2027),
        ];
        for (var d = new Date(1, Month.January, 2027); d <= new Date(31, Month.December, 2027); d += 1)
        {
            if (d.Weekday is Weekday.Saturday or Weekday.Sunday)
            {
                continue;
            }

            Assert.True(calendar.IsHoliday(d) == holidays2027.Contains(d), $"{d}");
        }
    }
}
