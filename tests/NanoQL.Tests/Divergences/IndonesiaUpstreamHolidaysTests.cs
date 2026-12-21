// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Indonesia's 2027 holidays. QuantLib 1.44's year-by-year data end in 2026 (<c>indonesia.cpp:554-586</c>), so 2027 has
/// the holidays its rules give alone; QuantLib's master adds the year (#3130, <c>133eb97f8</c>), with a check of every
/// weekday of it, which nanoql takes ahead of the pin, as a fix. The lines below are upstream's; QuantLib 1.44's
/// answers are recorded beside them.
/// </summary>
public class IndonesiaUpstreamHolidaysTests
{
    [Theory]
    [InlineData(IndonesiaMarket.BEJ)]
    [InlineData(IndonesiaMarket.JSX)]
    [InlineData(IndonesiaMarket.IDX)]
    public void AllTheWeekdayHolidaysOf2027(IndonesiaMarket market)
    {
        // Upstream: QuantLib's master's lines for #3130 (calendars.cpp's testIndonesiaCalendar, on IDX; the three
        // markets share one calendar); 1.44 has January 1st, March 26th, May 6th, June 1st and August 17th alone
        var calendar = new Indonesia(market);
        Date[] holidays2027 =
        [
            new(1, Month.January, 2027), new(5, Month.January, 2027), new(5, Month.February, 2027),
            new(8, Month.March, 2027), new(9, Month.March, 2027), new(10, Month.March, 2027),
            new(11, Month.March, 2027), new(12, Month.March, 2027), new(15, Month.March, 2027),
            new(25, Month.March, 2027), new(26, Month.March, 2027), new(6, Month.May, 2027),
            new(17, Month.May, 2027), new(18, Month.May, 2027), new(19, Month.May, 2027),
            new(20, Month.May, 2027), new(1, Month.June, 2027), new(17, Month.August, 2027),
            new(24, Month.December, 2027), new(31, Month.December, 2027),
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
