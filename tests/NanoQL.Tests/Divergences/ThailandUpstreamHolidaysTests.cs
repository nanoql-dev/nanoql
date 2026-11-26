// SPDX-FileCopyrightText: 2026 The nanoql Authors
// SPDX-License-Identifier: Apache-2.0

using NanoQL.Time;

namespace NanoQL.Tests.Divergences;

/// <summary>
/// Thailand's 2026 and 2027 holidays and 2025's two additional special holidays. QuantLib 1.44's year-by-year data end
/// in 2025 and lack the two (<c>thailand.cpp:299-307</c>); QuantLib's master adds them (#3038, <c>0e7a09f4d</c>), with
/// two new test lines and a new test case, which nanoql takes ahead of the pin, as a fix. The lines below are
/// upstream's; QuantLib 1.44's answers are recorded beside them.
/// </summary>
public class ThailandUpstreamHolidaysTests
{
    [Fact]
    public void TwoAdditionalSpecialHolidaysIn2025()
    {
        // Upstream: QuantLib's master's lines for #3038 (calendars.cpp's testThailandCalendar); 1.44: business days
        Calendar calendar = new Thailand();
        Assert.True(calendar.IsHoliday(new Date(2, Month.June, 2025))); // additional special holiday
        Assert.True(calendar.IsHoliday(new Date(11, Month.August, 2025))); // additional special holiday
    }

    [Fact]
    public void TestThailandHolidays2026And2027()
    {
        // Upstream: QuantLib's master's testThailandHolidays2026And2027, for #3038
        // Bank of Thailand notifications No. 31/2568 and 26/2569 (2026) and No. 37/2569 (2027); 1.44's list lacks
        // January 2nd, March 3rd, June 1st, July 29th and October 16th, 2026, and February 22nd, May 20th and July
        // 19th, 2027
        Date[] expectedHol =
        [
            new(1, Month.January, 2026),
            new(2, Month.January, 2026),
            new(3, Month.March, 2026),
            new(6, Month.April, 2026),
            new(13, Month.April, 2026),
            new(14, Month.April, 2026),
            new(15, Month.April, 2026),
            new(1, Month.May, 2026),
            new(4, Month.May, 2026),
            new(1, Month.June, 2026),
            new(3, Month.June, 2026),
            new(28, Month.July, 2026),
            new(29, Month.July, 2026),
            new(12, Month.August, 2026),
            new(13, Month.October, 2026),
            new(16, Month.October, 2026), // Bangkok only
            new(23, Month.October, 2026),
            new(7, Month.December, 2026),
            new(10, Month.December, 2026),
            new(31, Month.December, 2026),
            new(1, Month.January, 2027),
            new(22, Month.February, 2027),
            new(6, Month.April, 2027),
            new(13, Month.April, 2027),
            new(14, Month.April, 2027),
            new(15, Month.April, 2027),
            new(3, Month.May, 2027),
            new(4, Month.May, 2027),
            new(20, Month.May, 2027),
            new(3, Month.June, 2027),
            new(19, Month.July, 2027),
            new(28, Month.July, 2027),
            new(12, Month.August, 2027),
            new(13, Month.October, 2027),
            new(25, Month.October, 2027),
            new(6, Month.December, 2027),
            new(10, Month.December, 2027),
            new(31, Month.December, 2027),
        ];

        Calendar c = new Thailand();
        Assert.Equal(expectedHol, c.HolidayList(new Date(1, Month.January, 2026), new Date(31, Month.December, 2027)));
    }
}
